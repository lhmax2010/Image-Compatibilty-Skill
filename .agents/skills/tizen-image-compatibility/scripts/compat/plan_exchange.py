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
FEATURES={'IDIV','NEON','VFPV4','CRYPTO','CRC'}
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
REASONS={'MACHINE_ID_UNAVAILABLE','TARGET_INVENTORY_INCOMPLETE','LOADER_EVIDENCE_INCOMPLETE','ADMISSION_ONLY','AUTHORIZED_OBSERVATION','AUTHORIZATION_MISSING','AUTHORIZATION_INVALID','AUTHORIZATION_EXPIRED',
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


def validate_plan(p):
    fields(p,('schema','plan_sha256','report_run_id','target_arch','image_binding','created_utc','deferred_items','items'))
    require(p['schema']=='plan-exchange/1' and p['target_arch'] in ('armv7l','aarch64','UNKNOWN'))
    require(is_hash(p['plan_sha256']) and is_hash(p['report_run_id']))
    require(isinstance(p['created_utc'],str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ',p['created_utc']))
    require(type(p['deferred_items']) is int and p['deferred_items']>=0)
    fields(p['image_binding'],('candidate_build_id_sha256','baseline_build_id_sha256','candidate_loader_sha256','baseline_loader_sha256'))
    require(all(v is None or is_hash(v) for v in p['image_binding'].values()))
    require(isinstance(p['items'],list) and len(p['items'])<=40)
    ids=set()
    for item in p['items']:
        fields(item,('plan_id','finding_ref','rule_code','test_type','target_sha256','target_size','expected','side'))
        require(isinstance(item['plan_id'],str) and PLAN_ID.fullmatch(item['plan_id']) and item['plan_id'] not in ids)
        ids.add(item['plan_id'])
        require(is_hash(item['finding_ref']) and item['rule_code'] in RULES and item['test_type'] in TYPES)
        require(item['target_sha256'] is None or is_hash(item['target_sha256']))
        require(item['target_size'] is None or type(item['target_size']) is int and 0<=item['target_size']<=2**50)
        require(item['side'] in ('CANDIDATE','BASELINE'))
        require(item['test_type']==RULES[item['rule_code']] or
                item['test_type']=='LOADER_RESOLVE' and RULES[item['rule_code']].startswith('LOADER_'))
        fields(item['expected'],('oracles','required_features'))
        for key,allowed in (('oracles',ORACLES[item['test_type']]),('required_features',FEATURES)):
            values=item['expected'][key]
            require(isinstance(values,list) and len(values)<=16 and all(isinstance(x,str) and x in allowed for x in values))
    require(p['plan_sha256']==digest(compact(p['items'])))
    require(len(compact(p))<=LIMIT,'EXCHANGE_SIZE_EXCEEDED')
    return p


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


def create_exchange(a,b,rows,*,created=None,report_run_id=None):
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
        loaders={o.get('sha256') for o in m.get('elf_objects',[]) if o.get('path') in interpreters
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
    optional={'attestation','kernel_machine','unreadable_files'}
    fields({k:v for k,v in value.items() if k not in optional},('schema','plan_sha256','exchange_sha256','device_fingerprint_sha256','build_id_sha256','side','phase',
        'evidence_source','items','totals','reason_counts','multiple_matches'))
    require(value['schema']=='device-results/1' and value['plan_sha256']==plan['plan_sha256']
            and value['exchange_sha256']==block_sha(plan))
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
        fields(row,('plan_id','status','oracle_code','reason_code','duration_ms','evidence_sha256'))
        require(row['plan_id'] in expected and row['plan_id'] not in seen);seen.add(row['plan_id'])
        require(row['status'] in STATUSES and row['reason_code'] in REASONS)
        require(row['oracle_code'] in ORACLES[expected[row['plan_id']]['test_type']]|{'NOT_EXECUTED'})
        require(type(row['duration_ms']) is int and 0<=row['duration_ms']<=3600000)
        require(is_hash(row['evidence_sha256']))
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


def export_report(root,*,created=None):
    from .report_io import ReportStream,csv_reader,manifest_path
    root=Path(root)
    if (root/'plan-exchange.json').exists():return validate_plan(load_document(root/'plan-exchange.json'))
    with (root/'findings.csv').open(newline='') as stream:
        # Use the bounded selector once before manifest streaming.
        projected=create_exchange({'elf_objects':[]},{'elf_objects':[]},csv_reader(stream),created=created)
    wanted={i['finding_ref'] for i in projected['items']};rows=[]
    with (root/'findings.csv').open(newline='') as stream:
        for row in csv_reader(stream):
            if digest(row['id'].encode()) in wanted:
                rows.append({k:row.get(k) for k in ('id','component','reason_code','severity','interface','observation_side')})
    names=('elf_objects','filesystem','packages','public_headers','configurations','commands','services','hardware','network',
        'security_interfaces','available_packages','kernel','ipc','runtime_libraries','development','test_results','expected_tests',
        'sdk_headers','limitations','capabilities')
    arrays={(name,) for name in names}|{('sdk_package_manifest',name) for name in names};manifests=[]
    for side in ('baseline','candidate'):
        objects=[]
        def consume(parts,obj):
            if parts!=('elf_objects',):return
            require(len(objects)<200000,'EXCHANGE_INVENTORY_BUDGET')
            objects.append({k:obj.get(k) for k in ('path','sha256','size','machine','interpreter','aliases') if obj.get(k) is not None})
        metadata,_=ReportStream(manifest_path(root/(side+'-manifest.json')),arrays,{('sdk_package_manifest',)},consume).read()
        manifests.append({'image':metadata.get('image',{}),'elf_objects':objects})
    value=create_exchange(*manifests,rows,created=created or projected['created_utc'])
    value['deferred_items']=projected['deferred_items']+len(projected['items'])-len(value['items'])
    validate_plan(value);return value


def save_validation(output,state):
    import html
    output=Path(output);write_json(output/'validation-summary.json',state)
    write_json(output/'verification-status.json',{'schema':state['schema'],'findings':state['findings']})
    text='; '.join(key+': '+str(value) for key,value in sorted(state['totals'].items())) or 'No eligible observations'
    warning='Evidence scope: '+state['evidence_source']+'; attestation: '+state.get('attestation','NOT_ATTESTED')+'. Observation sidecar only; original static findings and compatibility verdicts are unchanged. Formal compatibility: UNKNOWN.'
    (output/'summary.md').write_text('# Verification observations\n\n'+text+'\n\n'+warning+'\n')
    table=''.join('<tr>'+''.join('<td>'+html.escape(str(row.get(k,'')))+'</td>' for k in ('finding_id','static_status','verification_status','evidence_level'))+'</tr>' for row in state['findings'])
    (output/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Verification observations</title><h1>Verification observations</h1><p>'+html.escape(text)+'</p><p>'+html.escape(warning)+'</p><table><tr><th>Finding</th><th>Static status</th><th>Observation</th><th>Evidence scope</th></tr>'+table+'</table>')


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
