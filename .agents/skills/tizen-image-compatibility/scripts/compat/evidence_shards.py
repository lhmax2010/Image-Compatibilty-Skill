"""Seekable blocked gzip storage of exact original evidence bytes."""
from functools import lru_cache
from pathlib import Path
import gzip,hashlib,io,json,os,re,stat,zlib
from .artifacts import ArtifactIntegrityError,DETAIL_NAME,EVIDENCE_NAME

SHARD_NAME=re.compile(r'evidence-shards/part-[0-9]{6}\.gz\Z')
CATALOG='object-evidence.json.gz'
MIN_FILES=128
MAX_ENTRIES=256
SHARD_BYTES=16*1024**2
BLOCK_BYTES=256*1024
STORAGE_KEYS={'file','block_offset','block_bytes','offset','bytes'}


def eligible(name):
    return bool(DETAIL_NAME.fullmatch(name) or name.startswith('evidence/') and EVIDENCE_NAME.fullmatch(name[9:]) and name.endswith('.gz'))


def stamp(path):
    info=path.stat(follow_symlinks=False)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:raise ArtifactIntegrityError('evidence_shards','unsafe physical artifact')
    return info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns


def regular_bytes(path,limit):
    if path.parent.is_symlink():raise ArtifactIntegrityError('evidence_shards','unsafe directory')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as stream:
        info=os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_size>limit:raise ArtifactIntegrityError('evidence_shards','unsafe or oversized artifact')
        data=stream.read(limit+1)
        if len(data)!=info.st_size:raise ArtifactIntegrityError('evidence_shards','artifact size changed')
    return data


def decode_block(data,expected):
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:payload=stream.read(SHARD_BYTES+1)
        if len(payload)>SHARD_BYTES:raise ValueError('block budget exceeded')
        offset=0;out={}
        for name,record in sorted(expected.items(),key=lambda item:item[1]['storage']['offset']):
            storage=record['storage'];size=storage['bytes']
            if storage['offset']!=offset or size!=record['compressed_bytes']:raise ValueError('member inventory mismatch')
            raw=payload[offset:offset+size]
            if len(raw)!=size or hashlib.sha256(raw).hexdigest()!=record['sha256']:raise ValueError('member SHA-256 mismatch')
            out[name]=raw;offset+=size
        if offset!=len(payload):raise ValueError('unattested block bytes')
        return out
    except (OSError,EOFError,ValueError,zlib.error) as exc:raise ArtifactIntegrityError('evidence_shards',type(exc).__name__) from exc


@lru_cache(maxsize=4)
def ledger(root,summary_stamp,ledger_stamp):
    from .artifacts import load_integrity
    root=Path(root);summary=json.loads(regular_bytes(root/'run-summary.json',32*1024**2));pointer=summary.get('artifact_integrity',{})
    if pointer.get('status')!='VERIFIED':raise ArtifactIntegrityError('evidence_shards','report is not sealed')
    rows=load_integrity(root,pointer);groups={}
    for name,row in rows.items():
        storage=row.get('storage') if isinstance(row,dict) else None
        if storage is None:continue
        if (not eligible(name) or not isinstance(storage,dict) or set(storage)!=STORAGE_KEYS or not SHARD_NAME.fullmatch(storage['file'])
                or any(type(storage[k]) is not int or storage[k]<0 for k in STORAGE_KEYS-{'file'})
                or not 0<storage['bytes']<=SHARD_BYTES or not 0<storage['block_bytes']<=SHARD_BYTES*2):
            raise ArtifactIntegrityError('evidence_shards','invalid storage reference')
        groups.setdefault(storage['file'],{}).setdefault((storage['block_offset'],storage['block_bytes']),{})[name]=row
    for name,blocks in groups.items():
        if name not in rows:raise ArtifactIntegrityError('evidence_shards','shard not attested')
        offset=0
        for (start,size),members in sorted(blocks.items()):
            if start!=offset or len(members)>MAX_ENTRIES:raise ArtifactIntegrityError('evidence_shards','invalid block inventory')
            offset+=size
        if offset!=rows[name]['compressed_bytes']:raise ArtifactIntegrityError('evidence_shards','shard inventory mismatch')
    return rows,groups


