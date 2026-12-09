"""Device risk targets, without device contact or target execution."""
import copy,json
from test_framework import Environment
import test_plan_exchange as fixtures
from test_day2_device import Transport
from compat.core import canonical,digest
from compat.plan_exchange import create_exchange,block_sha,ingest_exchange,validate_plan
from compat.device_verify import run_device


class Day3Plans(Environment):
    auth=fixtures.ExchangeTests.auth
    def manifests(self):
        obj={'path':'/usr/bin/fixture','sha256':'a'*64,'size':64,'machine':'ARM','interpreter':'/lib/fixture-loader'}
        loader={'path':'/lib/fixture-loader','sha256':'b'*64,'size':128,'machine':'ARM'}
        return {'image':{'os_version':{'BUILD_ID':['synthetic-build']}},'elf_objects':[obj,loader]}
    def row(self,reason='EXPORT_REMOVED',**kw):
        return {'id':'TC-fixture','component':'/usr/bin/fixture','reason_code':reason,'status':'INCOMPATIBLE',
                'severity':'HIGH','interface':'synthetic export',**kw}
    def generate(self,rows,**kw):
        m=self.manifests();return create_exchange(m,m,rows,created='2026-12-08T00:00:00Z',**kw)
    def execute(self,p,t=None):
        auth=self.auth(p)|{'allowed_test_types':['CPU_FEATURES','FILE_IDENTITY','LOADER_LIST','LOADER_RELOCATE'],'allow_target_resolver_code':True}
        return run_device(p,block_sha(p),auth,self.base/('attempt-'+str(len(list(self.base.glob('attempt-*'))))),phase='execute',transport=t or Transport())

    def test_export_library_only_is_identity_with_external_consumer_scope(self):
        p=self.generate([self.row(),self.row(id='TC-second')]);self.assertEqual(len(p['items']),1)
        i=p['items'][0];self.assertEqual(i['test_type'],'FILE_IDENTITY');self.assertEqual(i['category'],'EXPORT_IDENTITY')
        self.assertEqual(i['expected']['static_verdict_scope'],'EXTERNAL_BASELINE_CONSUMERS')
        self.assertFalse(any(x['test_type'].startswith('LOADER_') for x in p['items']))

    def test_unknown_consumers_spread_reasons_and_preserve_tuples_on_ingest(self):
        rows=[self.row('ALSO_UNSATISFIED_IN_BASELINE',status='UNKNOWN',kind='UNVERSIONED_IMPORT',consumer='/usr/bin/fixture',interface='AVAILABLE_SET UNVERSIONED_IMPORT synthetic')]
        p=self.generate(rows);self.assertEqual(p['items'][0]['category'],'UNKNOWN_REQUIREMENTS')
        self.assertEqual(p['items'][0]['test_type'],'LOADER_RELOCATE')
        v=self.execute(p);before=copy.deepcopy(rows);state=ingest_exchange(p,v,rows)
        self.assertEqual(rows,before);self.assertEqual(state['unknown_requirements']['resolved'],1)
        self.assertEqual(state['findings'][0]['verification_status'],'NOT_REPRODUCED')
        self.assertEqual(state['formal_compatibility'],'UNKNOWN')

    def test_unknown_library_and_version_choose_list_and_fail_is_not_resolution(self):
        for kind in ('DT_NEEDED','VERSION_NODE'):
            rows=[self.row('PROVIDER_AMBIGUOUS',status='UNKNOWN',kind=kind,consumer='/usr/bin/fixture')]
            p=self.generate(rows);self.assertEqual(p['items'][0]['test_type'],'LOADER_LIST')
            v=self.execute(p,Transport(text='fixture => not found',code=1))
            self.assertEqual(ingest_exchange(p,v,rows)['unknown_requirements']['failed'],1)

    def test_aggregated_cpu_without_profile_or_target_identity_maps_features(self):
        rows=[self.row('UNSUPPORTED_ISA_CANDIDATE',status='UNKNOWN',interface='ISA feature idiv at 1',observation_side='candidate')]
        p=self.generate(rows,candidate_features={'idiv':3,'neon':8})
        i=p['items'][0];self.assertEqual(i['category'],'CPU_REQUIREMENTS');self.assertIsNone(i['target_sha256'])
        self.assertEqual(i['expected']['required_features'],['IDIV','NEON'])
        v=self.execute(p);self.assertEqual(v['items'][0]['status'],'REPRODUCED')
        state=ingest_exchange(p,v,rows);self.assertEqual(state['findings'][0]['verification_status'],'REPRODUCED')
        self.assertEqual(state['candidate_isa']['unsupported_observed_rows'],11)

    def test_new_risk_types_and_cap_with_counted_deferrals(self):
        rows=[self.row(r,id='TC-'+r) for r in ('RELRO_REMOVED','TEXTREL_ADDED','TLS_MODEL_CHANGED','DYNAMIC_FLAGS_RISK')]
        p=self.generate(rows)
        self.assertEqual({i['rule_code']:i['test_type'] for i in p['items']},
            {'RELRO_REMOVED':'LOADER_LIST','TEXTREL_ADDED':'LOADER_RELOCATE','TLS_MODEL_CHANGED':'LOADER_RELOCATE','DYNAMIC_FLAGS_RISK':'LOADER_LIST'})
        m=self.manifests();m['elf_objects'] += [dict(m['elf_objects'][0],path='/synthetic/'+str(n),sha256=digest(str(n).encode())) for n in range(60)]
        rows=[self.row('ALSO_UNSATISFIED_IN_BASELINE',id='TC-'+str(n),status='UNKNOWN',kind='UNVERSIONED_IMPORT',consumer='/synthetic/'+str(n),component='/synthetic/'+str(n)) for n in range(60)]
        p=create_exchange(m,m,rows,candidate_features={'neon':1});validate_plan(p)
        self.assertLessEqual(len(p['items']),40);self.assertLessEqual(len(canonical(p).encode()),16384)
        self.assertLessEqual(p['selection']['by_category'].get('UNKNOWN_REQUIREMENTS',0),20)
        self.assertGreater(p['selection']['deferred_by_category']['UNKNOWN_REQUIREMENTS'],0)
        self.assertEqual(p['items'][0]['test_type'],'CPU_FEATURES')

    def test_identity_observation_is_only_static_precondition_not_risk_disproof(self):
        rows=[self.row()];p=self.generate(rows);v=self.execute(p);state=ingest_exchange(p,v,rows)
        self.assertEqual(state['findings'][0]['observation_meaning'],'STATIC_PRECONDITION_CONFIRMED')
        self.assertEqual(state['findings'][0]['static_status'],'INCOMPATIBLE')
        self.assertIn('BASELINE_CONSUMER_PROBE_DEFERRED_POST_DEMO',state['limitations'])

    def test_new_risk_ingest_means_loader_observation_only(self):
        rows=[self.row('RELRO_REMOVED',status='UNKNOWN')];p=self.generate(rows)
        v=self.execute(p);v['evidence_source']='SDB_OBSERVATION_UNATTESTED';v['attestation']='OWNER_AUTHORIZED_UNSIGNED'
        state=ingest_exchange(p,v,rows)
        self.assertEqual(state['findings'][0]['evidence_level'],'DEVICE_LOADER_OBSERVED')
        self.assertEqual(state['findings'][0]['observation_meaning'],'LOADER_OBSERVATION_ONLY_NOT_PROTECTION_OR_BEHAVIOR_PROOF')

    def test_per_feature_inconclusive_and_false_claims_are_not_success(self):
        from compat.device_verify import cpu_features
        from compat.plan_exchange import validate_results
        import base64
        text='AUXV_ELF_CLASS=1\nCPUINFO='+base64.b64encode(b'Features : synthetic\n').decode()+'\nAUXV='+base64.b64encode(b'16 0 26 0 0 0\n').decode()
        self.assertEqual(cpu_features(text,'armv7l',['FP16']),('UNCLASSIFIED','INCONCLUSIVE'))
        p=self.generate([],candidate_features={'idiv':1});v=self.execute(p)
        missing=copy.deepcopy(v);missing['items'][0].pop('feature_results')
        with self.assertRaises(ValueError):validate_results(missing,p)
        v['items'][0]['feature_results']={'IDIV':'FEATURE_PRESENT'}
        with self.assertRaises(ValueError):validate_results(v,p)

    def test_aggregate_history_is_preserved_and_bounded(self):
        p=self.generate([],candidate_features={'idiv':1});v=self.execute(p)
        first=ingest_exchange(p,v,[]);again=ingest_exchange(p,v,[],first)
        self.assertEqual(len(again['observations_history']),1)
        again['observations_history']=[{}]*100
        with self.assertRaisesRegex(ValueError,'VERIFICATION_HISTORY_BUDGET_EXCEEDED'):ingest_exchange(p,v,[],again)

    def test_all_source_tuple_members_are_bound_without_redundant_item_hashes(self):
        rows=[self.row(),self.row(id='TC-other')];p=self.generate(rows);v=self.execute(p)
        self.assertNotIn('finding_ref',p['items'][0])
        changed=copy.deepcopy(rows);changed[1]['id']='TC-changed'
        with self.assertRaisesRegex(ValueError,'EXCHANGE_SOURCE_IDENTITY_MISMATCH'):ingest_exchange(p,v,changed)

    def test_historical_library_loader_plan_is_readable_but_not_executed(self):
        from compat.plan_exchange import legacy_create_exchange
        m=self.manifests();p=legacy_create_exchange(m,m,[self.row()]);transport=Transport()
        result=self.execute(p,transport)
        self.assertEqual(result['reason_counts'],{'BASELINE_CONSUMER_PROBE_REQUIRED':1})
        self.assertNotIn('LOADER_RELOCATE',transport.calls)

    def test_partial_composite_features_cannot_claim_instruction_failure(self):
        import base64
        from compat.device_verify import cpu_features
        for feature,h,h2 in (('IDIV',1<<17,0),('CRYPTO',0,1)):
            text='AUXV_ELF_CLASS=1\nCPUINFO='+base64.b64encode(b'Features : synthetic\n').decode()+'\nAUXV='+base64.b64encode(('16 '+str(h)+' 26 '+str(h2)+' 0 0\n').encode()).decode()
            self.assertEqual(cpu_features(text,'armv7l',[feature]),('UNCLASSIFIED','INCONCLUSIVE'))
