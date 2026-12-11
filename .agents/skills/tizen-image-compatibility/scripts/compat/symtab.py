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
