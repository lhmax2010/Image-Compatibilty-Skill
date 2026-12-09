"""Finding-scoped device plans and separate, explicitly reviewed observations.

Plans never rewrite static findings and never authorize execution. Device dispatch
delegates to the existing frozen-bundle/SDB authorization workflow.
"""
from collections import Counter
import time
from .analysis_detail import publish,read_detail,_record
from .core import canonical,digest,InputError
from .core import finding

SCHEMA='tizen-finding-verification-plan/1'
RULES={'UNSUPPORTED_ISA_CANDIDATE':'ISA','LOADER_RELOCATION_UNSUPPORTED':'RELR',
       'LOADER_RELOCATION_CAPABILITY_UNKNOWN':'RELR','TEXTREL_ADDED':'TEXTREL',
       'IRELATIVE_ADDED':'IFUNC','COPY_RELOC_SIZE_CHANGED':'COPY',
       'DEFAULT_VERSION_LOOKUP_LOST':'DEFAULT_VERSION','DYNAMIC_LOAD_INTERFACE_OBSERVED':'DYNAMIC_LOADING'}


def dynamic_loading_observations(a,b,repository=None):
    rows=[];owners={}
    if repository:
        for pair in repository['elf_pairs']:
            keys=sorted({pair.get(side+'_package_id') for side in ('baseline','candidate') if pair.get(side+'_package_id')})
            for side in ('baseline','candidate'):
                if pair.get(side+'_object'):owners[side,pair[side+'_object']]=(pair['component'],keys)
    for side,manifest in (('baseline',a),('candidate',b)):
        for obj in manifest.get('elf_objects',[]):
            names=sorted({s.get('base_name',s.get('name')) for s in obj.get('imports',[])}&
                         {'dlopen','dlmopen','g_module_open'})
            if not names:continue
            component,packages=owners.get((side,obj['path']),(obj['path'],[]))
            row=finding('linking',component,'dynamic loading coverage '+side,None,
                {'observed_apis':names,'source_sha256':obj.get('sha256')},'UNKNOWN','MEDIUM',
                'dynamic symbol inventory; runtime-loaded paths and scopes are unknown',
                reason_code='DYNAMIC_LOAD_INTERFACE_OBSERVED',
                impact='Imports indicate a possible dynamic-loading path; static dependencies do not cover every runtime load.')
            row.update(analysis_origin='verification_plan_v1_4',observation_side=side)
            if repository:row['package_ids']=packages
            rows.append(row)
    return rows


def image_identity(manifest):
    image=manifest.get('image',{})
    values={key:image[key] for key in ('name','toolchain','architecture','os_version','kernel_version','scope','profile') if key in image}
    return {'sha256':digest(canonical(values).encode()),'declared':values,
            'status':'STATIC_INPUT_IDENTITY','runtime_environment_id':None}


