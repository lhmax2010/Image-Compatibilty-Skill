"""Declared dynamically loaded components; static presence is not loader success."""
from pathlib import PurePosixPath
import re
from .replacement_checks import Pair
from .elf import symbol_identity

def glibc_object(obj):
    name=obj.get('soname') or PurePosixPath(obj['path']).name
    return bool(re.fullmatch(r'(?:lib(?:c|m|dl|pthread|rt|resolv|util|anl)|ld-linux[^/]*)\.so(?:\..*)?',name))

def runtime_anchor(obj):
    name=obj.get('soname') or PurePosixPath(obj['path']).name
    return bool(re.fullmatch(r'(?:libc|ld|ld-linux[^/]*)\.so(?:\..*)?',name))

def gconv_object(obj):
    parts=PurePosixPath(obj['path']).parts
    # Standard library roots, including a multiarch subdirectory; not arbitrary
    # directories merely named gconv or paths traversing out of the module tree.
    return ('..' not in parts and 'gconv' in parts
            and parts.index('gconv')>1 and parts.index('gconv')<len(parts)-1
            and (parts[1] in ('lib','lib64') or len(parts)>2
                 and parts[1]=='usr' and parts[2] in ('lib','lib64')))

def private_imports(obj):
    result=set()
    for row in obj.get('imports',[]):
        identity=symbol_identity(row.get('name',''))
        version=identity['version'] or row.get('version')
        if isinstance(version,dict):version=version.get('name')
        if version=='GLIBC_PRIVATE':result.add(identity['base_name']+'@GLIBC_PRIVATE')
    return result

def text_inputs(manifest):
    return {row['path']:row.get('normalized','') for group in ('configurations','replacement_inputs') for row in manifest.get(group,[]) if row.get('status','COMPLETE')=='COMPLETE' and isinstance(row.get('normalized'),str)}

