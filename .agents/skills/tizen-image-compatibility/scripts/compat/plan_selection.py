"""Bounded device samples target consumers; identities never disprove export risks."""
from collections import Counter,defaultdict
import re,hashlib
from .core import digest,canonical

CATEGORIES={'CPU_REQUIREMENTS','UNKNOWN_REQUIREMENTS','NEW_RISKS','EXPORT_IDENTITY'}
EXPORT_RULES={'EXPORT_REMOVED','DEFAULT_VERSION_LOOKUP_LOST','VERSION_DEFINITION_REMOVED'}
RISK_TYPES={k:('LOADER_RELOCATE' if k in ('TEXTREL_ADDED','IRELATIVE_ADDED','TLS_MODEL_CHANGED') else 'LOADER_LIST')
    for k in ('RELRO_REMOVED','RELRO_REDUCED','TEXTREL_ADDED','RELR_ADDED_LOADER_CAPABILITY_UNKNOWN',
              'IRELATIVE_ADDED','DYNAMIC_FLAGS_RISK','TLS_MODEL_CHANGED','PT_LOAD_ALIGNMENT_DECREASED',
              'PT_LOAD_PAGE_SIZE_UNSUPPORTED','LOADER_RELOCATION_UNSUPPORTED')}
KINDS={'CONSUMER_INVENTORY','DT_NEEDED','VERSION_NODE','UNVERSIONED_IMPORT','VERSIONED_IMPORT','COPY_RELOCATION'}
UNKNOWN_REASONS={'ALSO_UNSATISFIED_IN_BASELINE','CONSUMER_INVENTORY_INCOMPLETE','PROVIDER_AMBIGUOUS',
    'REQUIREMENT_INVENTORY_INCOMPLETE','VERSION_NODE_UNAVAILABLE','VERSIONED_SYMBOL_UNAVAILABLE',
    'UNVERSIONED_SYMBOL_NOT_IN_CLOSURE','NEEDED_SONAME_UNAVAILABLE','CLOSURE_INCOMPLETE','OTHER_REQUIREMENT_UNKNOWN'}


def unknown_population(summary):
    """Full baseline-consumer requirement population, never bounded finding samples."""
    result={'status':'UNKNOWN','unknown':None,'baseline_preexisting':None,'other_unknown':None,
            'baseline_preexisting_percent':None}
    if not isinstance(summary,dict):return result
    kinds,reasons=summary.get('by_kind'),summary.get('by_reason')
    if not isinstance(kinds,dict) or not kinds or not isinstance(reasons,dict):return result
    if any(not isinstance(v,dict) or not any(k in v for k in ('unknown','failed','satisfied'))
           or any(type(v.get(k,0)) is not int or v.get(k,0)<0 for k in ('unknown','failed','satisfied'))
           for v in kinds.values()):return result
    if any(type(v) is not int or v<0 for v in reasons.values()):return result
    total=sum(v.get('unknown',0) for v in kinds.values())
    baseline=reasons.get('ALSO_UNSATISFIED_IN_BASELINE',0)
    if baseline>total:return result
    return result|{'status':'COMPLETE' if total else 'NOT_APPLICABLE','unknown':total,
        'baseline_preexisting':baseline,'other_unknown':total-baseline,
        'baseline_preexisting_percent':100*baseline/total if total else None}


def population_text(population):
    if population.get('status')=='COMPLETE':
        percent=population['baseline_preexisting_percent']
        return (f"Baseline-preexisting share of the full requirement population: "
                f"{population['baseline_preexisting']:,} of {population['unknown']:,} unknown requirements "
                f"({percent:.2f}%, approximately {percent:.0f}%) are ALSO_UNSATISFIED_IN_BASELINE; "
                f"{population['other_unknown']:,} have other reasons. "
                "This is baseline consumers in the candidate available set, not candidate self-consistency or a device sample.")
    return ('Baseline-preexisting share: no unknown requirements in the recorded full requirement population.'
            if population.get('status')=='NOT_APPLICABLE' else
            'Baseline-preexisting share: UNKNOWN; complete requirement population counters were not recorded.')


