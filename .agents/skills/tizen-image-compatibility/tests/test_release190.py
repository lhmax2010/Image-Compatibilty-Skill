"""Version-scoped report declarations do not alter compatibility grading."""
from unittest.mock import patch
from test_framework import Environment


class Release190Tests(Environment):
    def check_declaration(self,index,phrase):
        from compat.report import build_results,generate
        from compat.release_limits import declarations,FEATURE_SCOPE,VDFS_SCOPE
        with patch('compat.release_limits._version',return_value='1.9.0-rc6'):
            expected=declarations();self.assertEqual(len(expected),4)
            self.assertFalse({x['reason'] for x in expected}&set((*FEATURE_SCOPE,*VDFS_SCOPE)))
            a,b=self.blank(),self.blank();result=build_results(a,b,[],[],[],self.config)
            self.assertTrue(all(x in result['limitations'] for x in expected))
            self.assertEqual(result['findings'],[])
            generate(self.output,a,b,result,self.config,tools=self.tools)
        self.assertIn(phrase,expected[index]['reason'])
        for name in ('summary.md','index.html'):
            text=(self.output/name).read_text()
            self.assertIn(expected[index]['reason'],text)
            self.assertNotIn('not implemented in 1.8.0',text)

    def test_vdfs_native_preview_reaches_both_surfaces(self):
        self.check_declaration(0,'Preview')

    def test_device_demo_scope_reaches_both_surfaces(self):
        self.check_declaration(1,'bounded demo plan')

    def test_baseline_consumer_deferred_scope_reaches_both_surfaces(self):
        self.check_declaration(2,'Tier 2 / deferred')

    def test_codegen_budget_and_deferred_scope_reaches_both_surfaces(self):
        from compat.core import DEFAULTS
        self.assertEqual(DEFAULTS['codegen']['budget_seconds'],1800)
        self.check_declaration(3,'1800 s')

    def test_legacy_version_boundaries_remain_separate(self):
        from compat.release_limits import declarations
        for version,count in (('1.8.0',7),('1.8.1',7),('1.9.0',4),('2.0.0',0)):
            with self.subTest(version=version),patch('compat.release_limits._version',return_value=version):
                values=declarations();self.assertEqual(len(values),count)
                if version.startswith('1.9.'):
                    self.assertFalse(any('not implemented in 1.8.0' in x['reason'] for x in values))