def storage_ledger(root):
    root=Path(root)
    if root.is_symlink() or (root/'evidence-shards').is_symlink():raise ArtifactIntegrityError('evidence_shards','unsafe report root or shard directory')
    try:return ledger(str(root.resolve()),stamp(root/'run-summary.json'),stamp(root/'artifact-integrity.json.gz'))
    except ArtifactIntegrityError:raise
    except (OSError,ValueError) as exc:raise ArtifactIntegrityError('evidence_shards',type(exc).__name__) from exc


@lru_cache(maxsize=128)
def checked_shard(root,name,expected_sha,identity,ledger_key):
    from .artifacts import verify_gzip
    rows,_=storage_ledger(Path(root));record=rows.get(name)
    if not isinstance(record,dict) or record.get('sha256')!=expected_sha:raise ArtifactIntegrityError('evidence_shards','shard not attested')
    verify_gzip(Path(root)/name,expected=record)
    return True


@lru_cache(maxsize=2)
def block(root,name,start,size,identity,ledger_key):
    rows,groups=storage_ledger(Path(root));checked_shard(root,name,rows[name]['sha256'],identity,ledger_key)
    path=Path(root)/name
    if path.parent.is_symlink():raise ArtifactIntegrityError('evidence_shards','unsafe shard directory')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as stream:
        info=os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:raise ArtifactIntegrityError('evidence_shards','unsafe shard')
        stream.seek(start);raw=stream.read(size)
    if len(raw)!=size:raise ArtifactIntegrityError('evidence_shards','truncated block')
    return decode_block(raw,groups[name][start,size])


def packed_bytes(root,name):
    if not eligible(name):raise ArtifactIntegrityError('evidence_shards','invalid logical artifact')
    root=Path(root);rows,_=storage_ledger(root);record=rows.get(name,{})
    storage=record.get('storage')
    if not isinstance(storage,dict):raise ArtifactIntegrityError('evidence_shards','logical artifact unavailable')
    filename=storage['file'];data=block(str(root.resolve()),filename,storage['block_offset'],storage['block_bytes'],stamp(root/filename),stamp(root/'artifact-integrity.json.gz'))
    return data[name]


def raw_stream(path):
    path=Path(path)
    if path.exists() or path.is_symlink():return path.open('rb')
    name=path.parent.name+'/'+path.name
    if not eligible(name):return path.open('rb')
    return io.BytesIO(packed_bytes(path.parent.parent,name))


def stored(root,name):
    try:return bool(storage_ledger(root)[0].get(name,{}).get('storage'))
    except (FileNotFoundError,ArtifactIntegrityError):return False


def evidence_files(root):
    root=Path(root);folder=root/'evidence';names={p.name for p in folder.iterdir() if p.is_file() and not p.is_symlink()} if folder.is_dir() and not folder.is_symlink() else set()
    if (root/'evidence-shards').exists():names.update(name[9:] for name in storage_ledger(root)[0] if name.startswith('evidence/') and eligible(name))
    return [folder/name for name in sorted(names)]


