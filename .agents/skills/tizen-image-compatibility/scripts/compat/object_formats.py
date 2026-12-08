"""Read static containers and IR signatures without extracting member paths."""
from collections import Counter
import hashlib
import os
import stat
import time

from .elf_struct import Reader,_parse,ParseError,BudgetExceeded
from .analysis_detail import publish,_record


BITCODE=(b'BC\xc0\xde',b'\xde\xc0\x17\x0b')
SIGNATURES=(b'!<ar',b'!<th',*BITCODE)


class Slice:
    def __init__(self,stream,start):self.stream,self.start=stream,start
    def seek(self,position):self.stream.seek(self.start+position)
    def read(self,length):return self.stream.read(length)


def classify(stream,offset,size,budget):
    prefix=budget.read(offset,min(size,4))
    if prefix in BITCODE:
        return {'format':'LLVM_BITCODE','ordinary_elf':False,'content_validation':'NOT_VERIFIED'}
    if prefix!=b'\x7fELF':return {'format':'OTHER','ordinary_elf':False}
    view=Reader(Slice(stream,offset),size,budget.remaining,budget.max_entries)
    try:
        detail=_parse(view,None)
        ir=detail['header']['type']=='REL' and any(s['category']=='gcc_lto' for s in detail['sections'])
        return {'format':'GCC_LTO_IR' if ir else 'ELF','ordinary_elf':not ir,'machine':detail['header']['machine'],
                'elf_class':detail['header']['class'],'elf_type':detail['header']['type'],
                'status':detail['status'],'reason_codes':detail['reason_codes']}
    except (ValueError,ParseError) as error:
        return {'format':'ELF','ordinary_elf':True,'status':'PARTIAL',
                'reason_codes':['OBJECT_FORMAT_BUDGET_EXCEEDED' if isinstance(error,BudgetExceeded) else 'MEMBER_ELF_INCOMPLETE']}
    finally:budget.remaining=view.remaining


def inspect_ar(stream,size,budget,max_members,result):
    result['index_members']=0
    offset=8;longnames=b'';headers=0;name_cache={}
    while offset<size:
        if headers>=max_members:raise BudgetExceeded('ARCHIVE_MEMBER_LIMIT')
        headers+=1
        raw=budget.read(offset,60)
        if raw[58:60]!=b'`\n' or not raw[48:58].strip().isdigit():raise ParseError('AR_HEADER_INVALID')
        length=int(raw[48:58]);start=offset+60;end=start+length
        if end>size:raise ParseError('AR_MEMBER_PAST_EOF')
        try:name=raw[:16].decode('ascii').rstrip()
        except UnicodeError as exc:raise ParseError('AR_NAME_ENCODING_INVALID') from exc
        payload_start=start;payload_size=length
        if name=='//':
            longnames=budget.read(start,length)
        elif name in ('/','/SYM64/') or name.startswith('__.SYMDEF'):
            result['index_members']+=1
        else:
            if name.startswith('#1/'):
                digits=name[3:]
                if not digits.isdecimal() or int(digits)>length:raise ParseError('AR_LONG_NAME_INVALID')
                n=int(digits)
                if n>4096:raise BudgetExceeded('OBJECT_FORMAT_NAME_LIMIT')
                name=budget.read(start,n).rstrip(b'\0').decode('utf-8','replace')
                payload_start+=n;payload_size-=n
            elif name.startswith('/') and name[1:].isdigit():
                n=int(name[1:]);stop=longnames.find(b'/\n',n,min(len(longnames),n+4098))
                if n>=len(longnames) or n and longnames[n-1]!=10:raise ParseError('AR_LONG_NAME_INVALID')
                if stop<0:raise ParseError('AR_LONG_NAME_INVALID')
                if n not in name_cache:name_cache[n]=longnames[n:stop].decode('utf-8','replace')
                name=name_cache[n]
            else:name=name.removesuffix('/')
            record={'name':name,'offset':payload_start,'size':payload_size,
                    **classify(stream,payload_start,payload_size,budget)}
            result['members'].append(record)
            if record.get('status')=='PARTIAL':
                result['status']='PARTIAL';result['reason_codes'].extend(record['reason_codes'])
        if length%2:
            if budget.read(end,1)!=b'\n':raise ParseError('AR_PADDING_INVALID')
        offset=end+length%2
    return result


