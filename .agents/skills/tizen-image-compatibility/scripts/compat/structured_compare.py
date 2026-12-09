"""Additive structure/loader observations, never rewriting existing findings."""
from collections import defaultdict
import re

from .analysis_detail import read_detail
from .core import canonical,digest,finding
from .relocations import loader_support
from .resources import paired_objects


def target_glibc(manifest,config):
    declared=config.get('target',{}).get('glibc')
    if declared:return declared,'CONFIGURED'
    observed=[]
    for obj in manifest['elf_objects']:
        if obj.get('soname')!='libc.so.6' or obj.get('export_inventory_complete') is not True:continue
        for row in obj.get('version_definitions',[]):
            if not isinstance(row,dict) or 'BASE' in row.get('flags',[]):continue
            match=re.fullmatch(r'GLIBC_(\d+)\.(\d+)(?:\.(\d+))?',row.get('name',''))
            if match:observed.append(tuple(int(v or 0) for v in match.groups()))
    if not observed:return None,'UNKNOWN'
    version=max(observed)
    return '.'.join(map(str,version[:2]+(version[2:] if version[2] else ()))),'VERSION_DEFINITION_LOWER_BOUND'


def structure(obj,output):
    summary=(obj or {}).get('structure',{})
    if not isinstance(summary,dict):raise ValueError('Invalid structured summary')
    if not summary.get('detail_file'):return None
    value=read_detail(output,summary['detail_file'])
    if not value.get('header'):
        if value.get('status')=='COMPLETE':raise ValueError('Complete structure needs an ELF header')
        return value
    if not isinstance(value.get('program_headers'),list) or not isinstance(value.get('sections'),list):
        raise ValueError('Invalid structured ELF tables')
    for row in value['program_headers']:
        if not isinstance(row,dict) or not isinstance(row.get('type'),str) or any(
                type(row.get(key)) is not int or row[key]<0
                for key in ('index','offset','vaddr','filesz','memsz','flags','align')):
            raise ValueError('Invalid structured program header')
    header=value['header']
    if not isinstance(header,dict) or type(header.get('machine')) is not int or header.get('type') not in (
            'NONE','REL','EXEC','DYN','CORE'):
        raise ValueError('Invalid structured ELF identity')
    dynamic=value.get('dynamic',{})
    if not isinstance(dynamic,dict) or not isinstance(dynamic.get('tags'),dict):
        raise ValueError('Invalid dynamic table')
    if any(not isinstance(name,str) or not isinstance(values,list) or any(type(v) is not int or v<0 for v in values)
           for name,values in dynamic['tags'].items()):
        raise ValueError('Invalid dynamic tag values')
    return value


def observed_structure(obj,output):
    try:return structure(obj,output)
    except (ValueError,TypeError,KeyError) as exc:
        return {'status':'PARTIAL','reason_codes':['STRUCTURE_METADATA_INVALID'],'error_class':type(exc).__name__}


def descriptor(obj,detail):
    return {'source_sha256':(obj or {}).get('sha256'),
            'detail_file':(obj or {}).get('structure',{}).get('detail_file') if isinstance((obj or {}).get('structure',{}),dict) else None,
            'status':(detail or {}).get('status','NOT_EXECUTED')}


def flags(tags):
    return {name:tags[name] for name in ('FLAGS','FLAGS_1','BIND_NOW') if name in tags}


def initializers(tags):
    return {name:tags[name] for name in ('INIT','FINI','INIT_ARRAY','INIT_ARRAYSZ','FINI_ARRAY',
                                       'FINI_ARRAYSZ','PREINIT_ARRAY','PREINIT_ARRAYSZ') if name in tags}


def textrel(tags):
    return 'TEXTREL' in tags or any(value&4 for value in tags.get('FLAGS',[]))


