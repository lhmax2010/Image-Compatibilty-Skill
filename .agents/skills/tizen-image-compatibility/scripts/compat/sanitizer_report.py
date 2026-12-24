"""Instrumentation observations for report context, independent of ABI grading."""
from collections import Counter
from .profile import NEEDED,IMPORTS
KINDS=('ASAN','UBSAN','TSAN','HWASAN')

def rows(manifests):
    for side,m in zip(('baseline','candidate'),manifests):
        for obj in m['elf_objects']:
            if obj.get('elf_runtime_role')=='DEBUG_ONLY':continue
            for direction in ('imports','exports'):
                for symbol in obj.get(direction,[]):
                    for kind in KINDS:
                        if symbol.get('name','').startswith(IMPORTS[kind]):
                            yield {'side':side,'component':obj['path'],'direction':direction,'kind':kind,'symbol':symbol['name']}

def summarize(a,b):
    symbols=Counter();objects={};needed=Counter()
    for row in rows((a,b)):
        key=row['side'],row['kind'];symbols[key]+=1;objects.setdefault(key,set()).add(row['component'])
    for side,m in zip(('baseline','candidate'),(a,b)):
        for obj in m['elf_objects']:
            if obj.get('elf_runtime_role')=='DEBUG_ONLY':continue
            for kind in KINDS:
                if any(name.startswith(NEEDED.get(kind,())) for name in obj.get('needed',[])):
                    key=side,kind;needed[key]+=1;objects.setdefault(key,set()).add(obj['path'])
    sides={side:{'status':'DETECTED' if any((side,k) in objects for k in KINDS) else 'NOT_OBSERVED',
        'by_kind':{k:{'objects':len(objects.get((side,k),())),'symbols':symbols[side,k],'needed_objects':needed[side,k]}
                   for k in KINDS if (side,k) in objects},
        'coverage':'COMPLETE' if all(o.get('export_inventory_complete') for o in m['elf_objects']
            if o.get('elf_runtime_role')!='DEBUG_ONLY' and o.get('export_inventory_status')!='NOT_APPLICABLE') else 'PARTIAL'}
        for side,m in zip(('baseline','candidate'),(a,b))}
    observed=any(row['status']=='DETECTED' for row in sides.values())
    return {'sides':sides,'size_comparability':'NOT_DIRECTLY_COMPARABLE' if observed else 'NO_SANITIZER_EVIDENCE_OBSERVED',
        'interpretation':'Observed instrumentation does not identify compiler flags or establish compatibility; absent evidence is not proof of a non-sanitized build.'}

def banner(value):
    if not any(row['status']=='DETECTED' for row in value.get('sides',{}).values()):return ''
    labels=[side+' '+(', '.join(sorted(row['by_kind'])) or 'not observed') for side,row in value['sides'].items()]
    return 'SANITIZER BUILD EVIDENCE: '+'; '.join(labels)+'. Size differences are NOT DIRECTLY COMPARABLE; sanitizer symbols are grouped separately. No automatic compatibility conclusion.'
