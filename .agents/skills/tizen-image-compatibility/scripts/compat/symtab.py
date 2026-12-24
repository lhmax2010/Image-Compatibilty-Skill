"""Internal symbols are observations, separate from exported ABI contracts."""
from collections import Counter,defaultdict
import re
import time

from .analysis_detail import publish,_record
from .elf import DYNAMIC_SYMBOL_ROW,normalized_dynamic_row
from .elf_struct import union_bytes


CLONE=re.compile(r'(?:\.(?:constprop|isra|part|lto_priv)\.\d+|\.cold(?:\.\d+)?|\.llvm\.[A-Za-z0-9_]+)$')
MAPPING=re.compile(r'^\$([atdx])(?:\..*)?$')


def clone_base(name):
    previous=None
    while name!=previous:
        previous=name;name=CLONE.sub('',name)
    return name


def parse_symtab(text,*,complete=True):
    tables=list(re.finditer(r"^Symbol table '\.symtab' contains (\d+) entr(?:y|ies):\s*\n",text,re.M))
    result={'status':'COMPLETE' if complete else 'PARTIAL','reason_codes':[],
            'symbols':[],'mapping_symbols':[],'alias_groups':[],'icf_candidates':[]}
    if not tables:
        result.update(status='ABSENT_STRIPPED' if complete else 'PARTIAL',
                      reason_codes=['SYMTAB_ABSENT_STRIPPED' if complete else 'SYMTAB_INCOMPLETE'])
        result['counts']={'symbols':0};return result
    if len(tables)!=1:result['reason_codes'].append('SYMTAB_MULTIPLE_TABLES')
    start=tables[0].end();end=re.search(r"^Symbol table '|^Dynamic symbol information|^Histogram ",text[start:],re.M)
    body=text[start:start+end.start()] if end else text[start:]
    rows=[];malformed=0
    for line in body.splitlines():
        match=DYNAMIC_SYMBOL_ROW.match(line)
        if not match:
            if re.match(r'^\s*\d+:',line):malformed+=1
            continue
        index,value,size,kind,binding,visibility,section,name=normalized_dynamic_row(match)
        name=(name or '').strip()
        # Unlike a public interface inventory, local section/null symbols may
        # have no name. Retain physical rows and validate advertised positions.
        rows.append(dict(index=int(index),value=int(value,16),size=int(size,16) if size.lower().startswith('0x') else int(size),
            type=kind,binding=binding,visibility=visibility,section=section,name=name,
            defined=section!='UND',clone_base=clone_base(name),clone_candidate=clone_base(name)!=name))
    if (malformed or len(rows)!=int(tables[0][1]) or any(row['index']!=i for i,row in enumerate(rows))):
        result['reason_codes'].append('SYMTAB_ROWS_INCONSISTENT')
    if not complete:result['reason_codes'].append('SYMTAB_INCOMPLETE')
    if result['reason_codes']:result['status']='PARTIAL'
    result['symbols']=rows;groups=defaultdict(list);same_address=defaultdict(list);ranges=defaultdict(list)
    for row in rows:
        mapping=MAPPING.fullmatch(row['name'])
        if mapping and row['defined']:
            result['mapping_symbols'].append({'section':row['section'],'value':row['value'],
                'mode':{'a':'ARM','t':'THUMB','d':'DATA','x':'AARCH64'}[mapping[1]],'name':row['name']})
        if row['defined'] and row['size'] and row['section'].isdigit() and row['name']:
            groups[(row['section'],row['value'],row['size'])].append(row['name'])
            if row['type'] in ('FUNC','IFUNC','GNU_IFUNC'):
                same_address[(row['section'],row['value'])].append(row['name'])
                ranges[row['section']].append((row['value'],row['value']+row['size']))
    result['alias_groups']=[{'section':key[0],'value':key[1],'size':key[2],'names':sorted(set(names)),
                            'status':'CANDIDATE'} for key,names in sorted(groups.items()) if len(set(names))>1]
    result['icf_candidates']=[{'section':key[0],'value':key[1],'names':sorted(set(names)),'status':'CANDIDATE'}
                             for key,names in sorted(same_address.items()) if len(set(names))>1]
    result['counts']={'symbols':len(rows),'by_type':dict(Counter(r['type'] for r in rows)),
        'by_binding':dict(Counter(r['binding'] for r in rows)),
        'by_visibility':dict(Counter(r['visibility'] for r in rows)),
        'defined':sum(r['defined'] for r in rows),'local':sum(r['binding']=='LOCAL' for r in rows),
        'absolute':sum(r['section']=='ABS' for r in rows),'common':sum(r['section'] in ('COM','COMMON') for r in rows),
        'undefined_weak':sum(not r['defined'] and r['binding']=='WEAK' for r in rows),
        'mapping_symbols':len(result['mapping_symbols']),'alias_groups':len(result['alias_groups']),
        'icf_candidates':len(result['icf_candidates']),'clone_candidates':sum(r['clone_candidate'] for r in rows),
        'function_bytes_unique':sum(union_bytes(values) for values in ranges.values())}
    return result


