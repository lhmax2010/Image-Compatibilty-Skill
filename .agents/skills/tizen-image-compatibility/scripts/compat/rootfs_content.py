"""Bounded hashes of observed regular files; no security/runtime inference."""
from collections import Counter,defaultdict,deque
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import PurePosixPath
import posixpath
import stat
import time

from .analysis_detail import publish,read_detail,_record
from .core import finding
from .analysis_budget import gate as stage_gate


def hash_regular(root,path,expected_bytes,deadline=None):
    if not isinstance(path,str) or not path.startswith('/') or path!=posixpath.normpath(path) or path.startswith('//'):
        raise ValueError('ROOTFS_PATH_INVALID')
    parts=PurePosixPath(path).parts[1:]
    if not parts or any(p in ('.','..') for p in parts):raise ValueError('ROOTFS_PATH_INVALID')
    directory=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        for component in parts[:-1]:
            child=os.open(component,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=directory)
            os.close(directory);directory=child
        fd=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=directory)
    finally:os.close(directory)
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size!=expected_bytes:raise ValueError('ROOTFS_SOURCE_CHANGED')
        sha=hashlib.sha256();size=0
        while block:=stream.read(min(1024*1024,expected_bytes-size+1)):
            if deadline is not None and time.monotonic()>deadline:raise TimeoutError('ROOTFS_HASH_TIMEOUT')
            size+=len(block)
            if size>expected_bytes:raise ValueError('ROOTFS_SOURCE_CHANGED')
            sha.update(block)
        after=os.fstat(stream.fileno())
        if size!=expected_bytes or (before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns):
            raise ValueError('ROOTFS_SOURCE_CHANGED')
        return sha.hexdigest(),size


def inventory(root,entries,tools,*,path_inventory_complete=False,content_scope_complete=True,
              max_bytes=100*1024**3,chunk_size=1000,workers=1,timeout_seconds=3600,size_provider=None):
    start=time.monotonic();deadline=start+timeout_seconds;reserved=0;counts=Counter();reasons=set();pages=[];pending=[]
    record_complete=True
    if not path_inventory_complete:reasons.add('ROOTFS_PATH_INVENTORY_INCOMPLETE')
    if not content_scope_complete:reasons.add('ROOTFS_SOURCE_CONTENT_SCOPE_INCOMPLETE')
    def prepare(entry,pool):
        nonlocal reserved
        row={key:entry[key] for key in ('path','type','size','mode','target') if key in entry}
        if entry.get('type')!='file':return row,None
        counts['regular_files']+=1;size=entry.get('size');code=None
        if size is None and size_provider is not None:
            try:size=size_provider(entry['path']);row['size']=size
            except OSError:pass
        if type(size) is not int or size<0:code='ROOTFS_SIZE_UNAVAILABLE'
        elif (budget_code:=stage_gate(tools,'rootfs_content')):code=budget_code
        elif reserved+size>max_bytes:code='ROOTFS_HASH_BUDGET_EXCEEDED'
        elif time.monotonic()>deadline:code='ROOTFS_HASH_TIMEOUT'
        else:
            reserved+=size
            return row,pool.submit(hash_regular,root,entry['path'],size,deadline)
        row.update(status='PARTIAL',sha256=None,reason_code=code);return row,None
    def page():
        nonlocal record_complete
        if not pending:return
        detail={'format':'ROOTFS_CONTENT','status':'COMPLETE','reason_codes':[],
                'records':list(pending),'counts':{'records':len(pending)}}
        pages.append(publish(tools,'structure',detail))
        if detail['status']!='COMPLETE':
            reasons.update(detail['reason_codes']);record_complete=False
        counts['stored_records']+=len(detail.get('records',[]));pending.clear()
    def consume(row,future):
        counts['records']+=1
        if future is not None:
            try:
                sha,size=future.result();row.update(status='COMPLETE',sha256=sha)
                counts['hashed_files']+=1;counts['hashed_bytes']+=size
            except OSError as error:
                row.update(status='PARTIAL',sha256=None,
                           reason_code='ROOTFS_HASH_TIMEOUT' if isinstance(error,TimeoutError) else 'ROOTFS_FILE_UNREADABLE')
            except ValueError as error:row.update(status='PARTIAL',sha256=None,reason_code=str(error))
        if row.get('type')=='file' and row.get('status')!='COMPLETE':
            counts['unmeasured_files']+=1;reasons.add(row.get('reason_code','ROOTFS_FILE_UNMEASURED'))
        pending.append(row)
        if len(pending)>=chunk_size:page()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        queue=deque()
        for entry in sorted(entries,key=lambda row:row['path']):
            queue.append(prepare(entry,pool))
            if len(queue)>=workers*2:consume(*queue.popleft())
        while queue:consume(*queue.popleft())
    page()
    counts['hashed_files']+=0;counts['unmeasured_files']+=0
    result={'status':'PARTIAL' if reasons else 'COMPLETE','reason_codes':sorted(reasons),'counts':dict(counts),
            'detail_files':pages,'record_inventory_complete':record_complete and path_inventory_complete,
            'path_inventory_complete':path_inventory_complete,'content_scope_complete':content_scope_complete,
            'interpretation':'Observed representation only; hashes do not prove original security or runtime context.'}
    _record(tools,'rootfs_content',start,result['status'])
    return result