def components(a,b,config,output,repository):
    rows=[];findings=[];files={r['path']:r for r in b.get('filesystem',[])};texts=text_inputs(b)
    inventory=b.get('filesystem_path_inventory_complete') is True and repository is None
    def emit(path,kind,target,reason,exists):
        status='OBSERVED' if exists else 'NOT_VERIFIED' if not inventory else 'MISSING'
        rows.append({'component':path,'kind':kind,'target':target,'status':status,'reason':reason if not exists else '', 'scope':'FILE_PRESENCE_NOT_DYNAMIC_LOADING'})
        if not exists and inventory:findings.append(Pair(path,None,None,output).emit(reason,None,{'target':target},dimension='linking',subject=target))
    def exists(path):
        row=files.get(path)
        if not row:return False
        if row.get('type')=='file':return True
        if row.get('type')=='symlink':return bool(row.get('resolved') in files and files[row['resolved']].get('type')=='file')
        return False
    if '/etc/nsswitch.conf' in texts:
        services=set()
        for line in texts['/etc/nsswitch.conf'].splitlines():
            line=line.split('#',1)[0]
            if ':' not in line:continue
            body=re.sub(r'\[[^]]*\]',' ',line.split(':',1)[1])
            services.update(v for v in body.split() if re.fullmatch('[A-Za-z0-9_][A-Za-z0-9_.-]*',v))
        for name in sorted(services):
            filename='libnss_'+name+'.so.2';present=any(PurePosixPath(path).name==filename and exists(path) for path in files)
            emit('/etc/nsswitch.conf','NSS',filename,'NSS_MODULE_MISSING',present)
    else:rows.append({'component':'/etc/nsswitch.conf','kind':'NSS','status':'NOT_EXECUTED','reason':'NSS_CONFIGURATION_UNAVAILABLE'})
    configs=[(path,text) for path,text in texts.items() if '/gconv/' in path and (path.endswith('/gconv-modules') or '/gconv-modules.d/' in path and path.endswith('.conf'))]
    for path,text in sorted(configs):
        parent=PurePosixPath(path).parent
        if parent.name=='gconv-modules.d':parent=parent.parent
        for line in text.splitlines():
            fields=line.split('#',1)[0].split()
            if not fields or fields[0]!='module':continue
            if len(fields)<4:rows.append({'component':path,'kind':'GCONV','status':'NOT_VERIFIED','reason':'GCONV_CONFIGURATION_UNPARSED'});continue
            name=fields[3];relative=PurePosixPath(name)
            if relative.is_absolute() or '..' in relative.parts or not re.fullmatch('[A-Za-z0-9_.+/-]+',name):
                rows.append({'component':path,'kind':'GCONV','status':'NOT_VERIFIED','reason':'GCONV_MODULE_PATH_UNSUPPORTED'});continue
            target=str(parent/(name if name.endswith('.so') else name+'.so'));emit(path,'GCONV',target,'GCONV_MODULE_MISSING',exists(target))
    if not configs:rows.append({'component':'gconv','kind':'GCONV','status':'NOT_EXECUTED','reason':'GCONV_CONFIGURATION_UNAVAILABLE'})
    glibc=any(glibc_object(o) for o in b.get('elf_objects',[]))
    if glibc:
        present=any(exists(path) and (path.startswith('/usr/lib/locale/') or path.startswith('/usr/share/locale/')) for path in files)
        emit('/usr/lib/locale','LOCALE','locale data','LOCALE_DATA_MISSING',present)
    else:rows.append({'component':'locale','kind':'LOCALE','status':'NOT_EXECUTED','reason':'GLIBC_IDENTITY_UNAVAILABLE'})
    from .resources import package_sources
    owners,_=package_sources(b)
    # Ownership is observed, never guessed from a binary-package name.
    runtime_owners={owners[o['path']] for o in b.get('elf_objects',[])
                    if runtime_anchor(o) and o['path'] in owners}
    source_by_owner={(p.get('name'),p.get('arch')):p.get('sourcerpm') for p in b.get('packages',[])}
    runtime_sources={source_by_owner[key] for key in runtime_owners
                     if source_by_owner.get(key) not in (None,'','(none)','None')}
    baseline={}
    for obj in a.get('elf_objects',[]):baseline.setdefault(obj['path'],[]).append(obj)
    for obj in b.get('elf_objects',[]):
        owner=owners.get(obj['path']);source=source_by_owner.get(owner)
        if (runtime_anchor(obj) or gconv_object(obj) or owner in runtime_owners
                or source and source in runtime_sources):continue
        private=private_imports(obj)
        if not private:continue
        old=baseline.get(obj['path'],[])
        previous=private_imports(old[0]) if len(old)==1 else set()
        shared=sorted(private & previous)
        if shared:
            rows.append({'component':obj['path'],'kind':'GLIBC_PRIVATE','status':'PRE_EXISTING',
                         'target':shared,'reason':'BASELINE_PRIVATE_IMPORT_PRESENT','scope':'SAME_PATH_IMPORT_DIFFERENCE'})
        added=sorted(private-previous)
        if not added:continue
        # A partial or ambiguous baseline cannot establish that an import was absent.
        complete=(len(old)==1 and old[0].get('complete') is True
                  and old[0].get('export_inventory_complete') is True
                  and old[0].get('export_inventory_status') in (None,'COMPLETE')
                  and obj.get('complete') is True)
        if not complete:
            rows.append({'component':obj['path'],'kind':'GLIBC_PRIVATE','status':'NOT_VERIFIED',
                         'target':added,'reason':'BASELINE_IMPORT_DIFFERENCE_UNVERIFIED','scope':'SAME_PATH_IMPORT_DIFFERENCE'})
            continue
        rows.append({'component':obj['path'],'kind':'GLIBC_PRIVATE','status':'OBSERVED',
                     'target':added,'reason':'GLIBC_PRIVATE_IMPORT_ADDED','scope':'SAME_PATH_IMPORT_DIFFERENCE'})
        findings.append(Pair(obj['path'],old[0],obj,output).emit('GLIBC_PRIVATE_IMPORT_ADDED',
            {'symbols':sorted(previous)}, {'symbols':added,'owner_class':
             'DIFFERENT_OBSERVED_SOURCE' if owner and runtime_sources and source
             else 'OUTSIDE_KNOWN_RUNTIME_IDENTITIES_OWNER_UNVERIFIED'},dimension='linking'))
    return rows,findings
GLIBC_PROBE=('glibc_components','glibc-dynamic-components.csv',('component','kind','target','status','reason','scope'),components)
