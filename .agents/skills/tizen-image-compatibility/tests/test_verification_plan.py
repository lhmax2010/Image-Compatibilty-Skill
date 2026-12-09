"""Finding-derived plans do not dispatch or rewrite static evidence."""
import copy
from unittest.mock import patch
from test_framework import Environment


class VerificationPlanTests(Environment):
    def fixtures(self):
        from compat.core import finding
        obj={'path':'/lib/fixture.so','sha256':'a'*64,'imports':[{'name':'dlopen'}]}
        a=self.blank()|{'elf_objects':[obj]};b=copy.deepcopy(a)
        row=finding('elf',obj['path'],'ISA feature idiv',None,{'feature':'idiv'},'UNKNOWN','HIGH',
                    reason_code='UNSUPPORTED_ISA_CANDIDATE')
        return a,b,[row]

    def test_stable_plan_preserves_findings_and_binds_object_bytes_without_execution(self):
        from compat.verification_plan import generate,read_plans
        a,b,rows=self.fixtures();snapshot=copy.deepcopy((a,b,rows))
        summary=generate(a,b,rows,self.tools)
        all_plans=list(read_plans(self.output,summary));plans=[p for p in all_plans if p['finding_ids']]
        self.assertEqual(len(plans),1);self.assertEqual(len(all_plans),3)
        self.assertTrue(all(p['runtime_dispatch_allowed'] is False for p in all_plans if not p['finding_ids']))
        item=plans[0]
        self.assertEqual(item['state'],'NOT_EXECUTED');self.assertEqual(item['risk_state'],'POTENTIAL_RISK')
        self.assertEqual(item['target_object']['sha256'],'a'*64)
        self.assertEqual(item['finding_ids'],[rows[0]['id']])
        self.assertEqual((a,b,rows),snapshot)
        self.assertEqual(generate(a,b,rows,self.tools)['detail_files'],summary['detail_files'])
        b['elf_objects'][0]['sha256']='b'*64
        other=list(read_plans(self.output,generate(a,b,rows,self.tools)))[0]
        self.assertNotEqual(item['plan_id'],other['plan_id'])

    def test_rule_families_and_missing_identity_never_earn_a_runtime_pass(self):
        from compat.verification_plan import generate,read_plans,RULES
        from compat.core import finding
        a,b,_=self.fixtures();b['elf_objects'][0].pop('sha256')
        rows=[finding('linking','/lib/fixture.so',code,None,None,'UNKNOWN',reason_code=code) for code in RULES]
        summary=generate(a,b,rows,self.tools);plans=list(read_plans(self.output,summary))
        self.assertEqual(len([p for p in plans if p['finding_ids']]),len(rows));self.assertEqual(len(plans),len(rows)+1)
        self.assertTrue(all(p['state']=='NOT_EXECUTED' for p in plans))
        self.assertTrue(all('TARGET_OBJECT_SHA256_UNAVAILABLE' in p['missing_preconditions'] for p in plans))
        self.assertEqual(summary['counts']['by_state'],{'NOT_EXECUTED':len(plans)})

    def test_budget_is_explicit_and_does_not_drop_original_findings(self):
        from compat.verification_plan import generate,read_plans
        a,b,rows=self.fixtures();rows+=copy.deepcopy(rows)
        rows[1]['id']='TC-second';snapshot=copy.deepcopy(rows)
        summary=generate(a,b,rows,self.tools,max_plans=1)
        self.assertEqual(summary['status'],'PARTIAL');self.assertEqual(summary['counts']['omitted'],1)
        self.assertEqual(len(list(read_plans(self.output,summary))),1);self.assertEqual(rows,snapshot)

    def test_config_cannot_enable_dispatch_and_default_bridge_is_plan_only(self):
        from compat.verification_plan import dispatch
        a,b,rows=self.fixtures()
        from compat.verification_plan import generate,read_plans
        plan=list(read_plans(self.output,generate(a,b,rows,self.tools)))[0]
        config={'execute':True}
        with patch('runtime_workflow.run') as run:
            result=dispatch(plan,config,self.base/'device')
        self.assertEqual(result['state'],'NOT_EXECUTED');run.assert_not_called()

    def test_forged_or_unreviewed_receipt_cannot_close_a_risk(self):
        from compat.verification_plan import generate,read_plans,ingest
        a,b,rows=self.fixtures();plan=list(read_plans(self.output,generate(a,b,rows,self.tools)))[0]
        receipt={'result':'OBSERVED_SUCCESS','target_cleanup_status':'VERIFIED','behavior_match':True}
        result=ingest(plan,receipt,receipt_sha256='c'*64,review=None)
        self.assertEqual(result['state'],'POTENTIAL_RISK')
        self.assertEqual(result['formal_compatibility'],'UNKNOWN')
        self.assertEqual(result['reason_code'],'UNTRUSTED_RUNTIME_RECEIPT')

    def test_reviewed_observation_without_independent_target_proof_stays_potential(self):
        from compat.verification_plan import generate,read_plans,ingest
        a,b,rows=self.fixtures();plan=list(read_plans(self.output,generate(a,b,rows,self.tools)))[0]
        receipt={'result':'OBSERVED_SUCCESS','target_process_cleanup_status':'NOT_VERIFIED'}
        review={'plan_id':plan['plan_id'],'receipt_sha256':'c'*64,'basis':'Synthetic review fixture',
                'target_object_sha256':plan['target_object']['sha256']}
        result=ingest(plan,receipt,receipt_sha256='c'*64,review=review)
        self.assertEqual(result['state'],'POTENTIAL_RISK')
        self.assertEqual(result['reason_code'],'TARGET_PROCESS_PROOF_NOT_VERIFIED')

    def test_reviewed_pinned_supervisor_and_oracle_are_profile_observations_only(self):
        from compat.verification_plan import generate,read_plans,ingest
        from compat.core import canonical,digest
        a,b,rows=self.fixtures();b['image'].update(profile='synthetic-profile',os_version={'BUILD_ID':['synthetic-build']})
        plan=list(read_plans(self.output,generate(a,b,rows,self.tools)))[0]
        proof={'schema':'tizen-reviewed-target-exit/1','attempt_id':'synthetic-attempt','environment_id':'synthetic-environment',
               'boot_id':'synthetic-boot','pid':100,'starttime':200,'cgroup':'/synthetic-scope','cgroup_inode':300,
               'observed_members':[{'pid':100,'starttime':200}],'observed_running':True,'members_after':[],
               'scope_released':True,'directory_removed':True,'observer_identity':'independent-fixture',
               'controller_identity':'controller-fixture'}
        proof['artifact_sha256']='a'*64
        receipt={'attempt_id':proof['attempt_id'],'environment_id':proof['environment_id'],'boot_id':proof['boot_id'],
                 'independent_target_proof':proof,'target_process_cleanup_status':'VERIFIED','admission_status':'VERIFIED',
                 'deployment_status':'VERIFIED','target_cleanup_status':'VERIFIED','execution_status':'EXITED','artifact_sha256':'a'*64}
        receipt.update(build_id='synthetic-build',profile='synthetic-profile',scope='SR_RUNTIME')
        review={'plan_id':plan['plan_id'],'receipt_sha256':'c'*64,'basis':'Synthetic independent review, not an actual device',
                'target_object_sha256':'a'*64,'independent_proof_sha256':digest(canonical(proof).encode())}
        review['expected_image_sha256']=plan['target_image']['sha256']
        for decision in ('REPRODUCED','NOT_REPRODUCED'):
            result=ingest(plan,receipt,receipt_sha256='c'*64,review=review|{'observation_decision':decision})
            self.assertEqual(result['state'],decision);self.assertEqual(result['formal_compatibility'],'UNKNOWN')
        proof['members_after']=[100]
        result=ingest(plan,receipt,receipt_sha256='c'*64,review=review|{'observation_decision':'NOT_REPRODUCED'})
        self.assertEqual(result['state'],'POTENTIAL_RISK')

    def test_cli_ingest_retains_raw_receipt_and_original_report_with_no_dispatch(self):
        import json,contextlib,io
        from compat.core import write_json
        from compat.verification_plan import generate,read_plans,write_csv
        from verification_plan import main
        a,b,rows=self.fixtures();summary=generate(a,b,rows,self.tools)
        write_json(self.output/'verification-plans.json',summary)
        plan=list(read_plans(self.output,summary))[0];receipt=self.base/'receipt.json'
        receipt.write_text('{"result":"OBSERVED_SUCCESS"}')
        before={str(p.relative_to(self.output)):p.read_bytes() for p in self.output.rglob('*') if p.is_file()}
        out=self.base/'observation'
        with patch('runtime_workflow.run') as run,contextlib.redirect_stdout(io.StringIO()):
            code=main(['ingest','--report',str(self.output),'--plan-id',plan['plan_id'],
                       '--receipt',str(receipt),'--output',str(out)])
        self.assertEqual(code,3);run.assert_not_called()
        result=json.loads((out/'verification-observation.json').read_text())
        self.assertEqual(result['state'],'POTENTIAL_RISK')
        self.assertEqual((out/'evidence/runtime-receipt.json').read_bytes(),receipt.read_bytes())
        self.assertEqual(before,{str(p.relative_to(self.output)):p.read_bytes() for p in self.output.rglob('*') if p.is_file()})
        self.assertEqual(write_csv(self.output,summary,self.tools.artifact_integrity),3)

    def test_sqlite_plan_links_preserve_original_finding_identity(self):
        from compat.verification_plan import generate,index_plans
        from compat.report_store import Store,unpack
        a,b,rows=self.fixtures();summary=generate(a,b,rows,self.tools)
        out=self.base/'indexed';out.mkdir();store=Store(out,self.output,lambda:None)
        try:
            store._finding(rows[0]);index_plans(store,summary)
            pair=store.db.execute('SELECT plan_id,finding_id FROM verification_plan_findings').fetchone()
            self.assertEqual(pair['finding_id'],rows[0]['id'])
            record=unpack(store.db.execute('SELECT payload FROM verification_plans').fetchone()[0])
            self.assertEqual(record['state'],'NOT_EXECUTED')
            self.assertEqual(store.db.execute('PRAGMA foreign_key_check').fetchall(),[])
        finally:store.db.close()
