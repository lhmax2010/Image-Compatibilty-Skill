"""Added-stage budgets retain original interfaces and explicit partial evidence."""
from unittest.mock import patch
from test_framework import Environment


class BudgetTests(Environment):
    def test_stage_wall_and_memory_limits_are_real_and_recorded(self):
        from compat.analysis_budget import gate
        self.config['analysis']['stage_timeout_seconds']=1
        with patch('compat.analysis_budget.time.monotonic',side_effect=[0,2]),patch('compat.analysis_budget.current_rss',return_value=1):
            self.assertIsNone(gate(self.tools,'structure'))
            self.assertEqual(gate(self.tools,'structure'),'ANALYSIS_STAGE_TIMEOUT')
        with patch('compat.analysis_budget.current_rss',return_value=9_000_000_000):
            self.assertEqual(gate(self.tools,'codegen'),'ANALYSIS_RSS_BUDGET_EXCEEDED')
        self.assertEqual(self.tools.analysis_budget_reasons['structure']['ANALYSIS_STAGE_TIMEOUT'],1)

    def test_stopped_function_stage_does_not_probe_or_infer_compatibility(self):
        from compat.codegen import collect_functions
        from compat.analysis_budget import gate
        self.config['analysis']['max_rss_bytes']=1
        with patch('compat.codegen.llvm_tool') as tool:
            value=collect_functions(self.base/'absent',{},self.tools)
        tool.assert_not_called();self.assertEqual(value['status'],'PARTIAL')
        self.assertEqual(value['reason_codes'],['ANALYSIS_RSS_BUDGET_EXCEEDED'])

    def test_stopped_hashing_retains_path_and_never_claims_a_digest(self):
        from compat.rootfs_content import inventory
        self.config['analysis']['max_rss_bytes']=1
        root=self.base/'root';root.mkdir();(root/'fixture').write_bytes(b'content')
        with patch('compat.rootfs_content.hash_regular',side_effect=AssertionError('Must not hash after budget')):
            value=inventory(root,[{'path':'/fixture','type':'file','size':7}],self.tools,path_inventory_complete=True)
        self.assertEqual(value['status'],'PARTIAL');self.assertEqual(value['counts']['hashed_files'],0)
        self.assertEqual(value['counts']['unmeasured_files'],1)
        self.assertIn('ANALYSIS_RSS_BUDGET_EXCEEDED',value['reason_codes'])

    def test_original_readelf_inventory_survives_new_stage_budget(self):
        from make_structured_fixture import arm_isa_fixture
        from compat.elf import collect_elf
        from compat.analysis_budget import budget_gap
        p=self.base/'fixture';p.write_bytes(arm_isa_fixture());self.config['analysis']['max_rss_bytes']=1
        obj=collect_elf(p,'/bin/fixture',self.tools,'static')
        self.assertTrue(obj['export_inventory_complete']);self.assertTrue(obj['exports'])
        self.assertEqual(obj['structure']['status'],'PARTIAL');self.assertTrue(budget_gap(obj))
        self.assertEqual(p.read_bytes(),arm_isa_fixture())
        self.assertFalse(budget_gap({'functions':{'status':'PARTIAL','reason_codes':['UNATTRIBUTED_BYTES']}}))

    def test_budget_configuration_cannot_raise_the_ceiling(self):
        from compat.core import validate_config,InputError
        self.config['analysis']['stage_timeout_seconds']=3601
        with self.assertRaises(InputError):validate_config(self.config)
        self.config['analysis']['stage_timeout_seconds']=3600
        self.config['analysis']['max_rss_bytes']=8_000_000_001
        with self.assertRaises(InputError):validate_config(self.config)

    def test_host_tool_environment_cannot_enable_implicit_debug_network_or_external_cache(self):
        import os,sys,json
        with patch.dict(os.environ,{'DEBUGINFOD_URLS':'SYNTHETIC_NOT_A_URL','DEBUGINFOD_CACHE_PATH':'SYNTHETIC_OUTSIDE_CACHE'}):
            result=self.tools.run([sys.executable,'-c',"import os,json;print(json.dumps({k:os.environ.get(k) for k in ('DEBUGINFOD_URLS','DEBUGINFOD_CACHE_PATH')}))"])
        values=json.loads(result['stdout'])
        self.assertEqual(values['DEBUGINFOD_URLS'],'')
        self.assertTrue(__import__('pathlib').Path(values['DEBUGINFOD_CACHE_PATH']).is_relative_to(self.output))
