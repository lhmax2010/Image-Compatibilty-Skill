"""Opt-in host ELF extractors in a read-only bootstrap, never image programs."""
import fcntl
import io
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import stat
import struct
import sys
import tempfile

from .core import Tools, canonical, digest, hash_file
from .flash import PreparationError

MACHINES={'x86_64':62,'amd64':62,'i386':3,'i486':3,'i586':3,'i686':3,
          'aarch64':183,'arm64':183,'armv7l':40,'armv6l':40,'riscv64':243,
          'ppc64':21,'ppc64le':21,'s390x':22,'loongarch64':258}
RESERVE=64*1024**2


def validate(spec):
    if not isinstance(spec,dict) or set(spec)-{'enabled','root','formats'}:
        raise PreparationError('TRUSTED_EXTRACTOR_CONFIG','Invalid trusted extractor specification')
    if type(spec.get('enabled',False)) is not bool or not isinstance(spec.get('root',''),str):
        raise PreparationError('TRUSTED_EXTRACTOR_CONFIG','Invalid trust opt-in or root')
    formats=spec.get('formats',{})
    if not isinstance(formats,dict) or set(formats)-{'erofs','vdfs','squashfs'}:
        raise PreparationError('TRUSTED_EXTRACTOR_CONFIG','Unknown extractor format')
    if spec.get('enabled') and (not Path(spec.get('root','')).is_absolute() or not formats):
        raise PreparationError('TRUSTED_EXTRACTOR_CONFIG','Enabled extraction needs an absolute bootstrap root and formats')
    for item in formats.values():
        if not isinstance(item,dict) or set(item)-{'program','args','version_args','listing','metadata_receipt','preserves_mode'}:
            raise PreparationError('TRUSTED_EXTRACTOR_CONFIG','Invalid format fields')
        command_spec(item,extract=True)
        if type(item.get('preserves_mode',True)) is not bool:
            raise PreparationError('TRUSTED_EXTRACTOR_CONFIG','Invalid mode-preservation declaration')
        if 'listing' in item:
            listing=item['listing']
            if not isinstance(listing,dict) or set(listing)-{'program','args','parser'}:
                raise PreparationError('TRUSTED_EXTRACTOR_CONFIG','Invalid listing specification')
            command_spec(listing)
            if listing.get('parser','json') not in ('json','vdfs-info','erofs-list'):
                raise PreparationError('TRUSTED_EXTRACTOR_CONFIG','Unknown listing parser')
        if 'metadata_receipt' in item:
            name=PurePosixPath(item['metadata_receipt'])
            if name.is_absolute() or '..' in name.parts or str(name)!=item['metadata_receipt']:
                raise PreparationError('TRUSTED_EXTRACTOR_CONFIG','Metadata receipt must be a canonical work-relative path')


def command_spec(spec,extract=False):
    program=spec.get('program');args=spec.get('args',[])
    if (not isinstance(program,str) or not program.startswith('/') or '..' in PurePosixPath(program).parts
            or '\0' in program or not isinstance(args,list) or not all(isinstance(a,str) and '\0' not in a for a in args)):
        raise PreparationError('TRUSTED_EXTRACTOR_CONFIG','Expected a root-relative program and argument array')
    joined=' '.join(args)
    if any(key not in ('input','output') for key in re.findall(r'\{([^{}]+)\}',joined)):
        raise PreparationError('TRUSTED_EXTRACTOR_CONFIG','Unknown argument template placeholder')
    if extract and (joined.count('{input}')!=1 or joined.count('{output}')!=1):
        raise PreparationError('TRUSTED_EXTRACTOR_CONFIG','Extraction needs exactly one input and output placeholder')
    version=spec.get('version_args',['--version'])
    if not isinstance(version,list) or not all(isinstance(a,str) and not any(c in a for c in ('\0','{','}')) for a in version):
        raise PreparationError('TRUSTED_EXTRACTOR_CONFIG','Invalid version argument array')


