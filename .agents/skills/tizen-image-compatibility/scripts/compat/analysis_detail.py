"""Small manifest summaries backed by verified content-addressed detail files."""
from collections import Counter
from pathlib import Path
import gzip
import json
import re
import resource
import time
import hashlib
import tempfile

import os
import shutil
import zlib

from .artifacts import write_gzip,verify_gzip,DETAIL_NAME,ArtifactIntegrityError
from .core import canonical,digest,atomic_output
from .elf_struct import read_structure
from .packed_rows import encode_packed_rows

MAX_DETAIL_BYTES=128*1024**2


def _record(tools,stage,start,status):
    end=time.monotonic()
    # Linux ru_maxrss is a process high-water mark, not an incremental stage
    # allocation measurement. Keep this distinction explicit in the report.
    metric=(start,end,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,status)
    with tools.lock:
        if not hasattr(tools,'analysis_measurements'):tools.analysis_measurements={}
        tools.analysis_measurements.setdefault(stage,[]).append(metric)


def checkpoint(tools):
    with tools.lock:
        return {key:len(rows) for key,rows in getattr(tools,'analysis_measurements',{}).items()}


def stage_measurements(tools,*,since=None):
    with tools.lock:
        records={key:list(rows[(since or {}).get(key,0):])
                 for key,rows in getattr(tools,'analysis_measurements',{}).items()}
    result={}
    for key,rows in records.items():
        if not rows:continue
        active=0.0;previous=0.0
        for start,end,_,_ in sorted(rows):
            active+=max(0,end-max(previous,start));previous=max(previous,end)
        result[key]={'objects':len(rows),'wall_seconds':round(active,6),
            'worker_seconds':round(sum(end-start for start,end,_,_ in rows),6),
            'process_peak_rss_bytes':max(row[2] for row in rows),
            'rss_scope':'Process high-water mark, not stage-attributed allocation.',
            'budget_limit_seconds':getattr(tools,'analysis_stage_limits',{}).get('codegen' if key=='functions' else key,tools.config['analysis']['stage_timeout_seconds']),
            'rss_limit_bytes':tools.config['analysis'].get('max_rss_bytes',8_000_000_000),
            'budget_reason_counts':dict(getattr(tools,'analysis_budget_reasons',{}).get(key,{})),
            'status_counts':dict(Counter(row[3] for row in rows))}
    return result


def finish_image(tools,label,since):
    values=stage_measurements(tools,since=since)
    with tools.lock:
        if not hasattr(tools,'image_measurements'):tools.image_measurements={}
        tools.image_measurements[label]=values


def publish(tools,directory,detail):
    """Use existing durable write/CRC/read-back, with no untrusted path parts."""
    if directory not in ('structure','relocations','functions','symbols'):
        raise ValueError('Unknown analysis detail kind')
    folder=tools.output/directory
    if folder.is_symlink():raise ValueError('Analysis detail directory cannot be a symlink')
    folder.mkdir(exist_ok=True)
    # Avoid materializing the entire JSON string alongside the parsed tables.
    # Readers and writers share a hard ceiling. Oversized derived detail is a
    # named PARTIAL observation; raw collector evidence remains intact.
    with tempfile.TemporaryFile(dir=tools.raw) as payload:
        def encode():
            payload.seek(0);payload.truncate();size=0;sha=hashlib.sha256()
            encoder=json.JSONEncoder(ensure_ascii=False,sort_keys=True,separators=(',',':'),default=encode_packed_rows)
            for chunk in encoder.iterencode(detail):
                data=chunk.encode();size+=len(data)
                if size>MAX_DETAIL_BYTES:return None
                payload.write(data);sha.update(data)
            return sha.hexdigest()
        sha=encode()
        if sha is None:
            retained={key:detail[key] for key in ('counts','evidence','format','source_sha256','tool_exit_code') if key in detail}
            retained.update(status='PARTIAL',reason_codes=sorted(set(detail.get('reason_codes',[]))|{'ANALYSIS_DETAIL_BUDGET_EXCEEDED'}),
                detail_omitted_counts={key:len(value) for key,value in detail.items() if isinstance(value,list) and key not in retained})
            detail.clear();detail.update(retained);sha=encode()
            if sha is None:raise ValueError('ANALYSIS_SUMMARY_BUDGET_EXCEEDED')
        relative=directory+'/'+sha+'.json.gz';path=tools.output/relative
        lock=tools.evidence_locks[int(sha[:2],16)%len(tools.evidence_locks)]
        with lock:
            if path.is_symlink():raise ValueError('Analysis detail file cannot be a symlink')
            if relative not in tools.artifact_integrity:
                def write(stream):
                    payload.seek(0);shutil.copyfileobj(payload,stream,1024*1024)
                write_gzip(path,write,records=tools.artifact_integrity,relative=relative,expected_payload=sha)
    return relative