def read_records(root,inventory):
    for ref in inventory.get('detail_files',[]):
        yield from read_detail(root,ref).get('records',[])


def compare_content(a,b,*,baseline_complete,candidate_complete):
    findings=[];removed_hashes=defaultdict(list)
    for path in a.keys()-b.keys():
        if a[path].get('sha256'):removed_hashes[a[path]['sha256']].append(path)
    def emit(code,path,old,new):
        findings.append(finding('filesystem',path,'rootfs content observation',old,new,'UNKNOWN','INFO',
            'bounded full-file hashing and observable path metadata',reason_code=code,
            impact='Static content/availability observation; not proof of ABI, security or runtime compatibility.')|
            {'analysis_origin':'rootfs_content_v1_4'})
    for path in sorted(a.keys()|b.keys()):
        old,new=a.get(path),b.get(path)
        if old is None:emit('ROOTFS_ENTRY_ADDED' if baseline_complete else 'ROOTFS_PATH_UNOBSERVED',path,None,new)
        elif new is None:emit('ROOTFS_ENTRY_REMOVED' if candidate_complete else 'ROOTFS_PATH_UNOBSERVED',path,old,None)
        elif old.get('type')!=new.get('type'):emit('ROOTFS_TYPE_CHANGED',path,old,new)
        elif old.get('type')=='file':
            if not old.get('sha256') or not new.get('sha256'):emit('ROOTFS_FILE_CONTENT_INCOMPLETE',path,old,new)
            elif old['sha256']!=new['sha256']:emit('ROOTFS_CONTENT_CHANGED',path,old,new)
        if old is None and new and new.get('sha256') in removed_hashes:
            paths=sorted(removed_hashes[new['sha256']])
            emit('ROOTFS_CONTENT_MOVED_CANDIDATE',path,{'observed_old_paths':paths[:20],'count':len(paths)},new)
    return findings


def compare_manifests(a,b,root):
    inventories=[m.get('rootfs_content') for m in (a,b)]
    if not any(inventories):return {},[]
    values=[{row['path']:row for row in read_records(root,value)} if value else {} for value in inventories]
    findings=compare_content(*values,baseline_complete=bool(inventories[0] and inventories[0]['record_inventory_complete']),
                            candidate_complete=bool(inventories[1] and inventories[1]['record_inventory_complete']))
    summary={side:{k:v for k,v in (value or {'status':'NOT_EXECUTED'}).items() if k!='detail_files'}
             for side,value in zip(('baseline','candidate'),inventories)}
    summary['findings_by_reason']=dict(Counter(r['reason_code'] for r in findings))
    return summary,findings