def admit_program(root,program):
    root=Path(root).resolve()
    if not isinstance(program,str) or not program.startswith('/') or '..' in PurePosixPath(program).parts:
        raise PreparationError('EXTRACTOR_PATH_UNSAFE','Program must be a canonical bootstrap path')
    path=(root/program.lstrip('/')).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise PreparationError('EXTRACTOR_PATH_UNSAFE','Program escapes or is absent from the trusted root')
    info=path.stat()
    if not stat.S_ISREG(info.st_mode) or not os.access(path,os.X_OK):
        raise PreparationError('EXTRACTOR_PATH_UNSAFE','Program is not a regular executable')
    if info.st_mode&0o6000:raise PreparationError('EXTRACTOR_PRIVILEGED','Privileged extractor modes are refused')
    if path.name in ('sh','bash','dash','env','sudo','doas','pkexec','chroot','mount','losetup') or path.name.startswith(('qemu','python','ld-linux')):
        raise PreparationError('EXTRACTOR_LAUNCHER_REFUSED','Only filesystem extractors may be enrolled')
    with path.open('rb') as stream:header=stream.read(64)
    order='<' if len(header)>5 and header[5]==1 else '>'
    host=MACHINES.get(platform.machine().lower())
    if (len(header)<52 or header[:4]!=b'\x7fELF' or header[4] not in (1,2) or header[5] not in (1,2)
            or header[6]!=1 or host is None or struct.unpack_from(order+'H',header,18)[0]!=host
            or header[4]!=(1 if host in (3,40) else 2)
            or header[5]!=(1 if sys.byteorder=='little' else 2)):
        raise PreparationError('NON_HOST_EXTRACTOR','Extractor is not an ELF for the actual host machine')
    return {'program':program,'resolved_program':'/'+path.relative_to(root).as_posix(),
            'sha256':hash_file(path),'bytes':info.st_size,'e_machine':host,'elf_class':header[4]}


def sandbox(root,program,args,work,tools,source=None):
    binary=tools.path('bwrap')
    if not binary:raise PreparationError('TOOL_UNAVAILABLE','Trusted extraction requires bubblewrap')
    argv=[binary,'--unshare-all','--die-with-parent','--cap-drop','ALL','--ro-bind',str(root),'/',
          '--proc','/proc','--dev','/dev','--bind',str(work),'/tmp']
    if source is not None:argv+=['--ro-bind',str(source),'/tmp/in.img']
    return argv+['--chdir','/tmp','--clearenv','--setenv','PATH','/usr/bin:/bin:/usr/sbin:/sbin',
                 '--setenv','HOME','/tmp','--setenv','TMPDIR','/tmp','--setenv','LC_ALL','C','--',program,*args]


def inventory(root,byte_limit,file_limit,*,metadata=False):
    total=count=0;rows={};links={};original_modes={};privileged=[]
    if not root.exists():return {'files':0,'bytes':0,'metadata':{}}
    if root.is_symlink() or not root.is_dir():raise PreparationError('EXTRACTOR_OUTPUT_UNSAFE','Invalid extracted root')
    for directory,dirs,files in os.walk(root,followlinks=False):
        for name in sorted(dirs+files):
            path=Path(directory)/name;info=path.lstat();count+=1
            if stat.S_ISREG(info.st_mode):
                total+=info.st_size;links.setdefault((info.st_dev,info.st_ino),[0,info.st_nlink])[0]+=1
                kind='file'
            elif stat.S_ISDIR(info.st_mode):kind='directory'
            elif stat.S_ISLNK(info.st_mode):kind='symlink'
            else:raise PreparationError('EXTRACTOR_SPECIAL_FILE','Physical special files are not admitted')
            if total>byte_limit or count>file_limit:raise PreparationError('EXTRACT_LIMIT_EXCEEDED','Extracted content exceeds byte or entry limit')
            if metadata:
                virtual='/'+path.relative_to(root).as_posix()
                original=original_modes.setdefault((info.st_dev,info.st_ino),stat.S_IMODE(info.st_mode))
                rows[virtual]={'path':virtual,'type':kind,'mode':oct(original),
                               'uid':None,'gid':None,'target':os.readlink(path) if kind=='symlink' else None,
                               'metadata_available':{'mode':True,'uid':False,'gid':False}}
                if kind!='symlink' and info.st_mode&0o6000:privileged.append((path,original&~0o6000))
    if metadata and any(n!=expected for n,expected in links.values()):
        raise PreparationError('EXTRACTOR_HARDLINK_ESCAPE','Output hardlinks are not confined to the extracted tree')
    for path,mode in privileged:os.chmod(path,mode,follow_symlinks=False)
    return {'files':count,'bytes':total,'metadata':rows}


