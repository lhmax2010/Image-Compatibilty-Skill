"""Read-only EXT extraction with independently enumerated debugfs inventory."""
import io
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import time
from .core import Tools, digest, hash_file
from .flash import PreparationError
from .trusted_extractor import inventory, readable_copy, RESERVE, admit_program


def listing_rows(text):
    rows=[]
    for line in text.splitlines():
        if not line.strip():continue
        fields=line.split('/')
        if len(fields)!=8 or fields[0] or fields[-1] or not all(fields[i].isdigit() for i in (1,2,3,4)):
            raise PreparationError('EXTRACTOR_LISTING_UNKNOWN','Unrecognized debugfs ls -p row')
        inode,mode=int(fields[1]),int(fields[2],8)
        name=fields[5]
        if name in ('.','..') or inode==0:continue
        if not name or any(c in name for c in ('/','\\','"','\n','\r','\0')):
            raise PreparationError('EXTRACTOR_LISTING_UNKNOWN','Unsafe debugfs listing name')
        if not (stat.S_ISREG(mode) or stat.S_ISDIR(mode) or stat.S_ISLNK(mode)):
            raise PreparationError('EXTRACTOR_SPECIAL_FILE','Special EXT entries cannot be extracted')
        size=int(fields[6]) if fields[6].isdigit() else None
        if stat.S_ISREG(mode) and size is None:
            raise PreparationError('EXTRACTOR_LISTING_UNKNOWN','Regular EXT file lacks exact size')
        rows.append((name,mode,size or 0,inode))
    if len({r[0] for r in rows})!=len(rows):
        raise PreparationError('EXTRACTOR_LISTING_UNKNOWN','Duplicate debugfs listing names')
    return rows