def collect_structure(path,tools,readelf_text=''):
    from .analysis_budget import blocked,remaining
    if value:=blocked(tools,'structure'):return value
    start=time.monotonic()
    detail=read_structure(path,max_bytes=tools.config['analysis']['max_readelf_bytes'],
                          page_size=tools.config.get('target',{}).get('page_size'),
                          timeout_seconds=min(tools.config['analysis']['structure_timeout_seconds'],
                              remaining(tools,'structure')),include_inventory=True)
    inventory=detail.pop('inventory')
    if detail.get('header'):
        counts={'section':len(detail['sections']),'program':len(detail['program_headers'])}
        for kind,n in counts.items():
            observed=re.search(r'^\s*Number of '+kind+r' headers:\s*(\d+)(?:\s+\((\d+)\))?',readelf_text,re.M)
            if observed and int(observed[2] or observed[1])!=n:
                detail['status']='PARTIAL'
                detail['reason_codes']=sorted(set(detail['reason_codes'])|{'STRUCTURE_PARSE_MISMATCH'})
    relative=publish(tools,'structure',detail)
    result={'status':detail['status'],'reason_codes':detail['reason_codes'],'detail_file':relative,
            'inventory_file':publish(tools,'structure',inventory)}
    if 'header' in detail:
        tags=detail['dynamic']['tags']
        result.update(entry=detail['header']['entry'],exec_kind=detail['exec_kind'],
            section_count=len(detail['sections']),program_header_count=len(detail['program_headers']),
            sections_by_category=dict(Counter(s['category'] for s in detail['sections'])),
            programs_by_type=dict(Counter(p['type'] for p in detail['program_headers'])),
            load_alignments=sorted({p['align'] for p in detail['program_headers'] if p['type']=='LOAD'}),
            load={key:value for key,value in detail['load'].items() if key!='vaddr_ranges'},
            gnu_properties=detail['gnu_properties'],dynamic_status=detail['dynamic']['status'],
            relr={'encoded_entries':detail['relr']['encoded_entries'],'decoded_relocations':detail['relr']['decoded_relocations']},
            dynamic_flags={key:tags[key] for key in ('FLAGS','FLAGS_1','BIND_NOW','TEXTREL') if key in tags},
            initialization={key:tags[key] for key in ('INIT','FINI','INIT_ARRAY','INIT_ARRAYSZ','FINI_ARRAY',
                'FINI_ARRAYSZ','PREINIT_ARRAY','PREINIT_ARRAYSZ') if key in tags},
            gcc_lto=any(s['category']=='gcc_lto' for s in detail['sections']))
    _record(tools,'structure',start,detail['status'])
    return result