def invoke(root,program,args,work,tools,source=None,guard=None):
    argv=sandbox(root,program,args,work,tools,source)
    env={'PATH':'/usr/bin:/bin','LC_ALL':'C','HOME':'/tmp','TMPDIR':'/tmp'}
    limit=tools.config['analysis']['max_text_bytes']
    with tempfile.TemporaryFile(dir=work) as out,tempfile.TemporaryFile(dir=work) as err:
        code,error,cleanup=Tools.capture_bounded(argv,env,out,err,tools.config['analysis']['extract_timeout_seconds'],
                                               limit,work,keep_running=guard)
        values={}
        for key,stream in (('stdout',out),('stderr',err)):
            stream.seek(0);data=stream.read(limit)
            values[key]=data.decode('utf-8','replace')
            values[key+'_evidence']=tools.store_evidence(io.BytesIO(data),digest(data))
    return values|{'returncode':code,'error':error,'cleanup':cleanup,'argv':argv}


def working_copy(source,destination):
    if shutil.disk_usage(destination.parent).free<source.stat().st_size+RESERVE:
        raise PreparationError('EXTRACTOR_STORAGE_LIMIT','Insufficient private space for writable input copy')
    method='reflink'
    with source.open('rb') as old,destination.open('xb') as new:
        try:fcntl.ioctl(new.fileno(),0x40049409,old.fileno())
        except OSError:
            method='copy';new.truncate(0);shutil.copyfileobj(old,new,1024*1024)
        new.flush();os.fsync(new.fileno())
    destination.chmod(0o600)
    return {'method':method,'bytes':destination.stat().st_size,'sha256':hash_file(destination),'deleted':False}


def listing_counts(text,parser):
    if parser=='json':
        value=json.loads(text);counts=(value['files'],value['bytes'])
    elif parser=='vdfs-info':
        def number(pattern):
            match=re.search(pattern,text,re.I|re.M)
            if not match:raise ValueError('Listing lacks a complete count')
            return int(match[1])
        counts=(number(r'^\s*(?:files|file count|total files)\s*[:=]\s*(\d+)\s*$'),
                number(r'^\s*(?:uncompressed bytes|file bytes|total file bytes)\s*[:=]\s*(\d+)\s*$'))
    else:
        rows=[line for line in text.splitlines() if line.strip()]
        sizes=[]
        for line in rows:
            match=re.match(r'^[dl-][rwxstST-]{9}\s+\S+\s+(\d+)\s+',line)
            if not match:raise ValueError('Unrecognized EROFS listing')
            sizes.append(int(match[1]) if line.startswith('-') else 0)
        counts=(len(rows),sum(sizes))
    if any(type(n) is not int or n<0 for n in counts):raise ValueError('Invalid listing counters')
    return counts


