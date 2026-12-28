"""Observed mitigation regressions are not exploitability or Runtime verdicts."""
import re
from .replacement_kind import EXEC

def state(obj,detail):
    tags=detail.get('dynamic',{}).get('tags',{});kind=detail.get('exec_kind')
    imports={s.get('name','').split('@')[0] for s in obj.get('imports',[])}
    known=obj.get('complete') is True and obj.get('export_inventory_complete') is True
    stack=[p for p in detail.get('program_headers',[]) if p['type']=='GNU_STACK']
    return {'pie':kind=='PIE_EXECUTABLE' if kind in EXEC else None,
        'relro':any(p['type']=='GNU_RELRO' for p in detail.get('program_headers',[])),
        'bind_now':'BIND_NOW' in tags or any(v&8 for v in tags.get('FLAGS',[])) or any(v&1 for v in tags.get('FLAGS_1',[])),
        'stack_protector':'__stack_chk_fail' in imports if known else None,
        'fortified_imports':sum(bool(re.fullmatch('__.+_chk',name)) for name in imports) if known else None,
        'nonexecutable_stack':not bool(stack[0]['flags']&1) if len(stack)==1 else None}

def hardening(pair,totals):
    if not pair.complete:return [{'component':pair.component,'status':'NOT_VERIFIED','reason':'HARDENING_EVIDENCE_UNAVAILABLE'}],[]
    left,right=(state(o,d) for o,d in zip((pair.old,pair.new),pair.details));regressed=[]
    for key,old in left.items():
        new=right[key]
        if old is not None and new is not None and old>new:regressed.append(key)
    rows=[{'component':pair.component,'status':'COMPLETE' if all(v is not None for v in (*left.values(),*right.values())) else 'PARTIAL',
        'reason':'MITIGATION_EVIDENCE_INCOMPLETE' if any(v is None for v in (*left.values(),*right.values())) else '',
        'baseline':left,'candidate':right,'regressed':regressed}]
    return rows,[pair.emit('HARDENING_REGRESSED',{k:left[k] for k in regressed},{k:right[k] for k in regressed},dimension='security')] if regressed else []
HARDENING_PROBE=('hardening','hardening-changes.csv',('component','status','reason','baseline','candidate','regressed'),hardening)
