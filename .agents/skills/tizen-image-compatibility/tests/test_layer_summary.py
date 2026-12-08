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
