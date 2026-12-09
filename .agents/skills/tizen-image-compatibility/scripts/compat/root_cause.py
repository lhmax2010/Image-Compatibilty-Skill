"""Additive owner-review hypotheses. Never mutate or regrade source findings."""
from collections import Counter,defaultdict
import re
from .core import canonical,digest
from .elf import dynamic_exports,export_inventory_incomplete
from .report_io import csv_rows

KINDS=('LIBRARY_VERSION_SCRIPT_LOSS','CXX_VAGUE_LINKAGE_EXPORT','TOOLCHAIN_RUNTIME_SYMBOL','UNGROUPED')
RUNTIME_PREFIXES=('__asan_','__ubsan_','__tsan_','__gcov_','__llvm_','_Unwind_','__cxa_','__gxx_')


def is_runtime(obj):
    soname=obj.get('soname') or ''
    return bool(obj.get('runtime_symbol_provider') is True or soname.startswith(('libstdc++.','libc++.','libc++abi.','libgcc_s.','libunwind.','libclang_rt.')))


def version_loss(rows,old,new):
    if not old or not new or export_inventory_incomplete(old) or export_inventory_incomplete(new):return False
    versioned={s['name'] for s in dynamic_exports(old) if '@' in s['name']}
    present={s['name'] for s in dynamic_exports(new)}
    lost=versioned-present
    defaults={s.split('@@',1)[0] for s in lost if '@@' in s}
    observed={str(f.get('baseline')).split('@@',1)[0] for f in rows if f.get('reason_code')=='DEFAULT_VERSION_LOOKUP_LOST'}
    removed={f['baseline']['name'] for f in rows if f.get('reason_code')=='EXPORT_REMOVED' and isinstance(f.get('baseline'),dict)}
    return bool(versioned and len(lost)*2>len(versioned) and lost<=removed and defaults and defaults<=observed)


def group(findings,a,b):
    eligible=[f for f in findings if f.get('status')=='INCOMPATIBLE' or f.get('review')]
    before={o['path']:o for o in a.get('elf_objects',[])};after={o['path']:o for o in b.get('elf_objects',[])}
    by_object=defaultdict(list)
    for f in eligible:by_object[f['component']].append(f)
    buckets=defaultdict(list)
    for component,rows in by_object.items():
        script_loss=version_loss(rows,before.get(component),after.get(component))
        for f in rows:
            review=f.get('review',{});symbol=f.get('baseline');symbol=symbol.get('name','') if isinstance(symbol,dict) else str(symbol or '')
            name=review.get('symbol') or symbol;demangled=review.get('demangled','')
            from .observation import cxx_class
            vague=(review.get('cxx_class') or cxx_class(name)) in ('typeinfo','typeinfo_name','vtable','guard','template','cxx_template')
            encoded_namespace=bool(re.match(r'_Z(?:(?:TV|TI|TS)(?:N)?|GVN|N[KVR]*)(?:St|5boost)',name))
            scoped=re.sub(r'^(?:typeinfo(?: name)? for |vtable for |guard variable for )','',demangled)
            if script_loss and f.get('reason_code') in ('EXPORT_REMOVED','DEFAULT_VERSION_LOOKUP_LOST','VERSION_DEFINITION_REMOVED'):
                kind=KINDS[0]
            elif vague and (scoped.startswith(('std::','boost::')) or encoded_namespace) and not is_runtime(before.get(component,{})):
                kind=KINDS[1]
            elif name.startswith(RUNTIME_PREFIXES):kind=KINDS[2]
            else:kind=KINDS[3]
            buckets[kind,component].append(f)
    records=[]
    for (kind,component),rows in sorted(buckets.items()):
        ids=sorted({f['id'] for f in rows})
        records.append(dict(id='RCG-'+digest(canonical([kind,component]).encode())[:24],record_type='root_cause_group',kind=kind,
                            component=component,finding_ids=ids,finding_count=len(ids),review_findings=sum(bool(f.get('review')) for f in rows),
                            by_status=dict(sorted(Counter(f['status'] for f in rows).items())),evidence_level='GROUPING_ONLY',
                            limitation='Owner-review hypothesis; not proof of cause, compatibility or safe removal.'))
    review=sum(bool(f.get('review')) for f in eligible)
    grouped_review=sum(g['review_findings'] for g in records if g['kind']!='UNGROUPED')
    return dict(schema='root-cause-groups/1',groups=records,eligible_findings=len(eligible),review_findings=review,
                grouped_review_findings=grouped_review,review_grouped_share=grouped_review/review if review else None,
                by_kind=dict(sorted(Counter(g['kind'] for g in records).items())),distinct_groups=len(records))


def write(output,result):
    columns=('id','record_type','kind','component','finding_count','review_findings','by_status','finding_ids','evidence_level','limitation')
    csv_rows(output/'root-cause-groups.csv',columns,result['groups'])


def markdown(result):
    rows=sorted(result['groups'],key=lambda g:(-g['finding_count'],g['id']))[:20]
    return ['## Top root-cause groups','','Grouping hypotheses only; original findings and grading are unchanged.','',
            '| Kind | Findings | Owner review |','| --- | ---: | ---: |',
            *[f"| {r['kind']} | {r['finding_count']} | {r['review_findings']} |" for r in rows],'',
            'Full membership: root-cause-groups.csv.','']
