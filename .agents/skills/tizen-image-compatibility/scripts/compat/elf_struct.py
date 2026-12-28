"""Bounded ELF geometry, independent of section names and external tools.

This module reads data only. It does not infer loader success or interface
completeness from a structurally readable file. Addresses and file offsets are
kept separate, including for NOBITS and sectionless dynamic objects.
"""
from collections import Counter
import os
import stat
import struct
import time


PROGRAM_TYPES={0:'NULL',1:'LOAD',2:'DYNAMIC',3:'INTERP',4:'NOTE',5:'SHLIB',6:'PHDR',7:'TLS',
               0x6474e550:'GNU_EH_FRAME',0x6474e551:'GNU_STACK',0x6474e552:'GNU_RELRO',0x6474e553:'GNU_PROPERTY'}
SECTION_TYPES={0:'NULL',1:'PROGBITS',2:'SYMTAB',3:'STRTAB',4:'RELA',5:'HASH',6:'DYNAMIC',7:'NOTE',
               8:'NOBITS',9:'REL',10:'SHLIB',11:'DYNSYM',14:'INIT_ARRAY',15:'FINI_ARRAY',16:'PREINIT_ARRAY',
               17:'GROUP',18:'SYMTAB_SHNDX',19:'RELR',0x6ffffff6:'GNU_HASH',0x6ffffffd:'GNU_VERDEF',
               0x6ffffffe:'GNU_VERNEED',0x6fffffff:'GNU_VERSYM'}
DYNAMIC_TAGS={0:'NULL',1:'NEEDED',2:'PLTRELSZ',3:'PLTGOT',4:'HASH',5:'STRTAB',6:'SYMTAB',7:'RELA',
              8:'RELASZ',9:'RELAENT',10:'STRSZ',11:'SYMENT',12:'INIT',13:'FINI',14:'SONAME',15:'RPATH',
              17:'REL',18:'RELSZ',19:'RELENT',20:'PLTREL',22:'TEXTREL',23:'JMPREL',24:'BIND_NOW',
              25:'INIT_ARRAY',26:'FINI_ARRAY',27:'INIT_ARRAYSZ',28:'FINI_ARRAYSZ',29:'RUNPATH',30:'FLAGS',
              32:'PREINIT_ARRAY',33:'PREINIT_ARRAYSZ',35:'RELRSZ',36:'RELR',37:'RELRENT',
              0x6ffffef5:'GNU_HASH',0x6ffffffb:'FLAGS_1'}


class ParseError(ValueError):pass
class BudgetExceeded(ParseError):pass


class Reader:
    def __init__(self,stream,size,limit,max_entries,timeout_seconds=60):
        self.stream,self.size,self.remaining,self.max_entries=stream,size,limit,max_entries
        self.observed={}
        self.deadline=time.monotonic()+timeout_seconds

    def check(self):
        if time.monotonic()>self.deadline:raise BudgetExceeded('STRUCTURE_TIME_BUDGET_EXCEEDED')

    def read(self,offset,length):
        self.check()
        if offset<0 or length<0 or offset>self.size or length>self.size-offset:
            raise ParseError('ELF_RANGE_PAST_EOF')
        if length>self.remaining:raise BudgetExceeded('STRUCTURE_BUDGET_EXCEEDED')
        self.remaining-=length;self.stream.seek(offset);data=self.stream.read(length)
        if len(data)!=length:raise ParseError('ELF_TRUNCATED_READ')
        return data

    def table(self,offset,count,width,expected):
        if count>self.max_entries:raise BudgetExceeded('STRUCTURE_BUDGET_EXCEEDED')
        if count and (not offset or width!=expected):raise ParseError('ELF_TABLE_GEOMETRY_INVALID')
        return self.read(offset,count*width)


def classify_exec_kind(header,segments,dynamic,*,dynsym=False):
    kinds={s['type'] for s in segments};tags=dynamic.get('tags',{})
    if header['type']=='EXEC':
        return 'STATIC_EXECUTABLE' if not (kinds&{'INTERP','DYNAMIC'} or dynsym) else 'NON_PIE_EXECUTABLE'
    if header['type']=='DYN':
        if any(v&0x8000000 for v in tags.get('FLAGS_1',[])):
            return 'PIE_EXECUTABLE'
        if 'INTERP' in kinds:return 'UNCERTAIN' if tags.get('SONAME') else 'PIE_EXECUTABLE'
        if tags.get('SONAME') or header['entry']==0 and ('DYNAMIC' in kinds or tags or dynsym):return 'SHARED_LIBRARY'
    return 'UNCERTAIN'


