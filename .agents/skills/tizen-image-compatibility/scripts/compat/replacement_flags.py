"""Explicit producer options only; no debug evidence means NOT_EXECUTED."""
from .analysis_detail import read_detail
import re
OPTION=re.compile(r'(?<!\S)(-O(?:[0-3sgz]|fast)|-f(?:no-)?(?:fast-math|strict-aliasing|wrapv|unsigned-char)|-f(?:no-)?stack-protector(?:-all|-strong|-explicit)?)(?=\s|$)')
KEYS=('optimization','fast_math','no_strict_aliasing','wrapv','unsigned_char','stack_protector')
def options(text):
    values=dict.fromkeys(KEYS)
    for flag in OPTION.findall(text):
        if flag.startswith('-O'):values['optimization']=flag
        elif 'stack-protector' in flag:values['stack_protector']=flag
        else:
            name=flag.removeprefix('-f').removeprefix('no-');key={'fast-math':'fast_math','strict-aliasing':'no_strict_aliasing','wrapv':'wrapv','unsigned-char':'unsigned_char'}[name]
            values[key]=flag.startswith('-fno-') if key=='no_strict_aliasing' else not flag.startswith('-fno-')
    return values

def observed(obj,root):
    if not obj:return {'status':'NOT_EXECUTED','reason':'OBJECT_UNPAIRED'}
    summary=obj.get('build_evidence',{});records=summary.get('observed',[]);source=summary.get('sources',{}).get('producer')
    if summary.get('detail_file'):
        detail=read_detail(root,summary['detail_file']);records=detail.get('records',[]);source=detail.get('sources',{}).get('producer',source)
    producers=[r['text'] for r in records if r.get('source')=='DWARF_PRODUCER' and isinstance(r.get('text'),str)]
    if not producers:return {'status':'NOT_EXECUTED','reason':'DEBUG_PRODUCER_NOT_RECORDED'}
    parsed=[options(text) for text in producers];result={}
    for key in KEYS:
        values={row[key] for row in parsed};result[key]=next(iter(values)) if len(values)==1 else sorted(values,key=str)
    status='COMPLETE' if source=='COMPLETE' and all(v is not None and not isinstance(v,list) for v in result.values()) else 'PARTIAL'
    return {'status':status,'reason':'' if status=='COMPLETE' else 'PRODUCER_OPTIONS_INCOMPLETE_OR_MIXED','units':len(producers),'flags':result}

def flags(pair,totals):
    left,right=(observed(o,pair.root) for o in (pair.old,pair.new));changes={}
    for key in KEYS:
        a=left.get('flags',{}).get(key);b=right.get('flags',{}).get(key)
        if a is not None and b is not None and a!=b:changes[key]={'baseline':a,'candidate':b}
    status='NOT_EXECUTED' if all(v['status']=='NOT_EXECUTED' for v in (left,right)) else 'COMPLETE' if all(v['status']=='COMPLETE' for v in (left,right)) else 'PARTIAL'
    return [{'component':pair.component,'package':(pair.old or pair.new).get('rpm_archive_id','UNKNOWN'),'status':status,'reason':'DEBUG_PRODUCER_NOT_RECORDED' if status=='NOT_EXECUTED' else 'PRODUCER_OPTIONS_INCOMPLETE_OR_MIXED' if status=='PARTIAL' else '',
             'baseline':left,'candidate':right,'changed_options':changes}],[]
FLAGS_PROBE=('build_flags','build-flags-diff.csv',('component','package','status','reason','baseline','candidate','changed_options'),flags)
