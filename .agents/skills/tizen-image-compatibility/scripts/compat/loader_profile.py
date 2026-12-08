"""Read image-only loader configuration and bounded glibc cache metadata.

Format reference: glibc sysdeps/generic/dl-cache.h and elf/cache.c,
https://codebrowser.dev/glibc/glibc/sysdeps/generic/dl-cache.h.html
No host cache, library directory or loader process is consulted.
"""
from collections import defaultdict
from bisect import bisect_left
from fnmatch import fnmatchcase
from pathlib import PurePosixPath
import posixpath
import struct

OLD=b'ld.so-1.7.0'
NEW=b'glibc-ld.so.cache1.1'


def parse_cache(data,*,byteorder=None,max_entries=100000,max_bytes=64*1024**2):
    result={'status':'PARTIAL','format':'UNKNOWN','entries':[],'reason_codes':[],
            'selection_complete':False,'source':'IMAGE_DERIVED'}
    reasons=set()
    try:
        if len(data)>max_bytes:raise ValueError('LOADER_CACHE_BUDGET_EXCEEDED')
        endian={'little':'<','big':'>'}.get(byteorder)
        base=0;old_count=None
        if data.startswith(OLD):
            if endian is None:raise ValueError('LOADER_CACHE_ENDIAN_UNAVAILABLE')
            if len(data)<16:raise ValueError('LOADER_CACHE_TRUNCATED')
            old_count=struct.unpack_from(endian+'I',data,12)[0]
            if old_count>max_entries:raise ValueError('LOADER_CACHE_ENTRY_LIMIT')
            end=16+12*old_count
            if end>len(data):raise ValueError('LOADER_CACHE_TRUNCATED')
            embedded=(end+7)//8*8
            if data[embedded:embedded+len(NEW)]==NEW:base=embedded
            else:result['format']='OLD_1_7'
        if data[base:base+len(NEW)]==NEW:
            result['format']='COMPAT_NEW_1_1' if base else 'NEW_1_1'
            if len(data)-base<48:raise ValueError('LOADER_CACHE_TRUNCATED')
            flag=data[base+28];order={2:'<',3:'>'}.get(flag&3)
            if flag&3==1:raise ValueError('LOADER_CACHE_ENDIAN_INVALID')
            if flag&~3:reasons.add('LOADER_CACHE_FLAGS_UNSUPPORTED')
            if order and endian and order!=endian:raise ValueError('LOADER_CACHE_ENDIAN_MISMATCH')
            endian=order or endian
            if endian is None:raise ValueError('LOADER_CACHE_ENDIAN_UNAVAILABLE')
            count,length=struct.unpack_from(endian+'II',data,base+20)
            if count>max_entries:raise ValueError('LOADER_CACHE_ENTRY_LIMIT')
            begin=base+48;strings=begin+24*count;limit=strings+length
            if limit>len(data):raise ValueError('LOADER_CACHE_TRUNCATED')
            extension=struct.unpack_from(endian+'I',data,base+32)[0]
            if extension:
                if extension<limit or extension>=len(data):raise ValueError('LOADER_CACHE_EXTENSION_INVALID')
                reasons.add('LOADER_CACHE_EXTENSION_UNINTERPRETED')
            offsets=[struct.unpack_from(endian+'iIIIQ',data,begin+24*i) for i in range(count)]
            string_base=base
        elif result['format']=='OLD_1_7':
            begin=16;strings=begin+12*old_count;limit=len(data);string_base=strings
            offsets=[(*struct.unpack_from(endian+'iII',data,begin+12*i),0,0) for i in range(old_count)]
        else:raise ValueError('LOADER_CACHE_FORMAT_UNSUPPORTED')
        def string(offset):
            absolute=string_base+offset
            if not strings<=absolute<limit:raise ValueError('LOADER_CACHE_STRING_OFFSET_INVALID')
            end=data.find(b'\0',absolute,min(limit,absolute+4097))
            if end<0:raise ValueError('LOADER_CACHE_STRING_UNTERMINATED')
            try:return data[absolute:end].decode('utf-8')
            except UnicodeError as exc:raise ValueError('LOADER_CACHE_ENCODING_UNSUPPORTED') from exc
        for flags,key,value,osversion,hwcap in offsets:
            name,path=string(key),string(value)
            if not name or '/' in name or name in ('.','..'):raise ValueError('LOADER_CACHE_NAME_INVALID')
            if not path.startswith('/') or path!=posixpath.normpath(path) or path.startswith('//'):
                raise ValueError('LOADER_CACHE_PATH_NONCANONICAL')
            result['entries'].append({'name':name,'path':path,'flags':flags,'osversion':osversion,'hwcap':hwcap})
        result['status']='COMPLETE';result['byteorder']='little' if endian=='<' else 'big'
        if any(row['hwcap'] for row in result['entries']):reasons.add('LOADER_CACHE_HWCAP_CONTEXT_UNAVAILABLE')
        if any(row['flags'] not in (1,3) for row in result['entries']):reasons.add('LOADER_CACHE_ABI_FILTER_UNAVAILABLE')
        variants=defaultdict(set)
        for row in result['entries']:variants[row['name']].add(row['path'])
        if any(len(paths)>1 for paths in variants.values()):reasons.add('LOADER_CACHE_MULTIPLE_PROVIDERS')
        result['selection_complete']=not reasons
    except (ValueError,struct.error) as error:
        code=str(error) if isinstance(error,ValueError) and str(error).startswith('LOADER_') else 'LOADER_CACHE_FORMAT_INVALID'
        reasons.add(code)
    result['reason_codes']=sorted(reasons)
    return result


