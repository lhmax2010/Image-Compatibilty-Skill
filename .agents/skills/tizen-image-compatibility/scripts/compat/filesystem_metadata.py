"""Original metadata and virtual-image links; never host-target path traversal."""
from collections import defaultdict,deque
import hashlib,posixpath,re
from .file_facts import rows as file_rows

LOST={'UNKNOWN','NOT_RESTORED','UNAVAILABLE','NOT_PROVIDED'}

def lost(value):return isinstance(value,str) and value in LOST


def prepare(root,m):
    entries={};duplicates=set();invalid=0
    for row in m.get('filesystem',()):
        path=row.get('path') if isinstance(row,dict) else None
        if not isinstance(path,str) or not path.startswith('/') or posixpath.normpath(path)!=path:invalid+=1;continue
        if path in entries:duplicates.add(path)
        entries[path]=row
    groups=defaultdict(list);known={}
    scope=m.get('image',{}).get('input_evidence_scope',{})
    for row in file_rows(root,m):
        if row.get('record_type')!='METADATA':continue
        path=row['path'];entries.setdefault(path,row)
        if row.get('file_identity') and row.get('type')!='directory':
            groups[row['file_identity']].append(path)
            known[path]=(row.get('original_link_status')=='OBSERVED' and scope.get('hardlinks')!='NOT_RESTORED'
                         and (row.get('identity_source')=='TAR_HEADERS' or scope.get('hardlinks')=='OBSERVABLE'))
    links={};descriptors=[]
    for paths in groups.values():
        paths=sorted(set(paths));sha=hashlib.sha256()
        for path in paths:
            raw=path.encode();sha.update(len(raw).to_bytes(8,'big'));sha.update(raw)
        descriptor={'members_sha256':sha.hexdigest(),'members_count':len(paths),'examples':paths[:20],
                    'known':all(known.get(p,False) for p in paths)}
        descriptors.append((descriptor,paths))
        for path in paths:links[path]=descriptor
    complete=bool(m.get('filesystem_path_inventory_complete') or m.get('collection_complete')) and not invalid and not duplicates
    return {'manifest':m,'entries':entries,'duplicates':duplicates,'invalid':invalid,'complete':complete,'links':links,'groups':descriptors}


def resolve_link(path,entries,complete,excluded=()):
    """Resolve target components using only image records; root dot-dot clamps."""
    queue=deque(path.split('/'));stack=[];hops=0;seen=set();steps=0
    while queue:
        steps+=1
        if steps>4096:return {'status':'UNKNOWN','reason_code':'VIRTUAL_PATH_LIMIT'}
        part=queue.popleft()
        if part in ('','.'):continue
        if part=='..':
            if stack:stack.pop()
            continue
        current='/'+'/'.join(stack+[part]);row=entries.get(current)
        if row is None:
            if any(current==p or current.startswith(p.rstrip('/')+'/') for p in tuple(excluded)+('/proc','/sys','/dev')):
                return {'status':'UNKNOWN','reason_code':'VIRTUAL_SCOPE_EXCLUDED'}
            return {'status':'BROKEN' if complete else 'UNKNOWN','reason_code':'TARGET_MISSING' if complete else 'PATH_INVENTORY_INCOMPLETE'}
        if row.get('type')=='symlink':
            target=row.get('target')
            if not isinstance(target,str) or not target:return {'status':'UNKNOWN','reason_code':'SYMLINK_TARGET_UNAVAILABLE'}
            key=(current,tuple(queue))
            if key in seen:return {'status':'BROKEN','reason_code':'SYMLINK_CYCLE'}
            seen.add(key);hops+=1
            if hops>40:return {'status':'UNKNOWN','reason_code':'SYMLINK_DEPTH_LIMIT'}
            if target.startswith('/'):stack=[]
            queue.extendleft(reversed(target.split('/')))
        else:
            if queue and row.get('type')!='directory':return {'status':'BROKEN','reason_code':'TARGET_PARENT_NOT_DIRECTORY'}
            stack.append(part)
    return {'status':'PRESENT_IN_INVENTORY','reason_code':'VIRTUAL_TARGET_OBSERVED','target':'/'+'/'.join(stack),
            'policy':'No host existence, access-permission or Runtime claim.'}


def mode(value):
    if type(value) is int and 0<=value<=0o177777:return value&0o7777
    if isinstance(value,str) and re.fullmatch(r'(?:0o)?[0-7]{1,7}',value):return int(value,8)&0o7777
    return None


