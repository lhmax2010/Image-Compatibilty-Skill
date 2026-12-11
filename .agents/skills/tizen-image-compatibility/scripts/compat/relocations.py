"""Relocation observations and version-scoped loader facts; no host loading."""
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import re
import time

from .analysis_detail import publish,read_detail,_record


HEADER=re.compile(r"^Relocation section '([^']+)' .* contains (\d+) entr(?:y|ies):")
DYNAMIC_HEADER=re.compile(r"^'([^']+)' relocation section .* contains (\d+) bytes:")
ROW=re.compile(r'^\s*([a-fA-F0-9]+)\s+([a-fA-F0-9]+)\s+(R_\w+)(?:\s+(.*?))?\s*$')


def classify_relocation(name):
    if 'IRELATIVE' in name:return 'IRELATIVE'
    if 'TLS' in name or any(x in name for x in ('TPOFF','DTPMOD','DTPOFF')):return 'TLS'
    if name.endswith('_COPY'):return 'COPY'
    if any(x in name for x in ('JUMP_SLOT','JMP_SLOT','GLOB_DAT','GOT','PLT')):return 'PLT_GOT'
    if name in ('RELR','R_RELR') or name.endswith('_RELATIVE'):return 'RELATIVE'
    return 'OTHER'


def parse_relocations(text,*,complete=True,relr=None,word_bytes=None,dynamic_formats=None):
    records=[];counts=Counter();classes=Counter();advertised=0;table=None;fmt=None
    reasons=set();saw_empty=bool(re.search(r'There are no (?:dynamic |static )?relocations',text))
    expected=None;parsed=0
    def reconcile():
        if expected is not None and expected!=parsed:reasons.add('RELOCATION_ROWS_INCONSISTENT')
    for line in text.splitlines():
        header=HEADER.match(line)
        if header:
            reconcile();parsed=0
            table=header[1];fmt='RELA' if table.lower().startswith(('.rela','rela')) else 'RELR' if 'relr' in table.lower() else 'REL'
            expected=None if fmt=='RELR' else int(header[2])
            if fmt!='RELR':advertised+=int(header[2])
            continue
        header=DYNAMIC_HEADER.match(line)
        if header:
            reconcile();parsed=0;expected=None
            table=header[1];fmt=(dynamic_formats or {}).get(table,table if table in ('REL','RELA','RELR') else None)
            width=word_bytes*({'REL':2,'RELA':3,'RELR':1}.get(fmt,0)) if word_bytes in (4,8) else 0
            if not width or int(header[2])%width:reasons.add('RELOCATION_FORMAT_UNKNOWN')
            elif fmt!='RELR':
                expected=int(header[2])//width;advertised+=expected
            continue
        row=ROW.match(line)
        if not row:
            if 'unrecognized:' in line:reasons.add('RELOCATION_TYPE_UNRECOGNIZED')
            continue
        offset,info,kind,tail=row.groups();tail=tail or '';symbol=None;value=None;addend=None
        parsed+=1
        parts=tail.split()
        if len(parts)==1 and re.fullmatch(r'[a-fA-F0-9]+',parts[0]):
            if fmt=='RELA':addend=int(parts[0],16)
            else:value=int(parts[0],16)
        elif parts:
            entry=re.fullmatch(r'([a-fA-F0-9]+)\s+(\S+)(?:\s+([+-])\s+((?:0x)?[a-fA-F0-9]+))?',tail)
            if entry:
                value=int(entry[1],16);symbol=entry[2]
                if entry[3]:addend=int(entry[4],16)*(-1 if entry[3]=='-' else 1)
            else:reasons.add('RELOCATION_SYMBOL_OR_ADDEND_UNPARSED')
        records.append({'offset':int(offset,16),'info':int(info,16),'type':kind,'symbol':symbol,
                        'symbol_value':value,'addend':addend,'format':fmt,'section':table,'raw_fields':tail})
        counts[kind]+=1;classes[classify_relocation(kind)]+=1
    reconcile()
    if len(records)!=advertised:reasons.add('RELOCATION_ROWS_INCONSISTENT')
    if not complete:reasons.add('RELOCATION_COLLECTION_INCOMPLETE')
    if not advertised and not saw_empty and not relr:reasons.add('RELOCATION_INVENTORY_UNAVAILABLE')
    relr=relr or {};expanded=0
    for table in relr.get('tables',[]):
        for offset in table['offsets']:
            expanded+=1;records.append({'offset':offset,'type':'RELR','symbol':None,'addend':None,
                                       'format':'RELR','section':None})
    if expanded:counts['RELR']+=expanded;classes['RELATIVE']+=expanded
    return {'status':'PARTIAL' if reasons else 'COMPLETE','reason_codes':sorted(reasons),'records':records,
            'counts':{'total':len(records),'by_type':dict(counts),'by_class':dict(classes),
                      'relr_encoded_entries':relr.get('encoded_entries',0),'relr_decoded_relocations':expanded}}


