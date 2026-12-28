"""First-screen order and compact summaries do not alter machine findings."""
import contextlib,copy,io,json
from pathlib import Path
import test_wp20_triage as triage_tests
from compat.report import build_results,generate
from compat.report_front import compact_summary,table_visible
from compat import report_paging
import compat_workflow
class ReportFrontTests(triage_tests.ReplayFixture):
    sample=triage_tests.LibraryTriageTests.sample
    def report(self):
        a,b,rows=self.sample()
        result=build_results(a,b,rows,[],[],self.config);result['scope']='RUNTIME_ROOTFS';before=copy.deepcopy(rows)
        generate(self.output,a,b,result,self.config,objective='STATIC_REPORT')
        (self.output/'run-summary.json').write_text(json.dumps(result['run_summary']))
        self.assertEqual(rows,before);return result
    def order(self,text,html=False):
        names=(['id="analysis-conclusions"','id="confirmed-incompatibilities"','id="library-triage"','id="evidence-gaps"','id="next-steps"'] if html else ['# Analysis conclusions','## Confirmed incompatibilities','## Most affected libraries','## Unexecuted checks','## Next steps'])
        positions=[text.index(n) for n in names];self.assertEqual(positions,sorted(positions))
    def test_markdown_and_html_have_the_same_first_screen_order(self):
        result=self.report();self.order((self.output/'summary.md').read_text());page=(self.output/'index.html').read_text();self.order(page,True)
        self.assertIn('Overall analysis coverage:',page);self.assertIn('Export inventory coverage',page)
        self.assertIn('Runtime tests executed',page);self.assertIn('NOT_REQUESTED',page)
        self.assertNotIn('<details open',page);self.assertIn('confirmed-risk.csv',page)
    def test_paged_front_has_same_order_and_escaped_untrusted_names(self):
        result=self.report();result['triage']['top'][0]['library']='<script>synthetic</script>'
        catalog={k:{'total':0,'pages':0} for k in ('findings','missing','normalized','packages')}
        report_paging.index(self.output,result,catalog);text=(self.output/'index.html').read_text();self.order(text,True)
        self.assertNotIn('<script>synthetic',text);self.assertIn('&lt;script&gt;',text)
    def test_empty_and_zero_tables_are_omitted(self):
        self.assertFalse(table_visible([]));self.assertFalse(table_visible([['fixture',0,0]]))
        self.assertTrue(table_visible([['fixture',0,1]]));self.assertTrue(table_visible([['fixture','NOT_VERIFIED']]))
    def test_compact_and_full_cli_views_remain_valid_json(self):
        self.report();raw=json.loads((self.output/'run-summary.json').read_text());raw['large_detail']=['synthetic']*5000
        (self.output/'run-summary.json').write_text(json.dumps(raw))
        short=io.StringIO();full=io.StringIO()
        with contextlib.redirect_stdout(short):self.assertEqual(compat_workflow.main(['summary','--output',str(self.output)]),0)
        with contextlib.redirect_stdout(full):self.assertEqual(compat_workflow.main(['summary','--output',str(self.output),'--full']),0)
        self.assertLessEqual(len(short.getvalue().encode()),4096);self.assertEqual(json.loads(full.getvalue()),raw)
        self.assertEqual(json.loads(short.getvalue())['finding_counts'],raw['finding_counts']);self.assertNotIn('large_detail',json.loads(short.getvalue()))
    def test_wide_unicode_summary_is_bounded_and_keeps_five_risks(self):
        s={'schema':'tizen-compat-summary/1','errors':[{'reason':'大'*500,'reason_code':'SYNTHETIC'}]*100,
           'high_risk_findings':[{'id':'synthetic','component':'大'*500,'interface':'大'*500}]*100}
        data=compact_summary(s,Path('大'*300));self.assertLessEqual(len(data.encode()),4096);self.assertEqual(len(json.loads(data)['high_risk_findings']),5)
    def test_each_workflow_command_has_description_and_example(self):
        parser=compat_workflow.argument_parser();commands=next(a for a in parser._actions if hasattr(a,'choices') and isinstance(a.choices,dict)).choices
        for name,command in commands.items():
            self.assertTrue(command.description);self.assertIn('Example:',command.format_help())

    def test_build_records_and_reused_receipts_are_not_current_runtime_executions(self):
        from compat.report_front import runtime_observations
        data={'summary':{'total_tests':16},'tests':[{'execution_status':'UNKNOWN','compile_status':'COMPATIBLE'}]*16}
        self.assertEqual(runtime_observations(data),(0,'NOT_REQUESTED'))
        data['tests']=[{'execution_status':'SUCCESS'}];self.assertEqual(runtime_observations(data),(1,'OBSERVED'))
        data['run_summary']={'source_evidence':'MANIFEST_REUSE'}
        self.assertEqual(runtime_observations(data)[0],0)
