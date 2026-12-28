from pathlib import Path
from test_wp5 import ReplayFixture
from compat.comparison_labels import labels
from compat.report import build_results,generate
class LabelTests(ReplayFixture):
    def test_unconfigured_labels_are_neutral(self):
        self.assertEqual(labels(self.config),{'baseline':'baseline','candidate':'candidate'})
    def test_configured_labels_are_escaped_in_both_page_modes(self):
        self.config['comparison'].update(baseline_toolchain='synthetic <old>',candidate_toolchain='synthetic & new')
        a,b=self.manifest(),self.manifest();result=build_results(a,b,[],[],[],self.config);generate(self.output,a,b,result,self.config)
        self.assertIn('synthetic &lt;old&gt;', (self.output/'summary.md').read_text());self.assertIn('synthetic &amp; new',(self.output/'index.html').read_text())
        from compat.report_paging import index
        catalog={k:{'total':0,'pages':0} for k in ('findings','missing','normalized','packages')};index(self.output,result,catalog)
        self.assertIn('synthetic &lt;old&gt;',(self.output/'index.html').read_text())
    def test_browser_labels_are_dynamic_but_machine_columns_stay_original(self):
        text=(Path(__file__).parents[1]/'assets/enhanced-report.js').read_text()
        self.assertNotIn('GCC observed FUNC',text);self.assertNotIn('LLVM attributes',text);self.assertIn('r.gcc_observed_counts',text);self.assertIn('comparisonLabels.baseline',text)
