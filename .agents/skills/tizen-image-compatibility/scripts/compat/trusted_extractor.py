"""Opt-in host ELF extractors in a read-only bootstrap, never image programs."""
import fcntl
import io
import json
import os
import posixpath
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import stat
import struct
import sys
import tempfile
import unicodedata
from collections import Counter
from contextlib import ExitStack

from .core import Tools, canonical, digest, hash_file
from .flash import PreparationError

MACHINES={'x86_64':62,'amd64':62,'i386':3,'i486':3,'i586':3,'i686':3,
          'aarch64':183,'arm64':183,'armv7l':40,'armv6l':40,'riscv64':243,
          'ppc64':21,'ppc64le':21,'s390x':22,'loongarch64':258}
RESERVE=64*1024**2
GUEST_WORK='/run/compat/work'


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
    for kind,item in formats.items():
        if not isinstance(item,dict) or set(item)-{'program','args','version_args','listing','metadata_receipt','preserves_mode','xattr_restore'}:
            raise PreparationError('TRUSTED_EXTRACTOR_CONFIG','Invalid format fields')
        if 'xattr_restore' in item and (kind!='vdfs' or item['xattr_restore']!='suppress'):
            raise PreparationError('TRUSTED_EXTRACTOR_CONFIG','xattr_restore accepts suppress only for VDFS')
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
    if version is not None and (not isinstance(version,list) or not all(isinstance(a,str) and not any(c in a for c in ('\0','{','}')) for a in version)):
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


def sandbox(root,program,args,work,tools,source=None,*,seccomp_fd=None,dac_override=False):
    binary=tools.path('bwrap')
    if not binary:raise PreparationError('TOOL_UNAVAILABLE','Trusted extraction requires bubblewrap')
    # A read-only bind of / cannot create a mount point absent from the source.
    # Project the bootstrap entries into a fresh namespace root, then remount
    # that root read-only. The bootstrap itself is never changed.
    argv=[binary,'--unshare-all','--die-with-parent','--cap-drop','ALL']
    if dac_override:argv+=['--cap-add','CAP_DAC_OVERRIDE']
    argv+=['--tmpfs','/']
    for child in sorted(Path(root).iterdir()):
        if child.name in ('tmp','proc','dev','run'):continue
        if child.is_symlink():argv+=['--symlink',os.readlink(child),'/'+child.name]
        elif child.is_file() or child.is_dir():argv+=['--ro-bind',str(child),'/'+child.name]
        else:raise PreparationError('EXTRACTOR_ROOT_ENTRY_UNSAFE','Bootstrap root contains an unsupported entry')
    argv+=['--proc','/proc','--dev','/dev','--dir','/run/compat','--bind',str(work),GUEST_WORK,
           '--symlink',GUEST_WORK,'/tmp','--remount-ro','/']
    if source is not None:argv+=['--ro-bind',str(source),GUEST_WORK+'/in.img']
    if seccomp_fd is not None:argv+=['--seccomp',str(seccomp_fd)]
    return argv+['--chdir',GUEST_WORK,'--clearenv','--setenv','PATH','/usr/bin:/bin:/usr/sbin:/sbin',
                 '--setenv','HOME',GUEST_WORK,'--setenv','TMPDIR',GUEST_WORK,'--setenv','LC_ALL','C','--',program,*args]