def parse_config(read_file,paths,*,path_inventory_complete=False,max_files=256,max_bytes=4*1024**2):
    known=set(paths);directories=[];files=[];reasons=set();visited=set();active=set();used=0;work=0
    if not path_inventory_complete:reasons.add('LOADER_PATH_INVENTORY_INCOMPLETE')
    def visit(path,depth=0):
        nonlocal used,work
        if depth>32:reasons.add('LOADER_CONFIG_DEPTH_EXCEEDED');return
        if path in active:reasons.add('LOADER_CONFIG_INCLUDE_CYCLE');return
        if path in visited:return
        if len(visited)>=max_files:reasons.add('LOADER_CONFIG_FILE_LIMIT');return
        visited.add(path);active.add(path)
        try:
            data=read_file(path)
            if data is None:
                reasons.add('LOADER_CONFIG_FILE_UNAVAILABLE');return
            used+=len(data)
            if used>max_bytes:reasons.add('LOADER_CONFIG_BUDGET_EXCEEDED');return
            import hashlib
            files.append({'path':path,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
            text=data.decode('utf-8')
            for line in text.splitlines():
                text=line.partition('#')[0].strip()
                if not text:continue
                if text.startswith('include '):
                    for pattern in text.split()[1:]:
                        if not pattern.startswith('/') or '..' in PurePosixPath(pattern).parts:
                            reasons.add('LOADER_CONFIG_INCLUDE_UNSUPPORTED');continue
                        parts=PurePosixPath(pattern).parts;matched=[]
                        for target in known:
                            work+=1
                            if work>2000000:reasons.add('LOADER_CONFIG_MATCH_BUDGET_EXCEEDED');return
                            candidate=PurePosixPath(target).parts
                            if len(parts)==len(candidate) and all(fnmatchcase(pathtoken,token) for pathtoken,token in zip(candidate,parts)):
                                matched.append(target)
                        if not matched and not any(ch in pattern for ch in '*?['):
                            reasons.add('LOADER_CONFIG_FILE_UNAVAILABLE')
                        for target in sorted(matched):visit(target,depth+1)
                elif (text.startswith('/') and len(text.split())==1 and text==posixpath.normpath(text)
                      and not text.startswith('//') and '$' not in text):
                    if text not in directories:directories.append(text)
                else:reasons.add('LOADER_CONFIG_DIRECTIVE_UNSUPPORTED')
        except (OSError,UnicodeError):reasons.add('LOADER_CONFIG_READ_FAILED')
        finally:active.discard(path)
    if '/etc/ld.so.conf' in known:visit('/etc/ld.so.conf')
    elif not path_inventory_complete:reasons.add('LOADER_CONFIG_FILE_UNAVAILABLE')
    return {'status':'PARTIAL' if reasons else 'COMPLETE' if files else 'NOT_APPLICABLE',
            'configured_cache_dirs':directories,'files':files,'reason_codes':sorted(reasons),'source':'IMAGE_DERIVED'}


def derived_environment(operator,profile):
    """Only already attested process context may inherit complete cache facts."""
    result=dict(operator);result['source']='OPERATOR_AND_IMAGE' if operator else 'IMAGE_DERIVED'
    result['cache_source']='OPERATOR_CONFIGURED' if operator.get('cache_complete') is True else 'NOT_VERIFIED'
    result['environment_complete']=operator.get('environment_complete') is True
    result.setdefault('model','UNKNOWN')
    cache=profile.get('cache',{})
    if not operator.get('cache_complete'):
        if cache.get('status')=='COMPLETE' and cache.get('selection_complete') is True:
            entries=defaultdict(list)
            for row in cache.get('entries',[]):
                if row['path'] not in entries[row['name']]:entries[row['name']].append(row['path'])
            result['cache']=dict(entries);result['cache_complete']=True
            result['cache_source']='IMAGE_DERIVED'
        else:result['cache_complete']=False
    # ld.so.conf describes cache construction, not compiled-in default paths.
    # No namespace, preload, credentials, AT_SECURE or HWCAP is inferred here.
    return result


def aliased_inventory(paths,aliases,*,max_extra=200000,max_work=2000000):
    """Bounded virtual aliases from already resolved image-directory metadata."""
    known=set(paths);original=len(known);reasons=set();work=0
    if len(aliases)>256:
        aliases=aliases[:256];reasons.add('LOADER_CONFIG_ALIAS_BUDGET_EXCEEDED')
    for _ in range(32):
        ordered=sorted(known);extra=set()
        for alias,target in aliases:
            prefix=target.rstrip('/')+'/'
            position=bisect_left(ordered,prefix)
            while position<len(ordered) and ordered[position].startswith(prefix):
                work+=1
                if work>max_work or len(known)+len(extra)-original>=max_extra:
                    return known|extra,sorted(reasons|{'LOADER_CONFIG_ALIAS_BUDGET_EXCEEDED'})
                translated=alias.rstrip('/')+'/'+ordered[position][len(prefix):]
                if translated not in known:extra.add(translated)
                position+=1
        if not extra:return known,sorted(reasons)
        known.update(extra)
    return known,sorted(reasons|{'LOADER_CONFIG_ALIAS_BUDGET_EXCEEDED'})


def read_image_bytes(image,path,limit):
    """Resolve image links inside that image, then open every component nofollow."""
    import os,stat
    resolved=image.resolve(path)
    if resolved is None:return None
    parts=resolved.relative_to(image.root).parts
    if not parts:raise ValueError('LOADER_FILE_NOT_REGULAR')
    directory=os.open(image.root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        for part in parts[:-1]:
            child=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=directory)
            os.close(directory);directory=child
        fd=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=directory)
    finally:os.close(directory)
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):raise ValueError('LOADER_FILE_NOT_REGULAR')
        if before.st_size>limit:raise ValueError('LOADER_FILE_BUDGET_EXCEEDED')
        data=stream.read(limit+1);after=os.fstat(stream.fileno())
        if len(data)>limit:raise ValueError('LOADER_FILE_BUDGET_EXCEEDED')
        if (before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns):
            raise ValueError('LOADER_FILE_CHANGED')
        return data


