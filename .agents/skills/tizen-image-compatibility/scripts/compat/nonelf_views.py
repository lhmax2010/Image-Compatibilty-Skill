"""Non-ELF candidate classes and potential change domains, without execution."""
from collections import Counter
import posixpath,re
from .file_facts import rows as facts
from .rootfs_content import read_records
from .dependency_graph import bounded

RULES=(('SYSTEMD_UNIT',lambda p:'/systemd/' in p and p.endswith(('.service','.socket','.target','.timer','.mount','.path')),('STARTUP','PERMISSIONS')),
 ('DBUS_IPC',lambda p:'/dbus-1/' in p or '/dbus/' in p,('IPC','STARTUP','PERMISSIONS')),
 ('FIRMWARE',lambda p:'/firmware/' in p,('FIRMWARE','DEVICE_INITIALIZATION')),
 ('LOADER_CONFIG',lambda p:p=='/etc/ld.so.conf' or p.startswith('/etc/ld.so.conf.d/') or p=='/etc/ld.so.preload',('LIBRARY_SEARCH','STARTUP')),
 ('PLUGIN_CONFIG',lambda p:'plugin' in posixpath.basename(p).lower(),('PLUGIN_LOAD',)),
 ('CONFIGURATION',lambda p:p.startswith('/etc/') or p.endswith(('.conf','.cfg','.ini')),('CONFIGURATION','PERMISSIONS')))
DIRECTIVES=re.compile(r'^\s*(Exec\w*|Environment(?:File)?|User|Group|SupplementaryGroups|Capabilities|AmbientCapabilities|LibraryPath|PluginPath|Service|SystemdService)\s*=')


def side_data(root,m):
    entries={r['path']:r for r in m.get('filesystem',()) if r.get('path')}
    for archive in m.get('repository',{}).get('archives',()):
        for row in archive.get('payload_files',()):
            path='/@rpm/'+archive['id']+row['path'];entries[path]=dict(row,path=path,classification_path=row['path'])
    headers={r['path']:r.get('header_kind') for r in facts(root,m) if r.get('record_type')=='METADATA'}
    hashes={r['path']:r.get('sha256') for r in read_records(root,m['rootfs_content'])} if m.get('rootfs_content') else {}
    config={r['path']:r.get('normalized','') for r in m.get('configurations',())}
    return {'entries':entries,'headers':headers,'hashes':hashes,'config':config,
        'elfs':{o['path'] for o in m.get('elf_objects',())},'complete':m.get('filesystem_path_inventory_complete') is True or m.get('collection_complete') is True}


def classification(path,row,header):
    if header=='ELF':return None,(), 'ELF'
    p=row.get('classification_path',path)
    for name,predicate,domains in RULES:
        if predicate(p):return name,domains,'HEADER_NON_ELF_PATH_CANDIDATE' if header in ('OTHER','SCRIPT') else 'PATH_CANDIDATE_CONTENT_UNVERIFIED'
    if header=='SCRIPT':return 'SCRIPT',('STARTUP','PERMISSIONS'),'OBSERVED_SHEBANG'
    if p.endswith(('.sh','.py','.pl','.lua')):return 'SCRIPT',('STARTUP','PERMISSIONS'),'PATH_CANDIDATE_CONTENT_UNVERIFIED'
    return 'OTHER',(),'OBSERVED_NON_ELF' if header=='OTHER' else 'CONTENT_KIND_UNVERIFIED'


def rows(root,a,b):
    left,right=side_data(root,a),side_data(root,b)
    for path in sorted(left['entries'].keys()|right['entries'].keys()):
        old,new=left['entries'].get(path),right['entries'].get(path)
        if path in left['elfs'] or path in right['elfs'] or any(s['headers'].get(path)=='ELF' for s in (left,right)):continue
        if all((r or {}).get('type')!='file' for r in (old,new)):continue
        before,after=(left['hashes'].get(path,(old or {}).get('sha256')),right['hashes'].get(path,(new or {}).get('sha256')))
        change='ADDED' if old is None and left['complete'] else 'REMOVED' if new is None and right['complete'] else 'UNKNOWN' if old is None or new is None or not before or not after else 'CONTENT_CHANGED' if before!=after else 'CONTENT_UNCHANGED'
        archive_scope=bool(a.get('repository') or b.get('repository'))
        if archive_scope and (old is None or new is None):change='UNPAIRED_ARCHIVE_MEMBER'
        classes={};domains=set();uncertain=change=='UNPAIRED_ARCHIVE_MEMBER'
        for name,side,row in (('baseline',left,old),('candidate',right,new)):
            if not row:continue
            kind,impact,basis=classification(path,row,side['headers'].get(path));domains.update(impact)
            classes[name]={'class':kind,'basis':basis};uncertain|='UNVERIFIED' in basis
        directives={side:sorted({match[1] for line in values['config'].get(path,'').splitlines() if (match:=DIRECTIVES.match(line))})
                    for side,values in (('baseline',left),('candidate',right))}
        yield {'component':path,'status':'UNKNOWN' if uncertain or change=='UNKNOWN' else 'OBSERVATION',
            'reason_code':'NON_ELF_FILE_OBSERVATION','change':change,'classification':classes,
            'scope':'RPM_AVAILABLE_ARCHIVES' if archive_scope else 'IMAGE_INVENTORY',
            'potential_change_domains':sorted(domains) if change!='CONTENT_UNCHANGED' or (old or {}).get('mode')!=(new or {}).get('mode') else [],
            'observed_directive_keys':directives,'mode_change_observed':bool(old and new and old.get('mode')!=new.get('mode')),
            'policy':'Path classes and directive keys are candidates; no boot, privilege, plugin or Runtime outcome is inferred.'}
    if not left['entries'] or not right['entries']:
        yield {'status':'UNKNOWN','reason_code':'NON_ELF_INVENTORY_UNAVAILABLE'}


def write(output,a,b,result,config,artifacts):
    from .observation_reports import emit
    counts=Counter()
    def measured():
        for row in bounded(rows(output,a,b),config['analysis']['max_extract_files']):
            for side,value in row.get('classification',{}).items():counts[side+':'+str(value['class'])]+=1
            yield row
    summary=emit(output,'nonelf-change-observations.csv',measured(),config,artifacts)
    return summary|{'classification_counts':dict(counts),'scope':'Only recorded content/headers; missing legacy header evidence is explicit.'}