def field(side,path,name):
    row=side['entries'].get(path)
    if row is None:return side['complete'],None,'ABSENT_FROM_COMPLETE_SCOPE' if side['complete'] else 'PATH_UNOBSERVED'
    if path in side['duplicates']:return False,None,'DUPLICATE_PATH_METADATA'
    image=side['manifest'].get('image',{});scope=image.get('input_evidence_scope',{})
    loss=image.get('extraction_metadata_loss',{});available=row.get('metadata_available') or {}
    if name in ('mode','suid','sgid','sticky'):
        value=mode(row.get('mode'))
        known=(available.get('mode') is True or scope.get('uid_gid_mode') in ('OBSERVABLE','ARCHIVE_METADATA'))
        if lost(loss.get('mode')) or lost(loss.get('permissions')):known=False
        if value is None or not known:return False,None,'ORIGINAL_MODE_UNAVAILABLE'
        return True,value if name=='mode' else bool(value&{'suid':0o4000,'sgid':0o2000,'sticky':0o1000}[name]),'RECORDED_MODE'
    if name in ('uid','gid'):
        known=available.get(name,scope.get('uid_gid_mode') in ('OBSERVABLE','ARCHIVE_METADATA'))
        if (any(lost(loss.get(k)) for k in ('ownership','uid_gid','uid_gid_mode')) or loss.get('xattr_restore')=='SUPPRESSED_BY_SANDBOX'):known=False
        value=row.get(name)
        if type(value) is not int or value<0 or not known:return False,None,'ORIGINAL_OWNERSHIP_UNAVAILABLE'
        return True,value,'RECORDED_OWNERSHIP'
    if name=='symlink_target':
        if row.get('type')!='symlink':return True,None,'NOT_APPLICABLE'
        value=row.get('target');return isinstance(value,str),value if isinstance(value,str) else None,'RECORDED_TARGET' if isinstance(value,str) else 'TARGET_UNAVAILABLE'
    if row.get('type')=='directory':return True,None,'NOT_APPLICABLE'
    group=side['links'].get(path)
    if not group or not group['known']:return False,None,'ORIGINAL_LINK_GROUP_UNAVAILABLE'
    return True,{k:v for k,v in group.items() if k!='known'},'RECORDED_LINK_TOPOLOGY'


def compare(left,right):
    for path in sorted(left['entries'].keys()|right['entries'].keys()):
        old,new=left['entries'].get(path),right['entries'].get(path);values=[]
        for name in ('mode','uid','gid','suid','sgid','sticky','symlink_target','hardlink_group'):
            ka,a,ra=field(left,path,name);kb,b,rb=field(right,path,name)
            values.append({'field':name,'baseline':a,'candidate':b,'status':'UNKNOWN' if not ka or not kb else 'UNCHANGED' if a==b else 'CHANGED',
                           'baseline_reason':ra,'candidate_reason':rb})
        record={'component':path,'status':'UNKNOWN' if any(v['status']=='UNKNOWN' for v in values) else 'OBSERVATION',
            'reason_code':'FILESYSTEM_METADATA_OBSERVATION','fields':values,'baseline_type':(old or {}).get('type'),'candidate_type':(new or {}).get('type'),
            'presence':'ADDED' if old is None and left['complete'] else 'REMOVED' if new is None and right['complete'] else 'UNOBSERVED' if old is None or new is None else 'PAIRED',
            'policy':'Input metadata only; not access-control or security-strength certification.'}
        for side,name in ((left,'baseline'),(right,'candidate')):
            if side['entries'].get(path,{}).get('type')=='symlink':
                record[name+'_target_check']=resolve_link(path,side['entries'],side['complete'],side['manifest'].get('filesystem_exclusions',{}).get('paths',()))
        yield record
    for side,name in ((left,'baseline'),(right,'candidate')):
        if not side['entries']:
            empty=side['complete'] and not side['manifest'].get('repository')
            yield {'side':name,'status':'NOT_APPLICABLE' if empty else 'UNKNOWN',
                'reason_code':'EMPTY_FILESYSTEM_INVENTORY' if empty else 'FILESYSTEM_METADATA_SCOPE_UNAVAILABLE',
                'scope':'AVAILABLE_ARCHIVES_NOT_ASSEMBLED_ROOTFS' if side['manifest'].get('repository') else 'IMAGE_INVENTORY',
                'policy':'No filesystem metadata is inferred from an empty or unavailable installed-tree inventory.'}
        if side['invalid']:yield {'side':name,'status':'UNKNOWN','reason_code':'METADATA_RECORD_UNADDRESSABLE','count':side['invalid']}


def group_rows(sides):
    for name,side in sides.items():
        for descriptor,paths in side['groups']:
            if len(paths)<2:continue
            for path in paths:yield {'side':name,'component':path,'status':'OBSERVATION' if descriptor['known'] else 'UNKNOWN',
                'reason_code':'INPUT_LINK_GROUP','members_sha256':descriptor['members_sha256'],'members_count':len(paths),
                'original_metadata_known':descriptor['known']}


def write(output,a,b,result,config,artifacts):
    from .observation_reports import emit
    sides={name:prepare(output,m) for name,m in (('baseline',a),('candidate',b))}
    primary=emit(output,'filesystem-metadata-observations.csv',compare(*sides.values()),config,artifacts)
    groups=emit(output,'hardlink-groups.csv',group_rows(sides),config,artifacts)
    return primary|{'rows':primary['rows']+groups['rows'],'files':primary['files']|groups['files'],
                    'scope':'Virtual input inventory only; original ownership/link loss remains UNKNOWN.'}
