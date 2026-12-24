"""Static edge marker quadrants; never Runtime or dual-image certification."""
from collections import Counter,defaultdict
from .dependency_graph import edges,bounded,objects
from .resources import paired_objects

CELLS=('GCC_TO_GCC','GCC_TO_LLVM','LLVM_TO_GCC','LLVM_TO_LLVM','UNKNOWN')
CONTEXTS=(('baseline','baseline'),('baseline','candidate'),('candidate','baseline'),('candidate','candidate'))


def compiler(obj):
    observations=(obj or {}).get('build_evidence',{}).get('observed',())
    rows=[r for r in observations if r.get('role')=='compiler' and r.get('status')=='OBSERVED']
    families={r.get('family') for r in rows}
    family=next(iter(families)) if len(families)==1 else None
    known={'GCC':'GCC','CLANG':'LLVM'}.get(family,'UNKNOWN')
    return {'toolchain':known,'evidence_level':'STATIC_COMPILER_MARKER' if known!='UNKNOWN' else 'UNKNOWN',
        'reason_code':'OBSERVED_COMPILER_MARKER' if known!='UNKNOWN' else 'CONFLICTING_OR_UNAVAILABLE_COMPILER_MARKER',
        'observations':[ {k:r.get(k) for k in ('family','version','source','status')} for r in rows[:32]],
        'policy':'A static marker is not authenticated complete compilation provenance.'}


def finding_index(a,b,result):
    associations=defaultdict(set)
    for component,left,right in paired_objects(a,b,result.get('repository')):
        for obj in (left,right):
            if obj:associations[component].add(obj['path'])
    index=defaultdict(set);unassigned=0
    all_paths={o['path'] for m in (a,b) for o in objects(m)}
    for f in result.get('findings',()):
        paths=set(associations.get(f.get('component'),()))
        paths.update(p for p in (f.get('component'),f.get('consumer_path'),f.get('provider_path')) if isinstance(p,str) and p in all_paths)
        if not paths:unassigned+=1
        for path in paths:index[path].add(f['id'])
    return index,unassigned


def edge_rows(a,b,result,accounting=None):
    sides={'baseline':a,'candidate':b};maps={side:{o['path']:o for o in objects(m)} for side,m in sides.items()}
    index,unassigned=finding_index(a,b,result)
    for source,target in CONTEXTS:
        for edge in edges(sides[source],sides[target]):
            consumer=maps[source].get(edge.get('consumer'));provider=maps[target].get(edge.get('provider'))
            left,right=compiler(consumer),compiler(provider)
            l,r=left['toolchain'],right['toolchain'];known=l!='UNKNOWN' and r!='UNKNOWN'
            ids=index.get(edge.get('consumer'),set())|index.get(edge.get('provider'),set())
            key=(source.upper()+'_TO_'+target.upper(),l+'_TO_'+r if known else 'UNKNOWN')
            if accounting:accounting(key,ids)
            abi={side:{key:(obj or {}).get(key) for key in ('class','machine','endianness','flags','eabi')} for side,obj in (('consumer',consumer),('provider',provider))}
            yield dict(edge,context=source.upper()+'_TO_'+target.upper(),cell=l+'_TO_'+r if known else 'UNKNOWN',
                consumer_build=left,provider_build=right,
                evidence_level='STATIC_MARKERS_BOTH' if known else 'STATIC_MARKER_ONE' if l!='UNKNOWN' or r!='UNKNOWN' else 'UNKNOWN',
                abi_observations=abi,abi_assessment='NOT_REEVALUATED',runtime='NOT_VERIFIED',
                example_finding_ids=sorted(ids)[:20],related_finding_count=len(ids),
                finding_scope='Existing comparison references associated by exact recorded object component/path; not a verdict for this edge.',
                unassigned_comparison_findings=unassigned)


def write(output,a,b,result,config,artifacts):
    from .observation_reports import emit
    counts=Counter();grades=defaultdict(Counter);ids=defaultdict(set);binding=Counter();truncated=False;pending={}
    def account(key,values):
        pending.clear();pending[key]=values
    def measured():
        nonlocal truncated
        for row in bounded(edge_rows(a,b,result,account),config['analysis']['max_extract_files']):
            if row.get('reason_code')=='DEPENDENCY_OBSERVATION_LIMIT':truncated=True;yield row;continue
            key=row['context'],row['cell'];ids[key].update(pending[key]);counts[key]+=1;grades[key][row['evidence_level']]+=1
            binding[key]+=row.get('binding_status')!='VERIFIED'
            yield row
    detail=emit(output,'static-toolchain-edges.csv',measured(),config,artifacts)
    def cells():
        for source,target in CONTEXTS:
            context=source.upper()+'_TO_'+target.upper()
            for cell in CELLS:
                key=context,cell
                yield {'context':context,'cell':cell,'edges':counts[key],'related_findings':len(ids[key]),
                    'evidence_levels':dict(grades[key]),'unverified_binding_edges':binding[key],
                    'status':'UNKNOWN' if truncated or cell=='UNKNOWN' else 'OBSERVATION',
                    'reason_code':'STATIC_TOOLCHAIN_MATRIX','runtime':'NOT_VERIFIED','abi_assessment':'NOT_REEVALUATED',
                    'coverage':'PARTIAL' if truncated else 'RECORDED_AVAILABLE_SET_ONLY',
                    'policy':'Candidate-edge counts, not resolved Loader edges or Runtime quadrant completion.'}
    matrix=emit(output,'static-toolchain-matrix.csv',cells(),config,artifacts)
    return {'status':'OBSERVATIONS_ONLY','rows':detail['rows']+matrix['rows'],'files':detail['files']|matrix['files'],
        'runtime':'NOT_VERIFIED','binding':'NOT_VERIFIED','truncated':truncated,
        'scope':'Four image-side contexts and four observed compiler-marker cells plus UNKNOWN; declared image labels are never substituted.'}
