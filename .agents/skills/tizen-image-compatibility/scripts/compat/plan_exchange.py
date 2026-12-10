"""Strict bounded hash-only exchange; observations never regrade static findings."""
from collections import Counter
from datetime import datetime,timezone
import heapq,json,re
from pathlib import Path
from .core import canonical,digest,write_json

LIMIT=16*1024
HASH=re.compile(r'[a-f0-9]{64}\Z')
PLAN_ID=re.compile(r'[a-f0-9]{24}\Z')
STATUSES={'REPRODUCED','NOT_REPRODUCED','NOT_EXECUTED','INCONCLUSIVE'}
FEATURES={'IDIV','NEON','VFPV3','VFPV4','CRYPTO','CRC','FP16'}
TYPES={'CPU_FEATURES','FILE_IDENTITY','LOADER_RESOLVE','LOADER_LIST','LOADER_RELOCATE'}
RULES={'FILE_IDENTITY_REQUIRED':'FILE_IDENTITY','UNSUPPORTED_ISA_CANDIDATE':'CPU_FEATURES',
 'EXPORT_REMOVED':'LOADER_RELOCATE','DEFAULT_VERSION_LOOKUP_LOST':'LOADER_LIST','VERSION_DEFINITION_REMOVED':'LOADER_LIST',
 'LOADER_RELOCATION_UNSUPPORTED':'LOADER_RELOCATE','LOADER_RELOCATION_CAPABILITY_UNKNOWN':'LOADER_LIST',
 'RELR_ADDED_LOADER_CAPABILITY_UNKNOWN':'LOADER_LIST','TEXTREL_ADDED':'LOADER_RELOCATE','IRELATIVE_ADDED':'LOADER_RELOCATE',
 'COPY_RELOC_SIZE_CHANGED':'LOADER_RELOCATE','COPY_RELOCATION_SIZE_CHANGED':'LOADER_RELOCATE',
 'PT_LOAD_PAGE_SIZE_UNSUPPORTED':'LOADER_LIST'}
ORACLES={'CPU_FEATURES':{'FEATURE_PRESENT','FEATURE_ABSENT','UNCLASSIFIED','TIMEOUT'},
 'FILE_IDENTITY':{'IDENTITY_MATCH','IDENTITY_MISMATCH','UNCLASSIFIED','TIMEOUT'},
 'LOADER_RESOLVE':{'RESOLVED_ALL','UNDEFINED_SYMBOL','VERSION_NOT_FOUND','LIB_NOT_FOUND','LOADER_REJECTED','TIMEOUT','UNCLASSIFIED'}}
ORACLES['LOADER_LIST']={'RESOLVED_ALL','VERSION_NOT_FOUND','LIB_NOT_FOUND','TIMEOUT','UNCLASSIFIED'}
ORACLES['LOADER_RELOCATE']=set(ORACLES['LOADER_RESOLVE'])
REASONS={'ADMISSION_TRANSPORT','ADMISSION_INVENTORY_PROTOCOL','OPERATION_TRANSPORT_ALTERED','SCRATCH_BASE_UNAVAILABLE','LAUNCH_POLICY_UNVERIFIED','CAPABILITY_NOT_ZERO','BASELINE_CONSUMER_PROBE_REQUIRED','MACHINE_ID_UNAVAILABLE','TARGET_INVENTORY_INCOMPLETE','LOADER_EVIDENCE_INCOMPLETE','ADMISSION_ONLY','AUTHORIZED_OBSERVATION','AUTHORIZATION_MISSING','AUTHORIZATION_INVALID','AUTHORIZATION_EXPIRED',
 'AUTHORIZATION_PLAN_MISMATCH','IMAGE_MISMATCH','TARGET_NOT_ON_DEVICE','TARGET_CHANGED','TARGET_CODE_NONEXECUTION_UNPROVEN',
 'REQUIRED_FEATURES_UNAVAILABLE','CPU_EVIDENCE_INCOMPLETE','TRANSPORT_TIMEOUT','TRANSPORT_ERROR','TOTAL_TIME_BUDGET',
 'TEST_TYPE_NOT_AUTHORIZED','IDENTITY_UNAVAILABLE','BASELINE_OBSERVATION_ONLY','OBSERVATION_ONLY'}


def require(ok,code='EXCHANGE_REJECTED'):
    if not ok:raise ValueError(code)


def utc():return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')


def compact(value):return canonical(value).encode()


def block_sha(value):return digest(compact(value))


