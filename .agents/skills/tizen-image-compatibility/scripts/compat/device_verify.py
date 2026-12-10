"""Owner-gated evidence: no discovery/deployment; explicit device-only loader tests."""
import base64,datetime as dt,json,os,re,time
from collections import Counter
from pathlib import Path
from . import device_protocol as wire
from .core import canonical,digest,write_json
from .plan_exchange import validate_plan,validate_results,block_sha,is_hash,require,REASONS,save_block
from .sdb_runtime import safe_path,section_values,SdbRuntimeError


def authorize(plan,pin,auth,now=None):
    require(pin==block_sha(plan),'AUTHORIZATION_PLAN_MISMATCH')
    if auth is None:raise ValueError('AUTHORIZATION_MISSING')
    require(isinstance(auth,dict) and auth.get('schema')=='device-authorization/1','AUTHORIZATION_INVALID')
    require(auth.get('plan_sha256')==plan['plan_sha256'] and auth.get('exchange_sha256')==pin,'AUTHORIZATION_PLAN_MISMATCH')
    try:expires=dt.datetime.fromisoformat(auth['expires_utc'].replace('Z','+00:00'))
    except (ValueError,KeyError,TypeError):raise ValueError('AUTHORIZATION_INVALID')
    require(expires.tzinfo is not None and expires>(now or dt.datetime.now(dt.timezone.utc)),'AUTHORIZATION_EXPIRED')
    signer=auth.get('signed_by')
    # The exact OWNER role may carry a bounded ledger annotation. This remains
    # unsigned metadata, never a substitute for external conversation consent.
    owner_role=isinstance(signer,str) and re.fullmatch(r'OWNER(?: \([A-Za-z0-9 _.,:/+-]{1,160}\))?',signer)
    require(owner_role and is_hash(auth.get('device_fingerprint_sha256')),'AUTHORIZATION_INVALID')
    require(isinstance(auth.get('sdb_serial'),str) and re.fullmatch(r'[A-Za-z0-9._:+-]{1,256}',auth['sdb_serial']),'AUTHORIZATION_INVALID')
    require(isinstance(auth.get('build_id'),str) and re.fullmatch(r'[A-Za-z0-9._+-]{1,512}',auth['build_id']),'AUTHORIZATION_INVALID')
    require(auth.get('fingerprint_source','CPUINFO_SERIAL') in ('CPUINFO_SERIAL','MACHINE_ID','SDB_SERIAL'),'AUTHORIZATION_INVALID')
    from .device_launch import drop_identity
    drop_identity(auth.get('unprivileged_identity','65534:65534'))
    launch_keys=('launch_policy','launch_wrapper_path','launch_wrapper_sha256')
    if any(k in auth for k in launch_keys):
        require(auth.get('launch_policy')=='NO_NEW_PRIVS_ZERO_CAPS'
                and isinstance(auth.get('launch_wrapper_path'),str) and safe_path(auth['launch_wrapper_path'])
                and is_hash(auth.get('launch_wrapper_sha256')),'AUTHORIZATION_INVALID')
    allowed=auth.get('allowed_test_types')
    require(isinstance(allowed,list) and allowed and set(allowed)<={'CPU_FEATURES','FILE_IDENTITY','LOADER_RESOLVE','LOADER_LIST','LOADER_RELOCATE'},'AUTHORIZATION_INVALID')
    require(type(auth.get('allow_target_resolver_code',False)) is bool,'AUTHORIZATION_INVALID')
    for key,default,high in (('per_test_timeout_seconds',10,60),('total_timeout_minutes',30,30)):
        require(type(auth.get(key,default)) is int and 1<=auth.get(key,default)<=high,'AUTHORIZATION_INVALID')
    roots=auth.get('device_root_allowlist',['/usr/lib','/lib','/usr/bin','/usr/apps','/opt/usr/lib'])
    require(isinstance(roots,list) and 1<=len(roots)<=16 and all(safe_path(p) and p!='/' for p in roots),'AUTHORIZATION_INVALID')
    require(plan['target_arch'] in ('armv7l','aarch64'),'IDENTITY_UNAVAILABLE')
    builds=plan['image_binding'];checksum=digest(auth['build_id'].encode())
    # If both sides have the same build, use the requested side only as an
    # observation scope; no cross-image conclusion follows from that ambiguity.
    sides=[s.upper() for s in ('candidate','baseline') if builds[s+'_build_id_sha256']==checksum]
    require(sides,'IMAGE_MISMATCH')
    side=sides[0]
    require(is_hash(builds[side.lower()+'_loader_sha256']),'IDENTITY_UNAVAILABLE')
    return side