def collect_symtab(path,tools,geometry=None):
    from .analysis_budget import blocked,remaining
    if value:=blocked(tools,'symtab'):return value
    start=time.monotonic();tool=tools.path('readelf');evidence=[]
    if tool and geometry and geometry.get('status')=='COMPLETE' and geometry.get('detail_file'):
        from .analysis_detail import read_detail
        parsed=read_detail(tools.output,geometry['detail_file'])
        if parsed.get('status')=='COMPLETE' and parsed.get('header') and isinstance(parsed.get('sections'),list) and not any(s.get('name')=='.symtab' or s.get('type')=='SYMTAB' for s in parsed['sections']):
            detail=parse_symtab('',complete=True);detail['collection_source']='PARSED_SECTION_HEADERS'
            ref=publish(tools,'symbols',detail);_record(tools,'symtab',start,detail['status'])
            return {k:detail[k] for k in ('status','reason_codes','counts')}|{'detail_file':ref,'evidence':[]}

    if not tool:
        detail={'status':'NOT_EXECUTED','reason_codes':['TOOL_UNAVAILABLE'],'counts':{'symbols':0}}
    else:
        reply=tools.run([tool,'-W','-s','-wN',str(path)],timeout=max(.001,min(tools.config['analysis']['timeout_seconds'],remaining(tools,'symtab'))), max_capture_bytes=tools.config['analysis']['max_readelf_bytes'],full_output=True)
        complete=not (reply['returncode'] or reply.get('error') or reply.get('stdout_truncated')
                      or reply.get('stderr_truncated') or reply.get('stderr','').strip())
        detail=parse_symtab(reply['stdout'],complete=complete)
        detail['evidence']=[reply['stdout_evidence'],reply['stderr_evidence']]
        detail['tool_exit_code']=reply['returncode'];evidence=detail['evidence']
    ref=publish(tools,'symbols',detail)
    result={key:detail[key] for key in ('status','reason_codes','counts')}
    result.update(detail_file=ref,evidence=evidence)
    _record(tools,'symtab',start,detail['status'])
    return result


# Supplemental inventories never replace parse_symtab(), exports or imports.
ROW_KEYS=('name','value','size','type','binding','visibility','section')


