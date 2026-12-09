"""Release boundary and offline subprocess environment, without target execution."""
import os,sys
from unittest.mock import patch
from test_framework import Environment


class Release180Tests(Environment):
    def test_inherited_debuginfod_is_never_passed_to_tool(self):
        with patch.dict(os.environ,{'DEBUGINFOD_URLS':'https://invalid.example','DEBUGINFOD_CACHE_PATH':'/unapproved-cache'}):
            r=self.tools.run([sys.executable,'-c','import os;print(repr(os.environ.get("DEBUGINFOD_URLS")));print(os.environ.get("DEBUGINFOD_CACHE_PATH"))'])
        self.assertEqual(r['returncode'],0);lines=r['stdout'].splitlines()
        self.assertEqual(lines[0],"''");self.assertEqual(lines[1],str(self.tools.raw/'.debug-cache'))

    @patch("compat.release_limits._version",return_value="1.8.0")
    def test_release_limitations_reach_json_markdown_and_html(self,_):
        import json
        from compat.report import build_results,generate
        from compat.release_limits import declarations
        a,b=self.blank(),self.blank();result=build_results(a,b,[],[],[],self.config)
        expected=declarations();self.assertEqual(len(expected),7)
        self.assertTrue(all(x in result['limitations'] for x in expected))
        generate(self.output,a,b,result,self.config,tools=self.tools)
        for name in ('summary.md','index.html'):
            text=(self.output/name).read_text()
            self.assertIn('not implemented in 1.8.0',text)
            self.assertIn('SYSTEM_ONLY',text)
