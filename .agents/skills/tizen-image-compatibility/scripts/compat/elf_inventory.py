"""Additive ELF identity/attribute observations; never compatibility decisions."""
import struct


HEADER_FIELDS=('class','machine','endianness','type','osabi','abi_version','flags','entry','build_id')
ARM_TAGS={4:'Tag_CPU_raw_name',5:'Tag_CPU_name',6:'Tag_CPU_arch',7:'Tag_CPU_arch_profile',
    8:'Tag_ARM_ISA_use',9:'Tag_THUMB_ISA_use',10:'Tag_FP_arch',11:'Tag_WMMX_arch',
    12:'Tag_Advanced_SIMD_arch',13:'Tag_PCS_config',14:'Tag_ABI_PCS_R9_use',
    15:'Tag_ABI_PCS_RW_data',16:'Tag_ABI_PCS_RO_data',17:'Tag_ABI_PCS_GOT_use',
    18:'Tag_ABI_PCS_wchar_t',19:'Tag_ABI_FP_rounding',20:'Tag_ABI_FP_denormal',
    21:'Tag_ABI_FP_exceptions',22:'Tag_ABI_FP_user_exceptions',23:'Tag_ABI_FP_number_model',
    24:'Tag_ABI_align_needed',25:'Tag_ABI_align_preserved',26:'Tag_ABI_enum_size',
    27:'Tag_ABI_HardFP_use',28:'Tag_ABI_VFP_args',29:'Tag_ABI_WMMX_args',
    30:'Tag_ABI_optimization_goals',31:'Tag_ABI_FP_optimization_goals',
    34:'Tag_CPU_unaligned_access',36:'Tag_FP_HP_extension',38:'Tag_ABI_FP_16bit_format',
    42:'Tag_MPextension_use',44:'Tag_DIV_use',64:'Tag_nodefaults',67:'Tag_conformance',68:'Tag_Virtualization_use'}


def field(name,value=None,*,source='ELF_BYTES',reason=None):
    return {'field':name,'value':value,'status':'UNKNOWN' if value is None or reason else 'OBSERVED',
            'source':source,'reason_codes':[reason] if reason else ([] if value is not None else ['FIELD_NOT_OBSERVED'])}


def arm_attributes(data,endian,check=lambda:None,max_entries=1000000):
    """Bounded AEABI file-scope attributes; unknown vendors/scopes stay explicit."""
    values={};reasons=[];count=0
    def fail(code):raise ValueError(code)
    def uleb(pos,end):
        number=shift=0
        while pos<end and shift<64:
            byte=data[pos];pos+=1;number|=(byte&127)<<shift
            if byte<128:return number,pos
            shift+=7
        fail('ARM_ATTRIBUTE_ULEB_INVALID')
    def string(pos,end):
        stop=data.find(b'\0',pos,end)
        if stop<0:fail('ARM_ATTRIBUTE_STRING_UNTERMINATED')
        try:return data[pos:stop].decode('utf8','strict'),stop+1
        except UnicodeError:fail('ARM_ATTRIBUTE_TEXT_INVALID')
    if not data or data[0]!=65:fail('ARM_ATTRIBUTE_FORMAT_UNSUPPORTED')
    pos=1
    while pos<len(data):
        check()
        if pos+4>len(data):fail('ARM_ATTRIBUTE_VENDOR_TRUNCATED')
        size=struct.unpack_from(endian+'I',data,pos)[0];end=pos+size
        if size<5 or end>len(data):fail('ARM_ATTRIBUTE_VENDOR_TRUNCATED')
        vendor,cur=string(pos+4,end);pos=end
        if vendor!='aeabi':reasons.append('ARM_ATTRIBUTE_VENDOR_UNSUPPORTED');continue
        while cur<end:
            begin=cur;tag,cur=uleb(cur,end)
            if cur+4>end:fail('ARM_ATTRIBUTE_SCOPE_TRUNCATED')
            length=struct.unpack_from(endian+'I',data,cur)[0];cur+=4;limit=begin+length
            if limit<cur or limit>end:fail('ARM_ATTRIBUTE_SCOPE_TRUNCATED')
            if tag!=1:reasons.append('ARM_ATTRIBUTE_SCOPE_UNSUPPORTED');cur=limit;continue
            while cur<limit:
                check();count+=1
                if count>max_entries:fail('ARM_ATTRIBUTE_ENTRY_LIMIT')
                key,cur=uleb(cur,limit)
                if key not in ARM_TAGS:
                    reasons.append('ARM_ATTRIBUTE_TAG_UNSUPPORTED');cur=limit;break
                name=ARM_TAGS[key]
                value,cur=string(cur,limit) if key in (4,5,67) else uleb(cur,limit)
                if name in values and values[name]!=value:
                    reasons.append('ARM_ATTRIBUTE_VALUE_CONFLICT');values[name]=None
                elif name not in values:values[name]=value
    return values,sorted(set(reasons))