def ref(value):return digest(str(value).encode())


def requirement(row):
    kind=row.get('kind')
    if kind not in KINDS:
        match=re.match(r'^AVAILABLE_SET (\w+)\b',row.get('interface') or '')
        kind=match[1] if match and match[1] in KINDS else None
    if row.get('status')!='UNKNOWN' or kind is None:return None
    code=row.get('reason_code');code=code if code in UNKNOWN_REASONS else 'OTHER_REQUIREMENT_UNKNOWN'
    return row.get('consumer') or row.get('component'),code,kind


def observation_side(row):
    side=row.get('observation_side')
    if side:return side
    before=row.get('baseline')
    if isinstance(before,str) and before.startswith('{'):
        import json
        try:before=json.loads(before)
        except ValueError:before={}
    return before.get('observation_side','candidate') if isinstance(before,dict) else 'candidate'


def build(a,b,rows,*,created=None,report_run_id=None,candidate_features=None):
    from .plan_exchange import legacy_create_exchange,ORACLES,FEATURES,compact,validate_plan,LIMIT,is_hash
    value=legacy_create_exchange(a,b,[],created=created,report_run_id=report_run_id)
    value.update(plan_revision=2,selection={})
    objects={o.get('path'):o for o in b.get('elf_objects',[])}
    for obj in b.get('elf_objects',[]):
        for alias in obj.get('aliases',[]):
            if isinstance(alias,str):objects.setdefault(alias,obj)
    groups={};risks=defaultdict(dict);exports=defaultdict(dict);preferred=set();features=Counter()
    for feature,n in (candidate_features or {}).items():
        if str(feature).upper() in FEATURES and type(n) is int and n>0:features[str(feature).upper()]+=n
    isa_count=0;source_identity=hashlib.sha256()
    for row in rows:
        source_identity.update(canonical([row.get(k) or '' for k in ('id','status','reason_code')]).encode());source_identity.update(b'\n')
        component=row.get('component');rule=row.get('reason_code');req=requirement(row)
        if req:
            path,reason,kind=req;key=path,reason,kind
            if key not in groups:
                if len(groups)>=100000:raise ValueError('EXCHANGE_INVENTORY_BUDGET')
                groups[key]={'count':0}
            groups[key]['count']+=1
        elif component in objects:preferred.add(component)
        if rule in EXPORT_RULES:exports[rule][component]=exports[rule].get(component,0)+1
        if rule in RISK_TYPES:risks[rule][component]=risks[rule].get(component,0)+1
        if rule=='UNSUPPORTED_ISA_CANDIDATE' and observation_side(row)=='candidate':
            match=re.search(r'ISA feature (\w+)\b',row.get('interface') or '')
            if match and match[1].upper() in FEATURES:
                if not candidate_features:features[match[1].upper()]+=1
                isa_count+=1
    source=Counter();selected=[]
    def item(category,rule,kind,obj,records,expected=None,components=()):
        basis={'rule_code':rule,'test_type':kind,'target_sha256':obj.get('sha256') if obj and is_hash(obj.get('sha256')) else None,
            'target_size':obj.get('size') if obj else None,'side':'CANDIDATE','category':category,
            'component_refs':sorted({ref(c) for c in components}),
            'expected':{'oracles':[],'required_features':[],
                        'sample_count':len(records)}|(expected or {})}
        basis['plan_id']=digest(compact(basis))[:24];return basis
    if features:
        source['CPU_REQUIREMENTS']=1
        selected.append(item('CPU_REQUIREMENTS','CANDIDATE_ISA_OBSERVED','CPU_FEATURES',None,range(isa_count),
            {'required_features':sorted(features),'feature_row_counts':dict(sorted(features.items()))}))
    by_reason=defaultdict(list)
    for (path,reason,kind),group in groups.items():
        source['UNKNOWN_REQUIREMENTS']+=1
        if path in objects and is_hash(objects[path].get('sha256')):
            by_reason[reason].append(((path not in preferred,ref(path),kind),path,kind,group))
    for candidates in by_reason.values():candidates.sort(key=lambda r:r[0])
    chosen=[]
    preexisting='ALSO_UNSATISFIED_IN_BASELINE'
    priority={'UNVERSIONED_SYMBOL_NOT_IN_CLOSURE','CONSUMER_INVENTORY_INCOMPLETE',
              'REQUIREMENT_INVENTORY_INCOMPLETE'}
    tiers=[sorted(priority & by_reason.keys()),
           sorted(by_reason.keys()-priority-{preexisting}),[preexisting]]
    for reasons in tiers:
        tier_limit=min(20,len(chosen)+5) if reasons==[preexisting] else 20
        while len(chosen)<tier_limit and any(by_reason[r] for r in reasons):
            for reason in reasons:
                if len(chosen)>=tier_limit:break
                if by_reason[reason]:chosen.append((reason,*by_reason[reason].pop(0)[1:]))
    for reason,path,kind,group in chosen:
        test='LOADER_LIST' if kind in ('DT_NEEDED','VERSION_NODE') else 'LOADER_RELOCATE'
        selected.append(item('UNKNOWN_REQUIREMENTS','UNKNOWN_REQUIREMENT',test,objects[path],range(group['count']),
            {'unknown_reason':reason,'requirement_kind':kind,'sample_count':group['count']},[path]))
    for rule,components in sorted(risks.items()):
        source['NEW_RISKS']+=len(components)
        eligible=sorted((c for c in components if c in objects and is_hash(objects[c].get('sha256'))),key=ref)
        for c in eligible[:3]:selected.append(item('NEW_RISKS',rule,RISK_TYPES[rule],objects[c],range(components[c]),components=[c]))
    identity_groups=[]
    for rule,components in sorted(exports.items()):
        source['EXPORT_IDENTITY']+=1
        eligible=sorted((c for c in components if c in objects and is_hash(objects[c].get('sha256'))),key=ref)
        identity_groups.append((rule,components,eligible))
    source_run_id=digest(canonical({'images':value['image_binding'],'finding_tuples':source_identity.hexdigest()}).encode())
    if report_run_id is not None and report_run_id!=source_run_id:raise ValueError('EXCHANGE_SOURCE_IDENTITY_MISMATCH')
    value['report_run_id']=source_run_id
    selected=selected[:40];value['items']=selected
    def finish():
        by=Counter(i['category'] for i in selected);deferred={k:source[k]-by[k] for k in sorted(CATEGORIES)}
        value['selection']={'by_category':dict(by),'deferred_by_category':deferred,
            'unknown_requirements_sampled':sum(i['expected']['sample_count'] for i in selected if i['category']=='UNKNOWN_REQUIREMENTS'),
            'identity_objects_sampled':sum(i['expected']['identity_sampled_objects'] for i in selected if i['category']=='EXPORT_IDENTITY'),
            'identity_objects_deferred':sum(len(group[1]) for group in identity_groups)-sum(i['expected']['identity_sampled_objects'] for i in selected if i['category']=='EXPORT_IDENTITY')}
        value['deferred_items']=sum(deferred.values());value['plan_sha256']=digest(compact(selected))
    finish()
    while len(compact(value))>LIMIT and selected:selected.pop();finish()
    for rule,components,eligible in identity_groups:
        if len(selected)>=40:break
        for count in range(min(32,len(eligible)),0,-1):
            chosen=eligible[:count];targets={objects[c]['sha256']:objects[c].get('size') for c in chosen}
            selected.append(item('EXPORT_IDENTITY',rule,'FILE_IDENTITY',objects[chosen[0]],
                range(sum(components[c] for c in chosen)),
                {'static_verdict_scope':'EXTERNAL_BASELINE_CONSUMERS',
                 'identity_targets':[{'sha256':h,'size':n} for h,n in sorted(targets.items())],
                 'identity_sampled_objects':len(chosen),'identity_total_objects':len(components)},chosen))
            finish()
            if len(compact(value))<=LIMIT:break
            selected.pop();finish()
    return validate_plan(value)