def decode_relr(entries,word_bytes,*,max_relocations=1000000):
    """Decode ABI bitmap entries with bounded expansion and no implicit base."""
    if word_bytes not in (4,8):raise ValueError('RELR_WORD_SIZE_INVALID')
    result=[];cursor=None;maximum=(1<<(8*word_bytes))-1;last=-1
    for entry in entries:
        if entry<0 or entry>maximum:raise ValueError('RELR_ENTRY_OUT_OF_RANGE')
        if not entry&1:
            if entry%word_bytes or entry<=last:raise ValueError('RELR_ADDRESS_INVALID')
            addresses=(entry,);cursor=entry+word_bytes
        else:
            if cursor is None:raise ValueError('RELR_BITMAP_WITHOUT_BASE')
            addresses=tuple(cursor+(i-1)*word_bytes for i in range(1,word_bytes*8) if entry&(1<<i))
            cursor+=(word_bytes*8-1)*word_bytes
        for address in addresses:
            if address>maximum or address<=last:raise ValueError('RELR_ADDRESS_INVALID')
            if len(result)>=max_relocations:raise ValueError('RELR_EXPANSION_LIMIT')
            result.append(address);last=address
        if cursor>maximum+1:raise ValueError('RELR_ADDRESS_OVERFLOW')
    return result


def section_category(name,kind,flags):
    special={'.tdata':'tls_data','.tbss':'tls_bss','.got':'got','.got.plt':'got_plt','.plt':'plt',
             '.init':'init','.fini':'fini','.ctors':'init_array','.dtors':'fini_array',
             '.init_array':'init_array','.fini_array':'fini_array','.preinit_array':'preinit_array',
             '.ARM.exidx':'arm_exidx','.ARM.extab':'arm_extab','.eh_frame':'eh_frame',
             '.eh_frame_hdr':'eh_frame_hdr','.gcc_except_table':'gcc_except_table','.hash':'hash',
             '.gnu.hash':'gnu_hash','.relr.dyn':'relr','.gnu.prelink_undo':'prelink'}
    if name in special:return special[name]
    for prefix,category in (('.ctors.','init_array'),('.dtors.','fini_array'),
                            ('.init_array.','init_array'),('.fini_array.','fini_array'),
                            ('.preinit_array.','preinit_array'),('.relr','relr'),('.text','text'),('.rodata','rodata'),('.data','data'),('.bss','bss'),
                            ('.debug_','debug'),('.zdebug_','debug'),('.note.','note'),
                            ('.rela','rela'),('.rel','rel'),('.gnu.lto_','gcc_lto')):
        if name.startswith(prefix):return category
    if kind=='NULL':return 'null'
    return 'OTHER_CUSTOM'


def union_bytes(ranges):
    end=total=0
    for start,stop in sorted(ranges):
        if stop>start:
            total+=max(0,stop-max(start,end));end=max(end,stop)
    return total


def shared_pages(loads,page_size):
    if not page_size:return None
    events=Counter()
    for p in loads:
        if p['memsz']:
            start=p['vaddr']//page_size;stop=(p['vaddr']+p['memsz']+page_size-1)//page_size
            events[start]+=1;events[stop]-=1
    count=total=last=0
    for point,delta in sorted(events.items()):
        if count>1:total+=point-last
        count+=delta;last=point
    return total


