"""Count-only native review does not deserialize findings or expose names."""
import json
from test_framework import Environment
from compat.core import InputError


class LayerSummaryTests(Environment):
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
