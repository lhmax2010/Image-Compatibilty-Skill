"""Bounded static hints. Names never resolve providers or authorize execution."""
from collections import Counter
import re
from pathlib import PurePosixPath
from .core import canonical,digest,InputError

LIBRARY=re.compile(r'''(?<![A-Za-z0-9_./+-])([A-Za-z0-9_./+-]+\.so(?:\.[0-9]+)*)(?=$|[\s"'`,;\]\)}:])''')
APIS={'dlopen','dlmopen','g_module_open','g_module_open_full'}


def collect(a,b,repository=None,limit=10000):
    if type(limit) is not int or not 1<=limit<=10000:raise InputError('Invalid dynamic hint bound')
    rows=[];seen=set();deferred=0;oversized=0;unavailable=0
    def emit(kind,side,path,library=None,sha=None,apis=None):
        nonlocal deferred
        basis=dict(kind=kind,side=side,component=path,library_reference=library,target_sha256=sha,apis=apis or [])
        key=digest(canonical(basis).encode())
        if key in seen:return
        # Retain only the bounded published keys; overflow is occurrence-counted.
        if len(rows)>=limit:deferred+=1;return
        seen.add(key)
        rows.append(basis|dict(hint_id='DLH-'+key[:24],state='NOT_EXECUTED',execution_authorized=False,binding_status='NOT_VERIFIED',
            limitation='Static literal/import/path hint only; call reachability, provider, namespace and actual loading remain unverified.'))
    for side,manifest in (('baseline',a),('candidate',b)):
        known={obj['path'] for obj in manifest.get('elf_objects',[])}
        for obj in manifest.get('elf_objects',[]):
            apis=sorted({s.get('base_name') or s.get('name','').partition('@')[0] for s in obj.get('imports',[])}&APIS)
            if apis:emit('DLOPEN_IMPORT_HINT',side,obj['path'],sha=obj.get('sha256'),apis=apis)
            path=obj.get('package_path',obj['path']);parts={p.lower() for p in PurePosixPath(path).parts[:-1]}
            if parts&{'plugin','plugins','extensions'} and (obj.get('type')=='DYN' or LIBRARY.fullmatch(PurePosixPath(path).name)):
                emit('PLUGIN_DIRECTORY_LIBRARY_HINT',side,obj['path'],library=path,sha=obj.get('sha256'))
        for entry in manifest.get('filesystem',[]):
            path=entry['path'];parts={p.lower() for p in PurePosixPath(path).parts[:-1]}
            if path not in known and entry.get('type') in ('file','symlink') and parts&{'plugin','plugins','extensions'} and LIBRARY.fullmatch(PurePosixPath(path).name):
                emit('PLUGIN_DIRECTORY_LIBRARY_HINT',side,path,library=path)
        for record in manifest.get('configurations',[]):
            text=record.get('normalized')
            if not isinstance(text,str):unavailable+=1;continue
            if len(text)>1024**2:oversized+=1;continue
            for line in text.splitlines():
                if line.lstrip().startswith(('#',';')):continue
                for match in LIBRARY.finditer(line):emit('CONFIG_LIBRARY_HINT',side,record['path'],library=match[1])
    return dict(records=rows,by_kind=dict(sorted(Counter(r['kind'] for r in rows).items())),deferred=deferred,oversized_configs=oversized,unavailable_config_texts=unavailable,
                status='PARTIAL' if deferred or oversized or unavailable else 'COMPLETE',runtime_coverage='NOT_VERIFIED',scope='AVAILABLE_STATIC_HINTS_ONLY')