def symbol_table(rows,*,status,reason_codes=(),exported=()):
    public={tuple(s.get(k) for k in ROW_KEYS) for s in exported};symbols=[];row_gaps=False
    for source in rows:
        row=dict(source) if isinstance(source,dict) else {'invalid_record':type(source).__name__};row['raw_name']=row.get('raw_name',row.get('name',''))
        missing=[k for k in ROW_KEYS if k not in row or (k in ('value','size') and (type(row[k]) is not int or row[k]<0)) or (k not in ('value','size') and not isinstance(row[k],str))]
        if missing:row_gaps=True;row['missing_fields']=missing
        for key in missing:row[key]=None
        row['name']=row.get('name') or ''
        row['name']=re.sub(r' \(\d+\)$','',row.get('name',''))
        section=row['section'];row['defined']=None if not isinstance(section,str) else section!='UND'
        row['definition_state']='UNDEFINED' if section=='UND' else 'ABSOLUTE' if section=='ABS' else 'COMMON' if section in ('COM','COMMON') else 'DEFINED' if isinstance(section,str) and section.isdecimal() else 'UNKNOWN'
        row['type_class']='IFUNC' if row['type'] in ('IFUNC','GNU_IFUNC') else row['type'] or 'UNKNOWN'
        row['null_symbol']=row.get('index')==0 and not row['name'] and section=='UND' and row['value']==row['size']==0
        row['public_export']=not missing and tuple(row.get(k) for k in ROW_KEYS) in public
        row['clone_candidate']=clone_base(row['name'])!=row['name'];row['clone_base']=clone_base(row['name'])
        symbols.append(row)
    reasons=list(reason_codes)
    if row_gaps:reasons.append('SYMBOL_ROW_FIELDS_INCOMPLETE')
    if any(s['definition_state']=='UNKNOWN' for s in symbols):reasons.append('SYMBOL_DEFINITION_STATE_UNKNOWN')
    if reasons and status=='COMPLETE':status='PARTIAL'
    ranges=defaultdict(list);same=defaultdict(list);aliases=defaultdict(list);candidates=[]
    for row in symbols:
        if row['defined'] and row['section'].isdecimal() and row['name'] and type(row['value']) is int and type(row['size']) is int:
            same[row['section'],row['value']].append(row)
            aliases[row['section'],row['value'],row['size'],row['type_class']].append(row)
            if row['type_class'] in ('FUNC','IFUNC') and row['size']:
                ranges[row['section']].append((row['value'],row['value']+row['size']))
        if row['clone_candidate']:
            candidates.append({'kind':'LTO_CLONE_HINT' if '.llvm.' in row['name'] or '.lto_priv.' in row['name'] else 'COMPILER_CLONE_HINT',
                'status':'CANDIDATE','name':row['name'],'base_name_hint':row['clone_base'],'evidence':'NAME_SUFFIX_ONLY','identity_equivalence':False})
    for key,values in sorted(same.items()):
        names=sorted({s['name'] for s in values})
        if len(names)<2:continue
        candidates.append({'kind':'SAME_ADDRESS','status':'CANDIDATE','section':key[0],'value':key[1],'names':names,'identity_equivalence':False})
        funcs=sorted({s['name'] for s in values if s['type_class'] in ('FUNC','IFUNC')})
        if len(funcs)>1:candidates.append({'kind':'ICF','status':'CANDIDATE','section':key[0],'value':key[1],'names':funcs,'identity_equivalence':False})
    for key,values in sorted(aliases.items()):
        names=sorted({s['name'] for s in values})
        if len(names)>1:candidates.append({'kind':'ALIAS_SAME_RANGE','status':'CANDIDATE','section':key[0],'value':key[1],'size':key[2],'type':key[3],'names':names,'identity_equivalence':False})
    counts={'rows':len(symbols),'null_rows':sum(s['null_symbol'] for s in symbols),
        'by_type':dict(Counter(s['type'] or 'UNKNOWN' for s in symbols)),'by_binding':dict(Counter(s['binding'] or 'UNKNOWN' for s in symbols)),
        'by_visibility':dict(Counter(s['visibility'] or 'UNKNOWN' for s in symbols)),
        'by_definition_state':dict(Counter(s['definition_state'] for s in symbols)),
        'public_exports':sum(s['public_export'] for s in symbols),
        'local':sum(s['binding']=='LOCAL' and not s['null_symbol'] for s in symbols),
        'internal_defined':sum(bool(s['defined']) and not s['public_export'] for s in symbols),
        'undefined_strong':sum(s['definition_state']=='UNDEFINED' and s['binding']=='GLOBAL' for s in symbols),
        'undefined_weak':sum(s['definition_state']=='UNDEFINED' and s['binding']=='WEAK' for s in symbols),
        'absolute':sum(s['definition_state']=='ABSOLUTE' for s in symbols),
        'common':sum(s['definition_state']=='COMMON' for s in symbols),
        'function_bytes_unique':sum(union_bytes(v) for v in ranges.values())}
    return {'status':status,'reason_codes':sorted(set(reasons)),'symbols':symbols,'counts':counts,'candidates':candidates,
        'counts_scope':'ALL_REPORTED_PHYSICAL_ROWS' if status=='COMPLETE' else 'OBSERVED_ROWS_ONLY',
        'classification_axes':'Non-exclusive; public export matches reuse the existing ABI export inventory.',
        'byte_scope':'Per table and section virtual ranges; never sum dynsym and symtab or infer physical file/RSS bytes.'}


def parse_dynamic_inventory(text,*,complete=True,exported=()):
    headers=list(re.finditer(r"^Symbol table '\.dynsym' contains (\d+) entr(?:y|ies):\s*\n",text,re.M))
    if not headers:return symbol_table([],status='ABSENT' if complete else 'PARTIAL',reason_codes=[] if complete else ['DYNSYM_NOT_OBSERVED'],exported=exported)
    begin=headers[0].end();end=re.search(r"^Symbol table '|^Dynamic symbol information|^Histogram |^Version (?:symbols|definition|needs) section|^Relocation section|^Displaying notes found|^Attribute Section:",text[begin:],re.M)
    body=text[begin:begin+end.start()] if end else text[begin:];rows=[];bad=0
    for line in body.splitlines():
        match=DYNAMIC_SYMBOL_ROW.match(line)
        if not match:
            bad+=bool(re.match(r'^\s*\d+:',line));continue
        index,value,size,kind,binding,visibility,section,name=normalized_dynamic_row(match)
        try:rows.append({'index':int(index),'name':(name or '').strip(),'value':int(value,16),'size':int(size,16 if size.lower().startswith('0x') else 10),'type':kind,'binding':binding,'visibility':visibility,'section':section})
        except ValueError:bad+=1
    reasons=[]
    if len(headers)!=1:reasons.append('DYNSYM_MULTIPLE_TABLES')
    if bad or len(rows)!=int(headers[0][1]) or any(row['index']!=i for i,row in enumerate(rows)):reasons.append('DYNSYM_ROWS_INCONSISTENT')
    if not complete:reasons.append('DYNSYM_CAPTURE_INCOMPLETE')
    return symbol_table(rows,status='PARTIAL' if reasons else 'COMPLETE',reason_codes=reasons,exported=exported)


