"""Deterministic, one-to-one image ELF comparisons with auditable provenance.

Path identity is a comparison location, not proof of ABI compatibility. Only the
SONAME fallback requires a complete matching runtime ABI on both sides.
"""
from collections import Counter, defaultdict
from .elf import abi_key
from .profile import runtime_object
from .report_io import csv_rows

FILE = 'elf-pairing.csv'


def image_pairs(a,b):
    sides = [{o['path']:o for o in m.get('elf_objects',())} for m in (a,b)]
    matched = sides[0].keys() & sides[1].keys()
    catalog = [defaultdict(list),defaultdict(list)]
    for objects,by in zip(sides,catalog):
        for path,obj in objects.items():
            if runtime_object(obj) and obj.get('complete') and obj.get('soname') and all(abi_key(obj)):
                by[obj['soname'],abi_key(obj)].append(path)
    rows=[];used=set(matched)
    def row(left,right,basis,**extra):
        return dict(component=left or right,baseline_object=left,candidate_object=right,match=basis,**extra)
    for path,obj in sorted(sides[0].items()):
        if path in matched:
            rows.append(row(path,path,'PATH'));continue
        key=obj.get('soname'),abi_key(obj)
        targets=catalog[1].get(key,())
        if targets and len(targets)==len(catalog[0].get(key,()))==1 and targets[0] not in used:
            rows.append(row(path,targets[0],'UNIQUE_SONAME_ABI'));used.add(targets[0])
        else:
            basis=('AMBIGUOUS_SONAME_ABI' if targets else 'ABI_UNDETERMINED' if obj.get('soname')
                   and not all(abi_key(obj)) else 'BASELINE_ONLY')
            rows.append(row(path,None,basis,candidate_count=len(targets)))
    for path in sorted(sides[1].keys()-used):
        rows.append(row(None,path,'CANDIDATE_ONLY'))
    return rows


def peers(a,b,pairing=None):
    right={o['path']:o for o in b.get('elf_objects',())}
    return {row['baseline_object']:right.get(row['candidate_object'])
            for row in (image_pairs(a,b) if pairing is None else pairing) if row['baseline_object']}


def summarize(pairing):
    return dict(scope='IMAGE_ELF',by_basis=dict(Counter(row['match'] for row in pairing)),file=FILE)


def write(output,a,b,pairing):
    objects=[{o['path']:o for o in m.get('elf_objects',())} for m in (a,b)]
    def rows():
        for row in pairing:
            yield row|{side+'_abi':abi_key(objects[i][path]) if (path:=row.get(side+'_object')) else None
                       for i,side in enumerate(('baseline','candidate'))}
    csv_rows(output/FILE,('component','baseline_object','candidate_object','match','candidate_count',
                          'baseline_abi','candidate_abi'),rows())
