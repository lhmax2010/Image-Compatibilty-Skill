"""Count-only native review does not deserialize findings or expose names."""
import json
from test_framework import Environment
from compat.core import InputError


class LayerSummaryTests(Environment):
    def test_all_demo_layers_keep_counts_without_names_or_raw_paths(self):
        from compat.layer_summary import summarize
        value={'verdicts':{'prebuilt_binary_risk':{'status':'RISK_OBSERVED','incompatible_exports':3},
            'candidate_self_consistency':{'status':'UNKNOWN','failed':0,'satisfied':4,'unknown':2}},
            'structure':{'baseline':{'section_count':3,'program_header_count':2,
            'sections_by_category':{'text':1,'OTHER_CUSTOM':2},'programs_by_type':{'LOAD':1,'GNU_STACK':1}}},
            'functions':{'baseline':{'counts':{'decoded_bytes':4},'synthetic_fixture_objects':1}},
            'arm_attributes':{'baseline':{'objects_with_attributes':2,'by_key':{'Tag_ABI_enum_size':2}}},
            'verification_plans':{'counts':{'plans':1,'by_state':{'NOT_EXECUTED':1},'by_category':{'ISA':1}}},
            'native_component':'private-fixture','loader_profile':{'baseline':{'config':{'configured_cache_dirs':['/private-fixture']}}}}
        result=summarize(value)
        self.assertEqual(result['structure']['baseline']['section_count'],3)
        self.assertEqual(result['verdicts']['prebuilt_binary_risk']['incompatible_exports'],3)
        self.assertEqual(result['verdicts']['candidate_self_consistency']['unknown'],2)
        self.assertEqual(result['functions']['baseline']['synthetic_fixture_objects'],1)
        self.assertEqual(result['arm_attributes']['baseline']['by_key']['Tag_ABI_enum_size'],2)
        self.assertNotIn('private-fixture',json.dumps(result))
    def test_fixed_layers_counts_only_and_missing_layers_are_not_executed(self):
        from compat.layer_summary import summarize
        value={'finding_counts':{'INCOMPATIBLE':3},'structure':{'baseline':{'objects':2,'by_status':{'COMPLETE':2}}},
               'measurements':{'baseline':{'structure':{'wall_seconds':1.25,'process_peak_rss_bytes':12}}},
               'native_name':'private-fixture','high_risk_findings':[{'component':'private-fixture'}]}
        result=summarize(value)
        self.assertEqual(result['structure']['baseline']['objects'],2)
        self.assertEqual(result['functions']['status'],'NOT_EXECUTED')
        self.assertNotIn('private-fixture',json.dumps(result))
        self.assertNotIn('high_risk_findings',result)

    def test_reader_is_bounded_and_never_opens_manifest_or_results(self):
        from compat.layer_summary import read_summary
        path=self.output/'run-summary.json';path.write_text('{"finding_counts":{"UNKNOWN":4}}')
        (self.output/'results.json').write_text('not JSON')
        self.assertEqual(read_summary(self.output)['finding_counts']['UNKNOWN'],4)
        with self.assertRaisesRegex(InputError,'LAYER_SUMMARY_BUDGET_EXCEEDED'):read_summary(self.output,limit=8)

    def test_budget_measurements_and_exact_exchange_block_without_private_names(self):
        import contextlib,io,hashlib,os
        from unittest.mock import patch
        from compat.layer_summary import summarize,read_summary
        from analysis_summary import main
        from compat.plan_exchange import create_exchange,save_block
        value={'measurements':{'baseline':{'functions':{'wall_seconds':2,'budget_reason_counts':{'ANALYSIS_STAGE_TIMEOUT':1},
            'budget_limit_seconds':3,'rss_limit_bytes':8000000000}}},
            'functions':{'function_layer':{'status':'PARTIAL','D':None,'A':0}},
            'build_evidence':{'factors':{'TOOLCHAIN':{'status':'OBSERVED_DIFFERENCE'}}}}
        result=summarize(value)
        self.assertEqual(result['measurements']['baseline']['functions']['budget_reason_counts'],{'ANALYSIS_STAGE_TIMEOUT':1})
        self.assertIsNone(result['functions']['function_layer']['D'])
        self.assertEqual(result['build_evidence']['factors']['TOOLCHAIN']['status'],'OBSERVED_DIFFERENCE')
        (self.output/'run-summary.json').write_text(json.dumps(value))
        plan=create_exchange({'elf_objects':[]},{'elf_objects':[]},[],created='2026-12-08T00:00:00Z')
        save_block(self.output/'plan-exchange.json',plan)
        stream=io.StringIO()
        with patch('sys.argv',['analysis_summary','--report',str(self.output),'--plan-exchange']),contextlib.redirect_stdout(stream):
            self.assertEqual(main(),0)
        lines=stream.getvalue().splitlines();self.assertEqual(lines[1],'PLAN_EXCHANGE_BEGIN');self.assertEqual(lines[-1],'PLAN_EXCHANGE_END')
        self.assertEqual(lines[2].encode(),(self.output/'plan-exchange.json').read_bytes())
        self.assertEqual(lines[3],'SHA256 '+hashlib.sha256(lines[2].encode()).hexdigest())
        for text in (lines[0],lines[1],lines[-1]):
            for marker in ('/','.so','@','GLIBC_','lib'):self.assertNotIn(marker,text)
        (self.output/'run-summary.json').unlink();os.mkfifo(self.output/'run-summary.json')
        with self.assertRaisesRegex(InputError,'LAYER_SUMMARY_UNSAFE_INPUT'):read_summary(self.output)

    def test_day2_budgets_observations_refusal_and_plan_types_are_count_only(self):
        from compat.layer_summary import summarize
        value={'analysis_phases':{'PHASE1_CHEAP':{'budget_seconds':1200,'wall_seconds':10,'remaining_seconds':1190},
             'PHASE2_CODEGEN':{'budget_seconds':1800,'wall_seconds':20,'remaining_seconds':1780}},
             'observations_by_reason':{'ROOTFS_CONTENT_CHANGED':3,'private-fixture':999},
             'plan_exchange':{'items':2,'deferred_items':1,'by_test_type':{'LOADER_LIST':1,'LOADER_RELOCATE':1}},
             'image_default_refinement':{'status':'NOT_EXECUTED','reason_counts':{'IMAGE_DEFAULT_CONTEXT_REFINEMENT_DEFERRED':1}}}
        result=summarize(value)
        self.assertEqual(result['analysis_phases']['PHASE1_CHEAP']['budget_seconds'],1200)
        self.assertEqual(result['observations_by_reason'],{'ROOTFS_CONTENT_CHANGED':3})
        self.assertEqual(result['plan_exchange']['by_test_type'],{'LOADER_LIST':1,'LOADER_RELOCATE':1})
        self.assertEqual(result['image_default_refinement']['status'],'NOT_EXECUTED')
        self.assertNotIn('private-fixture',json.dumps(result))

    def test_day3_plan_precision_and_metadata_are_count_only(self):
        from compat.layer_summary import summarize
        value={'plan_exchange':{'by_category':{'CPU_REQUIREMENTS':1,'UNKNOWN_REQUIREMENTS':2,'NEW_RISKS':3,'EXPORT_IDENTITY':1},
            'deferred_by_category':{'NEW_RISKS':4},'identity_objects_sampled':2,'identity_objects_deferred':84,'unknown_requirements_sampled':3},
            'risk_precision':{'by_subreason':{'RELRO_ELIGIBLE_CONTENT_UNPROTECTED':3},
                'flag_directions':{'NOW_REMOVED':1},'tls_directions':{'TLS_DIRECTION_IE_TO_GD':1}},
            'extraction_metadata':{'baseline':{'metadata_loss':{'security_xattrs_unset':2,'system_xattrs_unset':1,
                'xattr_names':[{'name':'private-fixture','count':1}]},'input_evidence_scope':{'acl':'NOT_RESTORED'},
                'extraction_status_counts':{'EXTRACTED_WITH_METADATA_LOSS':1}}}}
        result=summarize(value)
        self.assertEqual(result['plan_exchange']['by_category']['UNKNOWN_REQUIREMENTS'],2)
        self.assertEqual(result['risk_precision']['flag_directions']['NOW_REMOVED'],1)
        self.assertEqual(result['risk_precision']['tls_directions']['TLS_DIRECTION_IE_TO_GD'],1)
        self.assertEqual(result['extraction_metadata']['baseline']['metadata_loss']['system_xattrs_unset'],1)
        self.assertEqual(result['extraction_metadata']['baseline']['input_evidence_scope']['acl'],'NOT_RESTORED')
        self.assertNotIn('private-fixture',json.dumps(result))