@lru_cache(maxsize=1)
def capabilities():
    table=Path(__file__).resolve().parents[2]/'references/loader_capabilities.json'
    return json.loads(table.read_text())


def loader_support(kind,machine,glibc):
    facts=capabilities()
    version=re.fullmatch(r'(\d+)\.(\d+)(?:\.(\d+))?',str(glibc))
    rule=facts['machines'].get(str(machine),{}).get(kind)
    if not rule or not version:
        return {'status':'UNKNOWN','reason_code':'LOADER_CAPABILITY_UNKNOWN'}
    current=tuple(int(n or 0) for n in version.groups());minimum=tuple(int(n) for n in rule['minimum_glibc'].split('.'))+(0,)
    return {'status':'SUPPORTED' if current>=minimum else 'UNSUPPORTED',
            'minimum_glibc':rule['minimum_glibc'],'evidence_source':facts['source'],
            'scope':'Upstream glibc baseline; vendor-specific loader capabilities require separate evidence.'}


def collect_relocations(path,tools,structure,*,reply=None):
    from .analysis_budget import blocked,remaining
    if value:=blocked(tools,'relocations'):return value
    start=time.monotonic();tool=tools.path('readelf')
    if not tool:
        detail={'status':'NOT_EXECUTED','reason_codes':['TOOL_UNAVAILABLE'],'records':[],'counts':{'total':0}}
    else:
        if reply is None:
            args=[tool,'-W','-r']
            if structure.get('section_count')==0 and structure.get('dynamic_status')=='COMPLETE':args+=['--use-dynamic']
            reply=tools.run([*args,str(path)],timeout=max(.001,min(tools.config['analysis']['timeout_seconds'],remaining(tools,'relocations'))), max_capture_bytes=tools.config['analysis']['max_readelf_bytes'],full_output=True)
        complete=not (reply['returncode'] or reply.get('error') or reply.get('stdout_truncated')
                      or reply.get('stderr_truncated') or reply.get('stderr','').strip())
        relr={};extra=[];word=None;formats={}
        if structure.get('relr',{}).get('encoded_entries') or structure.get('section_count')==0:
            try:
                facts=read_detail(tools.output,structure['detail_file']);relr=facts['relr']
                word={'ELF32':4,'ELF64':8}.get(facts['header']['class'])
                plt=(facts['dynamic']['tags'].get('PLTREL') or [None])[0]
                if plt in (7,17):formats['PLT']='RELA' if plt==7 else 'REL'
            except (OSError,ValueError) as exc:extra.append('RELR_DETAIL_UNAVAILABLE');complete=False
        detail=parse_relocations(reply['stdout'],complete=complete,relr=relr,word_bytes=word,dynamic_formats=formats)
        detail['reason_codes']=sorted(set(detail['reason_codes']+extra))
        detail['evidence']=[reply['stdout_evidence'],reply['stderr_evidence']]
        detail['tool_exit_code']=reply['returncode']
    ref=publish(tools,'relocations',detail)
    result={key:detail[key] for key in ('status','reason_codes','counts')}
    result['detail_file']=ref;result['evidence']=detail.get('evidence',[])
    _record(tools,'relocations',start,detail['status'])
    return result