def source_metadata(spec,work,source_sha,tree,tools):
    rows=tree['metadata']
    for row in rows.values():row['metadata_available']['mode']=spec.get('preserves_mode',True)
    name=spec.get('metadata_receipt')
    if not name:return False,None
    path=work/name
    if (path.is_symlink() or not path.resolve().is_relative_to(work) or
            any(p.is_symlink() for p in path.parents if p.is_relative_to(work)) or
            not path.is_file() or path.stat().st_nlink!=1 or path.stat().st_size>tools.config['analysis']['max_text_bytes']):
        raise PreparationError('EXTRACTOR_METADATA_INVALID','Expected bounded regular metadata receipt')
    try:
        raw=path.read_bytes();value=json.loads(raw)
        if value.get('schema')!='tizen-extractor-metadata/1' or value.get('input_sha256')!=source_sha:
            raise ValueError('Metadata does not bind the original input')
        entries=value['entries']
        if not isinstance(entries,list) or len(entries)>tools.config['analysis']['max_extract_files']:
            raise ValueError('Invalid metadata entries')
        seen=set()
        for entry in entries:
            virtual=entry['path'];part=PurePosixPath(virtual)
            if not part.is_absolute() or str(part)!=virtual or '..' in part.parts or virtual not in rows or virtual in seen:
                raise ValueError('Metadata path is not a unique extracted entry')
            seen.add(virtual)
            for field in ('uid','gid'):
                n=entry.get(field)
                if n is not None:
                    if type(n) is not int or not 0<=n<=0xffffffff:raise ValueError('Invalid owner value')
                    rows[virtual][field]=n;rows[virtual]['metadata_available'][field]=True
            if 'mode' in entry:
                n=entry['mode']
                if not isinstance(n,str) or not re.fullmatch(r'0o[0-7]{1,6}',n):raise ValueError('Invalid original mode')
                rows[virtual]['mode']=n;rows[virtual]['metadata_available']['mode']=True
        complete=bool(rows) and all(all(row['metadata_available'].values()) for row in rows.values())
        proof={'schema':value['schema'],'sha256':digest(raw),'entries':len(entries),
               'evidence':tools.store_evidence(io.BytesIO(raw),digest(raw))}
        return complete,proof
    except (ValueError,KeyError,TypeError,AttributeError) as exc:
        raise PreparationError('EXTRACTOR_METADATA_INVALID','Metadata receipt is invalid or belongs to another input') from exc


