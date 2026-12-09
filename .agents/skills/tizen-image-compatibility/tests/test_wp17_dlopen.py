"""Dynamic-loading hints are non-executable candidates, not resolved edges."""
from unittest.mock import patch
from test_framework import Environment
from test_static_fixes import elf,symbol


class DlopenHintTests(Environment):
    def test_import_config_and_plugin_hints_are_separate_and_deduplicated(self):
        from compat.dlopen_hints import collect
        a=self.blank();b=self.blank();b['elf_objects']=[elf('/bin/sample',imports=[symbol('dlopen@V1')]),elf('/usr/lib/plugins/example.so',type='DYN',sha256='a'*64)]
        b['configurations']=[dict(path='/etc/sample.conf',normalized='plugin=example.so.1\nother=example.so.1')]
        result=collect(a,b);self.assertEqual(len(result['records']),3)
        self.assertEqual({r['kind'] for r in result['records']},{'DLOPEN_IMPORT_HINT','CONFIG_LIBRARY_HINT','PLUGIN_DIRECTORY_LIBRARY_HINT'})
        self.assertTrue(all(r['state']=='NOT_EXECUTED' for r in result['records']))
        self.assertTrue(all(r['execution_authorized'] is False for r in result['records']))

    def test_non_library_and_adversarial_text_is_not_executed_or_resolved(self):
        from compat.dlopen_hints import collect
        b=self.blank();b['configurations']=[dict(path='/etc/sample.conf',normalized='text=.source\ncommand=$(do_something)\nname=foo.so.not_a_version')]
        self.assertEqual(collect(self.blank(),b)['records'],[])
        b['configurations']=[dict(path='/etc/sample.conf',normalized='name=../unsafe.so')]
        rows=collect(self.blank(),b)['records'];self.assertEqual(len(rows),1);self.assertIsNone(rows[0]['target_sha256'])
        self.assertEqual(rows[0]['binding_status'],'NOT_VERIFIED')

    def test_bounded_candidates_and_text_have_explicit_deferred_counts(self):
        from compat.dlopen_hints import collect
        b=self.blank();b['configurations']=[dict(path='/etc/sample.conf',normalized='a=one.so\nb=two.so')]
        result=collect(self.blank(),b,limit=1);self.assertEqual(len(result['records']),1);self.assertEqual(result['deferred'],1)
        b['configurations'][0]['normalized']='a.so '*300000
        self.assertEqual(collect(self.blank(),b)['oversized_configs'],1)
        b['configurations'][0]['normalized']=None
        self.assertEqual(collect(self.blank(),b)['unavailable_config_texts'],1)

    def test_plan_only_hints_reject_dispatch_and_keep_existing_findings_untouched(self):
        from compat.verification_plan import generate,read_plans,dispatch
        from compat.core import InputError
        a=self.blank();b=self.blank();b['configurations']=[dict(path='/etc/sample.conf',normalized='name=sample.so')]
        summary=generate(a,b,[],self.tools);plans=list(read_plans(self.output,summary))
        self.assertEqual(len(plans),1);self.assertFalse(plans[0]['runtime_dispatch_allowed'])
        with self.assertRaisesRegex(InputError,'HINT_REQUIRES_REVIEWED_FROZEN_PROBE'):dispatch(plans[0],{},self.base/'never',execute=True)
        self.assertFalse((self.base/'never').exists())
        self.assertEqual(dispatch(plans[0],{},self.base/'never')['state'],'NOT_EXECUTED')