def compare_structured(a,b,config,output,*,repository=None,test_scope=None):
    rows=[];page=config.get('target',{}).get('page_size');glibc,glibc_source=target_glibc(b,config)
    package_owners={}
    if repository:
        for pair in repository['elf_pairs']:
            owners=sorted({pair[key] for key in ('baseline_package_id','candidate_package_id') if pair.get(key)})
            for suffix in ('','/baseline','/candidate'):package_owners[pair['component']+suffix]=owners
    for component,old,new in paired_objects(a,b,repository):
        if test_scope and test_scope.register(component,(old or new).get('package_path') or component) and test_scope.mode=='exclude':continue
        left,right=observed_structure(old,output),observed_structure(new,output)
        if not left and not right:continue  # Legacy reports stay readable.
        refs=[descriptor(obj,value) for obj,value in ((old,left),(new,right))]
        evidence=sorted(set((old or {}).get('evidence',[])+(new or {}).get('evidence',[])))
        def emit(reason,interface,before,after,*,severity='INFO',status='UNKNOWN',dimension='elf'):
            row=finding(dimension,component,interface,before,after,status,severity,
                method='bounded ELF structure and explicit target contract',evidence=evidence,
                reason_code=reason,impact='Observed static structure; runtime behavior is not established.')
            row.update(analysis_origin='structured_analysis_v1_4',analysis_details=refs)
            if repository:
                row['package_ids']=package_owners.get(component,[])
            rows.append(row)
            return row
        if not left or not right or any(d.get('status')!='COMPLETE' for d in (left,right)):
            emit('STRUCTURE_EVIDENCE_INCOMPLETE','structured collection coverage',refs[0],refs[1])
        if right and right.get('status')=='COMPLETE' and right.get('header',{}).get('type') in ('DYN','EXEC'):
            loads=[p for p in right['program_headers'] if p['type']=='LOAD']
            # glibc dl-load.c validates target-page address/file congruence.
            # A small p_align alone is not proof that a mapping is rejected.
            bad=[p for p in loads if page and (p['vaddr']-p['offset'])%page]
            if bad:
                emit('PT_LOAD_PAGE_SIZE_UNSUPPORTED','PT_LOAD target-page address/offset congruence',{'target_page_size':page},
                     {'count':len(bad),'segments':[{'index':p['index'],'offset':p['offset'],'vaddr':p['vaddr'],
                        'remainder':(p['vaddr']-p['offset'])%page} for p in bad]},severity='HIGH',status='INCOMPATIBLE')
            small=[p for p in loads if p['align'] and page and p['align']<page]
            if small and not bad:
                emit('PT_LOAD_SMALL_ALIGNMENT_OBSERVED','PT_LOAD small alignment',{'target_page_size':page},
                     {'count':len(small),'minimum_alignment':min(p['align'] for p in small)},severity='INFO')
            relr=right.get('relr',{})
            if relr.get('encoded_entries'):
                capability=loader_support('RELR',right['header']['machine'],glibc)
                # Symbol namespaces give a version lower bound, not proof that
                # the actual loader lacks a later feature or a vendor backport.
                if capability['status']=='UNSUPPORTED' and glibc_source!='CONFIGURED':
                    capability=capability|{'status':'UNKNOWN','reason_code':'LOADER_VERSION_LOWER_BOUND_ONLY'}
                if capability['status']!='SUPPORTED':
                    added=not (left or {}).get('relr',{}).get('encoded_entries')
                    emit('LOADER_RELOCATION_UNSUPPORTED' if capability['status']=='UNSUPPORTED' else 'RELR_ADDED_LOADER_CAPABILITY_UNKNOWN' if added else 'LOADER_RELOCATION_CAPABILITY_UNKNOWN',
                         'DT_RELR loader capability',{'glibc':glibc,'source':glibc_source},capability,
                         severity='HIGH' if capability['status']=='UNSUPPORTED' else 'MEDIUM',
                         status='INCOMPATIBLE' if capability['status']=='UNSUPPORTED' else 'UNKNOWN',dimension='linking')
        if old and new:
            for reason,key,before,after,status,severity in arm_changes(old,new):
                emit(reason,'ARM '+key,before,after,status=status,severity=severity,dimension='abi')
        if not left or not right:continue
        if not all(d.get('header') for d in (left,right)):continue
        # A fingerprint and source reference replace large per-section payloads
        # in findings. The complete records stay in content-addressed details.
        if left.get('sections')!=right.get('sections'):
            emit('SECTION_LAYOUT_CHANGED','ELF section layout',
                 {'count':len(left['sections']),'fingerprint':digest(canonical(left['sections']).encode())},
                 {'count':len(right['sections']),'fingerprint':digest(canonical(right['sections']).encode())})
        programs=[defaultdict(list),defaultdict(list)]
        for table,detail in zip(programs,(left,right)):
            for p in detail['program_headers']:table[p['type']].append(p)
        for kind in sorted(programs[0].keys()|programs[1].keys()):
            before,after=(p.get(kind,[]) for p in programs)
            if before!=after:
                emit('PROGRAM_HEADER_CHANGED','ELF program header '+kind,
                    {'count':len(before),'fingerprint':digest(canonical(before).encode())},
                    {'count':len(after),'fingerprint':digest(canonical(after).encode())},
                    severity='MEDIUM' if kind in ('TLS','GNU_RELRO','GNU_STACK','DYNAMIC','GNU_PROPERTY') else 'INFO')
        for label,detail in (('baseline',left),('candidate',right)):
            if detail.get('load',{}).get('reason_codes'):
                emit('ELF_LOAD_GEOMETRY_INVALID','PT_LOAD geometry '+label,
                     None,detail['load']['reason_codes'],severity='MEDIUM')
        if all(d.get('status')=='COMPLETE' for d in (left,right)):
            for code,before,after in dynamic_risks(left,right,page=page):
                from .risk_precision import relro_classification,flag_directions
                details={}
                if code in ('RELRO_REMOVED','RELRO_REDUCED'):
                    details=relro_classification(left,right,old,new)
                    if details['subreason'] in ('NO_RELRO_ELIGIBLE_CONTENT','RELRO_MERGED_OR_RESIZED','OBJECT_PAIR_IDENTITY_UNPROVEN'):
                        original=code;code='RELRO_CHANGED_OBSERVATION';details['original_reason']=original
                if code=='DYNAMIC_FLAGS_RISK':details['flag_directions']=flag_directions(before,after)
                row=emit(code,'ELF risk '+(details.get('original_reason') or code),before,after,severity='MEDIUM',dimension='linking')
                if details:row['risk_details']=details
        tags=[d.get('dynamic',{}).get('tags',{}) for d in (left,right)]
        if flags(tags[0])!=flags(tags[1]):
            emit('DYNAMIC_FLAGS_CHANGED','ELF dynamic flags',flags(tags[0]),flags(tags[1]),severity='MEDIUM',dimension='linking')
        if initializers(tags[0])!=initializers(tags[1]):
            emit('INITIALIZATION_CHANGED','ELF initialization contract',initializers(tags[0]),initializers(tags[1]),severity='MEDIUM',dimension='linking')
        if textrel(tags[1]) and not textrel(tags[0]):
            emit('TEXTREL_ADDED','ELF text relocations',False,True,severity='HIGH',dimension='linking')
        reloc=[(obj or {}).get('relocations',{}) for obj in (old,new)]
        if all(r.get('status')=='COMPLETE' for r in reloc):
            counts=[r.get('counts',{}) for r in reloc]
            if counts[0].get('by_type')!=counts[1].get('by_type'):
                emit('RELOCATION_COUNTS_CHANGED','ELF relocation counts',counts[0].get('by_type',{}),counts[1].get('by_type',{}),dimension='linking')
            ir=[c.get('by_class',{}).get('IRELATIVE',0) for c in counts]
            tls=[sorted(k for k,v in c.get('by_type',{}).items() if v and 'TLS' in k) for c in counts]
            if tls[0]!=tls[1]:
                from .risk_precision import tls_models
                row=emit('TLS_MODEL_CHANGED','ELF TLS relocation models',tls[0],tls[1],severity='MEDIUM',dimension='linking')
                row['risk_details']={'tls_direction':'TLS_DIRECTION_'+('_AND_'.join(tls_models(tls[0])) or 'NONE')+'_TO_'+('_AND_'.join(tls_models(tls[1])) or 'NONE')}
            if ir[1]>ir[0]:emit('IRELATIVE_ADDED','ELF resolver relocations',ir[0],ir[1],severity='MEDIUM',dimension='linking')
    return rows


