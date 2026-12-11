"""Declared build labels and observed compiler/linker evidence stay distinct."""
from collections import Counter
import re
from .core import finding,canonical,digest
from .profile import instrumentation

VERSION=re.compile(r'\b\d{1,6}(?:\.\d{1,6}){1,3}\b')
RULES=(('compiler','CLANG',re.compile(r'\bclang(?:\+\+)?\s+version\b',re.I)),
       ('compiler','GCC',re.compile(r'\bGCC\b|\bGNU C(?:\+\+|\d+)?\b',re.I)),
       ('linker','LLD',re.compile(r'\bLLD\b',re.I)),
       ('linker','BFD',re.compile(r'\bGNU ld\b',re.I)))


def observe(lines,source,status):
    result=[];seen=set()
    for text in lines:
        if not text.strip():continue
        found=False
        for role,family,pattern in RULES:
            marker=pattern.search(text)
            if not marker:continue
            found=True
            version=VERSION.search(text,marker.start())
            value=version[0] if version else None;key=role,family,value,text
            if key in seen:continue
            seen.add(key)
            result.append({'role':role,'family':family,'version':value,'source':source,'status':status,'text':text})
        if not found:
            result.append({'role':'unknown','family':'UNKNOWN','version':None,'source':source,'status':status,'text':text})
    return result


def parse_comment(data):
    return observe(data.decode('utf-8','replace').split('\0'),'ELF_COMMENT','OBSERVED')


def parse_producers(text):
    return observe([line.split('DW_AT_producer',1)[1].lstrip(' :')
                    for line in text.splitlines() if 'DW_AT_producer' in line],'DWARF_PRODUCER','OBSERVED')


def parse_declarations(text):
    return observe(text.splitlines(),'IMAGE_TOOLCHAIN_INFO','DECLARED')


def declared_family(value):
    value=str(value).strip().lower()
    if value in ('gcc','gnu'):return 'GCC'
    if value in ('clang','llvm'):return 'CLANG'
    return None


def observed_counts(manifest):
    compilers=Counter();linkers=Counter();versions=Counter();observed=0
    for obj in manifest.get('elf_objects',[]):
        entries=obj.get('build_evidence',{}).get('observed',[])
        kinds={(r['role'],r['family']) for r in entries}
        versions.update({(r['role'],r['family'],r.get('version')) for r in entries
                         if r['role'] in ('compiler','linker') and r['family']!='UNKNOWN'})
        observed+=any(role in ('compiler','linker') and family!='UNKNOWN' for role,family in kinds)
        compilers.update(family for role,family in kinds if role=='compiler')
        linkers.update(family for role,family in kinds if role=='linker')
    return {'objects':len(manifest.get('elf_objects',[])),'objects_with_observations':observed,
            'compiler_families':dict(sorted(compilers.items())),'linker_families':dict(sorted(linkers.items())),
            'versions':[{'role':key[0],'family':key[1],'version':key[2],'objects':n}
                        for key,n in sorted(versions.items(),key=lambda row:str(row[0]))[:32]],
            'version_identity_sha256':digest(canonical(sorted(versions,key=str)).encode()),
            'version_kinds_omitted':max(0,len(versions)-32)}


def source_differences(a,b):
    records=[]
    for m in (a,b):
        packages=m.get('packages',[]) or [r['package'] for r in (m.get('repository') or {}).get('archives',[])
                                         if r.get('metadata_status')=='COMPLETE']
        index={}
        for p in packages:
            key=p.get('name'),p.get('arch')
            index.setdefault(key,set()).add((p.get('epoch'),p.get('version'),p.get('release')))
        records.append(index)
    common=records[0].keys()&records[1].keys()
    return {'paired_packages':len(common),'version_changed':sum(records[0][key]!=records[1][key] for key in common),
            'unpaired_packages':len(records[0].keys()^records[1].keys())}