def private_write(path,value):
    path=Path(path)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w') as stream:json.dump(value,stream,sort_keys=True);stream.write('\n')


def classify_loader(text,returncode):
    """Classify bounded loader output; unknown text never proves resolution."""
    if returncode in (124,137,143):return 'TIMEOUT','INCONCLUSIVE'
    lower=text.lower()
    if 'undefined symbol' in lower:return 'UNDEFINED_SYMBOL','REPRODUCED'
    if 'version' in lower and 'not found' in lower:return 'VERSION_NOT_FOUND','REPRODUCED'
    if 'cannot open shared object file' in lower or 'library not found' in lower or '=> not found' in lower:return 'LIB_NOT_FOUND','REPRODUCED'
    if any(s in lower for s in ('unsupported dynamic tag','unsupported relocation','textrel denied','relr not supported')):
        return 'LOADER_REJECTED','REPRODUCED'
    lines=[line.strip() for line in text.splitlines() if line.strip()]
    if returncode==0 and lines and all(re.fullmatch(r'(?:[^\s]+ => )?/[^\s]+ \(0x[0-9a-fA-F]+\)',line) for line in lines):
        return 'RESOLVED_ALL','NOT_REPRODUCED'
    return 'UNCLASSIFIED','INCONCLUSIVE'


def feature_bundle(values):
    return True if all(values) else False if not any(values) else None


def cpu_facts(text,arch):
    try:
        values=section_values(text);require(values.get('AUXV_ELF_CLASS')==('1' if arch=='armv7l' else '2'))
        cpu=base64.b64decode(values['CPUINFO'],validate=True).decode()
        data=base64.b64decode(values['AUXV'],validate=True).decode();words=[int(x) for x in data.split()]
        require(cpu and 2<=len(words)<=1024 and len(words)%2==0)
        aux={};ended=False
        for index in range(0,len(words),2):
            tag,value=words[index:index+2]
            if tag==0:ended=True;break
            require(tag not in aux and min(tag,value)>=0);aux[tag]=value
        require(ended and 16 in aux)
        h,h2=aux[16],aux.get(26)
        if arch=='armv7l':
            facts={'IDIV':feature_bundle([bool(h&(1<<17)),bool(h&(1<<18))]), 'NEON':bool(h&(1<<12)), 'VFPV3':bool(h&((1<<13)|(1<<14))), 'VFPV4':bool(h&(1<<16)), 'FP16':None,
                'CRYPTO':None if h2 is None else feature_bundle([bool(h2&1),bool(h2&(1<<2)),bool(h2&(1<<3))]),
                'CRC':None if h2 is None else bool(h2&(1<<4))}
        else:facts={'IDIV':True,'NEON':bool(h&2),'VFPV3':bool(h&1),'VFPV4':bool(h&1),'FP16':None if bool(h&(1<<9))!=bool(h&(1<<10)) else bool(h&(1<<9)),'CRYPTO':feature_bundle([bool(h&(1<<3)),bool(h&(1<<5)),bool(h&(1<<6))]),'CRC':bool(h&(1<<7))}
        return facts
    except (ValueError,KeyError,UnicodeError):return {}


def cpu_features(text,arch,required):
    facts=cpu_facts(text,arch)
    if not required or any(facts.get(k) is None for k in required):return 'UNCLASSIFIED','INCONCLUSIVE'
    return ('FEATURE_PRESENT','NOT_REPRODUCED') if all(facts[k] for k in required) else ('FEATURE_ABSENT','REPRODUCED')


def inventory_entry(line,size,roots):
    """Incoming digest is strict; producer-side splitting is never used here."""
    try:
        _,sha,number,encoded=line.split('|',3)
        path=base64.b64decode(encoded,validate=True).decode()
        require(is_hash(sha) and number==str(size) and safe_path(path))
        require(any(path==r or path.startswith(r.rstrip('/')+'/') for r in roots))
        return sha,path
    except (ValueError,UnicodeError,TypeError):
        raise ValueError('ADMISSION_INVENTORY_PROTOCOL') from None


def load_results_receipt(output,plan):
    """Missing results are an explicit blocked state, never an uncaught open."""
    from .plan_exchange import load_document
    path=Path(output)/'device-results.json'
    if not path.is_file():raise ValueError('DEVICE_RESULTS_RECEIPT_MISSING')
    return validate_results(load_document(path),plan)