def linked(item,row):
    category=item['category'];expected=item['expected']
    if category=='CPU_REQUIREMENTS':
        if row.get('reason_code')!='UNSUPPORTED_ISA_CANDIDATE' or observation_side(row)!='candidate':return False
        match=re.search(r'ISA feature (\w+)\b',row.get('interface') or '')
        return bool(match and match[1].upper() in expected['required_features'])
    if category=='UNKNOWN_REQUIREMENTS':
        value=requirement(row)
        return bool(value and ref(value[0]) in item['component_refs'] and value[1]==expected['unknown_reason'] and value[2]==expected['requirement_kind'])
    return row.get('reason_code')==item['rule_code'] and ref(row.get('component')) in item['component_refs']


def ingest(plan,results,rows,previous=None):
    from .plan_exchange import require,block_sha
    records={r['plan_id']:r for r in results['items']};old={r['finding_ref']:r for r in (previous or {}).get('findings',[])}
    if previous is not None:
        require(previous.get('schema')=='validation-summary/1' and previous.get('plan_sha256')==plan['plan_sha256']
                and previous.get('exchange_sha256')==block_sha(plan),'VERIFICATION_HISTORY_PLAN_MISMATCH')
    require(len(old)==len((previous or {}).get('findings',[])),'VERIFICATION_HISTORY_DUPLICATE')
    findings=[];seen=set();matched=Counter();requirements=Counter();isa={};source_identity=hashlib.sha256()
    for item in plan['items']:
        record=records[item['plan_id']]
        if item['category']=='UNKNOWN_REQUIREMENTS':
            requirements[{'NOT_REPRODUCED':'resolved','REPRODUCED':'failed'}.get(record['status'],'inconclusive')]+=item['expected']['sample_count']
        if item['category']=='CPU_REQUIREMENTS':
            facts=record.get('feature_results',{});counts=item['expected']['feature_row_counts']
            trusted=results.get('attestation')=='OWNER_AUTHORIZED_UNSIGNED' and results['evidence_source']!='SYNTHETIC'
            isa={'status':'SYNTHETIC_ONLY' if results['evidence_source']=='SYNTHETIC' else 'SUPPORTED_ON_THIS_DEVICE' if trusted and record['oracle_code']=='FEATURE_PRESENT' else 'NOT_VERIFIED',
                'observed_rows':sum(counts.values()),'unsupported_observed_rows':sum(n for k,n in counts.items() if facts.get(k)=='FEATURE_ABSENT'),
                'features':facts,'scope':'Observed candidate instructions only; no reachability or product compatibility proof.',
                'function_isa_mapping':[{'feature':k,'observed_rows':n,'oracle_code':facts.get(k,'UNKNOWN'),
                    'verification_status':{'FEATURE_PRESENT':'NOT_REPRODUCED','FEATURE_ABSENT':'REPRODUCED'}.get(facts.get(k),'INCONCLUSIVE')}
                    for k,n in sorted(counts.items())]}
    for row in rows:
        source_identity.update(canonical([row.get(k) or '' for k in ('id','status','reason_code')]).encode());source_identity.update(b'\n')
        for item in plan['items']:
            if not linked(item,row):continue
            matched[item['plan_id']]+=1;reference=ref(row['id'])
            require(reference not in seen,'EXCHANGE_FINDING_ASSOCIATION_AMBIGUOUS');seen.add(reference)
            record=records[item['plan_id']];state=record['status'];meaning='LOADER_CONTEXT_SAMPLE'
            if item['category']=='CPU_REQUIREMENTS':
                match=re.search(r'ISA feature (\w+)\b',row.get('interface') or '')
                feature=(match[1].upper() if match else None);fact=record.get('feature_results',{}).get(feature)
                state={'FEATURE_PRESENT':'NOT_REPRODUCED','FEATURE_ABSENT':'REPRODUCED'}.get(fact,'INCONCLUSIVE')
                meaning='OBSERVED_ISA_ON_THIS_DEVICE'
            elif item['category']=='EXPORT_IDENTITY':meaning='STATIC_PRECONDITION_CONFIRMED' if record['oracle_code']=='IDENTITY_MATCH' else 'STATIC_PRECONDITION_NOT_VERIFIED'
            elif item['category']=='NEW_RISKS':meaning='LOADER_OBSERVATION_ONLY_NOT_PROTECTION_OR_BEHAVIOR_PROOF'
            evidence='SYNTHETIC_ONLY' if results['evidence_source']=='SYNTHETIC' else 'UNATTESTED_DEVICE_OBSERVATION'
            if results.get('attestation')=='OWNER_AUTHORIZED_UNSIGNED' and results['evidence_source']!='SYNTHETIC':
                evidence={'REPRODUCED':'DEVICE_REPRODUCED','NOT_REPRODUCED':'DEVICE_NOT_REPRODUCED'}.get(state,evidence)
                if item['category']=='EXPORT_IDENTITY':evidence='DEVICE_IDENTITY_OBSERVED'
                elif item['category']=='NEW_RISKS':evidence='DEVICE_LOADER_OBSERVED'
            history=list(old.get(reference,{}).get('history',[]));require(len(history)<100,'VERIFICATION_HISTORY_BUDGET_EXCEEDED')
            if reference in old:history.append({k:v for k,v in old[reference].items() if k!='history'})
            findings.append({'finding_id':row['id'],'finding_ref':reference,'plan_id':item['plan_id'],
                'verification_status':state,'oracle_code':record['oracle_code'],'reason_code':record['reason_code'],
                'observation_meaning':meaning,'evidence_level':evidence,'history':history,
                'static_status':row.get('status'),'static_reason_code':row.get('reason_code'),'formal_compatibility':'UNKNOWN'})
    require(plan['report_run_id']==digest(canonical({'images':plan['image_binding'],'finding_tuples':source_identity.hexdigest()}).encode()),'EXCHANGE_SOURCE_IDENTITY_MISMATCH')
    for item in plan['items']:
        if item['category']!='CPU_REQUIREMENTS':require(matched[item['plan_id']]==item['expected']['sample_count'],'EXCHANGE_FINDING_NOT_FOUND')
    history=list((previous or {}).get('observations_history',[]))
    require(len(history)<100,'VERIFICATION_HISTORY_BUDGET_EXCEEDED')
    if previous:history.append({k:previous.get(k) for k in ('results_sha256','candidate_isa','unknown_requirements','attestation')})
    return {'schema':'validation-summary/1','observations_history':history,'plan_sha256':plan['plan_sha256'],'exchange_sha256':block_sha(plan),
        'results_sha256':block_sha(results),'evidence_source':results['evidence_source'],'attestation':results.get('attestation','NOT_ATTESTED'),
        'findings':findings,'totals':dict(Counter(r['verification_status'] for r in findings)),
        'unknown_requirements':{'sampled':plan['selection']['unknown_requirements_sampled'],
            **{k:requirements[k] for k in ('resolved','failed','inconclusive')}},'candidate_isa':isa,
        'limitations':['BASELINE_CONSUMER_PROBE_DEFERRED_POST_DEMO','DEVICE_OBSERVATIONS_DO_NOT_REGRADE_STATIC_RESULTS'],
        'original_findings_unchanged':True,'formal_compatibility':'UNKNOWN'}