def restore_details(manifest,source,tools):
    """Restore only fixed-family content hashes, never paths from image data."""
    for obj in manifest.get('elf_objects',[]):
        for key in ('structure','relocations','symtab','functions','build_evidence','symbol_inventory'):
            record=obj.get(key,{})
            if not isinstance(record,dict):raise ValueError('Invalid analysis summary')
            if key=='structure' and record.get('inventory_file'):
                restore_details({'elf_objects':[{'structure':{'detail_file':record['inventory_file']}}]},source,tools)
            ref=record.get('detail_file')
            if ref is None:continue
            if not isinstance(ref,str) or not DETAIL_NAME.fullmatch(ref):
                raise ValueError('Invalid analysis detail reference')
            family,filename=ref.split('/')
            if ref in tools.artifact_integrity:continue
            if (source/family).is_symlink():raise ArtifactIntegrityError(family,'invalid detail directory')
            folder=tools.output/family
            if folder.is_symlink():raise ValueError('Invalid analysis detail directory')
            folder.mkdir(exist_ok=True)
            from .evidence_shards import stored,raw_stream
            if stored(source,ref):
                with raw_stream(source/ref) as stream,atomic_output(folder/filename) as out:shutil.copyfileobj(stream,out,1024*1024)
                tools.artifact_integrity[ref]=verify_gzip(folder/filename,payload_sha256=filename.removesuffix('.json.gz'))
                continue
            fd=os.open(source/family,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            try:
                filefd=os.open(filename,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
                with os.fdopen(filefd,'rb') as stream,atomic_output(folder/filename) as out:
                    import stat
                    if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                        raise ArtifactIntegrityError(family,'invalid detail file')
                    shutil.copyfileobj(stream,out,1024*1024)
            finally:os.close(fd)
            tools.artifact_integrity[ref]=verify_gzip(folder/filename,payload_sha256=filename.removesuffix('.json.gz'))
    for nested in ('sdk_package_manifest',):
        if manifest.get(nested):restore_details(manifest[nested],source,tools)
    if manifest.get('build_evidence',{}).get('detail_file'):
        restore_details({'elf_objects':[{'structure':manifest['build_evidence']}]},source,tools)
    if manifest.get('loader_profile',{}).get('detail_file'):
        restore_details({'elf_objects':[{'structure':manifest['loader_profile']}]},source,tools)
    for ref in manifest.get('rootfs_content',{}).get('detail_files',[]):
        restore_details({'elf_objects':[{'structure':{'detail_file':ref}}]},source,tools)
    for ref in manifest.get('file_facts',{}).get('detail_files',[]):
        restore_details({'elf_objects':[{'structure':{'detail_file':ref}}]},source,tools)
    for record in manifest.get('object_formats',[]):
        if not isinstance(record,dict):raise ValueError('Invalid container summary')
        restore_details({'elf_objects':[{'structure':record}]},source,tools)


def read_detail(root,ref,*,limit=128*1024**2):
    if not isinstance(ref,str) or not DETAIL_NAME.fullmatch(ref):raise ValueError('Invalid analysis detail reference')
    path=root/ref
    if path.parent.is_symlink() or path.is_symlink():raise ValueError('Invalid analysis detail path')
    from .report_io import open_payload
    with open_payload(path) as stream:payload=stream.read(limit+1)
    if len(payload)>limit:raise ValueError('ANALYSIS_DETAIL_BUDGET_EXCEEDED')
    if digest(payload)!=path.name.removesuffix('.json.gz'):raise ArtifactIntegrityError(path.parent.name,'payload hash mismatch')
    try:value=json.loads(payload)
    except RecursionError as exc:raise ValueError('Invalid analysis detail depth') from exc
    if not isinstance(value,dict):raise ValueError('Invalid analysis detail payload')
    return value


def detail_references(obj):
    for kind in ('structure','symtab','relocations','functions','build_evidence','symbol_inventory'):
        record=obj.get(kind,{})
        if not isinstance(record,dict):raise ValueError('Invalid analysis summary')
        ref=record.get('detail_file')
        if ref:
            if not isinstance(ref,str) or not DETAIL_NAME.fullmatch(ref):raise ValueError('Invalid analysis detail reference')
            yield kind,ref,record.get('evidence',[])
        if kind=='structure' and record.get('inventory_file'):
            ref=record['inventory_file']
            if not isinstance(ref,str) or not DETAIL_NAME.fullmatch(ref):raise ValueError('Invalid identity detail reference')
            yield 'structure_inventory',ref,[]


def cache_details(obj,cache,tools,*,restore=False):
    """Cache derived evidence independently; preserve the original ABI ID inputs."""
    from .collect import read_cache_file,MAX_CACHE_OBJECT_BYTES
    from .report_io import open_payload,evidence_path
    import io,stat
    for kind,ref,evidence in detail_references(obj):
        start=time.monotonic()
        folder=cache/ref.split('/')[0]
        if not restore:folder.mkdir(exist_ok=True,mode=0o700)
        info=folder.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=os.geteuid() or info.st_mode&0o022:
            raise ValueError('Invalid analysis cache directory')
        cached=folder/Path(ref).name
        if restore:
            blob=read_cache_file(cached,MAX_CACHE_OBJECT_BYTES)
            try:
                with gzip.GzipFile(fileobj=io.BytesIO(blob)) as stream:payload=stream.read(MAX_CACHE_OBJECT_BYTES+1)
            except (OSError,EOFError,zlib.error) as exc:raise ValueError('Invalid analysis cache gzip') from exc
            if len(payload)>MAX_CACHE_OBJECT_BYTES or digest(payload)!=cached.name.removesuffix('.json.gz'):
                raise ValueError('Invalid analysis cache digest')
            dest=tools.output/ref
            if dest.parent.is_symlink() or dest.is_symlink():raise ValueError('Invalid analysis output')
            dest.parent.mkdir(exist_ok=True)
            with atomic_output(dest) as stream:stream.write(blob)
            tools.artifact_integrity[ref]=verify_gzip(dest,payload_sha256=cached.name.removesuffix('.json.gz'))
        else:
            with (tools.output/ref).open('rb') as source,atomic_output(cached) as dest:
                shutil.copyfileobj(source,dest,1024*1024)
        for item in evidence:
            if not isinstance(item,str) or not re.fullmatch(r'evidence/[a-f0-9]{64}\.txt',item):
                raise ValueError('Invalid analysis evidence reference')
            raw=cache/Path(item).name
            if restore:
                blob=read_cache_file(raw,max(MAX_CACHE_OBJECT_BYTES,tools.config['analysis']['max_readelf_bytes']))
                if digest(blob)!=raw.stem:raise ValueError('Invalid analysis evidence digest')
                tools.store_evidence(io.BytesIO(blob),raw.stem)
            else:
                with open_payload(evidence_path(tools.output,item)) as source,atomic_output(raw) as dest:
                    shutil.copyfileobj(source,dest,1024*1024)
        if restore:_record(tools,kind,start,'CACHE_HIT')


def detail_files(root):
    """Fixed content-addressed families only, shared by budgeting and immutability."""
    seen=set()
    for family in ('structure','relocations','functions','symbols'):
        folder=root/family
        if folder.is_symlink():raise ArtifactIntegrityError(family,'invalid detail directory')
        if folder.is_dir():
            for path in sorted(folder.iterdir()):
                if not DETAIL_NAME.fullmatch(family+'/'+path.name):continue
                if path.is_symlink() or not path.is_file():raise ArtifactIntegrityError(family,'invalid detail file')
                seen.add(path.relative_to(root).as_posix());yield path

    if (root/'evidence-shards').is_dir():
        from .evidence_shards import storage_ledger
        for name in sorted(storage_ledger(root)[0]):
            if DETAIL_NAME.fullmatch(name) and name not in seen:yield root/name