def is_hash(v):return isinstance(v,str) and HASH.fullmatch(v) is not None


def fields(value,keys):require(isinstance(value,dict) and set(value)==set(keys))


def create_exchange(a,b,rows,*,created=None,report_run_id=None,candidate_features=None):
    from .plan_selection import build
    return build(a,b,rows,created=created,report_run_id=report_run_id,candidate_features=candidate_features)


def validate_plan(p):
    modern=p.get('plan_revision')==2
    if modern:
        from .plan_selection import CATEGORIES
        fields({k:v for k,v in p['selection'].items() if k not in ('identity_objects_sampled','identity_objects_deferred')},('by_category','deferred_by_category','unknown_requirements_sampled'))
        for field in ('identity_objects_sampled','identity_objects_deferred'):
            require(type(p['selection'].get(field,0)) is int and p['selection'].get(field,0)>=0)
        for field in ('by_category','deferred_by_category'):
            require(isinstance(p['selection'][field],dict) and set(p['selection'][field])<=CATEGORIES)
            require(all(type(n) is int and n>=0 for n in p['selection'][field].values()))
        require(type(p['selection']['unknown_requirements_sampled']) is int and p['selection']['unknown_requirements_sampled']>=0)
    fields({k:v for k,v in p.items() if not modern or k not in ('plan_revision','selection')},('schema','plan_sha256','report_run_id','target_arch','image_binding','created_utc','deferred_items','items'))
    require(p['schema']=='plan-exchange/1' and p['target_arch'] in ('armv7l','aarch64','UNKNOWN'))
    require(is_hash(p['plan_sha256']) and is_hash(p['report_run_id']))
    require(isinstance(p['created_utc'],str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ',p['created_utc']))
    require(type(p['deferred_items']) is int and p['deferred_items']>=0)
    fields(p['image_binding'],('candidate_build_id_sha256','baseline_build_id_sha256','candidate_loader_sha256','baseline_loader_sha256'))
    require(all(v is None or is_hash(v) for v in p['image_binding'].values()))
    require(isinstance(p['items'],list) and len(p['items'])<=40)
    ids=set()
    for item in p['items']:
        keys=('plan_id','rule_code','test_type','target_sha256','target_size','expected','side')
        if not modern:keys=(*keys,'finding_ref')
        fields({k:v for k,v in item.items() if not modern or k not in ('category','component_refs','finding_ref')},keys)
        require(isinstance(item['plan_id'],str) and PLAN_ID.fullmatch(item['plan_id']) and item['plan_id'] not in ids)
        ids.add(item['plan_id'])
        require(item['test_type'] in TYPES)
        if 'finding_ref' in item:require(is_hash(item['finding_ref']))
        if not modern:require(item['rule_code'] in RULES)
        require(item['target_sha256'] is None or is_hash(item['target_sha256']))
        require(item['target_size'] is None or type(item['target_size']) is int and 0<=item['target_size']<=2**50)
        require(item['side'] in ('CANDIDATE','BASELINE'))
        if not modern:
            require(item['test_type']==RULES[item['rule_code']] or
                    item['test_type']=='LOADER_RESOLVE' and RULES[item['rule_code']].startswith('LOADER_'))
            fields(item['expected'],('oracles','required_features'))
        else:validate_modern_item(item)
        for key,allowed in (('oracles',ORACLES[item['test_type']]),('required_features',FEATURES)):
            values=item['expected'][key]
            require(isinstance(values,list) and len(values)<=16 and all(isinstance(x,str) and x in allowed for x in values))
    if modern:
        require(p['selection']['by_category']==dict(Counter(i['category'] for i in p['items'])))
        require(p['deferred_items']==sum(p['selection']['deferred_by_category'].values()))
    require(p['plan_sha256']==digest(compact(p['items'])))
    require(len(compact(p))<=LIMIT,'EXCHANGE_SIZE_EXCEEDED')
    return p



def validate_modern_item(item):
    from .plan_selection import CATEGORIES,EXPORT_RULES,RISK_TYPES,KINDS,UNKNOWN_REASONS
    category=item['category'];require(category in CATEGORIES)
    require(isinstance(item['component_refs'],list) and len(item['component_refs'])<=32 and all(is_hash(x) for x in item['component_refs']))
    expected=item['expected'];extra=()
    if category=='CPU_REQUIREMENTS':
        require(item['rule_code']=='CANDIDATE_ISA_OBSERVED' and item['test_type']=='CPU_FEATURES' and item['target_sha256'] is None)
        extra=('feature_row_counts',);require(isinstance(expected['feature_row_counts'],dict) and set(expected['feature_row_counts'])<=FEATURES)
        require(all(type(n) is int and n>0 for n in expected['feature_row_counts'].values()))
        require(set(expected['required_features'])==set(expected['feature_row_counts']))
    elif category=='UNKNOWN_REQUIREMENTS':
        extra=('unknown_reason','requirement_kind');require(item['rule_code']=='UNKNOWN_REQUIREMENT')
        require(expected['unknown_reason'] in UNKNOWN_REASONS and expected['requirement_kind'] in KINDS)
        require(item['test_type']==('LOADER_LIST' if expected['requirement_kind'] in ('DT_NEEDED','VERSION_NODE') else 'LOADER_RELOCATE'))
    elif category=='NEW_RISKS':require(item['rule_code'] in RISK_TYPES and item['test_type']==RISK_TYPES[item['rule_code']])
    else:
        require(item['rule_code'] in EXPORT_RULES and item['test_type']=='FILE_IDENTITY')
        extra=('static_verdict_scope','identity_targets','identity_sampled_objects','identity_total_objects')
        require(expected['static_verdict_scope']=='EXTERNAL_BASELINE_CONSUMERS')
        require(type(expected['identity_sampled_objects']) is int and type(expected['identity_total_objects']) is int
                and 1<=expected['identity_sampled_objects']<=expected['identity_total_objects'])
        require(isinstance(expected['identity_targets'],list) and 1<=len(expected['identity_targets'])<=32)
        for target in expected['identity_targets']:
            fields(target,('sha256','size'));require(is_hash(target['sha256']) and type(target['size']) is int and 0<=target['size']<=2**50)
    fields(expected,('oracles','required_features','sample_count',*extra))
    require(type(expected['sample_count']) is int and expected['sample_count']>=0)


def build_value(image):
    value=image.get('os_version',{})
    if isinstance(value,dict):
        value=value.get('BUILD_ID')
        if isinstance(value,list):value=value[0] if len(value)==1 else None
        return value if isinstance(value,str) and value else None
    if isinstance(value,str):
        rows=re.findall(r'^BUILD_ID=[\"\']?([^\"\'\n]+)',value,re.M)
        return rows[0] if len(set(rows))==1 else None
    return None


def legacy_create_exchange(a,b,rows,*,created=None,report_run_id=None):
    selected=[];eligible=0;levels={'CRITICAL':0,'HIGH':1,'MEDIUM':2,'LOW':3,'INFO':4}
    for row in rows:
        if row.get('reason_code') not in RULES:continue
        eligible+=1
        # Retain only a bounded number of small projections, not full CSV payloads.
        small={k:row.get(k) for k in ('id','component','reason_code','severity','interface','observation_side')}
        if not isinstance(small['id'],str):continue
        key=(levels.get(small['severity'],5),digest(small['id'].encode()))
        selected.append((key,small));selected.sort(key=lambda p:p[0]);del selected[40:]
    objects={side:{o.get('path'):o for o in m.get('elf_objects',[])} for side,m in (('baseline',a),('candidate',b))}
    architectures={o.get('machine') for m in (a,b) for o in m.get('elf_objects',[]) if o.get('machine') in ('ARM','AArch64')}
    arch='armv7l' if architectures=={'ARM'} else 'aarch64' if architectures=={'AArch64'} else 'UNKNOWN'
    binding={}
    for side,m in (('baseline',a),('candidate',b)):
        build=build_value(m.get('image',{}));binding[side+'_build_id_sha256']=digest(build.encode()) if build else None
        interpreters={o['interpreter'] for o in m.get('elf_objects',[]) if o.get('interpreter')}
        # Collected loaders may live behind both directory and file symlinks.
        # Resolve only recorded image links; never guess from a basename or host.
        from .linker import alias
        files={f['path']:f for f in m.get('filesystem',[]) if f.get('type')=='symlink'}
        resolved_interpreters={alias(p,files) for p in interpreters}
        loaders={o.get('sha256') for o in m.get('elf_objects',[]) if o.get('path') in interpreters
                 or o.get('path') in resolved_interpreters
                 or any(p in interpreters for p in o.get('aliases',[]) if isinstance(p,str))}
        binding[side+'_loader_sha256']=next(iter(loaders)) if len(loaders)==1 and is_hash(next(iter(loaders))) else None
    items=[]
    for _,row in selected:
        side='baseline' if row.get('observation_side')=='baseline' else 'candidate'
        obj=objects[side].get(row['component'],{})
        feature=re.search(r'ISA feature (idiv|neon|vfpv4|crypto|crc)\b',row.get('interface') or '')
        kind=RULES[row['reason_code']]
        item={'finding_ref':digest(row['id'].encode()),'rule_code':row['reason_code'],'test_type':kind,
            'target_sha256':obj.get('sha256') if is_hash(obj.get('sha256')) else None,
            'target_size':obj.get('size'),'expected':{'oracles':sorted(ORACLES[kind]),
                'required_features':[feature[1].upper()] if feature else []},'side':side.upper()}
        item['plan_id']=digest(compact(item))[:24];items.append(item)
    value={'schema':'plan-exchange/1','plan_sha256':digest(compact(items)),
        'report_run_id':report_run_id if is_hash(report_run_id) else digest(compact({'images':binding,'items':items})),
        'target_arch':arch,'image_binding':binding,'created_utc':created or utc(),'deferred_items':eligible-len(items),'items':items}
    while len(compact(value))>LIMIT and value['items']:
        value['items'].pop();value['deferred_items']+=1;value['plan_sha256']=digest(compact(value['items']))
    return validate_plan(value)


def validate_results(value,plan):
    validate_plan(plan)
    optional={'attestation','kernel_machine','unreadable_files','launch_policy'}
    fields({k:v for k,v in value.items() if k not in optional},('schema','plan_sha256','exchange_sha256','device_fingerprint_sha256','build_id_sha256','side','phase',
        'evidence_source','items','totals','reason_counts','multiple_matches'))
    require(value['schema']=='device-results/1' and value['plan_sha256']==plan['plan_sha256']
            and value['exchange_sha256']==block_sha(plan))
    require(value.get('launch_policy') in (None,'NO_NEW_PRIVS_ZERO_CAPS'))
    require(value['side'] in ('CANDIDATE','BASELINE','UNKNOWN') and value['phase'] in ('ADMIT','EXECUTE'))
    require(value['evidence_source'] in ('SYNTHETIC','SDB_OBSERVATION_UNATTESTED','NOT_CONTACTED'))
    label=value.get('attestation','NOT_ATTESTED')
    require(label in ('NOT_ATTESTED','SYNTHETIC_ONLY','OWNER_AUTHORIZED_UNSIGNED'))
    if value['evidence_source']=='SYNTHETIC':require(label in ('NOT_ATTESTED','SYNTHETIC_ONLY'))
    if label=='OWNER_AUTHORIZED_UNSIGNED':require(value['evidence_source']=='SDB_OBSERVATION_UNATTESTED')
    require(value.get('kernel_machine','UNKNOWN') in ('armv7l','armv8l','aarch64','OTHER','UNKNOWN'))
    require(type(value.get('unreadable_files',0)) is int and 0<=value.get('unreadable_files',0)<=2**40)
    require(all(v is None or is_hash(v) for v in (value['device_fingerprint_sha256'],value['build_id_sha256'])))
    require(type(value['multiple_matches']) is int and value['multiple_matches']>=0)
    require(isinstance(value['items'],list) and len(value['items'])<=40)
    if value['side']!='UNKNOWN' and value['build_id_sha256'] is not None:
        require(value['build_id_sha256']==plan['image_binding'][value['side'].lower()+'_build_id_sha256'])
    expected={i['plan_id']:i for i in plan['items']};seen=set()
    for row in value['items']:
        fields({k:v for k,v in row.items() if k!='feature_results'},('plan_id','status','oracle_code','reason_code','duration_ms','evidence_sha256'))
        require(row['plan_id'] in expected and row['plan_id'] not in seen);seen.add(row['plan_id'])
        require(row['status'] in STATUSES and row['reason_code'] in REASONS)
        require(row['oracle_code'] in ORACLES[expected[row['plan_id']]['test_type']]|{'NOT_EXECUTED'})
        require(type(row['duration_ms']) is int and 0<=row['duration_ms']<=3600000)
        require(is_hash(row['evidence_sha256']))
        if plan.get('plan_revision')==2 and expected[row['plan_id']]['test_type']=='CPU_FEATURES' and row['oracle_code'] in ('FEATURE_PRESENT','FEATURE_ABSENT'):
            require('feature_results' in row)
        if 'feature_results' in row:
            require(expected[row['plan_id']]['test_type']=='CPU_FEATURES')
            facts=row['feature_results'];require(isinstance(facts,dict) and set(facts)==set(expected[row['plan_id']]['expected']['required_features']))
            require(all(x in ('FEATURE_PRESENT','FEATURE_ABSENT','UNKNOWN') for x in facts.values()))
            if row['oracle_code']=='FEATURE_PRESENT':require(all(x=='FEATURE_PRESENT' for x in facts.values()))
            if row['oracle_code']=='FEATURE_ABSENT':require('FEATURE_ABSENT' in facts.values() and 'UNKNOWN' not in facts.values())
        expected_oracles={'REPRODUCED':{'FEATURE_ABSENT','UNDEFINED_SYMBOL','VERSION_NOT_FOUND','LIB_NOT_FOUND','LOADER_REJECTED'},
            'NOT_REPRODUCED':{'FEATURE_PRESENT','RESOLVED_ALL','IDENTITY_MATCH'},
            'NOT_EXECUTED':{'NOT_EXECUTED'},'INCONCLUSIVE':{'TIMEOUT','UNCLASSIFIED'}}
        require(row['oracle_code'] in expected_oracles[row['status']])
        if value['phase']=='ADMIT':require(row['status']=='NOT_EXECUTED')
    require(seen==set(expected))
    require(value['totals']==dict(Counter(r['status'] for r in value['items'])))
    require(value['reason_counts']==dict(Counter(r['reason_code'] for r in value['items'])))
    require(len(compact(value))<=LIMIT,'EXCHANGE_SIZE_EXCEEDED')
    return value


def ingest_exchange(plan,results,rows,previous=None):
    validate_results(results,plan)
    if plan.get('plan_revision')==2:
        from .plan_selection import ingest
        return ingest(plan,results,rows,previous)
    wanted={item['finding_ref']:item for item in plan['items']};records={r['plan_id']:r for r in results['items']}
    if previous is not None:
        require(previous.get('schema')=='validation-summary/1' and previous.get('plan_sha256')==plan['plan_sha256']
            and previous.get('exchange_sha256')==block_sha(plan),'VERIFICATION_HISTORY_PLAN_MISMATCH')
    old={r['finding_ref']:r for r in (previous or {}).get('findings',[])}
    require(len(old)==len((previous or {}).get('findings',[])),'VERIFICATION_HISTORY_DUPLICATE')
    findings=[]
    for row in rows:
        ref=digest(row['id'].encode())
        if ref not in wanted:continue
        item=wanted[ref];r=records[item['plan_id']]
        require(row.get('reason_code')==item['rule_code'],'EXCHANGE_FINDING_RULE_MISMATCH')
        state=r['status'];evidence='SYNTHETIC_ONLY' if results['evidence_source']=='SYNTHETIC' else 'UNATTESTED_DEVICE_OBSERVATION'
        # The explicit owner authorization is the accepted unsigned trust root.
        # Imported JSON is not cryptographic attestation; verdicts stay unchanged.
        if results.get('attestation')=='OWNER_AUTHORIZED_UNSIGNED' and results['evidence_source']!='SYNTHETIC':
            evidence={'REPRODUCED':'DEVICE_REPRODUCED','NOT_REPRODUCED':'DEVICE_NOT_REPRODUCED'}.get(state,'UNATTESTED_DEVICE_OBSERVATION')
        history=list(old.get(ref,{}).get('history',[]))
        require(len(history)<100,'VERIFICATION_HISTORY_BUDGET_EXCEEDED')
        if ref in old:history.append({k:v for k,v in old[ref].items() if k!='history'})
        findings.append({'finding_id':row['id'],'finding_ref':ref,'verification_status':state,'oracle_code':r['oracle_code'],
            'reason_code':r['reason_code'],'evidence_level':evidence,'history':history,
            'static_status':row.get('status'),'static_reason_code':row.get('reason_code'),'formal_compatibility':'UNKNOWN'})
    require({r['finding_ref'] for r in findings}==set(wanted),'EXCHANGE_FINDING_NOT_FOUND')
    return {'schema':'validation-summary/1','plan_sha256':plan['plan_sha256'],'exchange_sha256':block_sha(plan),
        'results_sha256':block_sha(results),'evidence_source':results['evidence_source'],
        'attestation':results.get('attestation','NOT_ATTESTED'),
        'findings':findings,'totals':dict(Counter(r['verification_status'] for r in findings)),
        'original_findings_unchanged':True,'formal_compatibility':'UNKNOWN'}


def print_block(value):
    print(canonical(value));print('SHA256 '+block_sha(value))


def export_report(root,*,created=None,regenerate=False):
    from .report_io import ReportStream,csv_reader,manifest_path
    root=Path(root)
    if not regenerate and (root/'plan-exchange.json').exists():return validate_plan(load_document(root/'plan-exchange.json'))
    names=('elf_objects','filesystem','packages','public_headers','configurations','commands','services','hardware','network',
        'security_interfaces','available_packages','kernel','ipc','runtime_libraries','development','test_results','expected_tests',
        'sdk_headers','limitations','capabilities')
    arrays={(name,) for name in names}|{('sdk_package_manifest',name) for name in names};manifests=[];features=Counter()
    for side in ('baseline','candidate'):
        objects=[];links=[]
        def consume(parts,obj):
            if parts==('filesystem',) and obj.get('type')=='symlink':
                require(len(links)<200000,'EXCHANGE_INVENTORY_BUDGET')
                links.append({k:obj.get(k) for k in ('path','type','resolved')})
            if parts!=('elf_objects',):return
            require(len(objects)<200000,'EXCHANGE_INVENTORY_BUDGET')
            objects.append({k:obj.get(k) for k in ('path','sha256','size','machine','interpreter','aliases') if obj.get(k) is not None})
            if side=='candidate' and (ref:=obj.get('functions',{}).get('detail_file')):
                from .analysis_detail import read_detail
                detail=read_detail(root,ref)
                if detail.get('machine') in (40,183):
                    features.update(str(row['feature']).upper() for row in detail.get('feature_observations',[]) if str(row.get('feature','')).upper() in FEATURES)
        metadata,_=ReportStream(manifest_path(root/(side+'-manifest.json')),arrays,{('sdk_package_manifest',)},consume).read()
        manifests.append({'image':metadata.get('image',{}),'elf_objects':objects,'filesystem':links})
    with (root/'findings.csv').open(newline='') as stream:
        return create_exchange(*manifests,csv_reader(stream),created=created,candidate_features=dict(features))


def save_validation(output,state):
    import html
    output=Path(output);write_json(output/'validation-summary.json',state)
    write_json(output/'verification-status.json',{'schema':state['schema'],'findings':state['findings']})
    text='; '.join(key+': '+str(value) for key,value in sorted(state['totals'].items())) or 'No eligible observations'
    warning='Evidence scope: '+state['evidence_source']+'; attestation: '+state.get('attestation','NOT_ATTESTED')+'. Observation sidecar only; original static findings and compatibility verdicts are unchanged. Formal compatibility: UNKNOWN.'
    if 'unknown_requirements' in state:
        counts=state['unknown_requirements']
        warning+=' Unknown requirement samples: '+str(counts['sampled'])+'; resolved '+str(counts['resolved'])+', failed '+str(counts['failed'])+', inconclusive '+str(counts['inconclusive'])+'.'
        warning+=' File identity only confirms static preconditions for external baseline consumers. Baseline-built consumer probes are Tier 2, DEFERRED_POST_DEMO. Loader resolution does not disprove protection changes.'
    (output/'summary.md').write_text('# Verification observations\n\n'+text+'\n\n'+warning+'\n')
    table=''.join('<tr>'+''.join('<td>'+html.escape(str(row.get(k,'')))+'</td>' for k in ('finding_id','static_status','verification_status','evidence_level','observation_meaning'))+'</tr>' for row in state['findings'])
    (output/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Verification observations</title><h1>Verification observations</h1><p>'+html.escape(text)+'</p><p>'+html.escape(warning)+'</p><table><tr><th>Finding</th><th>Static status</th><th>Observation</th><th>Evidence scope</th><th>Evidence meaning</th></tr>'+table+'</table>')


def load_document(path,*,limit=LIMIT,private=False):
    import os,stat
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode),'EXCHANGE_INPUT_INVALID')
        if private:require(before.st_uid==os.getuid() and before.st_nlink==1 and not before.st_mode&0o077,'AUTHORIZATION_INVALID')
        data=stream.read(limit+1);after=os.fstat(stream.fileno())
        require(len(data)<=limit and (before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_size,after.st_mtime_ns,after.st_ctime_ns),'EXCHANGE_INPUT_INVALID')
    def unique(pairs):
        values={}
        for key,value in pairs:
            require(key not in values);values[key]=value
        return values
    value=json.loads(data,object_pairs_hook=unique)
    require(isinstance(value,dict));return value


def save_block(path,value):
    from .core import atomic_output
    with atomic_output(Path(path)) as stream:stream.write(compact(value))