def readable_copy(root,byte_limit,file_limit):
    """Normalize only private owned nodes; snapshot modes before access changes."""
    if not root.exists() and not root.is_symlink():return {},[]
    if root.is_symlink() or not root.is_dir():raise PreparationError('EXTRACTOR_OUTPUT_UNSAFE','Invalid private extracted root')
    modes={};errors=[];files=[];links={};total=count=0;pending=[root]
    def visit(directory):
        nonlocal total,count
        try:
            info=directory.lstat();mode=stat.S_IMODE(info.st_mode)
            if directory!=root:modes['/'+directory.relative_to(root).as_posix()]=mode
            wanted=(mode|0o500)&~0o6000
            if wanted!=mode:os.chmod(directory,wanted,follow_symlinks=False)
            entries=sorted(directory.iterdir())
        except OSError:
            errors.append({'path':'/'+directory.relative_to(root).as_posix(),'reason_code':'EXTRACTOR_ENTRY_UNREADABLE','operation':'directory_access'});return
        for path in entries:
            count+=1
            try:info=path.lstat()
            except OSError:
                errors.append({'path':'/'+path.relative_to(root).as_posix(),'reason_code':'EXTRACTOR_ENTRY_UNREADABLE','operation':'stat'});continue
            virtual='/'+path.relative_to(root).as_posix();modes[virtual]=stat.S_IMODE(info.st_mode)
            if stat.S_ISREG(info.st_mode):
                total+=info.st_size;files.append((path,info));links.setdefault((info.st_dev,info.st_ino),[0,info.st_nlink])[0]+=1
            elif stat.S_ISDIR(info.st_mode):pending.append(path)
            elif not stat.S_ISLNK(info.st_mode):raise PreparationError('EXTRACTOR_SPECIAL_FILE','Physical special files are not admitted')
            if total>byte_limit or count>file_limit:raise PreparationError('EXTRACT_LIMIT_EXCEEDED','Extracted content exceeds access-pass limits')
    while pending:visit(pending.pop())
    if any(n!=expected for n,expected in links.values()):raise PreparationError('EXTRACTOR_HARDLINK_ESCAPE','Output hardlinks are not confined')
    for path,info in files:
        try:
            wanted=(stat.S_IMODE(info.st_mode)|0o400)&~0o6000
            if wanted!=stat.S_IMODE(info.st_mode):os.chmod(path,wanted,follow_symlinks=False)
        except OSError:errors.append({'path':'/'+path.relative_to(root).as_posix(),'reason_code':'EXTRACTOR_ENTRY_UNREADABLE','operation':'file_access'})
    return modes,errors


def inventory(root,byte_limit,file_limit,*,metadata=False,original_modes=None):
    total=count=regular=symlinks=0;directories=1;rows={};links={};other_inodes=set();inode_modes={};privileged=[];errors=[]
    if not root.exists():return {'files':0,'regular_files':0,'bytes':0,'directories':0,
        'non_directory_paths':0,'non_directory_unique_inodes':0,'metadata':{},'entry_errors':[]}
    if root.is_symlink() or not root.is_dir():raise PreparationError('EXTRACTOR_OUTPUT_UNSAFE','Invalid extracted root')
    def walk_error(exc):errors.append({'path':'/'+Path(exc.filename).relative_to(root).as_posix(),'reason_code':'EXTRACTOR_ENTRY_UNREADABLE','operation':'inventory'})
    for directory,dirs,files in os.walk(root,followlinks=False,onerror=walk_error):
        for name in sorted(dirs+files):
            path=Path(directory)/name;count+=1
            try:info=path.lstat()
            except OSError:
                errors.append({'path':'/'+path.relative_to(root).as_posix(),'reason_code':'EXTRACTOR_ENTRY_UNREADABLE','operation':'stat'});continue
            if stat.S_ISREG(info.st_mode):
                regular+=1
                total+=info.st_size;links.setdefault((info.st_dev,info.st_ino),[0,info.st_nlink])[0]+=1
                kind='file'
            elif stat.S_ISDIR(info.st_mode):kind='directory';directories+=1
            elif stat.S_ISLNK(info.st_mode):
                kind='symlink';symlinks+=1;other_inodes.add((info.st_dev,info.st_ino))
            else:raise PreparationError('EXTRACTOR_SPECIAL_FILE','Physical special files are not admitted')
            if total>byte_limit or count>file_limit:raise PreparationError('EXTRACT_LIMIT_EXCEEDED','Extracted content exceeds byte or entry limit')
            if metadata:
                virtual='/'+path.relative_to(root).as_posix()
                original=(original_modes or {}).get(virtual,inode_modes.setdefault((info.st_dev,info.st_ino),stat.S_IMODE(info.st_mode)))
                rows[virtual]={'path':virtual,'type':kind,'mode':oct(original),
                               'uid':None,'gid':None,'target':os.readlink(path) if kind=='symlink' else None,
                               'metadata_available':{'mode':True,'uid':False,'gid':False}}
                if kind!='symlink' and info.st_mode&0o6000:privileged.append((path,original&~0o6000))
    if metadata and any(n!=expected for n,expected in links.values()):
        raise PreparationError('EXTRACTOR_HARDLINK_ESCAPE','Output hardlinks are not confined to the extracted tree')
    for path,mode in privileged:os.chmod(path,mode,follow_symlinks=False)
    return {'files':count,'regular_files':regular,'bytes':total,'directories':directories,
            'non_directory_paths':regular+symlinks,'non_directory_unique_inodes':len(links)+len(other_inodes),
            'metadata':rows,'entry_errors':errors}


