"""Imported API modes are hints; absence does not establish preprocessor macros."""
import os
from .replacement_closure import process,dynamic_exports
TIME={'clock_gettime','clock_settime','clock_getres','time','gettimeofday','nanosleep','clock_nanosleep','timer_gettime','timer_settime','utimensat','futimens','pselect','ppoll','sem_timedwait','pthread_cond_timedwait','mq_timedreceive','mq_timedsend'}
LFS={'open','openat','fopen','freopen','stat','fstat','lstat','fstatat','lseek',os.truncate.__name__,'ftruncate','mmap','readdir','scandir','fgetpos','fsetpos','ftello','fseeko','statfs','fstatfs','sendfile','pread','pwrite','creat','__xstat','__fxstat','__lxstat','__fxstatat'}
def infer(obj):
    if obj.get('class')!='ELF32':return None
    if not obj.get('complete') or obj.get('export_inventory_complete') is not True:return {'status':'NOT_VERIFIED'}
    names={s.get('name','').split('@')[0] for s in obj.get('imports',[])}
    def mode(old,new):
        flags={label for label,values in (('LEGACY_API',old),('WIDE_API',new)) if names&values}
        return next(iter(flags)) if len(flags)==1 else 'MIXED_API' if flags else 'UNKNOWN'
    return {'status':'OBSERVED','time':mode(TIME,{'__'+s+'64' for s in TIME}|{name for name in names if name.startswith('__') and name.endswith('_time64')}),
            'large_file':mode(LFS,{s+'64' for s in LFS}),'source':'IMPORTED_API_HINT_NOT_MACRO_PROOF'}

def modes(pair,totals):
    if not process(pair.new):return [{'component':pair.component,'status':'NOT_APPLICABLE','reason':'NOT_PROCESS_ROOT'}],[]
    if pair.new.get('class')!='ELF32':return [{'component':pair.component,'status':'NOT_APPLICABLE','reason':'NOT_32_BIT'}],[]
    if pair.context is None:return [{'component':pair.component,'status':'NOT_EXECUTED','reason':'CLOSURE_CONTEXT_UNAVAILABLE'}],[]
    members,scope=pair.context.closure(pair.new,0 if pair.side=='baseline' else 1)
    if members is None:return [{'component':pair.component,'status':'NOT_VERIFIED','reason':scope}],[]
    index={o.get('soname'):o for o in members if o.get('soname')};observed={o['path']:infer(o) for o in members};examples=[];count=0
    for consumer in members:
        old=observed[consumer['path']];imports={s.get('name','').split('@')[0] for s in consumer.get('imports',[])}
        if not old or old['status']!='OBSERVED':continue
        for name in sorted(set(consumer.get('needed',[]))):
            provider=index.get(name);new=observed.get((provider or {}).get('path'))
            if not new or new['status']!='OBSERVED' or not imports&{s['name'].split('@')[0] for s in dynamic_exports(provider)}:continue
            differences=[key for key in ('time','large_file') if {old[key],new[key]}=={'LEGACY_API','WIDE_API'}]
            if differences:
                count+=1
                if len(examples)<20:examples.append({'consumer':consumer['path'],'provider':provider['path'],'consumer_mode':old,'provider_mode':new,'different_hints':differences})
    row={'component':pair.component,'status':'PARTIAL' if any(not v or v.get('status')!='OBSERVED' or 'UNKNOWN' in v.values() or 'MIXED_API' in v.values() for v in observed.values()) else 'COMPLETE',
         'reason':'API_MODE_INFERENCE_INCOMPLETE','scope':scope,'object_modes':observed,'mismatched_edges':count,'examples':examples}
    return [row],[pair.emit('TIME64_LFS_MODE_MISMATCH',None,{'edges':count,'examples':examples,'scope':scope},dimension='abi')] if count else []
MODE_PROBE=('time64_lfs','time64-lfs-modes.csv',('component','side','status','reason','scope','object_modes','mismatched_edges','examples'),modes)