# Different CPU/FP instruction levels do not establish an incompatible PCS.
# Only known, contradictory interface representations are confirmed here.
ARM_EXACT={'Tag_ABI_enum_size':{'int':'int','small':'small'},
           'Tag_ABI_PCS_wchar_t':{'2':'2','4':'4'}}
ARM_OBSERVED=('Tag_ABI_align_needed','Tag_ABI_align_preserved','Tag_ABI_FP_denormal',
              'Tag_ABI_FP_exceptions','Tag_ABI_FP_number_model','Tag_ABI_FP_rounding')


def arm_changes(old,new):
    if 'ARM' not in old.get('machine','') or 'ARM' not in new.get('machine',''):return
    attrs=[o.get('arm_attributes',{}) if isinstance(o.get('arm_attributes',{}),dict) else {} for o in (old,new)]
    for key in (*ARM_EXACT,*ARM_OBSERVED):
        before,after=(a.get(key) for a in attrs)
        if before==after:continue
        reason='ARM_ATTRIBUTE_CHANGED';status='UNKNOWN';severity='MEDIUM'
        if before is None or after is None or not all(o.get('complete') is True and
                o.get('arch_attributes_status')!='NOT_VERIFIED' for o in (old,new)):
            reason='ARM_ATTRIBUTE_EVIDENCE_INCOMPLETE'
        elif key in ARM_EXACT and before in ARM_EXACT[key] and after in ARM_EXACT[key]:
            reason='ARM_ABI_REPRESENTATION_CHANGED';status='INCOMPATIBLE';severity='HIGH'
        yield reason,key,before,after,status,severity