def stderr_preview(text,work):
    """Inert first lines; permit only paths resolving inside private work."""
    text=' '.join(text.splitlines()[:3])[:8192]
    text=''.join(c for c in text if unicodedata.category(c) not in ('Cc','Cf'))
    def redact(match):
        raw=match.group(2) if match.group(1) else match.group(3)
        normalized=posixpath.normpath(raw)
        for prefix in (str(work),GUEST_WORK) if work is not None else ():
            if normalized==prefix or normalized.startswith(prefix+'/'):
                relative=normalized[len(prefix):]
                try:
                    if (Path(work)/relative.lstrip('/')).resolve().is_relative_to(Path(work).resolve()):return '<work>'+relative
                except (OSError,ValueError):pass
        return '<redacted-path>'
    return re.sub(r'''(["'])(/[^"'\r\n]*)\1|(?<![\w])(/[^\s"'<>`]+)''',redact,text)[:300]


def invoke(root,program,args,work,tools,source=None,guard=None,*,seccomp_filter=None,dac_override=False):
    env={'PATH':'/usr/bin:/bin','LC_ALL':'C','HOME':'/tmp','TMPDIR':'/tmp'}
    limit=tools.config['analysis']['max_text_bytes']
    with tempfile.TemporaryFile(dir=work) as out,tempfile.TemporaryFile(dir=work) as err,ExitStack() as stack:
        fd=None
        if seccomp_filter is not None:
            from .xattr_filter import filter_fd
            fd=stack.enter_context(filter_fd(seccomp_filter))
        argv=sandbox(root,program,args,work,tools,source,seccomp_fd=fd,dac_override=dac_override)
        code,error,cleanup=Tools.capture_bounded(argv,env,out,err,tools.config['analysis']['extract_timeout_seconds'],
                                               limit,work,keep_running=guard,**({'pass_fds':(fd,)} if fd is not None else {}))
        values={}
        for key,stream in (('stdout',out),('stderr',err)):
            stream.seek(0);data=stream.read(limit+1)
            values['capture_at_limit']=values.get('capture_at_limit',False) or len(data)>=limit
            data=data[:limit]
            values[key]=data.decode('utf-8','replace')
            values[key+'_evidence']=tools.store_evidence(io.BytesIO(data),digest(data))
    return values|{'returncode':code,'error':error,'cleanup':cleanup,'argv':argv}


def observe(info,result,stage,work):
    info['stage']=stage
    code=('TOOL_TIMEOUT' if result['error']=='timeout' else 'EXTRACTOR_PROCESS_FAILED' if
          result['returncode'] or result['error'] else 'COMPLETED')
    entry={'stage':stage,'exit_code':result['returncode'],'reason_code':code,
           'stderr_preview':stderr_preview(result['stderr'],work)}
    if code!='COMPLETED' and not entry['stderr_preview']:entry['stderr_preview']='No stderr was captured.'
    info.setdefault('diagnostics',[]).append(entry)
    if result['cleanup']!='VERIFIED':
        info['stage']='CLEANUP'
        info['diagnostics'].append(entry|{'stage':'CLEANUP','operation_stage':stage,'reason_code':'EXTRACTOR_CLEANUP_UNVERIFIED'})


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