def load_geometry(programs,page_size=None):
    loads=[p for p in programs if p['type']=='LOAD'];reasons=set()
    for p in loads:
        align=p['align']
        if align and align&(align-1):reasons.add('LOAD_ALIGNMENT_NOT_POWER_OF_TWO')
        if align>1 and p['offset']%align!=p['vaddr']%align:reasons.add('LOAD_ALIGNMENT_INCONGRUENT')
        if p['filesz']>p['memsz']:reasons.add('LOAD_FILESIZE_EXCEEDS_MEMSIZE')
    ordered=sorted((p['vaddr'],p['vaddr']+p['memsz']) for p in loads if p['memsz'])
    if any(stop>next_start for (_,stop),(next_start,_) in zip(ordered,ordered[1:])):
        reasons.add('LOAD_VIRTUAL_RANGES_OVERLAP')
    return {'file_bytes':union_bytes((p['offset'],p['offset']+p['filesz']) for p in loads),
            'memory_bytes':union_bytes(ordered),'vaddr_ranges':[list(r) for r in ordered],
            'zero_fill_bytes':union_bytes((p['vaddr']+p['filesz'],p['vaddr']+p['memsz']) for p in loads),
            'padding_bytes':sum(max(0,b-a) for (_,a),(b,_) in zip(ordered,ordered[1:])),
            'shared_pages':shared_pages(loads,page_size),'page_size':page_size,
            'reason_codes':sorted(reasons),'measurement':'Static geometry; not RSS or PSS.'}


def virtual_offset(address,length,programs):
    matches={p['offset']+address-p['vaddr'] for p in programs if p['type']=='LOAD'
             and p['vaddr']<=address and address+length<=p['vaddr']+p['filesz']}
    return next(iter(matches)) if len(matches)==1 else None


