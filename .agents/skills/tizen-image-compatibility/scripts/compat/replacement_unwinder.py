"""Multiple exception providers are conditional conflicts, never observed bindings."""
from .replacement_closure import process,runtime_families,dynamic_exports,family

def unwinder(pair,totals):
    if not process(pair.new):return [{'component':pair.component,'status':'NOT_APPLICABLE','reason':'NOT_PROCESS_ROOT'}],[]
    if pair.context is None:return [{'component':pair.component,'status':'NOT_EXECUTED','reason':'CLOSURE_CONTEXT_UNAVAILABLE'}],[]
    members,scope=pair.context.closure(pair.new,0 if pair.side=='baseline' else 1)
    if members is None:return [{'component':pair.component,'status':'NOT_VERIFIED','reason':scope}],[]
    providers=[]
    for obj in members:
        names=sorted({s['name'].split('@')[0] for s in dynamic_exports(obj) if s['name'].split('@')[0].startswith('_Unwind_') or s['name'].split('@')[0] in ('__cxa_throw','__gxx_personality_v0')})
        if not names:continue
        primary=family(obj.get('soname') or obj['path']);own={primary} if primary else runtime_families(obj);families=set()
        if own&{'libgcc_s','libstdcxx'}:families.add('GNU_RUNTIME')
        if own&{'libunwind','libcxx'}:families.add('LLVM_RUNTIME')
        providers.append({'path':obj['path'],'families':sorted(families),'symbols':names})
    conflict=any(a['path']!=b['path'] and set(a['families']) and set(b['families']) and set(a['families']).isdisjoint(b['families']) for a in providers for b in providers)
    unknown=any(len(p['families'])!=1 for p in providers)
    row={'component':pair.component,'status':'PARTIAL' if unknown else 'COMPLETE','reason':'PROVIDER_FAMILY_UNVERIFIED' if unknown else '','scope':scope,'providers':providers,'conflict':conflict}
    return [row],[pair.emit('UNWINDER_PROVIDER_CONFLICT',None,{'providers':providers,'scope':scope},dimension='compiler_runtime',severity='HIGH')] if conflict else []
UNWINDER_PROBE=('unwinder','unwinder-providers.csv',('component','side','status','reason','scope','providers','conflict'),unwinder)