def listing_counts(text,parser,*,details=False,require_folders=False):
    """Parse exact counters; preserve the historical two-value return by default."""
    extra={}
    if parser=='json':
        value=json.loads(text);counts=(value['files'],value['bytes'])
        if require_folders:extra['folders']=value.get('folders')
    elif parser=='vdfs-info':
        def number(pattern,optional=False):
            values=re.findall(pattern,text,re.I|re.M)
            if not values and optional:return None
            if len(values)!=1:raise ValueError('Listing lacks a single complete count')
            return int(values[0])
        legacy=r'^\s*(?:regular files|files|file count|total files)\s*[:=]\s*(\d+)\s*$'
        # Informational folder/inode labels may accompany a legacy counter.
        # Only the primary volume-file label selects the new contract.
        vendor=bool(re.search(r'^\s*-\s*files cnt\b',text,re.M))
        if vendor:
            def vendor_number(label,optional=False):
                escaped=re.escape(label)
                occurrences=re.findall(r'^\s*-\s*'+escaped+r'\b[^\n]*$',text,re.M)
                values=re.findall(r'^\s*-\s*'+escaped+r'\s*:\s*(\d+)\s*$',text,re.M)
                if not occurrences and optional:return None
                if len(occurrences)!=1 or len(values)!=1:
                    raise ValueError('Volume summary lacks a single complete count')
                return int(values[0])
            if re.search(legacy,text,re.I|re.M):raise ValueError('Mixed listing count contracts')
            counts=(vendor_number('files cnt'),None)
            extra={'folders':vendor_number('folders cnt'),'image_inodes':vendor_number('img inode cnt',True),
                   'count_basis':'UNDETERMINED','listing_format':'VDFS_VOLUME_SUMMARY'}
        else:
            # Legacy counters have the established regular-path/logical-byte
            # contract. A volume summary determines its basis from actual nodes.
            counts=(number(legacy),number(r'^\s*(?:total regular file bytes|uncompressed bytes|file bytes|total file bytes)\s*[:=]\s*(\d+)\s*$',optional=True))
            if require_folders:extra['folders']=number(r'^\s*(?:folders|directories|folder count)\s*[:=]\s*(\d+)\s*$')
    else:
        rows=[line for line in text.splitlines() if line.strip()]
        sizes=[]
        for line in rows:
            match=re.match(r'^[dl-][rwxstST-]{9}\s+\S+\s+(\d+)\s+',line)
            if not match:raise ValueError('Unrecognized EROFS listing')
            sizes.append(int(match[1]) if line.startswith('-') else 0)
        counts=(len(rows),sum(sizes))
    if any((n is None and not (parser=='vdfs-info' and i==1)) or (n is not None and (type(n) is not int or n<0)) for i,n in enumerate(counts)):raise ValueError('Invalid listing counters')
    if require_folders and (type(extra.get('folders')) is not int or extra['folders']<0):raise ValueError('A strict VDFS listing requires a folder count')
    if details:return {'files':counts[0],'bytes':counts[1],
        'bytes_status':'MEASURED' if counts[1] is not None else 'NOT_PROVIDED',**extra}
    return counts


def match_vdfs_listing(tree,listing,*,strict=False):
    """No inferred inode/byte totals: require exact observed paths and folders."""
    observed={'REGULAR_PATHS':tree['regular_files'],
              'NON_DIRECTORY_PATHS':tree['non_directory_paths'],
              'NON_DIRECTORY_UNIQUE_INODES':tree['non_directory_unique_inodes']}
    vendor=listing.get('listing_format')=='VDFS_VOLUME_SUMMARY'
    # Vendor file totals may count symlinks, including links to directories.
    # Suppressed extraction never accepts a unique-inode-only match.
    bases=('REGULAR_PATHS','NON_DIRECTORY_PATHS') if vendor and strict else (
        tuple(observed) if vendor else ('REGULAR_PATHS',))
    basis=next((key for key in bases if observed[key]==listing['files']),None)
    rule='NOT_PROVIDED'
    if vendor or strict:
        # directories includes the extracted root. Prefer exact equality before
        # the one explicit root-exclusion allowance; never use img inode cnt.
        rule='ROOT_INCLUDED' if listing['folders']==tree['directories'] else (
            'ROOT_EXCLUDED' if listing['folders']==tree['directories']-1 else None)
    matched=bool(basis and rule and tree['complete'] and (
        listing['bytes'] is None or tree['bytes']==listing['bytes']))
    listing.update(inventory_match=matched,count_basis_matched=basis if matched else None,
                   folder_count_rule=rule if matched else None,observed_counts=observed,
                   observed_directories=tree['directories'],observed_regular_files=tree['regular_files'],
                   observed_bytes=tree['bytes'])
    return matched