def prepare(root,records):
    """Stage verified blocks while originals exist; caller performs durability."""
    from .artifacts import verify_gzip
    from .core import atomic_output
    root=Path(root);selected=[name for name,record in sorted(records.items()) if eligible(name) and not record.get('storage') and 0<record.get('compressed_bytes',0)<=SHARD_BYTES]
    if len(selected)<MIN_FILES:return []
    folder=root/'evidence-shards'
    if folder.is_symlink():raise ArtifactIntegrityError('evidence_shards','unsafe shard directory')
    folder.mkdir(exist_ok=True);groups=[];chunk=[];size=0
    for name in selected:
        n=records[name]['compressed_bytes']
        if chunk and (len(chunk)>=MAX_ENTRIES or size+n>SHARD_BYTES):groups.append(chunk);chunk=[];size=0
        chunk.append(name);size+=n
    if chunk:groups.append(chunk)
    removal=[];updates={}
    for number,names in enumerate(groups):
        relative=f'evidence-shards/part-{number:06d}.gz';expected={name:dict(records[name]) for name in names}
        originals={name:stamp(root/name) for name in names};blocks=[];members=[];size=0
        for name in names:
            n=expected[name]['compressed_bytes']
            if members and (len(members)>=16 or size+n>BLOCK_BYTES):blocks.append(members);members=[];size=0
            members.append(name);size+=n
        if members:blocks.append(members)
        position=0;checks=[]
        with atomic_output(root/relative) as stream:
            for members in blocks:
                raw=bytearray();offsets={}
                for name in members:
                    data=regular_bytes(root/name,SHARD_BYTES)
                    if len(data)!=expected[name]['compressed_bytes'] or hashlib.sha256(data).hexdigest()!=expected[name]['sha256']:raise ArtifactIntegrityError('evidence_shards','source bytes changed')
                    offsets[name]=len(raw);raw.extend(data)
                data=gzip.compress(raw,compresslevel=9,mtime=0);block_rows={}
                for name in members:
                    storage={'file':relative,'block_offset':position,'block_bytes':len(data),'offset':offsets[name],'bytes':expected[name]['compressed_bytes']}
                    block_rows[name]=expected[name]|{'storage':storage};updates[name]=block_rows[name]
                stream.write(data);checks.append((position,len(data),block_rows));position+=len(data)
        updates[relative]=verify_gzip(root/relative,payload_bytes=sum(expected[n]['compressed_bytes'] for n in names))
        with (root/relative).open('rb') as stream:
            for start,size,block_rows in checks:stream.seek(start);decode_block(stream.read(size),block_rows)
        removal.extend((name,originals[name]) for name in names)
    for name,record in updates.items():dict.__setitem__(records,name,record)
    return removal

def finish(root,removal):
    from .artifacts import sync_directory
    parents=set()
    for name,identity in removal:
        path=Path(root)/name
        if path.parent.is_symlink() or stamp(path)!=identity:raise ArtifactIntegrityError('evidence_shards','source changed before cleanup')
        path.unlink();parents.add(path.parent)
    for folder in sorted(parents):sync_directory(folder)
    if removal:sync_directory(Path(root))


def catalog(output,a,b,artifacts):
    from .analysis_detail import detail_references
    from .report_io import digest
    from .artifacts import write_gzip
    from .structured_report import objects
    rows={}
    for side,manifest in (('baseline',a),('candidate',b)):
        for scope,obj in objects(manifest):
            identity={'side':side,'scope':scope,'path':obj['path'],'source_sha256':obj.get('sha256'),'archive':obj.get('rpm_archive_id')}
            key=digest(identity);refs={kind:ref for kind,ref,_ in detail_references(obj)}
            evidence=[]
            for value in obj.get('evidence',[]) if isinstance(obj.get('evidence',[]),list) else []:
                if isinstance(value,str) and value.startswith('evidence/'):
                    value=value if value.endswith('.gz') else value+'.gz'
                    if eligible(value):evidence.append(value)
            entry={'id':key,**identity,'details':refs,'evidence':sorted(set(evidence))}
            if key in rows and rows[key]!=entry:raise ArtifactIntegrityError('evidence_shards','ambiguous object identity')
            rows[key]=entry
    payload=json.dumps({'schema':'tizen-object-evidence/1','objects':rows},sort_keys=True,separators=(',',':')).encode()
    write_gzip(Path(output)/CATALOG,lambda stream:stream.write(payload),records=artifacts,relative=CATALOG)
