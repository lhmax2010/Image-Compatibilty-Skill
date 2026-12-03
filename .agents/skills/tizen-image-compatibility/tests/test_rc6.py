from test_wp5 import ReplayFixture
from test_static_fixes import elf
from compat.image_verdicts import boot_parts, export_coverage


class ReportTests(ReplayFixture):
    def test_t_coverage_two_ways(self):
        coverage = export_coverage([elf(p,sha256='a'*64,export_inventory_complete=False) for p in ('/a','/b')])
        self.assertEqual(coverage['paths'],dict(complete=0,applicable=2))
        self.assertEqual(coverage['unique_content']['applicable'],1)
        self.assertEqual(coverage['unique_content']['top_gap_path_counts_by_reason'],{'OBJECT_INCOMPLETE':[2]})

    def test_t_boot_scope(self):
        m = self.manifest(elf('/modules/a.ko'),elf('/hal/b'))
        m['filesystem'] = [{'path':'/modules'},{'path':'/hal'}]
        self.assertEqual(boot_parts(m)['modules']['elf_paths'],1)
        self.assertEqual(boot_parts(m)['hal']['installed_rpm'],'NOT_APPLICABLE')
        from compat.image_verdicts import candidate_verdict
        answer = candidate_verdict(m,self.config)
        self.assertEqual(answer['status'],'NOT_EXECUTED')
        self.assertNotIn('failed',answer)
        m['filesystem'].append({'path':'/usr/bin'})
        self.assertIsNone(boot_parts(m))

    def test_reuse_table_empty_after_collection(self):
        from unittest.mock import patch
        from compat.collect import collect, consume_groups
        from compat.images import Image
        root = self.base/'root'
        root.mkdir()
        for n in ('a','b','c'):
            (root/n).write_bytes(b'\x7fELF'+bytes(48))
        seen = []
        def track(table):
            seen.append(table)
            yield from consume_groups(table)
        with patch('compat.collect.consume_groups',track):
            m = collect(Image(root,self.workspace,self.tools,'baseline'),'sample','baseline',
                        'quick',self.tools,self.workspace)
        self.assertEqual(seen,[{}])
        self.assertEqual(len(m['elf_objects']),3)

    def test_t_provenance(self):
        import subprocess
        from compat.provenance import tool_identity
        root = self.base/'skill'
        root.mkdir()
        (root/'SKILL.md').write_text('fixture')
        self.assertEqual(len(tool_identity(root)['packaged_files_sha256']),64)
        def git(*args):
            subprocess.run(['git','-C',str(root),*args],check=True,capture_output=True)
        git('init')
        git('add','SKILL.md')
        git('-c','user.name=test','-c','user.email=test@example.invalid','commit','-m','fixture')
        self.assertFalse(tool_identity(root)['dirty'])
        (root/'SKILL.md').write_text('changed')
        self.assertTrue(tool_identity(root)['dirty'])

    def test_t_two_answers(self):
        from compat.image_verdicts import candidate_verdict
        from compat.report import build_results, generate
        import json
        m = self.manifest()
        self.config['analysis']['modes'] = ['abi']
        result = build_results(m,m,[],[],[],self.config)
        result['scope'] = 'RUNTIME_ROOTFS'
        generate(self.output,m,m,result,self.config)
        v = result['run_summary']['verdicts']['candidate_self_consistency']
        self.assertEqual(v['status'],'NOT_EXECUTED')
        self.assertNotIn('failed',v)
        for file in ('summary.md','index.html'):
            self.assertIn('Linking checks were disabled.',(self.output/file).read_text())
        self.config['analysis']['modes'] = ['linking']
        m = self.manifest(elf('/app',needed=['absent'])) | {'filesystem_path_inventory_complete':True,
            'collector_execution':{'readelf':{'status':'COMPLETE','attempted':1}}}
        self.assertEqual(candidate_verdict(m,self.config)['failed'],1)