def run_device(plan,pin,authorization,output,*,phase,transport=None,factory=None):
    validate_plan(plan);require(phase in ('admit','execute'))
    output=Path(output);output.mkdir(parents=True,exist_ok=False,mode=0o700)
    raw=output/'raw.private';raw.mkdir(mode=0o700)
    value={'schema':'device-results/1','plan_sha256':plan['plan_sha256'],'exchange_sha256':block_sha(plan),
        'device_fingerprint_sha256':None,'build_id_sha256':None,'side':'UNKNOWN','phase':phase.upper(),
        'evidence_source':'NOT_CONTACTED','items':[],'totals':{},'reason_counts':{},'multiple_matches':0}
    value.update(attestation='NOT_ATTESTED',kernel_machine='UNKNOWN',unreadable_files=0)
    start=time.monotonic();capture=0;binding=None;resolved={};reason=None;stage='AUTHORIZATION';session_class='UNKNOWN';item_dispatched=False;executed_count=0;dispatch_attempts=0
    def call(op,*args):
        nonlocal capture,stage,item_dispatched,executed_count,dispatch_attempts
        stage=wire.name(op)
        authorize(plan,pin,authorization)
        require(time.monotonic()-start<authorization.get('total_timeout_minutes',30)*60,'TOTAL_TIME_BUDGET')
        capture+=1
        record=raw/(str(capture)+'.private.json')
        try:response=transport.shell(op,*args,timeout=authorization.get('per_test_timeout_seconds',10)+3)
        except (SdbRuntimeError,OSError,ValueError) as exc:
            if op in (wire.CPU,wire.LOADER_LIST,wire.LOADER_RELOCATE) and getattr(transport,'operation_dispatched',True):
                item_dispatched=True;dispatch_attempts+=1
            private_write(record,{'operation':wire.name(op),'exception_class':type(exc).__name__,'message':str(exc)[:3000]})
            raise
        if op in (wire.CPU,wire.LOADER_LIST,wire.LOADER_RELOCATE):
            item_dispatched=True;dispatch_attempts+=1;executed_count+=1
        private_write(record,{'operation':wire.name(op),'returncode':response.returncode,'text':response.text})
        fields=section_values(response.text)
        require(fields.get('ADMISSION_REASON')!='MACHINE_ID_UNAVAILABLE','MACHINE_ID_UNAVAILABLE')
        if op not in (wire.LOADER_LIST,wire.LOADER_RELOCATE):
            require(response.returncode==0,'TRANSPORT_TIMEOUT' if response.returncode in (124,137,143) else 'TRANSPORT_ERROR')
        fields['_returncode']=response.returncode
        if binding:require((fields.get('BOOT'),fields.get('UID'))==binding,'IMAGE_MISMATCH')
        return response.text,fields
    try:
        side=authorize(plan,pin,authorization);value['side']=side
        if authorization.get('launch_policy'):value['launch_policy']=authorization['launch_policy']
        if transport is None:
            require(factory is not None,'TRANSPORT_ERROR');transport=factory(authorization,raw)
        value['evidence_source']='SYNTHETIC' if getattr(transport,'synthetic',False) else 'SDB_OBSERVATION_UNATTESTED'
        value['attestation']='SYNTHETIC_ONLY' if getattr(transport,'synthetic',False) else 'OWNER_AUTHORIZED_UNSIGNED'
        auth=authorization;fingerprint_source=auth.get('fingerprint_source','CPUINFO_SERIAL')
        loader=auth.get('loader_path','/lib/ld-linux.so.3' if plan['target_arch']=='armv7l' else '/lib/ld-linux-aarch64.so.1')
        require(safe_path(loader),'AUTHORIZATION_INVALID')
        stage='ADMIT'
        _,fields=call(wire.ADMIT,plan['target_arch'],fingerprint_source,auth['build_id'],loader)
        session_class=fields.get('SESSION_UID_CLASS','NON_ROOT')
        if auth.get('launch_policy')=='NO_NEW_PRIVS_ZERO_CAPS':
            from .device_launch import valid_identity
            require(valid_identity(fields),'LAUNCH_POLICY_UNVERIFIED')
        actual=digest(auth['sdb_serial'].encode()) if fingerprint_source=='SDB_SERIAL' else fields.get('DEVICE')
        header=bytes(int(x) for x in fields.get('LOADER_ELF','').split())
        require(len(header)==20 and header[:4]==b'\x7fELF' and header[5] in (1,2),'IMAGE_MISMATCH')
        machine=int.from_bytes(header[18:20],'little' if header[5]==1 else 'big')
        expected=(1,40) if plan['target_arch']=='armv7l' else (2,183)
        require((header[4],machine)==expected,'IMAGE_MISMATCH')
        kernel=fields.get('KERNEL','UNKNOWN');value['kernel_machine']=kernel if kernel in ('armv7l','armv8l','aarch64') else 'OTHER'
        require(fields.get('BUILD')==auth['build_id']
            and actual==auth['device_fingerprint_sha256']
            and fields.get('LOADER')==plan['image_binding'][side.lower()+'_loader_sha256']
            and re.fullmatch(r'[1-9][0-9]*',fields.get('UID',''))
            and re.fullmatch(r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}',fields.get('BOOT',''))
            and re.fullmatch(r'0+',fields.get('CAPS','')),'IMAGE_MISMATCH')
        binding=fields['BOOT'],fields['UID'];value['device_fingerprint_sha256']=actual;value['build_id_sha256']=digest(auth['build_id'].encode())
        identities=[{'sha256':i['target_sha256'],'size':i['target_size']} for i in plan['items'] if i['target_sha256']]
        identities += [t for i in plan['items'] for t in i['expected'].get('identity_targets',[])]
        sizes={i['size'] for i in identities if type(i['size']) is int}
        targets={i['sha256'] for i in identities};matches={}
        stage='INVENTORY'
        for root in sorted(set(auth.get('device_root_allowlist',['/usr/lib','/lib','/usr/bin','/usr/apps','/opt/usr/lib']))):
            for size in sorted(sizes):
                text,_=call(wire.INVENTORY,*binding,root,size,auth.get('per_test_timeout_seconds',10))
                for line in text.splitlines():
                    if line.startswith('UNREADABLE='):
                        require(line=='UNREADABLE=1','TRANSPORT_ERROR');value['unreadable_files']+=1;continue
                    if not line.startswith('ENTRY|'):continue
                    sha,path=inventory_entry(line,size,auth.get('device_root_allowlist',['/usr/lib','/lib','/usr/bin','/usr/apps','/opt/usr/lib']))
                    if sha in targets:matches.setdefault(sha,set()).add(path)
        resolved={sha:sorted(paths)[0] for sha,paths in matches.items()};value['multiple_matches']=sum(len(paths)-1 for paths in matches.values())
    except (ValueError,SdbRuntimeError,OSError,KeyError,TypeError,UnicodeError) as exc:
        code=getattr(exc,'code',str(exc))
        reason=code if code in REASONS else 'TRANSPORT_ERROR'
        if reason in ('TRANSPORT_ERROR','TRANSPORT_TIMEOUT','TOTAL_TIME_BUDGET'):reason='ADMISSION_TRANSPORT'
    private_write(output/'resolve.private.json',resolved)
    for item in plan['items']:
        begin=time.monotonic();why=reason;state='NOT_EXECUTED';oracle='NOT_EXECUTED';first=capture;feature_results=None;item_dispatched=False
        try:
            if why:raise ValueError(why)
            if item['side']!=value['side'] and plan['image_binding']['candidate_build_id_sha256']!=plan['image_binding']['baseline_build_id_sha256']:
                raise ValueError('BASELINE_OBSERVATION_ONLY')
            if item['test_type'] not in authorization['allowed_test_types']:raise ValueError('TEST_TYPE_NOT_AUTHORIZED')
            if item['rule_code'] in ('EXPORT_REMOVED','DEFAULT_VERSION_LOOKUP_LOST','VERSION_DEFINITION_REMOVED') and item['test_type'].startswith('LOADER_'):
                raise ValueError('BASELINE_CONSUMER_PROBE_REQUIRED')
            kind=item['test_type'];path=None
            if kind!='CPU_FEATURES' or plan.get('plan_revision')!=2:
                item_targets=item['expected'].get('identity_targets') or [{'sha256':item['target_sha256'],'size':item['target_size']}]
                for target in item_targets:
                    current=resolved.get(target['sha256'])
                    if current is None:raise ValueError('TARGET_INVENTORY_INCOMPLETE' if value['unreadable_files'] else 'TARGET_NOT_ON_DEVICE')
                    if phase!='admit':
                        _,fields=call(wire.IDENTITY,*binding,current)
                        require(fields.get('SHA')==target['sha256'] and fields.get('SIZE')==str(target['size']),'TARGET_CHANGED')
                path=resolved.get(item['target_sha256'])
            if phase=='admit':raise ValueError('ADMISSION_ONLY')
            if kind=='FILE_IDENTITY':
                oracle,state='IDENTITY_MATCH','NOT_REPRODUCED';why='OBSERVATION_ONLY';executed_count+=1
            elif kind=='CPU_FEATURES':
                text,_=call(wire.CPU,*binding,plan['target_arch'])
                required=item['expected']['required_features']
                oracle,state=cpu_features(text,plan['target_arch'],required)
                if plan.get('plan_revision')==2:
                    facts=cpu_facts(text,plan['target_arch'])
                    feature_results={k:'UNKNOWN' if facts.get(k) is None else 'FEATURE_PRESENT' if facts[k] else 'FEATURE_ABSENT' for k in required}
                why='CPU_EVIDENCE_INCOMPLETE' if state=='INCONCLUSIVE' else 'AUTHORIZED_OBSERVATION'
            else:
                kind=item['test_type']
                if kind in ('LOADER_RELOCATE','LOADER_RESOLVE') and not authorization.get('allow_target_resolver_code',False):
                    raise ValueError('TARGET_CODE_NONEXECUTION_UNPROVEN')
                operation=wire.LOADER_LIST if kind=='LOADER_LIST' else wire.LOADER_RELOCATE
                text,fields=call(operation,*binding,loader,path,auth.get('per_test_timeout_seconds',10))
                # Admission fields are protocol framing, not loader observations.
                trace='\n'.join(line for line in text.splitlines() if not line.startswith(('BOOT=','UID=')))
                oracle,state=classify_loader(trace,fields['_returncode'])
                from .plan_exchange import ORACLES
                if oracle not in ORACLES[kind]:oracle,state='UNCLASSIFIED','INCONCLUSIVE'
                why='AUTHORIZED_OBSERVATION' if state in ('REPRODUCED','NOT_REPRODUCED') else 'LOADER_EVIDENCE_INCOMPLETE'
        except (ValueError,SdbRuntimeError,OSError,KeyError,TypeError,UnicodeError) as exc:
            code=getattr(exc,'code',str(exc));why=code if code in REASONS else 'TRANSPORT_ERROR'
            if why in ('TRANSPORT_TIMEOUT','TRANSPORT_ERROR','TOTAL_TIME_BUDGET'):
                if item_dispatched and phase=='execute':
                    state='INCONCLUSIVE';oracle='TIMEOUT' if why in ('TRANSPORT_TIMEOUT','TOTAL_TIME_BUDGET') else 'UNCLASSIFIED'
                else:why='ADMISSION_TRANSPORT'
        hashes=[]
        for n in range(first+1,capture+1):hashes.append(digest((raw/(str(n)+'.private.json')).read_bytes()))
        evidence={'plan_id':item['plan_id'],'record_sha256':hashes,
            'prior_record_sha256':[digest((raw/(str(n)+'.private.json')).read_bytes()) for n in range(1,first+1)],'reason':why}
        evidence_file=raw/('item-'+item['plan_id']+'.private.json');private_write(evidence_file,evidence)
        value['items'].append({'plan_id':item['plan_id'],'status':state,'oracle_code':oracle,
            'reason_code':why or 'OBSERVATION_ONLY','duration_ms':min(3600000,int((time.monotonic()-begin)*1000)),
            'evidence_sha256':digest(evidence_file.read_bytes())})
        if feature_results is not None:value['items'][-1]['feature_results']=feature_results
    value['totals']=dict(Counter(i['status'] for i in value['items']));value['reason_counts']=dict(Counter(i['reason_code'] for i in value['items']))
    validate_results(value,plan);save_block(output/'device-results.json',value)
    private_write(output/'device-run-receipt.json',{'schema':'device-run-receipt/1',
        'results_sha256':digest((output/'device-results.json').read_bytes()),'exchange_sha256':block_sha(plan),
        'executed_count':executed_count,'dispatch_attempted_count':dispatch_attempts,
        'stage_reached':stage,'reason_counts':value['reason_counts'],'session_uid_class':session_class,
        'scratch_cleanup_status':'NOT_VERIFIED' if authorization and authorization.get('launch_wrapper_path') else 'NOT_APPLICABLE'})
    return value