def listing_rollup(prepared):
    """Count-only preparation receipts for the small summary and operator kit."""
    extractors=[p.get('extractor') for p in prepared.get('partitions',[]) if isinstance(p,dict)]
    if not extractors:extractors=[prepared.get('extractor')]
    listings=[e['listing'] for e in extractors if isinstance(e,dict) and isinstance(e.get('listing'),dict)]
    if not listings:return {'status':'NOT_PROVIDED'}
    def counts(key,allowed,matched=False):
        return dict(sorted(Counter(row[key] for row in listings if isinstance(row.get(key),str)
            and row[key] in allowed and (not matched or row.get('inventory_match') is True)).items()))
    return {'status':'OBSERVABLE','listing_records':len(listings),
        'by_status':counts('status',{'COMPLETE','UNKNOWN','UNAVAILABLE'}),
        'count_basis_matched':counts('count_basis_matched',{'REGULAR_PATHS','NON_DIRECTORY_PATHS','NON_DIRECTORY_UNIQUE_INODES'},True),
        'folder_count_rule':counts('folder_count_rule',{'ROOT_INCLUDED','ROOT_EXCLUDED','NOT_PROVIDED'},True),
        'bytes_status':counts('bytes_status',{'MEASURED','NOT_PROVIDED'})}


def vdfs_errors(stdout,stderr):
    """Classify bounded captured output; retain raw lines only in private evidence."""
    counts=Counter();labels=Counter();system_labels=Counter()
    pattern=r'\[VDFS-ERROR\]\s*:\s*cannot set xattr (security|system)\.([A-Za-z0-9_][A-Za-z0-9_.-]*) for file .+ \(err:(\d+)\)'
    for text in (stdout,stderr):
        for line in text.splitlines():
            if '[VDFS-ERROR]' not in line:continue
            match=re.fullmatch(pattern,line.strip());code='OTHER'
            if match and match[1]=='security' and match[3]=='1':
                code='XATTR_SECURITY_UNSET';labels[match[2]]+=1
            elif match and match[1]=='system' and match[3] in ('22','95'):
                code='XATTR_SYSTEM_UNSET';system_labels[match[2]]+=1
            counts[code]+=1
    return {'by_reason':dict(counts),'xattr_names':[{'name':k,'count':v} for k,v in sorted(labels.items())],
            'system_xattr_names':[{'name':k,'count':v} for k,v in sorted(system_labels.items())]}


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


def merge_metadata_loss(losses):
    """Keep measured error counts distinct from uncounted suppressed syscalls."""
    observed=[loss for loss in losses if loss.get('xattr_restore')!='SUPPRESSED_BY_SANDBOX']
    labels=Counter();system_labels=Counter()
    for loss in observed:
        for label in loss['xattr_names']:labels[label['name']]+=label['count']
        for label in loss.get('system_xattr_names',[]):system_labels[label['name']]+=label['count']
    result={'security_xattrs_unset':sum(loss['security_xattrs_unset'] for loss in observed),
        'system_xattrs_unset':sum(loss.get('system_xattrs_unset',0) for loss in observed),
        'xattr_names':[{'name':name,'count':count} for name,count in sorted(labels.items())],
        'system_xattr_names':[{'name':name,'count':count} for name,count in sorted(system_labels.items())]}
    if len(observed)==len(losses):return result
    return {'xattr_restore':'SUPPRESSED_BY_SANDBOX',**({'observed_restore_errors':result} if observed else {})}


