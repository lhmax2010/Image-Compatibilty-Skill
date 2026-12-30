"""Observed public runtime definitions in non-runtime ELF, never link proof."""
from collections import Counter
import re
from .core import finding
from .elf import symbol_identity
from .profile import runtime_object
from .resources import paired_objects
from .compiler_runtime import family
from .report_io import csv_rows

FILE='embedded-runtime.csv'
RUNTIME_FAMILIES={'libstdcxx','libcxx','libgcc_s','libunwind','compiler_rt'}


def marker(name):
    name=symbol_identity(name)['base_name']
    if name.startswith('_Unwind_'):return 'UNWINDER_UNSPECIFIED'
    if name.startswith('__cxa_') or name=='__gxx_personality_v0':return 'CXX_ABI_UNSPECIFIED'
    # Only definitions qualified in the runtime namespace, not arbitrary user
    # function signatures with std types in their parameters.
    if re.match(r'^_Z(?:N[KVRrO]*|T[ISV]N)St3__1',name):return 'LIBCXX_NAMESPACE'
    if re.match(r'^_Z(?:N[KVRrO]*St|T[ISV]NSt|St|NS[as])',name):return 'LIBSTDCXX_NAMESPACE'
    return None


def observe(obj,root=None):
    excluded=family(obj.get('soname') or '') in RUNTIME_FAMILIES
    if excluded:return {'status':'NOT_APPLICABLE','basis':'RUNTIME_SONAME','families':[], 'definitions':[]}
    rows=list(obj.get('exports',()))
    tables={}
    if root is not None:
        from .symtab import for_object
        tables=for_object(root,obj).get('tables',{})
        rows.extend(s for table in tables.values() for s in table.get('symbols',()))
    elif obj.get('symtab',{}).get('symbols'):
        tables={'.symtab':obj['symtab']};rows.extend(obj['symtab']['symbols'])
    observed={}
    for row in rows:
        section=row.get('section')
        if (row.get('binding') not in ('GLOBAL','WEAK','UNIQUE','GNU_UNIQUE')
                or row.get('visibility') not in ('DEFAULT','PROTECTED')
                or not isinstance(section,str) or not (section.isdecimal() or section in ('ABS','COM','COMMON'))):
            continue
        name=row.get('name','');code=marker(name)
        if code:observed[name]=code
    return {'status':'OBSERVED' if observed else 'NOT_OBSERVED',
            'basis':'PUBLIC_DEFINED_SYMBOLS_STATIC_EMBEDDING_POSSIBLE_NOT_PROVEN',
            'families':sorted(set(observed.values())), 'definitions':sorted(observed),
            'inventory_status':{'.dynsym':obj.get('export_inventory_status','UNKNOWN'),
                                '.symtab':tables.get('.symtab',{}).get('status','NOT_EXECUTED')},
            'limitations':'Namespace definitions can be template instantiations. Stripped or hidden definitions may be unavailable. No package-name inference or Runtime conclusion.'}


def compare(a,b,config,root=None,repository=None,pairing=None,test_scope=None):
    if 'compiler_runtime' not in config['analysis']['modes']:return {},[],[]
    records=[];findings=[];counts={side:Counter() for side in ('baseline','candidate')}
    for component,left,right in paired_objects(a,b,repository,pairing=pairing):
        if test_scope is not None and test_scope.mode=='exclude' and any(
                test_scope.matches(o.get('package_path') or o['path']) for o in (left,right) if o):continue
        observations=[]
        for side,obj in zip(('baseline','candidate'),(left,right)):
            value=observe(obj,root) if obj and runtime_object(obj) else None
            observations.append(value)
            if value is not None:
                records.append({'side':side,'component':component,'path':obj['path'],**value})
                counts[side].update(value['families'])
        before,after=observations
        # Unpaired/excluded objects are documented in CSV, not compared against
        # a fabricated empty inventory. Missing symbols never prove no runtime.
        if not before or not after or 'NOT_APPLICABLE' in (before['status'],after['status']):continue
        old,new=before['families'],after['families']
        if old==new:continue
        reason='EMBEDDED_CXX_RUNTIME_CHANGED' if (set(old)^set(new))-{'UNWINDER_UNSPECIFIED'} else 'EMBEDDED_UNWINDER_CHANGED'
        item=finding('compiler_runtime',component,'embedded runtime definition observations',before,after,
            'UNKNOWN','MEDIUM','public dynamic and internal symbol definitions',
            sorted(set(left.get('evidence',[])+right.get('evidence',[]))),
            impact='Observed runtime definitions differ; static embedding, hidden/stripped symbols and actual runtime boundaries require verification.',
            reason_code=reason)
        findings.append(item)
    return {'scope':'OBSERVED_DEFINITIONS_NOT_LINK_OR_RUNTIME_PROOF','by_side':{k:dict(v) for k,v in counts.items()},
            'changed_objects':len(findings),'file':FILE},records,findings


def write(output,rows):
    csv_rows(output/FILE,('side','component','path','status','basis','families','definitions','inventory_status','limitations'),rows)
