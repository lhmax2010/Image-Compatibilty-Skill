"""Mangled standard-type tokens are boundary candidates, not a C++ ABI proof."""
from .replacement_closure import process,cxx_family,identities,dynamic_exports

def standard_type(name):
    return name.startswith('_Z') and ('NSt' in name or 'St' in name or any(token in name for token in ('Ss','Sb','Sa','Si','So','Sd')))

def boundary(pair,totals):
    if not process(pair.new):return [{'component':pair.component,'status':'NOT_APPLICABLE','reason':'NOT_PROCESS_ROOT'}],[]
    if pair.context is None:return [{'component':pair.component,'status':'NOT_EXECUTED','reason':'CLOSURE_CONTEXT_UNAVAILABLE'}],[]
    members,scope=pair.context.closure(pair.new,0 if pair.side=='baseline' else 1)
    if members is None:return [{'component':pair.component,'status':'NOT_VERIFIED','reason':scope}],[]
    assigned={obj['path']:cxx_family(obj) for obj in members};both=set(assigned.values())>={'libstdcxx','libcxx'}
    matches=[];count=0
    if both:
        exports={}
        for obj in members:
            if assigned[obj['path']] is None:continue
            for symbol in dynamic_exports(obj):
                if standard_type(symbol['name']):
                    for key in identities(symbol,True):exports.setdefault(key,[]).append(obj)
        for obj in members:
            if assigned[obj['path']] is None:continue
            for symbol in obj.get('imports',[]):
                if not standard_type(symbol.get('name','')):continue
                providers={p['path']:p for key in identities(symbol) for p in exports.get(key,[]) if p['path']!=obj['path'] and assigned[p['path']]!=assigned[obj['path']]}
                for path in sorted(providers):
                    count+=1
                    if len(matches)<20:matches.append({'consumer':obj['path'],'provider':path,'symbol':symbol['name'],'evidence':'MANGLED_STD_TOKEN_CANDIDATE'})
    row={'component':pair.component,'status':'COMPLETE','scope':scope,'mixed_families':both,'boundary_matches':count,'examples':matches}
    return [row],[pair.emit('CXX_RUNTIME_BOUNDARY_MISMATCH',None,{'matches':count,'examples':matches,'scope':scope},dimension='compiler_runtime',severity='HIGH')] if count else []
CXX_PROBE=('cxx_boundary','cxx-runtime-boundaries.csv',('component','side','status','reason','scope','mixed_families','boundary_matches','examples'),boundary)