def observation(detail,*,build_ids=(),interpreter=None,interpreter_reason=None,attributes=None,
                attribute_reasons=(),source='ELF_BYTES',build_id=None,attribute_source=None):
    header=detail.get('header') or detail.get('observed',{}).get('header',{})
    values=dict(header);ids=sorted(set(build_ids))
    if build_id is not None:ids=[build_id]
    values['build_id']=ids[0] if len(ids)==1 else None
    rows=[field(name,values.get(name),source=source,
        reason='BUILD_ID_CONFLICT' if name=='build_id' and len(ids)>1 else None) for name in HEADER_FIELDS]
    arch=[];machine=header.get('machine');attrs=attributes or {}
    if machine==40:
        eabi=(header.get('flags',0)>>24)&255
        arch.append(field('ARM_EABI_VERSION',eabi,source=source,reason='ARM_EABI_UNSPECIFIED' if not eabi else None))
        for name in sorted(set(attrs)|{'Tag_CPU_arch','Tag_FP_arch','Tag_ABI_VFP_args'}):
            arch.append(field(name,attrs.get(name),source=attribute_source or source,
                reason='ARM_ATTRIBUTES_INCOMPLETE' if attribute_reasons else None))
    elif machine==183:
        for name in ('aarch64_bti','aarch64_pac'):
            arch.append(field(name,detail.get('gnu_properties',{}).get(name),source=source))
    else:arch.append(field('architecture_attributes',source=source,reason='ARCHITECTURE_ATTRIBUTES_UNSUPPORTED'))
    failure=detail.get('status') not in ('COMPLETE','PARTIAL')
    role=detail.get('exec_kind','UNCERTAIN') if detail.get('status')=='COMPLETE' and not interpreter_reason else 'UNCERTAIN'
    return {'schema':'elf-observations/1','status':'OBSERVED' if header and detail.get('status')=='COMPLETE' else detail.get('status','NOT_EXECUTED'),
            'reason_codes':detail.get('reason_codes',[]), 'error_class':detail.get('error_class'),
            'header_fields':rows,'execution':{'kind':role,'interpreter':field('PT_INTERP',interpreter,source=source,
                reason=interpreter_reason or ('PT_INTERP_NOT_PRESENT' if interpreter is None else None))},
            'architecture_fields':arch,'architecture_reason_codes':list(attribute_reasons),
            'compatibility_assessment':'NOT_PERFORMED'}


def supplement(reader,detail):
    from .elf_struct import ParseError
    interpreter=None;interp_reason=None;attrs={};reasons=[]
    endian='<' if detail['header']['endianness']=='little' else '>'
    programs=[p for p in detail['program_headers'] if p['type']=='INTERP']
    if len(programs)>1:interp_reason='PT_INTERP_AMBIGUOUS'
    elif programs:
        try:
            p=programs[0]
            if not 1<p['filesz']<=4096:raise ParseError('PT_INTERP_STRING_INVALID')
            raw=reader.read(p['offset'],p['filesz'])
            if not raw.endswith(b'\0') or b'\0' in raw[:-1]:raise ParseError('PT_INTERP_STRING_INVALID')
            interpreter=raw[:-1].decode('utf8','strict')
        except (ValueError,OSError) as exc:interp_reason=str(exc) if isinstance(exc,ParseError) else 'PT_INTERP_STRING_INVALID'
    if detail['header']['machine']==40:
        for s in detail['sections']:
            if s['name']!='.ARM.attributes' and s['type_id']!=0x70000003:continue
            try:
                parsed,errors=arm_attributes(reader.read(s['offset'],s['size']),endian,reader.check,reader.max_entries)
                for key,value in parsed.items():
                    if key in attrs and attrs[key]!=value:reasons.append('ARM_ATTRIBUTE_VALUE_CONFLICT');attrs[key]=None
                    else:attrs[key]=value
                reasons.extend(errors)
            except (ValueError,OSError) as exc:reasons.append(str(exc) if isinstance(exc,(ParseError,ValueError)) else 'ARM_ATTRIBUTE_READ_FAILED')
    return observation(detail,build_ids=getattr(reader,'inventory_build_ids',()),interpreter=interpreter,
        interpreter_reason=interp_reason,attributes=attrs,attribute_reasons=sorted(set(reasons)))


def for_object(root,obj):
    """Read new sidecars; legacy evidence stays immutable and explicitly scoped."""
    from .analysis_detail import read_detail
    summary=obj.get('structure',{})
    if ref:=summary.get('inventory_file'):return read_detail(root,ref)
    detail=read_detail(root,summary['detail_file']) if summary.get('detail_file') else {
        'status':summary.get('status','NOT_EXECUTED'),'reason_codes':summary.get('reason_codes',['STRUCTURE_NOT_OBSERVED'])}
    return observation(detail,build_id=obj.get('build_id'),interpreter=obj.get('interpreter'),
        interpreter_reason='PT_INTERP_NOT_DECODED' if not obj.get('interpreter') and any(p.get('type')=='INTERP' for p in detail.get('program_headers',[])) else None,
        attributes=obj.get('arm_attributes'),source='LEGACY_STRUCTURAL_MANIFEST',attribute_source='MANIFEST_READELF')


def differences(left,right):
    a={row['field']:row for row in left['architecture_fields']};b={row['field']:row for row in right['architecture_fields']}
    for key in sorted(a.keys()|b.keys()):
        x=a.get(key) or field(key);y=b.get(key) or field(key)
        if (x['value'],x['status'])!=(y['value'],y['status']):
            yield {'field':key,'baseline':x,'candidate':y,
                   'observation':'CHANGED' if x['status']==y['status']=='OBSERVED' else 'NOT_VERIFIED',
                   'finding_created':False}