def inventory_from_observations(obj,internal,text,*,capture_complete):
    from .elf import dynamic_exports
    exported=list(dynamic_exports(obj))
    dyn=parse_dynamic_inventory(text,complete=capture_complete,exported=exported)
    if dyn['status']=='ABSENT' and ('Dynamic section at offset' in text or obj.get('structure',{}).get('dynamic_status')=='COMPLETE'):
        dyn['status']='PARTIAL';dyn['reason_codes']=['DYNSYM_TABLE_NOT_OBSERVED']
    if not text and (obj.get('exports') or obj.get('imports')):
        dyn=symbol_table([dict(s,index=i) for i,s in enumerate(list(obj.get('exports',[]))+list(obj.get('imports',[])))],
            status='PARTIAL',reason_codes=['LEGACY_DYNSYM_SUBSET_ONLY'],exported=exported)
    sym=symbol_table(internal.get('symbols',[]),status=internal.get('status','NOT_EXECUTED'),
        reason_codes=internal.get('reason_codes',['SYMTAB_NOT_OBSERVED']),exported=exported)
    preferred=sym if sym['status']=='COMPLETE' else dyn
    return {'schema':'symbol-observations/1','status':'OBSERVED','tables':{'.dynsym':dyn,'.symtab':sym},
        'byte_summary':{'preferred_table':'.symtab' if preferred is sym else '.dynsym',
            'function_bytes_unique':preferred['counts']['function_bytes_unique'],'counts_scope':preferred['counts_scope'],
            'tables_are_not_additive':True},'counts':{'.dynsym':dyn['counts'],'.symtab':sym['counts']},'compatibility_assessment':'NOT_PERFORMED'}


def collect_symbol_inventory(obj,text,tools,*,capture_complete):
    from .analysis_budget import blocked
    from .analysis_detail import read_detail
    if value:=blocked(tools,'symbol_inventory'):return value
    summary=obj.get('symtab',{})
    internal=read_detail(tools.output,summary['detail_file']) if summary.get('detail_file') else summary
    detail=inventory_from_observations(obj,internal,text,capture_complete=capture_complete)
    ref=publish(tools,'symbols',detail)
    return {'status':detail['status'],'detail_file':ref,'counts':detail.get('counts',{}),'evidence':[]}


def for_object(root,obj,*,limit=4*1024**2):
    from .analysis_detail import read_detail
    from .report_io import open_payload,evidence_path
    from .core import digest
    from .artifacts import ArtifactIntegrityError
    summary=obj.get('symbol_inventory',{})
    if ref:=summary.get('detail_file'):
        value=read_detail(root,ref)
        if 'tables' in value:return value
        tables={name:symbol_table([],status='PARTIAL',reason_codes=value.get('reason_codes',['SYMBOL_DETAIL_UNAVAILABLE'])) for name in ('.dynsym','.symtab')}
        for name,table in tables.items():
            if name in value.get('counts',{}):table['counts']=value['counts'][name]
        return value|{'tables':tables,'byte_summary':{'function_bytes_unique':None,'tables_are_not_additive':True,'counts_scope':'DETAIL_NOT_AVAILABLE'}}
    text='';complete=False
    for ref in obj.get('evidence',[])[:1]:
        if not re.fullmatch(r'evidence/[a-f0-9]{64}\.txt',ref):break
        try:
            with open_payload(evidence_path(root,ref)) as stream:data=stream.read(limit+1)
        except FileNotFoundError:break
        if len(data)>limit:break
        if digest(data)!=ref.rsplit('/',1)[-1].removesuffix('.txt'):raise ArtifactIntegrityError('evidence','symbol source hash mismatch')
        text=data.decode('utf8','replace');complete=bool(obj.get('complete') or obj.get('export_inventory_complete'))
    summary=obj.get('symtab',{});internal=read_detail(root,summary['detail_file']) if summary.get('detail_file') else summary
    return inventory_from_observations(obj,internal,text,capture_complete=complete)