def _parse(reader,page_size):
    ident=reader.read(0,16)
    if ident[:4]!=b'\x7fELF':raise ParseError('ELF_MAGIC_INVALID')
    if ident[4] not in (1,2) or ident[5] not in (1,2) or ident[6]!=1:
        raise ParseError('ELF_ENCODING_UNSUPPORTED')
    wide=ident[4]==2;endian='<' if ident[5]==1 else '>';word=8 if wide else 4
    fmt=endian+('HHIQQQIHHHHHH' if wide else 'HHIIIIIHHHHHH')
    raw=struct.unpack(fmt,reader.read(16,struct.calcsize(fmt)))
    kind,machine,version,entry,phoff,shoff,flags,ehsize,phentsize,phnum,shentsize,shnum,shstr=raw
    if version!=1 or ehsize!=(64 if wide else 52):raise ParseError('ELF_HEADER_GEOMETRY_INVALID')
    header={'class':'ELF64' if wide else 'ELF32','endianness':'little' if endian=='<' else 'big',
            'type':{0:'NONE',1:'REL',2:'EXEC',3:'DYN',4:'CORE'}.get(kind,'TYPE_'+str(kind)),
            'machine':machine,'entry':entry,'flags':flags,'osabi':ident[7],'abi_version':ident[8]}
    reader.observed['header']=header
    sfmt=endian+('IIQQQQIIQQ' if wide else 'IIIIIIIIII');swidth=struct.calcsize(sfmt)
    if shoff and (shnum==0 or phnum==65535 or shstr==65535):
        zero=struct.unpack(sfmt,reader.table(shoff,1,shentsize,swidth))
        if shnum==0:shnum=zero[5]
        if phnum==65535:phnum=zero[7]
        if shstr==65535:shstr=zero[6]
    elif phnum==65535 or shstr==65535:raise ParseError('ELF_EXTENDED_COUNTS_MISSING')
    pfmt=endian+('IIQQQQQQ' if wide else 'IIIIIIII');pwidth=struct.calcsize(pfmt)
    programs=[];reader.observed['program_headers']=programs
    for i,p in enumerate(struct.iter_unpack(pfmt,reader.table(phoff,phnum,phentsize,pwidth))):
        if wide:typ,pflags,offset,addr,paddr,filesz,memsz,align=p
        else:typ,offset,addr,paddr,filesz,memsz,pflags,align=p
        if offset>reader.size or filesz>reader.size-offset:raise ParseError('ELF_SEGMENT_PAST_EOF')
        programs.append(dict(index=i,type=PROGRAM_TYPES.get(typ,'TYPE_'+str(typ)),type_id=typ,
                             offset=offset,vaddr=addr,paddr=paddr,filesz=filesz,memsz=memsz,flags=pflags,align=align))
    if shnum*phnum>reader.max_entries:raise BudgetExceeded('STRUCTURE_BUDGET_EXCEEDED')
    sections=[];reader.observed['sections']=sections
    rawsections=list(struct.iter_unpack(sfmt,reader.table(shoff,shnum,shentsize,swidth)))
    if shstr and (shstr>=shnum or rawsections[shstr][1]!=3):raise ParseError('ELF_SECTION_NAMES_INVALID')
    names=reader.read(rawsections[shstr][4],rawsections[shstr][5]) if shstr else b''
    decoded_names={}
    for i,s in enumerate(rawsections):
        if not i%1024:reader.check()
        n,typ,sflags,addr,offset,size,link,info,align,entsize=s
        if names:
            if n not in decoded_names:
                end=names.find(b'\0',n,min(len(names),n+4096))
                if n>=len(names):raise ParseError('ELF_SECTION_NAME_UNTERMINATED')
                if end<0:raise BudgetExceeded('STRUCTURE_STRING_BUDGET_EXCEEDED')
                if end-n>reader.remaining:raise BudgetExceeded('STRUCTURE_BUDGET_EXCEEDED')
                reader.remaining-=end-n
                decoded_names[n]=names[n:end].decode('utf-8','replace')
            name=decoded_names[n]
        else:name=''
        if typ not in (0,8) and (offset>reader.size or size>reader.size-offset):raise ParseError('ELF_SECTION_PAST_EOF')
        skind=SECTION_TYPES.get(typ,'TYPE_'+str(typ))
        record=dict(index=i,name=name,type=skind,type_id=typ,flags=sflags,offset=offset,addr=addr,size=size,
                    align=align,entsize=entsize,link=link,info=info,compressed=bool(sflags&0x800) or name.startswith('.zdebug_'),
                    file_bytes=0 if typ in (0,8) else size,memory_bytes=size if sflags&2 else 0,
                    category=section_category(name,skind,sflags),segments=[])
        for p in programs:
            memory=p['vaddr']<=addr and addr+size<=p['vaddr']+p['memsz']
            backed=typ==8 or p['offset']<=offset and offset+size<=p['offset']+p['filesz']
            if i and size and backed and (not sflags&2 or memory):record['segments'].append(p['index'])
        sections.append(record)
    dynamic={'source':None,'status':'NOT_APPLICABLE','tags':{},'file_offsets':{}}
    dynamics=[p for p in programs if p['type']=='DYNAMIC']
    if not dynamics:
        dynamics=[{'offset':s['offset'],'filesz':s['size']} for s in sections if s['type']=='DYNAMIC']
    if len(dynamics)>1:raise ParseError('ELF_DYNAMIC_TABLE_AMBIGUOUS')
    if dynamics:
        p=dynamics[0];dfmt=endian+('qQ' if wide else 'iI');dwidth=word*2
        if p['filesz']%dwidth:raise ParseError('ELF_DYNAMIC_GEOMETRY_INVALID')
        if p['filesz']//dwidth>reader.max_entries:raise BudgetExceeded('STRUCTURE_BUDGET_EXCEEDED')
        tags=dynamic['tags'];terminated=False
        for tag,value in struct.iter_unpack(dfmt,reader.read(p['offset'],p['filesz'])):
            if tag==0:terminated=True;break
            tags.setdefault(DYNAMIC_TAGS.get(tag,'TAG_'+hex(tag)),[]).append(value)
        if not terminated:raise ParseError('ELF_DYNAMIC_UNTERMINATED')
        dynamic.update(source='PT_DYNAMIC' if any(p['type']=='DYNAMIC' for p in programs) else 'SHT_DYNAMIC',status='COMPLETE')
        for tag in ('SYMTAB','STRTAB','REL','RELA','RELR','JMPREL','HASH','GNU_HASH'):
            if tag in tags:dynamic['file_offsets'][tag]=virtual_offset(tags[tag][0],1,programs)
    geometry=load_geometry(programs,page_size)
    result=dict(status='PARTIAL' if geometry['reason_codes'] else 'COMPLETE',reason_codes=geometry['reason_codes'],
                header=header,sections=sections,program_headers=programs,dynamic=dynamic,load=geometry,
                program_headers_status='NOT_APPLICABLE' if kind==1 and not programs else 'OBSERVED',
                exec_kind=classify_exec_kind(header,programs,dynamic,dynsym=any(s['type']=='DYNSYM' for s in sections)))
    result['relr']=_relr(reader,sections,programs,dynamic,word,endian)
    result['gnu_properties']=_properties(reader,sections,programs,word,endian)
    return result