def generate(a,b,findings,tools,*,repository=None,max_plans=10000):
    from .resources import paired_objects
    if type(max_plans) is not int or not 1<=max_plans<=100000:raise InputError('Invalid verification plan budget')
    start=time.monotonic();objects={};pages=[];pending=[];counts=Counter();categories=Counter()
    for component,left,right in paired_objects(a,b,repository):
        for side,obj in (('baseline',left),('candidate',right)):
            if obj:
                objects[side,component]=obj;objects[side,obj['path']]=obj
    identity=image_identity(b)
    def flush():
        if not pending:return
        detail={'format':SCHEMA,'status':'COMPLETE','records':list(pending),'reason_codes':[],
                'counts':{'plans':len(pending)}}
        pages.append(publish(tools,'structure',detail));pending.clear()
        if detail['status']!='COMPLETE':counts['detail_pages_incomplete']+=1
    for row in findings:
        code=row.get('reason_code');category=RULES.get(code)
        if category is None:continue
        counts['eligible_findings']+=1
        if counts['plans']>=max_plans:counts['omitted']+=1;continue
        obj=objects.get(('candidate',row['component']),{})
        missing=['OWNER_EXECUTION_AUTHORIZATION','FROZEN_PROBE_AND_ORACLE','TARGET_ENVIRONMENT_ATTESTATION']
        if not obj.get('sha256'):missing.append('TARGET_OBJECT_SHA256_UNAVAILABLE')
        basis={'schema':SCHEMA,'finding_ids':[row['id']],'category':category,'source_reason':code,
               'target_image':identity,'target_object':{'path':obj.get('path',row['component']),'sha256':obj.get('sha256')},
               'observation_side':row.get('observation_side','baseline')}
        plan=basis|{'plan_id':'VP-'+digest(canonical(basis).encode())[:24],
             'mode':'PLAN_ONLY','state':'NOT_EXECUTED','risk_state':'POTENTIAL_RISK',
             'missing_preconditions':missing,'required_environment':'OWNER_AUTHORIZED_DEVICE',
             'oracle':{'status':'NOT_CONFIGURED','required':'Reviewed frozen probe exercises this risk with explicit expected exit/output/binding'},
             'execution_entrypoint':'runtime_workflow.py run --config <reviewed-config> --output <new-output> --execute',
             'formal_compatibility':'UNKNOWN'}
        pending.append(plan);counts['plans']+=1;categories[category]+=1
        if len(pending)>=100:flush()
    from .dlopen_hints import collect as dynamic_hints
    hints=dynamic_hints(a,b,repository,limit=min(max_plans,10000));covered=0
    existing_dynamic={(f['component'],f.get('observation_side','baseline')) for f in findings if f.get('reason_code')=='DYNAMIC_LOAD_INTERFACE_OBSERVED'}
    for hint in hints['records']:
        if hint['kind']=='DLOPEN_IMPORT_HINT' and (hint['component'],hint['side']) in existing_dynamic:
            covered+=1;continue
        if counts['plans']>=max_plans:counts['hint_plans_omitted']+=1;continue
        basis={'schema':SCHEMA,'finding_ids':[],'category':'DYNAMIC_LOADING_HINT','source_reason':hint['kind'],
               'target_image':image_identity(a if hint['side']=='baseline' else b),
               'target_object':{'path':hint['component'],'sha256':hint['target_sha256']},'observation_side':hint['side'],'hint':hint}
        pending.append(basis|{'plan_id':'VP-'+digest(canonical(basis).encode())[:24], 'mode':'PLAN_ONLY','state':'NOT_EXECUTED',
            'risk_state':'UNVERIFIED_HINT','runtime_dispatch_allowed':False,
            'missing_preconditions':['OWNER_EXECUTION_AUTHORIZATION','REVIEWED_FROZEN_DYNAMIC_LOADING_PROBE','ACTUAL_PROVIDER_AND_NAMESPACE'],
            'required_environment':'OWNER_AUTHORIZED_DEVICE','oracle':{'status':'NOT_CONFIGURED'},'formal_compatibility':'UNKNOWN'})
        if not hint['target_sha256']:pending[-1]['missing_preconditions'].append('TARGET_OBJECT_SHA256_UNAVAILABLE')
        counts['plans']+=1;counts['hint_plans']+=1;categories['DYNAMIC_LOADING_HINT']+=1
        if len(pending)>=100:flush()
    flush();reasons=[]
    if counts['omitted']:reasons.append('VERIFICATION_PLAN_BUDGET_EXCEEDED')
    if hints['deferred'] or hints['oversized_configs'] or hints['unavailable_config_texts'] or counts['hint_plans_omitted']:reasons.append('DYNAMIC_LOADING_HINT_BUDGET_EXCEEDED')
    if counts['detail_pages_incomplete']:reasons.append('VERIFICATION_PLAN_DETAIL_INCOMPLETE')
    result={'schema':SCHEMA,'status':'PARTIAL' if reasons else 'COMPLETE' if counts['plans'] else 'NOT_APPLICABLE',
            'reason_codes':reasons,'mode':'PLAN_ONLY','detail_files':pages,
            'counts':dict(counts)|{'by_category':dict(categories),'by_state':{'NOT_EXECUTED':counts['plans']}},
            'formal_compatibility':'UNKNOWN','target_executions':0,
            'dynamic_loading_hints':{k:v for k,v in hints.items() if k!='records'}|{'covered_by_existing_plan':covered}}
    _record(tools,'verification_plans',start,result['status'])
    return result