def compare_build(a,b):
    observed={side:observed_counts(m) for side,m in (('baseline',a),('candidate',b))}
    findings=[];conflicts=0
    for side,m in (('baseline',a),('candidate',b)):
        user=declared_family(m.get('image',{}).get('toolchain'))
        image_labels={r['family'] for r in m.get('build_evidence',{}).get('declarations',[])
                      if r.get('role')=='compiler'}
        compilers=set(observed[side]['compiler_families'])
        if user and (image_labels and user not in image_labels or compilers and user not in compilers):
            conflicts+=1
            findings.append(finding('elf',side,'toolchain declaration and observed sample',
                {'user_declared':user,'image_declared':sorted(image_labels)},
                {key:value for key,value in observed[side].items() if key!='version_identity_sha256'},
                'UNKNOWN','LOW','image declarations and per-object compiler/linker observations',
                reason_code='TOOLCHAIN_LABEL_MISMATCH',
                impact='Labels disagree with declarations or the observed sample; this does not prove compiler provenance for every object.')|
                {'analysis_origin':'build_evidence_v1_4'})
    source=source_differences(a,b)
    instrument={side:dict(sorted(Counter(kind for obj in m.get('elf_objects',[]) for kind in instrumentation(obj)).items()))
                for side,m in (('baseline',a),('candidate',b))}
    have_tools=all(row['objects_with_observations'] for row in observed.values())
    identities=[value['version_identity_sha256'] for value in observed.values()]
    different_tools=identities[0]!=identities[1]
    factors={
        'SOURCE':{'status':'OBSERVED_DIFFERENCE' if source['version_changed'] or source['unpaired_packages'] else 'UNKNOWN',
                  'counts':source,'reason_code':'PACKAGE_VERSIONS_ARE_NOT_SOURCE_EQUIVALENCE_PROOF'},
        'TOOLCHAIN':{'status':'OBSERVED_DIFFERENCE' if conflicts or have_tools and different_tools else
                     'NO_OBSERVED_DIFFERENCE' if have_tools else 'UNKNOWN','label_conflicts':conflicts},
        'INSTRUMENTATION':{'status':'OBSERVED_DIFFERENCE' if instrument['baseline']!=instrument['candidate'] else 'UNKNOWN',
                           'observed':instrument},
        'UNKNOWN':{'status':'UNKNOWN','reason_code':'SOURCE_AND_BUILD_CONFIGURATION_NOT_FULLY_PROVEN'}}
    declared={side:{'user_toolchain':declared_family(m.get('image',{}).get('toolchain')) or 'UNKNOWN',
        'image':[compact(row) for row in m.get('build_evidence',{}).get('declarations',[])][:256]}
        for side,m in (('baseline',a),('candidate',b))}
    return {'observed':observed,'declared':declared,'factors':factors,'interpretation':'Comparability factors; no causal or compatibility certification.'},findings


def compact(row):
    return {key:value for key,value in row.items() if key!='text'}


def collect_object(path,tools,obj):
    from .analysis_budget import blocked,remaining
    if value:=blocked(tools,'build_evidence'):return value
    import os,stat,time
    from .analysis_detail import read_detail,publish,_record
    start=time.monotonic();rows=[];reasons=[];evidence=[];sources={}
    try:
        geometry=read_detail(tools.output,obj['structure']['detail_file'])
        sections=geometry.get('sections')
        if not isinstance(sections,list) or not sections:
            sources['comment']='NOT_VERIFIED';reasons.append('BUILD_SECTIONS_UNAVAILABLE')
        else:
            comments=[s for s in sections if s['name']=='.comment' and s.get('type')!='NOBITS']
            sources['comment']='NOT_APPLICABLE' if not comments else 'COMPLETE'
            fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            with os.fdopen(fd,'rb') as stream:
                before=os.fstat(stream.fileno())
                if not stat.S_ISREG(before.st_mode):raise ValueError('Not a regular object')
                used=0
                for section in comments:
                    used+=section['size']
                    if used>tools.config['analysis']['max_text_bytes']:
                        reasons.append('BUILD_COMMENT_BUDGET_EXCEEDED');sources['comment']='PARTIAL';break
                    if section['offset']>before.st_size or section['size']>before.st_size-section['offset']:
                        raise ValueError('Invalid comment range')
                    stream.seek(section['offset']);data=stream.read(section['size'])
                    if len(data)!=section['size']:raise ValueError('Short comment read')
                    rows.extend(parse_comment(data))
                after=os.fstat(stream.fileno())
                if (before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns):
                    reasons.append('BUILD_OBJECT_CHANGED_DURING_READ')
    except (OSError,ValueError,KeyError,TypeError):
        reasons.append('BUILD_COMMENT_UNAVAILABLE');sources['comment']='PARTIAL'
    if obj.get('debug_info'):
        readelf=tools.path('readelf')
        if not readelf:
            sources['producer']='NOT_EXECUTED';reasons.append('BUILD_PRODUCER_TOOL_UNAVAILABLE')
        else:
            reply=tools.run([readelf,'-W','--debug-dump=info','--debug-dump=no-follow-links','--dwarf-depth=1',str(path)],
                timeout=max(.001,min(tools.config['analysis']['timeout_seconds'],remaining(tools,'build_evidence'))), max_capture_bytes=tools.config['analysis']['max_readelf_bytes'],full_output=True)
            evidence=[reply['stdout_evidence'],reply['stderr_evidence']]
            rows.extend(parse_producers(reply['stdout']))
            complete=not(reply['returncode'] or reply.get('error') or reply.get('stdout_truncated') or reply.get('stderr_truncated') or reply.get('stderr','').strip())
            sources['producer']='COMPLETE' if complete else 'PARTIAL'
            if not complete:reasons.append('BUILD_PRODUCER_COLLECTION_INCOMPLETE')
    else:sources['producer']='NOT_APPLICABLE'
    observed=bounded_observations(rows,reasons)
    detail={'status':'PARTIAL' if reasons else 'COMPLETE','reason_codes':sorted(set(reasons)),
            'format':'BUILD_EVIDENCE','records':rows,'evidence':evidence,'sources':sources,
            'counts':{'observations':len(rows),'unclassified':sum(row['family']=='UNKNOWN' for row in rows)}}
    ref=publish(tools,'structure',detail)
    result={key:detail[key] for key in ('status','reason_codes','counts')}
    result.update(observed=observed,sources=sources,evidence=evidence,detail_file=ref)
    _record(tools,'build_evidence',start,detail['status'])
    return result


