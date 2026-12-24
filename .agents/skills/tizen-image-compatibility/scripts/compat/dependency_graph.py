"""Candidate dependency graphs, explicitly not a second dynamic resolver."""
from collections import defaultdict,deque
import posixpath

ASSUMPTIONS={'basis':'Recorded DT_NEEDED matched by exact path or SONAME/basename in the available set.',
 'unknown_context':['root consumer','search order','loader cache','preload','namespace','AT_SECURE','dlopen'],
 'ambiguity':'All candidates retained; a unique candidate is not a verified binding.',
 'impact':'Potential reverse reachability, not observed loading or behavior.','runtime':'NOT_VERIFIED'}


def objects(m):return [o for o in m.get('elf_objects',()) if o.get('elf_runtime_role')!='DEBUG_ONLY']

def inventory_complete(m):return m.get('collection_complete') is True and all(o.get('complete') is True for o in objects(m))


def edges(consumers,providers=None):
    providers=consumers if providers is None else providers
    names=defaultdict(list);paths=defaultdict(list)
    for obj in objects(providers):
        path=obj['path'];paths[path].append(obj)
        if obj.get('package_path') and obj['package_path']!=path:paths[obj['package_path']].append(obj)
        for name in {obj.get('soname'),posixpath.basename(obj.get('package_path') or path)}-{None,''}:names[name].append(obj)
    for consumer in sorted(objects(consumers),key=lambda o:o['path']):
        if not consumer.get('complete'):
            yield {'consumer':consumer['path'],'provider':None,'needed':None,'status':'UNKNOWN','reason_code':'CONSUMER_INVENTORY_INCOMPLETE','candidate_count':0}
        for need in sorted(set(consumer.get('needed',()))):
            raw=paths.get(need,()) if need.startswith('/') else () if '/' in need else names.get(need,())
            candidates={o['path']:o for o in raw};paths_sorted=sorted(candidates)
            # Repeated path records are ambiguous even if they share the same path string.
            ambiguous=len(paths_sorted)>1 or any(len(paths.get(p,()))>1 for p in paths_sorted)
            reason='PROVIDER_CANDIDATES_AMBIGUOUS' if ambiguous else 'STATIC_AVAILABLE_CANDIDATE' if paths_sorted else 'NOT_IN_AVAILABLE_SET' if inventory_complete(providers) else 'PROVIDER_INVENTORY_INCOMPLETE'
            if '/' in need and not need.startswith('/'):reason='RELATIVE_NEEDED_CONTEXT_UNKNOWN'
            for path in paths_sorted or [None]:
                yield {'consumer':consumer['path'],'provider':path,'needed':need,'candidate_count':len(paths_sorted),
                    'status':'OBSERVATION' if reason=='STATIC_AVAILABLE_CANDIDATE' else 'UNKNOWN','reason_code':reason,
                    'match_basis':'EXACT_PATH' if need.startswith('/') else 'SONAME_OR_BASENAME',
                    'scope':'RPM_AVAILABLE_SET' if providers.get('repository') else 'IMAGE_AVAILABLE_SET',
                    'binding_status':'NOT_VERIFIED'}


def bounded(rows,limit):
    for index,row in enumerate(rows):
        if index>=limit:
            yield {'status':'UNKNOWN','reason_code':'DEPENDENCY_OBSERVATION_LIMIT','count_lower_bound':limit+1};return
        yield row


def changes(left,right,complete):
    key=lambda r:(r.get('consumer'),r.get('needed'),r.get('provider'))
    maps=[{key(r):r for r in side if r.get('consumer')} for side in (left,right)]
    for value in sorted(maps[0].keys()|maps[1].keys(),key=repr):
        a,b=(side.get(value) for side in maps)
        if a==b:continue
        yield {'consumer':value[0],'needed':value[1],'provider':value[2],
            'status':'OBSERVATION' if all(complete) else 'UNKNOWN','reason_code':'DEPENDENCY_EDGE_CHANGED',
            'change':'CHANGED' if a and b else 'REMOVED' if a and complete[1] else 'ADDED' if b and complete[0] else 'UNOBSERVED',
            'baseline_reason':a.get('reason_code') if a else None,'candidate_reason':b.get('reason_code') if b else None}


def impact(side,edge_rows,seeds):
    reverse=defaultdict(set)
    for row in edge_rows:
        if row.get('provider'):reverse[row['provider']].add(row['consumer'])
    for seed in sorted(seeds):
        queue=deque((p,1) for p in sorted(reverse.get(seed,())));seen={seed}
        while queue:
            path,depth=queue.popleft()
            if path in seen:continue
            seen.add(path)
            yield {'side':side,'component':path,'seed':seed,'depth':depth,'relation':'DIRECT' if depth==1 else 'TRANSITIVE',
                'status':'OBSERVATION','reason_code':'POTENTIAL_DEPENDENCY_IMPACT','runtime':'NOT_VERIFIED'}
            queue.extend((p,depth+1) for p in sorted(reverse.get(path,())) if p not in seen)


def write(output,a,b,result,config,artifacts):
    from .observation_reports import emit
    limit=config['analysis']['max_extract_files'];sides={k:list(bounded(edges(m),limit)) for k,m in (('baseline',a),('candidate',b))}
    delta=list(bounded(changes(*sides.values(),(inventory_complete(a),inventory_complete(b))),limit))
    def missing():
        for side,rows in sides.items():
            for row in rows:
                if row.get('provider') is None or row.get('status')=='UNKNOWN':yield dict(row,side=side)
        for row in result.get('findings',()):
            if row.get('dimension')=='linking' and row.get('status') in ('UNKNOWN','INCOMPATIBLE'):
                yield {'status':'UNKNOWN','reason_code':'EXISTING_LINKING_OBSERVATION','finding_id':row['id'],
                    'original_status':row['status'],'original_reason':row.get('reason_code'),'component':row.get('component')}
    def impacts():
        for name,rows in sides.items():
            seeds={r.get('provider') for r in delta if r.get('provider')}
            seeds.update(r.get('consumer') for r in rows if not r.get('provider') and r.get('consumer'))
            yield from impact(name,rows,seeds)
    reports=[emit(output,'dependency-edges.csv', (dict(row,side=side) for side,rows in sides.items() for row in rows),config,artifacts),
        emit(output,'dependency-edge-changes.csv',iter(delta),config,artifacts),
        emit(output,'dependency-missing.csv',bounded(missing(),limit),config,artifacts),
        emit(output,'dependency-impact.csv',bounded(impacts(),limit),config,artifacts)]
    return {'status':'OBSERVATIONS_ONLY','rows':sum(r['rows'] for r in reports),'files':{k:v for r in reports for k,v in r['files'].items()},
        'assumptions':ASSUMPTIONS,'side_inventory_complete':{'baseline':inventory_complete(a),'candidate':inventory_complete(b)}}