def _relr(reader,sections,programs,dynamic,word,endian):
    ranges={(s['offset'],s['size'],s['entsize']) for s in sections if s['type']=='RELR'}
    tags=dynamic['tags']
    if tags.get('RELR'):
        size=(tags.get('RELRSZ') or [None])[0];width=(tags.get('RELRENT') or [None])[0]
        if size is None or width!=word:raise ParseError('RELR_DYNAMIC_GEOMETRY_INVALID')
        offset=virtual_offset(tags['RELR'][0],size,programs)
        if offset is None:raise ParseError('RELR_ADDRESS_UNMAPPED')
        ranges.add((offset,size,width))
    encoded=[]
    for offset,size,width in sorted(ranges):
        if width!=word or size%word:raise ParseError('RELR_GEOMETRY_INVALID')
        if size//word>reader.max_entries:raise BudgetExceeded('STRUCTURE_BUDGET_EXCEEDED')
        entries=[v[0] for v in struct.iter_unpack(endian+('Q' if word==8 else 'I'),reader.read(offset,size))]
        encoded.append({'offset':offset,'encoded_entries':len(entries),
                        'offsets':decode_relr(entries,word,max_relocations=reader.max_entries)})
    return {'encoded_entries':sum(r['encoded_entries'] for r in encoded),
            'decoded_relocations':sum(len(r['offsets']) for r in encoded),'tables':encoded}


def _properties(reader,sections,programs,word,endian):
    ranges={(s['offset'],s['size']) for s in sections if s['type']=='NOTE'}
    ranges.update((p['offset'],p['filesz']) for p in programs if p['type'] in ('NOTE','GNU_PROPERTY'))
    properties={}
    for offset,size in sorted(ranges):
        data=reader.read(offset,size);pos=0
        while pos+12<=len(data):
            namesz,descsz,typ=struct.unpack_from(endian+'III',data,pos);pos+=12
            if not namesz and not descsz and not typ:break
            end=pos+((namesz+3)&~3)+((descsz+3)&~3)
            if end>len(data):raise ParseError('ELF_NOTE_TRUNCATED')
            name=data[pos:pos+namesz];desc=pos+((namesz+3)&~3);limit=desc+descsz;pos=end
            if name==b'GNU\0' and typ==3:
                if not hasattr(reader,'inventory_build_ids'):reader.inventory_build_ids=set()
                if descsz:reader.inventory_build_ids.add(data[desc:limit].hex())
            if name!=b'GNU\0' or typ!=5:continue
            while desc+8<=limit:
                prop,length=struct.unpack_from(endian+'II',data,desc);desc+=8
                if desc+length>limit:raise ParseError('ELF_PROPERTY_TRUNCATED')
                if prop==0xc0000000 and length==4:
                    flags=struct.unpack_from(endian+'I',data,desc)[0]
                    properties.update(aarch64_bti=bool(flags&1),aarch64_pac=bool(flags&2))
                desc+=(length+word-1)//word*word
    return properties


def read_structure(path,*,max_bytes=64*1024**2,max_entries=1000000,page_size=None,timeout_seconds=60,include_inventory=False):
    """Preserve parse failures as data; never grant symbol-collection credit."""
    reader=None
    try:
        fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
        with os.fdopen(fd,'rb') as stream:
            before=os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode):raise ParseError('ELF_NOT_REGULAR')
            reader=Reader(stream,before.st_size,max_bytes,max_entries,timeout_seconds)
            result=_parse(reader,page_size)
            if include_inventory:
                from .elf_inventory import supplement
                result['inventory']=supplement(reader,result)
            from .replacement_unwind import collect as collect_arm_unwind
            result['arm_unwind']=collect_arm_unwind(reader,result)
            after=os.fstat(stream.fileno())
            if (before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns):
                raise ParseError('ELF_CHANGED_DURING_READ')
            return result
    except (OSError,ValueError,struct.error) as exc:
        result={'status':'PARTIAL' if isinstance(exc,BudgetExceeded) else 'PARSE_ERROR',
                'reason_codes':[str(exc) if isinstance(exc,ParseError) else 'ELF_READ_OR_FORMAT_ERROR'],
                'error_class':type(exc).__name__,'observed':reader.observed if reader else {}}
        if include_inventory:
            from .elf_inventory import observation
            result['inventory']=observation(result)
        return result
