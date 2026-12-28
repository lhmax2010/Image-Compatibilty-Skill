import json
from test_wp5 import ReplayFixture
from compat.core import InputError,validate_config
from compat.replacement_focus import focus,markdown,html
class FocusTests(ReplayFixture):
    def test_scope_lists_related_results_and_explicit_unverified_checks(self):
        value=focus({'checks':{'hardening':{'status':'COMPLETE','new_findings_by_reason':{'HARDENING_REGRESSED':2}}}},['compiler'])
        self.assertEqual(value['checks']['build_flags']['status'],'NOT_EXECUTED');self.assertTrue(value['unverified'])
        text='\n'.join(markdown({'focus':value}));self.assertIn('HARDENING_REGRESSED',text);self.assertIn('NOT_VERIFIED',text)
    def test_job_and_config_reject_unknown_duplicate_or_untyped_categories(self):
        import compat_workflow
        for bad in (['unknown'],['libc','libc'],'libc',[1]):
            self.config['comparison']['changes']=bad
            with self.assertRaises(InputError):validate_config(self.config)
            job=self.base/'job.json';job.write_text(json.dumps({'baseline':'old','candidate':'new','output':'report','changes':bad}))
            with self.assertRaises(InputError):compat_workflow.options(job)
    def test_focus_is_first_in_static_and_paged_reports_only_when_declared(self):
        from compat.report import build_results,generate
        a,b=self.manifest(),self.manifest();result=build_results(a,b,[],[],[],self.config)
        result['replacement_checks']={'focus':focus({},['libc']),'checks':{}}
        generate(self.output,a,b,result,self.config)
        self.assertTrue((self.output/'summary.md').read_text().startswith('## Declared replacements: libc'))
        text=(self.output/'index.html').read_text();self.assertLess(text.index('id="replacement-focus"'),text.index('id="library-triage"'))
        self.assertEqual(markdown({'focus':focus({},[])}),[])
    def test_cli_accepts_changes_without_running_inputs_and_job_passes_them(self):
        import tizen_compat
        args=tizen_compat.parser().parse_args(['--changes','libc,linker']);self.assertEqual(args.changes,'libc,linker')
        import compat_workflow
        job=self.base/'job.json';job.write_text(json.dumps({'baseline':'old','candidate':'new','output':'report','changes':['libc']}))
        self.assertEqual(compat_workflow.options(job)['changes'],['libc'])