def extract(source,kind,work,tools,*,record=None):
    source,work=Path(source).resolve(),Path(work).resolve()
    config=tools.config['preparation'].get('trusted_extractor',{})
    validate(config)
    if not config.get('enabled'):raise PreparationError('TRUSTED_EXTRACTOR_DISABLED','Trusted extraction is off')
    spec=config.get('formats',{}).get(kind)
    if spec is None:raise PreparationError(kind.upper()+'_EXTRACTOR_UNAVAILABLE','No trusted format program was configured')
    root=Path(config['root']).resolve()
    if (not root.is_dir() or root==work or work.is_relative_to(root) or root.is_relative_to(work)
            or source.is_relative_to(root) or root.is_relative_to(source)):
        raise PreparationError('EXTRACTOR_ROOT_UNSAFE','Bootstrap, image and work storage must be independent')
    if not (root/'tmp').is_dir() or (root/'tmp').is_symlink():
        raise PreparationError('EXTRACTOR_ROOT_UNSAFE','Bootstrap must supply a real temporary-directory mount point')
    info=admit_program(root,spec['program'])
    if record is not None:record['extractor']=info
    work.mkdir(parents=True,exist_ok=True,mode=0o700)
    if any(work.iterdir()):raise PreparationError('EXTRACTOR_OUTPUT_EXISTS','Extraction needs an empty private work directory')
    work.chmod(0o700)
    source_sha=hash_file(source)
    version=invoke(root,spec['program'],spec.get('version_args',['--version']),work,tools)
    info.update(version=(version['stdout'] or version['stderr']).strip()[:4096],
                version_status='COMPLETE' if version['returncode']==0 and not version['error'] else 'UNAVAILABLE',
                version_evidence=[version['stdout_evidence'],version['stderr_evidence']],implementation='trusted-bootstrap')
    if version['error'] or version['cleanup']!='VERIFIED':
        if version['error']=='interrupted':raise KeyboardInterrupt
        raise PreparationError('TOOL_TIMEOUT' if version['error']=='timeout' else 'TRUSTED_EXTRACTOR_VERSION_FAILED',
                               'Version capture failed or did not clean up')
    writable=kind=='vdfs'
    if writable:info['writable_copy']=working_copy(source,work/'in.img')
    else:(work/'in.img').touch(exist_ok=False)
    virtual={'input':'/tmp/in.img','output':'/tmp/rootfs'}
    def args(values):return [value.replace('{input}',virtual['input']).replace('{output}',virtual['output']) for value in values]
    ro=None if writable else source
    info['listing']={'status':'UNAVAILABLE','reason_code':'EXTRACTOR_LISTING_UNAVAILABLE'}
    if listing:=spec.get('listing'):
        admitted=admit_program(root,listing['program'])
        result=invoke(root,listing['program'],args(listing['args']),work,tools,ro)
        info['listing']={'program':admitted,'evidence':[result['stdout_evidence'],result['stderr_evidence']]}
        if result['error'] or result['cleanup']!='VERIFIED':
            if result['error']=='interrupted':raise KeyboardInterrupt
            raise PreparationError('TOOL_TIMEOUT' if result['error']=='timeout' else 'TRUSTED_EXTRACTOR_LISTING_FAILED',
                                   'Listing capture failed or did not clean up')
        try:
            if result['returncode'] or result['error']:raise ValueError('Listing failed')
            count,size=listing_counts(result['stdout'],listing.get('parser','json'))
            info['listing'].update(status='COMPLETE',files=count,bytes=size)
            if count>tools.config['analysis']['max_extract_files'] or size>tools.config['analysis']['max_extract_bytes']:
                raise PreparationError('EXTRACT_LIMIT_EXCEEDED','Listing exceeds extraction limits')
        except PreparationError:
            raise
        except (ValueError,KeyError,TypeError) as exc:
            info['listing'].update(status='UNKNOWN',reason_code='EXTRACTOR_LISTING_UNMEASURED')
    stopped=[]
    def guard():
        try:
            inventory(work/'rootfs',tools.config['analysis']['max_extract_bytes'],tools.config['analysis']['max_extract_files'])
            inventory(work,tools.config['analysis']['max_extract_bytes']+(source.stat().st_size if writable else 0)+RESERVE,
                      tools.config['analysis']['max_extract_files']+16)
            if shutil.disk_usage(work).free<RESERVE:raise PreparationError('EXTRACTOR_STORAGE_LIMIT','Private space reserve exhausted')
            return True
        except PreparationError as exc:stopped.append(exc.code);return False
    result=invoke(root,spec['program'],args(spec['args']),work,tools,ro,guard)
    info.update(exit_code=result['returncode'],cleanup=result['cleanup'],
                evidence=[result['stdout_evidence'],result['stderr_evidence']])
    if stopped:raise PreparationError(stopped[0],'Live extraction guard stopped the extractor')
    if result['error']=='timeout':raise PreparationError('TOOL_TIMEOUT','Trusted extractor deadline expired')
    if result['error']=='interrupted':raise KeyboardInterrupt
    if result['returncode'] or result['error'] or result['cleanup']!='VERIFIED':
        raise PreparationError('TRUSTED_EXTRACTION_FAILED','Extractor or namespace cleanup failed; see evidence')
    tree=inventory(work/'rootfs',tools.config['analysis']['max_extract_bytes'],tools.config['analysis']['max_extract_files'],metadata=True)
    if not tree['files']:raise PreparationError('ROOTFS_EMPTY','Trusted extractor returned no files')
    if hash_file(source)!=source_sha or admit_program(root,spec['program'])['sha256']!=info['sha256']:
        raise PreparationError('INPUT_CHANGED','Read-only input or trusted program changed')
    original_metadata,proof=source_metadata(spec,work,source_sha,tree,tools)
    if proof:info['metadata_receipt']=proof
    if writable:
        (work/'in.img').unlink();info['writable_copy']['deleted']=True
    else:(work/'in.img').unlink()
    return tree|{'root':work/'rootfs','extractor':info,'input_sha256':source_sha,
                 'evidence_scope':dict(paths='OBSERVABLE',file_contents='OBSERVABLE',uid_gid_mode='ARCHIVE_METADATA' if original_metadata else 'NOT_RESTORED',
                      xattrs='UNKNOWN',acl='UNKNOWN',smack='UNKNOWN',file_capabilities='UNKNOWN',hardlinks='UNKNOWN',
                      ramdisk='UNKNOWN',special_files='NOT_RESTORED')}