def read_plans(root,summary):
    if summary.get('schema')!=SCHEMA:raise InputError('Invalid finding verification plan schema')
    for ref in summary.get('detail_files',[]):
        detail=read_detail(root,ref)
        if detail.get('format')!=SCHEMA:raise InputError('Invalid finding verification detail format')
        yield from detail.get('records',[])


def write_csv(root,summary,artifacts=None):
    from .structured_report import gzip_csv
    columns=('plan_id','finding_ids','category','source_reason','state','mode','target_object','target_image',
             'oracle','missing_preconditions','formal_compatibility')
    return gzip_csv(root,'verification-plans.csv.gz',columns,
        lambda:([row.get(key) for key in columns] for row in read_plans(root,summary)),artifacts)


def index_plans(store,summary):
    from .report_store import pack
    for row in read_plans(store.source,summary):
        store.check()
        store.db.execute('INSERT INTO verification_plans VALUES(?,?,?)',
                         (row['plan_id'],pack(row),digest(canonical(row).encode())))
        for ident in row['finding_ids']:
            if not store.db.execute('SELECT 1 FROM findings WHERE id=?',(ident,)).fetchone():
                raise InputError('VERIFICATION_PLAN_FINDING_REFERENCE_MISSING')
            store.db.execute('INSERT INTO verification_plan_findings VALUES(?,?)',(row['plan_id'],ident))


def dispatch(plan,config,output,*,execute=False,admit=False):
    """No device access without explicit flags; F-18 still gates real dispatch."""
    if not execute and not admit:
        return {'plan_id':plan['plan_id'],'state':'NOT_EXECUTED','reason_code':'PLAN_ONLY','target_executions':0}
    if plan.get('runtime_dispatch_allowed') is False:raise InputError('HINT_REQUIRES_REVIEWED_FROZEN_PROBE')
    binding=config.get('verification_plan_binding',{})
    if (binding.get('plan_id')!=plan['plan_id'] or not plan['target_object'].get('sha256')
            or binding.get('target_object_sha256')!=plan['target_object']['sha256']
            or not isinstance(binding.get('review_basis'),str) or not binding['review_basis']):
        raise InputError('VERIFICATION_PLAN_BINDING_REQUIRED')
    if config.get('static_analysis') or config.get('build_reports'):
        raise InputError('Finding verification cannot rebuild or rerun static collection')
    from runtime_workflow import prepare,run
    prepared,schedule=prepare(config)
    expected=plan['target_image']['declared'].get('os_version',{}).get('BUILD_ID',[])
    expected=[expected] if isinstance(expected,str) else expected
    for test,enrollment,artifact,bundle in schedule:
        # Distinct profiles and release variants are never silently substituted.
        if not expected or enrollment['build_id'] not in expected:
            raise InputError('VERIFICATION_TARGET_IMAGE_NOT_ATTESTED')
        if artifact['artifact_id']!=binding.get('artifact_id'):
            raise InputError('VERIFICATION_ARTIFACT_NOT_BOUND')
        identity=artifact.get('sha256');files=artifact.get('files',[])
        hashes={identity}
        if isinstance(files,list):hashes.update(item.get('sha256') for item in files if isinstance(item,dict))
        elif isinstance(files,dict):hashes.update(value for value in files.values() if isinstance(value,str))
        if plan['target_object']['sha256'] not in hashes:
            raise InputError('VERIFICATION_OBJECT_NOT_IN_FROZEN_BUNDLE')
    code=run(config,output,admit=admit,execute=execute)
    return {'plan_id':plan['plan_id'],'state':'POTENTIAL_RISK' if execute else 'NOT_EXECUTED',
            'exit_code':code,'reason_code':'INDEPENDENT_RESULT_REVIEW_REQUIRED','formal_compatibility':'UNKNOWN'}