def extract(source,work,tools,record):
    from .release_stages import ext_sandbox
    binaries={name:tools.path(name) for name in ('bwrap','debugfs','e2fsck')}
    if not all(binaries.values()):
        raise PreparationError('EXT_EXTRACTOR_UNAVAILABLE','Trusted EXT extraction needs bwrap, debugfs and e2fsck')
    source=Path(source).resolve()
    for name in ('debugfs','e2fsck'):
        binary=Path(binaries[name]).resolve()
        if binary==source or binary.is_relative_to(work):
            raise PreparationError('EXT_EXTRACTOR_UNAVAILABLE','Host tools must be independent of input and private output')
        admit_program(Path('/'),str(binary))
    work.mkdir(mode=0o700)
    target=work/'rootfs';target.mkdir(mode=0o700)
    if source.is_relative_to(work) or work.is_relative_to(source):
        raise PreparationError('EXTRACTOR_ROOT_OVERLAP','EXT input and output must be independent')
    source_sha=hash_file(source);tool_sha={k:hash_file(Path(v).resolve()) for k,v in binaries.items()}
    argv,commands=ext_sandbox(source,target,binaries)
    info=record['extractor']={'implementation':'debugfs','version':None,'sha256':tool_sha['debugfs'],
        'tool_sha256':tool_sha,'input_sha256':source_sha,'evidence':[],'cleanup':'NOT_VERIFIED'}
    deadline=time.monotonic()+tools.config['analysis']['extract_timeout_seconds']
    limit=tools.config['analysis']['max_text_bytes'];byte_limit=tools.config['analysis']['max_extract_bytes'];file_limit=tools.config['analysis']['max_extract_files']
    def run(command,stage):
        remaining=deadline-time.monotonic()
        if remaining<=0:raise PreparationError('TOOL_TIMEOUT','EXT extraction budget exhausted')
        def guard():
            if shutil.disk_usage(work).free<RESERVE:return False
            try:inventory(target,byte_limit,file_limit)
            except PreparationError:return False
            return True
        with io.BytesIO() as out,io.BytesIO() as err:
            code,error,cleanup=Tools.capture_bounded(command,{'PATH':'/usr/bin:/bin','LC_ALL':'C','HOME':'/out','TMPDIR':'/out'},out,err,remaining,limit,work,keep_running=guard)
            rawout=out.getvalue();rawerr=err.getvalue()
        info['evidence'] += [tools.store_evidence(io.BytesIO(data),digest(data)) for data in (rawout,rawerr)]
        info.update(stage=stage,exit_code=code,cleanup=cleanup)
        if code or error or cleanup!='VERIFIED' or len(rawout)+len(rawerr)>=limit:
            raise PreparationError('TRUSTED_EXTRACTION_FAILED','EXT '+stage+' did not complete within trusted capture/cleanup limits')
        return rawout.decode('utf8','strict'),rawerr.decode('utf8','strict')
    version,err=run(argv+[commands['debugfs'],'-V'],'VERSION')
    info['version']=(version or err).strip()[:4096]
    run(argv+[commands['e2fsck'],'-fn','/input'],'FILESYSTEM_CHECK')
    pending=['/'];seen_dirs=set();expected={};total=0
    while pending:
        directory=pending.pop()
        text,err=run(argv+[commands['debugfs'],'-R','ls -p "'+directory+'"','/input'],'LISTING')
        if any(line.strip() and not line.startswith('debugfs ') for line in err.splitlines()):
            raise PreparationError('EXTRACTOR_LISTING_UNKNOWN','debugfs listing diagnostic is not a version banner')
        for name,mode,size,inode in listing_rows(text):
            virtual=str(PurePosixPath(directory)/name);expected[virtual]=(mode,size)
            if stat.S_ISDIR(mode):
                if inode in seen_dirs:raise PreparationError('EXTRACTOR_LISTING_UNKNOWN','EXT directory cycle or alias')
                seen_dirs.add(inode);pending.append(virtual)
            if stat.S_ISREG(mode):total+=size
            if len(expected)>file_limit or total>byte_limit:
                raise PreparationError('EXTRACT_LIMIT_EXCEEDED','EXT listing exceeds unchanged extraction limits')
    info['listing']={'status':'COMPLETE','files':sum(stat.S_ISREG(m) for m,s in expected.values()),
                     'directories':1+sum(stat.S_ISDIR(m) for m,s in expected.values()),'bytes':total}
    text,err=run(argv+[commands['debugfs'],'-R','rdump / /out','/input'],'EXTRACTION')
    for line in (text+'\n'+err).splitlines():
        if line.strip() and not line.startswith('debugfs ') and ' while changing ownership of /out/' not in line:
            raise PreparationError('TRUSTED_EXTRACTION_FAILED','Unexpected debugfs extraction diagnostic')
    modes,errors=readable_copy(target,byte_limit,file_limit)
    tree=inventory(target,byte_limit,file_limit,metadata=True,original_modes=modes)
    tree['entry_errors']+=errors
    actual={name:(row['type'],(target/name.lstrip('/')).lstat().st_size if row['type']=='file' else 0) for name,row in tree['metadata'].items()}
    wanted={name:('file' if stat.S_ISREG(m) else 'directory' if stat.S_ISDIR(m) else 'symlink',size if stat.S_ISREG(m) else actual.get(name,('',0))[1]) for name,(m,size) in expected.items()}
    if tree['entry_errors'] or actual!=wanted or tree['bytes']!=total:
        raise PreparationError('EXTRACTOR_LISTING_MISMATCH','EXT extracted paths/types/file sizes differ from debugfs inventory')
    if hash_file(source)!=source_sha or any(hash_file(Path(binaries[k]).resolve())!=v for k,v in tool_sha.items()):
        raise PreparationError('INPUT_CHANGED','EXT input or trusted tool changed')
    loss={'ownership':'NOT_RESTORED','xattrs':'NOT_RESTORED','acl':'NOT_RESTORED','file_capabilities':'NOT_RESTORED'}
    tree.update(root=target,extraction_status='EXTRACTED_WITH_METADATA_LOSS',metadata_loss=loss,
        evidence_scope=dict(paths='OBSERVABLE',file_contents='OBSERVABLE',uid_gid_mode='NOT_RESTORED',xattrs='NOT_RESTORED',acl='NOT_RESTORED',smack='NOT_RESTORED',file_capabilities='NOT_RESTORED',hardlinks='UNKNOWN',ramdisk='UNKNOWN',special_files='NOT_RESTORED'))
    info.update(status='EXTRACTED_WITH_METADATA_LOSS',metadata_loss=loss)
    return tree
