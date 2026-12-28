"""Original findings are retained while only new probe rows are appended."""
import copy,csv,json,contextlib,io
from collections import Counter
from unittest.mock import patch
from test_wp21_support import ReplacementFixture
from compat.analysis_detail import publish
from compat.replacement_checks import completion,run
from compat.replacement_sections import presence
class IntegrationTests(ReplacementFixture):
    def test_no_missing_evidence_status_is_misreported_complete(self):
        for state in ('MISSING','NOT_VERIFIED','PARTIAL'):
            self.assertEqual(completion(Counter({state:1})),'PARTIAL')
        self.assertEqual(completion(Counter({'NOT_EXECUTED':3})),'NOT_EXECUTED')
    def test_excluded_dimensions_keep_new_probes_not_requested(self):
        a=self.blank();a['elf_objects']=[self.object(sections=[self.section('.note.gnu.build-id')])]
        b=self.blank();b['elf_objects']=[self.object()];self.config['analysis']['modes']=['packages']
        summary,findings=run(a,b,self.config,self.output);self.assertEqual(findings,[])
        self.assertTrue(all(v['status']=='NOT_REQUESTED' for v in summary['checks'].values()))
    def test_baseline_relocation_reference_can_establish_a_linker_set_candidate(self):
        a=self.object(sections=[self.section('set_demo')]);a['relocations']={'detail_file':publish(self.tools,'relocations',{'status':'COMPLETE','records':[{'symbol':{'name':'__stop_set_demo'}}]})}
        rows,findings=presence(self.pair(a,self.object()),Counter());self.assertTrue(any(f['reason_code']=='LINKER_SET_SECTION_REMOVED' for f in findings))
    def test_real_host_workflow_append_does_not_mutate_old_core_records(self):
        import tizen_compat
        import test_framework as fixtures
        case=fixtures.EndToEndTests('test_full_offline_cli_and_reuse');case.setUp();self.addCleanup(case.doCleanups)
        first=self.base/'fresh';control=self.base/'old';second=self.base/'new'
        with patch('compat.replacement_checks.run',return_value=({'checks':{},'files':[]},[])),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            code1=tizen_compat.main(['--baseline',str(case.images/'baseline'),'--candidate',str(case.images/'candidate'),'--output',str(first)])
        with patch('compat.replacement_checks.run',return_value=({'checks':{},'files':[]},[])),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            code1=tizen_compat.main(['--reuse',str(first),'--output',str(control)])
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):code2=tizen_compat.main(['--reuse',str(first),'--output',str(second)])
        def read(root):
            with (root/'findings.csv').open(newline='') as stream:return {r['id']:tuple(r[k] for k in ('id','status','reason_code','component')) for r in csv.DictReader(stream)}
        old,new=read(control),read(second);self.assertTrue(all(new.get(key)==value for key,value in old.items()));self.assertEqual(code1,code2)
        self.assertTrue((second/'section-presence.csv').exists());summary=json.loads((second/'run-summary.json').read_text());self.assertIn('replacement_checks',summary)
    def test_runtime_observations_are_side_scoped_and_ids_do_not_collide(self):
        from compat.replacement_checks import Pair
        from compat.replacement_closure import Context
        from test_static_fixes import elf
        a=self.blank();b=self.blank();a['filesystem_path_inventory_complete']=b['filesystem_path_inventory_complete']=True
        root=elf('/bin/demo');a['elf_objects']=[root];b['elf_objects']=[dict(root)]
        summary,findings=run(a,b,self.config,self.output)
        with (self.output/'unwinder-providers.csv').open(newline='') as f:rows=list(csv.DictReader(f))
        self.assertEqual({r['side'] for r in rows},{'baseline','candidate'})
        left=Pair('/bin/demo',None,root,self.output,Context(a,b,self.config,None),'baseline').emit('DEMO',None,1)
        right=Pair('/bin/demo',None,root,self.output,Context(a,b,self.config,None),'candidate').emit('DEMO',None,1)
        self.assertNotEqual(left['id'],right['id']);self.assertEqual(left['status'],'UNKNOWN')
    def test_explicit_private_time64_import_is_a_wide_hint(self):
        from compat.replacement_modes import infer
        from test_static_fixes import elf,symbol
        self.assertEqual(infer(elf(imports=[symbol('__stat64_time64')],**{'class':'ELF32'}))['time'],'WIDE_API')