def extract(source,kind,work,tools,*,record=None):
    source,work=Path(source).resolve(),Path(work).resolve()
    config=tools.config['preparation'].get('trusted_extractor',{})
    validate(config)
    if not config.get('enabled'):raise PreparationError('TRUSTED_EXTRACTOR_DISABLED','Trusted extraction is off')
    spec=config.get('formats',{}).get(kind)
    if spec is None:raise PreparationError(kind.upper()+'_EXTRACTOR_UNAVAILABLE','No trusted format program was configured')
    root=Path(config['root']).resolve()
    if not root.is_dir():raise PreparationError('EXTRACTOR_ROOT_UNAVAILABLE','Bootstrap root is unavailable')
    if (root==work or work.is_relative_to(root) or root.is_relative_to(work)
            or source.is_relative_to(root) or root.is_relative_to(source)):
        raise PreparationError('EXTRACTOR_ROOT_OVERLAP','Bootstrap, image and work storage overlap')
    info=admit_program(root,spec['program'])
    if record is not None:record['extractor']=info
    suppress=spec.get('xattr_restore')=='suppress';seccomp_filter=None
    if suppress:
        from .xattr_filter import admit_filter
        info['xattr_restore']='suppress'
        seccomp_filter,info['seccomp']=admit_filter(info,tools)
    work.mkdir(parents=True,exist_ok=True,mode=0o700)
    if any(work.iterdir()):raise PreparationError('EXTRACTOR_OUTPUT_EXISTS','Extraction needs an empty private work directory')
    work.chmod(0o700)
    source_sha=hash_file(source)
    version_args=spec.get('version_args',[] if kind=='vdfs' else ['--version'])
    info.update(version='',version_status='VERSION_UNPARSED',version_evidence=[],implementation='trusted-bootstrap')
    if version_args is not None:
        version=invoke(root,spec['program'],version_args,work,tools)
        observe(info,version,'VERSION_PROBE',work)
        text=(version['stdout']+'\n'+version['stderr']).strip()
        match=re.search(r'^.*?\bversion\s*[:=]?\s*([0-9][0-9A-Za-z.+_-]*).*$',text,re.I|re.M)
        line=match[0] if match else next((line for line in text.splitlines() if re.search(r'\b\d+\.\d+(?:\.\d+)?\b',line)),None)
        info.update(version=(line or text)[:4096],parsed_version_line=line[:4096] if line else None,
            version_status='COMPLETE' if line and version['returncode']==0 and not version['error'] else 'VERSION_UNPARSED',
            version_evidence=[version['stdout_evidence'],version['stderr_evidence']])
        if version['error']=='interrupted':raise KeyboardInterrupt
        if version['cleanup']!='VERIFIED':
            raise PreparationError('TRUSTED_EXTRACTOR_VERSION_FAILED','Optional probe cleanup is unverified; refusing another process')
    writable=kind=='vdfs'
    if writable:info['writable_copy']=working_copy(source,work/'in.img')
    else:(work/'in.img').touch(exist_ok=False)
    virtual={'input':GUEST_WORK+'/in.img','output':GUEST_WORK+'/rootfs'}
    def args(values):return [value.replace('{input}',virtual['input']).replace('{output}',virtual['output']) for value in values]
    ro=None if writable else source
    info['listing']={'status':'UNAVAILABLE','reason_code':'EXTRACTOR_LISTING_UNAVAILABLE'}
    if listing:=spec.get('listing'):
        admitted=admit_program(root,listing['program'])
        result=invoke(root,listing['program'],args(listing['args']),work,tools,ro)
        observe(info,result,'LISTING',work)
        info['listing']={'program':admitted,'evidence':[result['stdout_evidence'],result['stderr_evidence']]}
        if result['error'] or result['cleanup']!='VERIFIED' or result.get('capture_at_limit'):
            if result['error']=='interrupted':raise KeyboardInterrupt
            raise PreparationError('TOOL_TIMEOUT' if result['error']=='timeout' else 'TRUSTED_EXTRACTOR_LISTING_FAILED',
                                   'Listing capture failed or did not clean up')
        try:
            if result['returncode'] or result['error']:raise ValueError('Listing failed')
            counters=listing_counts(result['stdout'],listing.get('parser','json'),details=True,require_folders=suppress)
            count,size=counters['files'],counters['bytes']
            info['listing'].update({'status':'COMPLETE','count_basis':'REGULAR_FILES' if kind=='vdfs' else 'ENTRIES',**counters})
            if (count>tools.config['analysis']['max_extract_files']
                    or counters.get('folders',0)>tools.config['analysis']['max_extract_files']+1
                    or (size is not None and size>tools.config['analysis']['max_extract_bytes'])):
                raise PreparationError('EXTRACT_LIMIT_EXCEEDED','Listing exceeds extraction limits')
        except PreparationError:
            raise
        except (ValueError,KeyError,TypeError) as exc:
            info['listing'].update(status='UNKNOWN',reason_code='EXTRACTOR_LISTING_UNMEASURED')
    if suppress and info['listing']['status']!='COMPLETE':
        raise PreparationError('EXTRACTOR_LISTING_UNVERIFIED','Suppressed metadata restoration requires complete file and folder counts')
    if suppress:
        from .extractor_capability import admit_dac
        admission=admit_dac(work,tools,seccomp_filter,record=info)
        if admission['bwrap_sha256']!=info['seccomp']['bwrap_sha256']:
            raise PreparationError('INPUT_CHANGED','Sandbox program changed between filter and capability admission')
        info['capability_admission']=admission
        info['retained_capabilities']=admission['retained_capabilities']
    stopped=[];live_errors={}
    def guard():
        try:
            root_inventory=inventory(work/'rootfs',tools.config['analysis']['max_extract_bytes'],tools.config['analysis']['max_extract_files'])
            work_inventory=inventory(work,tools.config['analysis']['max_extract_bytes']+(source.stat().st_size if writable else 0)+RESERVE,
                      tools.config['analysis']['max_extract_files']+16)
            if suppress:
                for scope,snapshot in (('rootfs',root_inventory),('work',work_inventory)):
                    counts=Counter(e['reason_code'] for e in snapshot.get('entry_errors',[]))
                    if counts:
                        saved=live_errors.setdefault(scope,{})
                        for code,count in counts.items():saved[code]=max(saved.get(code,0),count)
            if shutil.disk_usage(work).free<RESERVE:raise PreparationError('EXTRACTOR_STORAGE_LIMIT','Private space reserve exhausted')
            return True
        except PreparationError as exc:stopped.append(exc.code);return False
    result=invoke(root,spec['program'],args(spec['args']),work,tools,ro,guard,
                  **({'seccomp_filter':seccomp_filter,'dac_override':True} if suppress else {}))
    observe(info,result,'EXTRACTION',work)
    info.update(exit_code=result['returncode'],cleanup=result['cleanup'],
                evidence=[result['stdout_evidence'],result['stderr_evidence']])
    if suppress and live_errors:
        info['live_inventory']={'counting':'PEAK_ENTRY_ERROR_OBSERVATIONS_PER_SCAN','by_scope':live_errors}
        info['diagnostics'].append({'stage':'LIVE_INVENTORY','exit_code':result['returncode'],
            'reason_code':'EXTRACTOR_ENTRY_UNREADABLE',
            'count':max(counts.get('EXTRACTOR_ENTRY_UNREADABLE',0) for counts in live_errors.values()),
            'stderr_preview':'Some private entries were not traversable during extraction; final inventory is required.'})
    if stopped:raise PreparationError(stopped[0],'Live extraction guard stopped the extractor')
    if result['error']=='timeout':raise PreparationError('TOOL_TIMEOUT','Trusted extractor deadline expired')
    if result['error']=='interrupted':raise KeyboardInterrupt
    classified=vdfs_errors(result['stdout'],result['stderr']) if kind=='vdfs' else {'by_reason':{}}
    if kind=='vdfs':info['vdfs_errors']=classified
    security_loss=classified['by_reason'].get('XATTR_SECURITY_UNSET',0)
    system_loss=classified['by_reason'].get('XATTR_SYSTEM_UNSET',0)
    loss=security_loss+system_loss
    if (result['error'] or result['cleanup']!='VERIFIED' or result.get('capture_at_limit')
            or result['returncode']<0 or classified['by_reason'].get('OTHER')
            or (result['returncode'] and not loss)):
        raise PreparationError('TRUSTED_EXTRACTION_FAILED','Extractor or namespace cleanup failed; see evidence')
    if suppress and (result['returncode']!=0 or classified['by_reason']):
        raise PreparationError('TRUSTED_EXTRACTION_FAILED','Suppressed extraction requires exit zero and no VDFS error lines')
    if loss and info['listing']['status']!='COMPLETE':
        raise PreparationError('EXTRACTOR_LISTING_UNVERIFIED','Metadata-loss admission requires a complete matched listing')
    modes,access_errors=readable_copy(work/'rootfs',tools.config['analysis']['max_extract_bytes'],tools.config['analysis']['max_extract_files'])
    tree=inventory(work/'rootfs',tools.config['analysis']['max_extract_bytes'],tools.config['analysis']['max_extract_files'],metadata=True,original_modes=modes)
    tree['entry_errors']=access_errors+tree['entry_errors'];tree['complete']=not tree['entry_errors']
    if not tree['files']:raise PreparationError('ROOTFS_EMPTY','Trusted extractor returned no files')
    if kind=='vdfs' and info['listing']['status']=='COMPLETE':
        if not match_vdfs_listing(tree,info['listing'],strict=suppress):
            raise PreparationError('EXTRACTOR_LISTING_MISMATCH','Extracted file basis, folders or bytes differ from the listing')
    if hash_file(source)!=source_sha or admit_program(root,spec['program'])['sha256']!=info['sha256']:
        raise PreparationError('INPUT_CHANGED','Read-only input or trusted program changed')
    original_metadata,proof=source_metadata(spec,work,source_sha,tree,tools)
    if proof:info['metadata_receipt']=proof
    tree['extraction_status']='EXTRACTED_WITH_METADATA_LOSS' if loss or suppress else 'EXTRACTED'
    if loss or suppress:
        tree['metadata_loss']=info['metadata_loss']=({'xattr_restore':'SUPPRESSED_BY_SANDBOX'} if suppress else
            {'security_xattrs_unset':security_loss,'system_xattrs_unset':system_loss,
             'xattr_names':classified['xattr_names'],'system_xattr_names':classified['system_xattr_names']})
        for row in tree['metadata'].values():row['metadata_available'].update(security_xattrs=False,smack=False,file_capabilities=False,xattrs=False,acl=False)
        info['status']='EXTRACTED_WITH_METADATA_LOSS'
        info['diagnostics'].append({'stage':'EXTRACTION','exit_code':result['returncode'],
            'reason_code':'XATTR_RESTORE_SUPPRESSED' if suppress else 'XATTR_RESTORE_METADATA_LOSS',
            **({} if suppress else {'count':loss,'by_reason':classified['by_reason']}),
            'stderr_preview':'Xattr restoration was suppressed; call counts are unavailable.' if suppress else
                             'Known security/system xattrs were not restored; listing inventory matched.'})
    if writable:
        (work/'in.img').unlink();info['writable_copy']['deleted']=True
    else:(work/'in.img').unlink()
    return tree|{'root':work/'rootfs','extractor':info,'input_sha256':source_sha,
                 'evidence_scope':dict(paths='OBSERVABLE',file_contents='OBSERVABLE',uid_gid_mode='ARCHIVE_METADATA' if original_metadata else 'NOT_RESTORED',
                      xattrs='NOT_RESTORED' if loss or suppress else 'UNKNOWN',acl='NOT_RESTORED' if loss or suppress else 'UNKNOWN',smack='NOT_RESTORED' if loss or suppress else 'UNKNOWN',
                      file_capabilities='NOT_RESTORED' if loss or suppress else 'UNKNOWN',hardlinks='UNKNOWN',
                      ramdisk='UNKNOWN',special_files='NOT_RESTORED')}
