"""Declared dynamically loaded components; static presence is not loader success."""
from pathlib import PurePosixPath
import re
from .replacement_checks import Pair
from .elf import symbol_identity

def glibc_object(obj):
    name=obj.get('soname') or PurePosixPath(obj['path']).name
    return bool(re.fullmatch(r'(?:lib(?:c|m|dl|pthread|rt|resolv|util|anl)|ld-linux[^/]*)\.so(?:\..*)?',name))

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
    runtime_owners={owners[o['path']] for o in b.get('elf_objects',[]) if glibc_object(o) and o['path'] in owners}
    source_by_owner={(p.get('name'),p.get('arch')):p.get('sourcerpm') for p in b.get('packages',[])}
    runtime_sources={source_by_owner[key] for key in runtime_owners if source_by_owner.get(key)}
    for obj in b.get('elf_objects',[]):
        owner=owners.get(obj['path']);source=source_by_owner.get(owner)
        if glibc_object(obj) or owner in runtime_owners or source and source in runtime_sources:continue
        private=[s['name'] for s in obj.get('imports',[]) if symbol_identity(s['name'])['version']=='GLIBC_PRIVATE' or s.get('version')=='GLIBC_PRIVATE']
        if private:
            rows.append({'component':obj['path'],'kind':'GLIBC_PRIVATE','status':'OBSERVED','target':private,'reason':'GLIBC_PRIVATE_IMPORTED'})
            findings.append(Pair(obj['path'],None,obj,output).emit('GLIBC_PRIVATE_IMPORTED',None,{'symbols':private,'owner_class':'DIFFERENT_OBSERVED_SOURCE' if owner and runtime_sources and source else 'OUTSIDE_KNOWN_RUNTIME_IDENTITIES_OWNER_UNVERIFIED'},dimension='linking'))
    return rows,findings
GLIBC_PROBE=('glibc_components','glibc-dynamic-components.csv',('component','kind','target','status','reason','scope'),components)