def reconcile_repository(repository,findings):
    """Add new observations to existing ownership; never replace old relations."""
    by_package=defaultdict(list)
    for row in findings:
        if row.get('analysis_origin') not in ('structured_analysis_v1_4','codegen_v1_4','verification_plan_v1_4'):continue
        for owner in row.get('package_ids',[]):by_package[owner].append(row)
    for package in repository['packages']:
        observed=by_package.get(package['id'],[])
        existing=set(package['finding_ids'])
        package['finding_ids'].extend(row['id'] for row in observed if row['id'] not in existing)
        if any(row['status']=='INCOMPATIBLE' for row in observed):package['status']='INCOMPATIBLE'
    incompatible={row['component'] for row in findings if row.get('analysis_origin')=='structured_analysis_v1_4' and row['status']=='INCOMPATIBLE'}
    for pair in repository['elf_pairs']:
        if pair['component'] in incompatible:pair['status']='INCOMPATIBLE'


def dynamic_risks(left,right,*,page):
    """Select explicit risky sub-kinds without treating layout movement as failure."""
    before=defaultdict(list);after=defaultdict(list)
    for table,data in ((before,left),(after,right)):
        for record in data.get('program_headers',[]):table[record['type']].append(record)
    x=lambda records:any(r.get('flags',0)&1 for r in records)
    if after['GNU_STACK'] and x(after['GNU_STACK']) and not x(before['GNU_STACK']):
        yield 'EXECSTACK_ADDED',False,True
    sizes=[sum(p.get('memsz',0) for p in table['GNU_RELRO']) for table in (before,after)]
    if sizes[0] and sizes[1]<sizes[0]:yield ('RELRO_REMOVED' if not after['GNU_RELRO'] else 'RELRO_REDUCED'),*sizes
    aligns=[min((r.get('align',0) for r in table['LOAD'] if r.get('align',0)),default=0) for table in (before,after)]
    if page is None and aligns[0] and aligns[1] and aligns[1]<aligns[0]:yield 'PT_LOAD_ALIGNMENT_DECREASED',*aligns
    def risks(detail):
        tags=detail.get('dynamic',{}).get('tags',{});one=0;zero=0
        for value in tags.get('FLAGS_1',[]):one|=value
        for value in tags.get('FLAGS',[]):zero|=value
        values={name for name,bit in (('NOW',1),('GLOBAL',2),('NODELETE',8),('INITFIRST',32),('NOOPEN',64),('ORIGIN',128)) if one&bit}
        if zero&1:values.add('ORIGIN')
        if zero&8 or 'BIND_NOW' in tags:values.add('NOW')
        return sorted(values)
    values=[risks(d) for d in (left,right)]
    if values[0]!=values[1]:yield 'DYNAMIC_FLAGS_RISK',*values