def inventory_object(path,*,max_members=100000,max_bytes=64*1024**2):
    result={'status':'PARTIAL','format':'UNKNOWN','members':[],'reason_codes':[]}
    try:
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,'rb') as stream:
            info=os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode):raise ParseError('OBJECT_NOT_REGULAR')
            reader=Reader(stream,info.st_size,max_bytes,max_members)
            magic=reader.read(0,min(info.st_size,8))
            if magic==b'!<thin>\n':
                result.update(status='NOT_EXECUTED',format='THIN_AR',reason_codes=['THIN_ARCHIVE_EXTERNAL_MEMBERS_UNSUPPORTED'])
            elif magic==b'!<arch>\n':
                # Preserve accepted member evidence if a later header fails.
                result={'status':'COMPLETE','format':'AR','members':[],'reason_codes':[]}
                result=inspect_ar(stream,info.st_size,reader,max_members,result)
            else:
                result.update(classify(stream,0,info.st_size,reader));result['status']=result.get('status','COMPLETE')
                if result['format'] in ('LLVM_BITCODE','OTHER'):result['status']='COMPLETE'
            after=os.fstat(stream.fileno())
            if (info.st_size,info.st_mtime_ns,info.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns):
                raise ParseError('OBJECT_CHANGED_DURING_READ')
    except (OSError,ValueError) as exc:
        result['status']='PARTIAL';result['reason_codes'].append(str(exc) if isinstance(exc,ParseError) else 'OBJECT_FORMAT_READ_ERROR')
    result['reason_codes']=sorted(set(result['reason_codes']))
    rows=result['members'] or ([result] if result['format'] not in ('AR','THIN_AR','UNKNOWN') else [])
    result['counts']={'members':len(result['members']),
                      'by_format':dict(Counter(r['format'] for r in rows))}
    return result


def collect_object_format(path,virtual,tools,*,source_sha256=None):
    start=time.monotonic()
    before=path.lstat()
    detail=inventory_object(path,max_bytes=tools.config['analysis']['max_readelf_bytes'])
    if source_sha256 is None and before.st_size<=tools.config['analysis']['max_readelf_bytes']:
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,'rb') as stream:
            observed=os.fstat(stream.fileno())
            if not stat.S_ISREG(observed.st_mode) or (observed.st_ino,observed.st_dev,observed.st_size,
                 observed.st_mtime_ns,observed.st_ctime_ns)!=(before.st_ino,before.st_dev,before.st_size,before.st_mtime_ns,before.st_ctime_ns):
                detail['status']='PARTIAL';detail['reason_codes'].append('OBJECT_CHANGED_DURING_READ')
            else:
                sha=hashlib.sha256()
                for block in iter(lambda:stream.read(1024*1024),b''):sha.update(block)
                after=os.fstat(stream.fileno())
                if (observed.st_size,observed.st_mtime_ns,observed.st_ctime_ns)==(after.st_size,after.st_mtime_ns,after.st_ctime_ns):
                    source_sha256=sha.hexdigest()
    if source_sha256 is None:
        detail['status']='PARTIAL';detail['reason_codes'].append('OBJECT_FORMAT_BYTES_UNHASHED')
    detail['source_sha256']=source_sha256
    ref=publish(tools,'structure',detail)
    result={key:detail[key] for key in ('format','status','reason_codes','counts')}
    result.update(path=virtual,sha256=source_sha256,detail_file=ref)
    _record(tools,'object_formats',start,detail['status'])
    return result