def collect_image(image,manifest,tools):
    import hashlib,time,os,stat
    from pathlib import PurePosixPath
    from .analysis_detail import publish,_record
    start=time.monotonic();rows=[];files=[];reasons=[];cap=tools.config['analysis']['max_text_bytes'];used=0
    for entry in manifest.get('filesystem',[]):
        if entry.get('type')!='file' or PurePosixPath(entry['path']).name!='toolchain_info.txt':continue
        if len(files)>=256:
            reasons.append('BUILD_DECLARATION_FILE_LIMIT');break
        path=image.resolve(entry['path'])
        try:
            if not path:raise ValueError('Input unavailable')
            fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            with os.fdopen(fd,'rb') as stream:
                before=os.fstat(stream.fileno())
                if not stat.S_ISREG(before.st_mode):raise ValueError('Input is not a regular file')
                data=stream.read(cap-used+1);after=os.fstat(stream.fileno())
                if (before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns):
                    raise ValueError('Declaration changed during read')
            if len(data)>cap-used:reasons.append('BUILD_DECLARATION_BUDGET_EXCEEDED');break
            used+=len(data)
            declarations=parse_declarations(data.decode('utf-8','replace'))
            rows.extend(declarations)
            files.append({'path':entry['path'],'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
        except (OSError,ValueError):reasons.append('BUILD_DECLARATION_UNREADABLE')
    declarations=bounded_observations(rows,reasons)
    detail={'status':'PARTIAL' if reasons else 'COMPLETE','reason_codes':sorted(set(reasons)),
            'format':'IMAGE_BUILD_DECLARATIONS','records':rows,'files':files,'counts':{'files':len(files),'declarations':len(rows)}}
    ref=publish(tools,'structure',detail)
    _record(tools,'image_build_evidence',start,detail['status'])
    return {key:detail[key] for key in ('status','reason_codes','counts')}|{
        'declarations':declarations,'detail_file':ref,'files':files}


def bounded_observations(rows,reasons):
    observed={}
    for row in rows:
        value=compact(row);key=tuple(sorted(value.items()))
        if key in observed:continue
        if len(observed)>=256:
            reasons.append('BUILD_SUMMARY_BUDGET_EXCEEDED');break
        observed[key]=value
    return list(observed.values())


def render_summary(summary):
    def number(value):return str(value) if type(value) is int and value>=0 else 'UNKNOWN'
    def scalar(value):return value[:80] if isinstance(value,str) else 'UNKNOWN'
    observed=summary.get('observed',{});rows=[]
    for side in ('baseline','candidate'):
        declared=summary.get('declared',{}).get(side,{})
        image=', '.join(scalar(row.get('role'))+' '+scalar(row.get('family'))+' '+scalar(row.get('version'))
                       for row in declared.get('image',[])[:20]) or 'not supplied'
        rows.append((side+' declarations','operator '+scalar(declared.get('user_toolchain'))+'; image '+image+' (DECLARED, not observed compiler execution).'))
    for key,label in (('compiler_families','Observed compilers'),('linker_families','Observed linkers')):
        values=[]
        for side in ('baseline','candidate'):
            entries=observed.get(side,{}).get(key,{})
            values.append(side+' '+(', '.join(scalar(name)+': '+number(n) for name,n in sorted(entries.items())) or 'unavailable'))
        rows.append((label,'; '.join(values)))
    for side in ('baseline','candidate'):
        versions=observed.get(side,{}).get('versions',[])
        values=[scalar(row.get('role'))+' '+scalar(row.get('family'))+' '+scalar(row.get('version'))+
                ' ('+number(row.get('objects'))+' objects)' for row in versions[:20]]
        rows.append((side+' observed versions', '; '.join(values) if values else 'Not available; compiler identity is not verified.'))
        if len(versions)>20:rows.append((side+' version preview',str(len(versions))+' variants; '+str(len(versions)-20)+' hidden; full list in run-summary.json.'))
    factors=summary.get('factors',{});source=factors.get('SOURCE',{}).get('counts',{})
    rows.append(('Source comparability',number(source.get('version_changed'))+' package version/release changes; source equivalence is not proven.'))
    rows.append(('Toolchain labels',number(factors.get('TOOLCHAIN',{}).get('label_conflicts'))+' conflicts in image declarations or the observed sample.'))
    rows.append(('Instrumentation factor',scalar(factors.get('INSTRUMENTATION',{}).get('status'))+'; no causal attribution.'))
    rows.append(('Evidence boundary','Image labels are DECLARED; object strings/producers are OBSERVED. Build options and source equivalence remain unverified.'))
    return rows
