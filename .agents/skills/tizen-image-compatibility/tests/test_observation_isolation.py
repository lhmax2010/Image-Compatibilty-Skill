"""Optional table failures never replace original results or CI behavior."""
import copy,json,shutil
from types import SimpleNamespace
from unittest.mock import patch
from test_framework import Environment,create,main
from compat import observation_reports as observations
from compat.artifacts import OBSERVATION_ARTIFACTS,load_integrity

class IsolationTests(Environment):
    def test_registry_contains_only_all_nineteen_owned_observation_csvs(self):
        names=[p for writer in observations.WRITERS for p in observations.WRITER_FILES[writer]]
        self.assertEqual(len(names),len(set(names)));self.assertEqual(set(names),OBSERVATION_ARTIFACTS)

    def test_writer_failure_discards_complete_and_partial_tables_and_continues(self):
        result={'findings':[{'id':'F1','status':'INCOMPATIBLE','reason_code':'FIXTURE','component':'/fixture'}],'status':'INCOMPATIBLE'}
        before=copy.deepcopy(result);(self.output/'findings.csv').write_bytes(b'original core')
        artifacts={'findings.csv':{'fixture':'preserved'}}
        def broken(output,a,b,r,config,pending):
            observations.emit(output,'export-compatibility-observations.csv',iter([{'status':'OBSERVATION'}]),config,pending)
            (output/'import-requirements.csv').write_bytes(b'partial')
            raise RuntimeError('sensitive fixture text must not be relayed')
        from compat.external_referral import write as good
        modules={'.symbol_views':SimpleNamespace(write=broken),'.external_referral':SimpleNamespace(write=good)}
        with patch.object(observations,'WRITERS',('symbol_views','external_referral')),patch.object(observations,'import_module',side_effect=lambda name,package:modules[name]):
            reports=observations.write(self.output,self.blank(),self.blank(),result,self.config,artifacts)
        failure=reports['symbol_views'];self.assertEqual(failure['status'],'FAILED')
        self.assertEqual((failure['reason_code'],failure['exception_class'],failure['cleanup_status']),('OBSERVATION_WRITER_FAILED','RuntimeError','VERIFIED'))
        self.assertEqual(failure['files'],{});self.assertEqual(result,before)
        for name in observations.WRITER_FILES['symbol_views']:self.assertFalse((self.output/name).exists());self.assertNotIn(name,artifacts)
        self.assertEqual((self.output/'findings.csv').read_bytes(),b'original core');self.assertEqual(artifacts['findings.csv'],{'fixture':'preserved'})
        self.assertIn('external-referrals.csv',artifacts);self.assertTrue((self.output/'external-referrals.csv').is_file())
        self.assertIn('RuntimeError','\n'.join(observations.markdown(reports)))
        self.assertNotIn('sensitive fixture',json.dumps(reports))

    def test_cli_exit_findings_and_original_headlines_survive_optional_failure(self):
        if not shutil.which('gcc') or not shutil.which('readelf'):self.skipTest('HOST_C_FIXTURE_REQUIRES_GCC_AND_READELF')
        inputs=self.base/'inputs';inputs.mkdir();create(inputs)
        def run(output):return main(['--baseline',str(inputs/'baseline'),'--candidate',str(inputs/'candidate'),'--mode','static','--output',str(output)])
        control=self.base/'control';code=run(control)
        def broken(output,a,b,r,config,pending):
            observations.emit(output,'export-compatibility-observations.csv',iter([{'status':'OBSERVATION'}]),config,pending)
            (output/'import-requirements.csv').write_bytes(b'partial')
            raise ValueError('sensitive fixture')
        with patch('compat.symbol_views.write',side_effect=broken):failed_code=run(self.output)
        self.assertEqual((code,failed_code),(1,1))
        self.assertEqual((control/'findings.csv').read_bytes(),(self.output/'findings.csv').read_bytes())
        old=json.loads((control/'run-summary.json').read_text());new=json.loads((self.output/'run-summary.json').read_text())
        for key in ('finding_counts','execution_status','compatibility_status','coverage_status','report_status','quality_gate'):self.assertEqual(old.get(key),new.get(key),key)
        self.assertEqual(new['report_status'],'COMPLETE');self.assertEqual(new['observation_reports']['symbol_views']['status'],'FAILED')
        ledger=load_integrity(self.output,new['artifact_integrity'])
        for name in observations.WRITER_FILES['symbol_views']:self.assertNotIn(name,ledger);self.assertFalse((self.output/name).exists())
        self.assertIn('OBSERVATION_WRITER_FAILED',(self.output/'summary.md').read_text())
        self.assertTrue((self.output/'static-toolchain-matrix.csv').exists())

    def test_disabled_csv_writer_exception_is_also_isolated(self):
        self.config['report']['csv']=False
        with patch.object(observations,'WRITERS',('symbol_views',)),patch.object(observations,'import_module',side_effect=OSError('fixture')):
            reports=observations.write(self.output,self.blank(),self.blank(),{},self.config,None)
        self.assertEqual(reports['symbol_views']['status'],'FAILED');self.assertEqual(reports['symbol_views']['files'],{})

    def test_keyboard_interrupt_is_not_swallowed_as_optional_failure(self):
        with patch.object(observations,'WRITERS',('symbol_views',)),patch.object(observations,'import_module',side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):observations.write(self.output,self.blank(),self.blank(),{},self.config,{})
