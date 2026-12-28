"""ARM unwind-table contents are observations, never unwinding success."""
import struct

def collect(reader,result):
    if result.get('header',{}).get('machine')!=40:return {'status':'NOT_APPLICABLE','reason':'NOT_ARM'}
    sections=[s for s in result.get('sections',[]) if s.get('name')=='.ARM.exidx' or s.get('type_id')==0x70000001]
    if not sections:return {'status':'NOT_APPLICABLE','reason':'EXIDX_ABSENT','entries':0,'cantunwind':0}
    try:
        n=cant=0;endian='<' if result['header']['endianness']=='little' else '>'
        for section in sections:
            if section['size']%8:raise ValueError('EXIDX_GEOMETRY_INVALID')
            data=reader.read(section['offset'],section['size'])
            for address,word in struct.iter_unpack(endian+'II',data):n+=1;cant+=word==1
        return {'status':'COMPLETE','entries':n,'cantunwind':cant,'ratio':cant/n if n else None,'source':'EXIDX_CONTENT'}
    except (ValueError,OSError,struct.error) as exc:
        return {'status':'NOT_VERIFIED','reason':'EXIDX_CONTENT_UNAVAILABLE','exception_class':type(exc).__name__}

def observed(detail):
    if not detail:return {'status':'NOT_VERIFIED','reason':'STRUCTURE_UNAVAILABLE'}
    if detail.get('arm_unwind'):return detail['arm_unwind']
    tables=[s for s in detail.get('sections',[]) if s.get('name')=='.ARM.exidx']
    counts=[s.get('size') for s in tables]
    entries=sum(counts)//8 if counts and all(type(n) is int and n%8==0 for n in counts) else 0 if not tables else None
    return {'status':'NOT_VERIFIED','reason':'LEGACY_EXIDX_CONTENT_NOT_RECORDED','entries':entries,'cantunwind':None,'ratio':None}

def unwind(pair,totals):
    left,right=map(observed,pair.details);row={'component':pair.component,'baseline':left,'candidate':right,'status':'NOT_VERIFIED','reason':'EXIDX_CONTENT_UNAVAILABLE'}
    if not (pair.complete and all(d.get('status')=='COMPLETE' for d in (left,right))):return [row],[]
    row.update(status='COMPLETE',reason='')
    x,y=left['entries'],right['entries']
    # Ten percentage points, computed without a rounded ratio comparison.
    raised=x>0 and y>0 and (right['cantunwind']*x-left['cantunwind']*y)*10>=x*y
    return [row],[pair.emit('EXIDX_CANTUNWIND_INCREASED',left,right,dimension='performance',severity='INFO')] if raised else []
UNWIND_PROBE=('arm_unwind','arm-unwind-coverage.csv',('component','status','reason','baseline','candidate'),unwind)
