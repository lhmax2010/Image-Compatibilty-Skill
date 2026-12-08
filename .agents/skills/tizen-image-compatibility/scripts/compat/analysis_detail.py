"""Small manifest summaries backed by verified content-addressed detail files."""
from collections import Counter
from pathlib import Path
import re
import resource
import time

import os
import shutil

from .artifacts import write_gzip,verify_gzip,DETAIL_NAME,ArtifactIntegrityError
from .core import canonical,digest,atomic_output
from .elf_struct import read_structure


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
    payload=canonical(detail).encode();sha=digest(payload)
    relative=directory+'/'+sha+'.json.gz';path=tools.output/relative
    lock=tools.evidence_locks[int(sha[:2],16)%len(tools.evidence_locks)]
    with lock:
        if path.is_symlink():raise ValueError('Analysis detail file cannot be a symlink')
        if relative not in tools.artifact_integrity:
            write_gzip(path,lambda stream:stream.write(payload),records=tools.artifact_integrity,
                       relative=relative,expected_payload=sha)
    return relative


def collect_structure(path,tools,readelf_text=''):
    start=time.monotonic()
    detail=read_structure(path,max_bytes=tools.config['analysis']['max_readelf_bytes'],
                          page_size=tools.config.get('target',{}).get('page_size'))
    if detail.get('header'):
        counts={'section':len(detail['sections']),'program':len(detail['program_headers'])}
        for kind,n in counts.items():
            observed=re.search(r'^\s*Number of '+kind+r' headers:\s*(\d+)(?:\s+\((\d+)\))?',readelf_text,re.M)
            if observed and int(observed[2] or observed[1])!=n:
                detail['status']='PARTIAL'
                detail['reason_codes']=sorted(set(detail['reason_codes'])|{'STRUCTURE_PARSE_MISMATCH'})
    relative=publish(tools,'structure',detail)
    result={'status':detail['status'],'reason_codes':detail['reason_codes'],'detail_file':relative}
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
        for key in ('structure','relocations','symtab','functions'):
            ref=obj.get(key,{}).get('detail_file')
            if ref is None:continue
            if not isinstance(ref,str) or not DETAIL_NAME.fullmatch(ref):
                raise ValueError('Invalid analysis detail reference')
            family,filename=ref.split('/')
            if ref in tools.artifact_integrity:continue
            if (source/family).is_symlink():raise ArtifactIntegrityError(family,'invalid detail directory')
            folder=tools.output/family
            if folder.is_symlink():raise ValueError('Invalid analysis detail directory')
            folder.mkdir(exist_ok=True)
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