def ingest(plan,receipt,*,receipt_sha256,review=None):
    """A reviewed sidecar observation is never a static or product verdict."""
    result={'plan_id':plan['plan_id'],'finding_ids':list(plan['finding_ids']),
            'state':'POTENTIAL_RISK','formal_compatibility':'UNKNOWN','receipt_sha256':receipt_sha256,
            'reason_code':'UNTRUSTED_RUNTIME_RECEIPT','original_finding_unchanged':True}
    from .runtime_plan import sha
    if not sha(receipt_sha256) or not sha(plan['target_object'].get('sha256')):return result
    if not review or (review.get('plan_id'),review.get('receipt_sha256'),review.get('target_object_sha256'))!=(
            plan['plan_id'],receipt_sha256,plan['target_object']['sha256']) or not review.get('basis'):return result
    if receipt.get('target_process_cleanup_status')!='VERIFIED':
        return result|{'reason_code':'TARGET_PROCESS_PROOF_NOT_VERIFIED'}
    image=plan['target_image']['declared'];builds=image.get('os_version',{}).get('BUILD_ID',[])
    builds=[builds] if isinstance(builds,str) else builds
    if (review.get('expected_image_sha256')!=plan['target_image']['sha256'] or not builds
            or receipt.get('build_id') not in builds or not image.get('profile')
            or receipt.get('profile')!=image['profile'] or receipt.get('scope') not in ('SR_RUNTIME','SR_HEADED_RUNTIME')):
        return result|{'reason_code':'RUNTIME_PROFILE_IDENTITY_NOT_VERIFIED'}
    # Do not trust a controller's cleanup string. The owner must separately
    # review the exact independent supervisor payload and its identity binding.
    proof=receipt.get('independent_target_proof')
    if (not isinstance(proof,dict) or review.get('independent_proof_sha256')!=digest(canonical(proof).encode())
            or proof.get('schema')!='tizen-reviewed-target-exit/1'
            or not sha(receipt.get('artifact_sha256')) or proof.get('artifact_sha256')!=receipt['artifact_sha256']
            or proof.get('attempt_id')!=receipt.get('attempt_id') or not proof.get('attempt_id')
            or proof.get('environment_id')!=receipt.get('environment_id') or not proof.get('environment_id')
            or proof.get('boot_id')!=receipt.get('boot_id') or not proof.get('boot_id')
            or proof.get('observed_running') is not True or proof.get('members_after')!=[]
            or proof.get('scope_released') is not True or proof.get('directory_removed') is not True):
        return result|{'reason_code':'INDEPENDENT_TARGET_PROOF_UNTRUSTED'}
    pid,start=proof.get('pid'),proof.get('starttime')
    if (type(pid) is not int or pid<=0 or type(start) is not int or start<=0
            or type(proof.get('cgroup_inode')) is not int or proof['cgroup_inode']<=0
            or not isinstance(proof.get('cgroup'),str) or not proof['cgroup'].startswith('/')
            or proof.get('observed_members')!=[{'pid':pid,'starttime':start}]
            or not proof.get('observer_identity') or proof['observer_identity']==proof.get('controller_identity')):
        return result|{'reason_code':'INDEPENDENT_TARGET_IDENTITY_INCOMPLETE'}
    if (receipt.get('admission_status')!='VERIFIED' or receipt.get('deployment_status')!='VERIFIED'
            or receipt.get('target_cleanup_status')!='VERIFIED' or receipt.get('execution_status')!='EXITED'):
        return result|{'reason_code':'RUNTIME_STAGES_INCOMPLETE'}
    actual={receipt.get('artifact_sha256')}
    actual.update(row.get('sha256') for row in receipt.get('loader',{}).get('files',[]) if isinstance(row,dict))
    if plan['target_object']['sha256'] not in actual:
        return result|{'reason_code':'RUNTIME_OBJECT_IDENTITY_MISMATCH'}
    decision=review.get('observation_decision')
    if decision not in ('REPRODUCED','NOT_REPRODUCED'):
        return result|{'reason_code':'REPRODUCTION_ORACLE_NOT_REVIEWED'}
    return result|{'state':decision,'reason_code':'OWNER_REVIEWED_PROFILE_SCOPED_OBSERVATION',
                  'observed_scope':receipt['scope'],'observed_build_id':receipt['build_id'],'observed_profile':receipt['profile'],
                  'review_basis':review['basis'],'trust_scope':'Explicit owner review of pinned observation and independent proof; not a product certification.'}