def collect_image(image,manifest,tools):
    from .analysis_budget import blocked
    if value:=blocked(tools,'loader_profile'):return value,dict(manifest.get('loader_environment',{}))
    import hashlib,time
    from .analysis_detail import publish,_record
    start=time.monotonic();paths=[r['path'] for r in manifest['filesystem'] if r['type'] in ('file','symlink')]
    directories={r['path'] for r in manifest['filesystem'] if r['type']=='directory'}
    aliases=[(r['path'],r['resolved']) for r in manifest['filesystem']
             if r['type']=='symlink' and r.get('resolved') in directories]
    paths,alias_reasons=aliased_inventory(paths,aliases)
    complete=manifest.get('filesystem_path_inventory_complete') is True
    limit=min(tools.config['analysis']['max_readelf_bytes'],64*1024**2)
    config=parse_config(lambda path:read_image_bytes(image,path,min(limit,4*1024**2)),paths,
                        path_inventory_complete=complete)
    if alias_reasons:config.update(status='PARTIAL',reason_codes=sorted(set(config['reason_codes']+alias_reasons)))
    orders={order for obj in manifest['elf_objects'] for order in ('little','big') if order in obj.get('endianness','')}
    order=next(iter(orders)) if len(orders)==1 else None
    try:
        data=read_image_bytes(image,'/etc/ld.so.cache',limit)
        if data is None:
            cache={'status':'NOT_APPLICABLE' if complete else 'PARTIAL','reason_codes':[] if complete else
                   ['LOADER_PATH_INVENTORY_INCOMPLETE'],'entries':[],'selection_complete':False}
        else:
            cache=parse_cache(data,byteorder=order,max_bytes=limit)
            cache.update(sha256=hashlib.sha256(data).hexdigest(),bytes=len(data))
            objects={obj['path']:obj for obj in manifest['elf_objects']}
            missing=0
            for row in cache['entries']:
                resolved=image.resolve(row['path'])
                path='/'+resolved.relative_to(image.root).as_posix() if resolved is not None else None
                provider=objects.get(path,{})
                row['provider_path']=path;row['provider_sha256']=provider.get('sha256')
                row['provider_inventory_complete']=provider.get('complete') is True
                missing+=not (row['provider_inventory_complete'] and row['provider_sha256'])
            cache['unverified_provider_records']=missing
            if missing:
                cache['selection_complete']=False
                cache['reason_codes']=sorted(set(cache['reason_codes'])|{'LOADER_CACHE_PROVIDER_EVIDENCE_INCOMPLETE'})
    except (OSError,ValueError):
        cache={'status':'PARTIAL','reason_codes':['LOADER_CACHE_READ_FAILED'],'entries':[],'selection_complete':False}
    reasons=sorted(set(config['reason_codes']+cache['reason_codes']))
    detail={'format':'IMAGE_LOADER_PROFILE','status':'PARTIAL' if reasons else 'COMPLETE',
            'source':'IMAGE_DERIVED','reason_codes':reasons,'config':config,'cache':cache}
    ref=publish(tools,'structure',detail)
    summary={'status':detail['status'],'reason_codes':detail['reason_codes'],'detail_file':ref,
             'source':'IMAGE_DERIVED','process_context_status':'NOT_VERIFIED',
             'config':{k:v for k,v in config.items() if k!='files'},
             'cache':{k:v for k,v in cache.items() if k!='entries'}}
    summary['cache']['entry_count']=len(cache['entries'])
    summary['config']['configured_cache_dirs_count']=len(config['configured_cache_dirs'])
    summary['config']['configured_cache_dirs']=config['configured_cache_dirs'][:128]
    summary['config']['directory_preview_omitted']=max(0,len(config['configured_cache_dirs'])-128)
    environment=derived_environment(manifest.get('loader_environment',{}),detail)
    if detail['status']!='COMPLETE' and manifest.get('loader_environment',{}).get('cache_complete') is not True:
        # A bounded-detail failure must not preserve successful cache credit.
        environment.update(cache={},cache_complete=False)
    _record(tools,'loader_profile',start,summary['status'])
    return summary,environment
