"""Release checks for the installed script bytes and disclosure policy."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import build_hq_package as builder


class DeliveryTests(unittest.TestCase):
    def test_restricted_path_excludes_optional_tools_and_keeps_precedence(self):
        with tempfile.TemporaryDirectory() as temp:
            work=Path(temp);first=work/'first';second=work/'second'
            first.mkdir();second.mkdir()
            for directory,names in ((first,('python3','bwrap','llvm-cxxfilt','llvm-cxxfilt-22')),
                                    (second,('python3','readelf','llvm-cxxfilt-9'))):
                for name in names:(directory/name).symlink_to(sys.executable)
            result=builder.restricted_tools_path(work,os.pathsep.join(map(str,(first,second,work/'absent'))))
            self.assertEqual({p.name for p in result.iterdir()},{'python3','readelf'})
            self.assertEqual(os.readlink(result/'python3'),str(first/'python3'))

    def test_missing_tools_suite_runs_discovery_and_propagates_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            work=Path(temp);tools=work/'tools';tools.mkdir();tests=work/'tests';tests.mkdir()
            case=tests/'test_fixture.py'
            case.write_text('import unittest\nclass Fixture(unittest.TestCase):\n def test_fixture(self): self.assertTrue(True)\n')
            argv=[sys.executable,'-c',builder.MISSING_TOOLS_SUITE,str(tests)]
            env=os.environ|{'PATH':str(tools),'PYTHONDONTWRITEBYTECODE':'1'}
            result=subprocess.run(argv,env=env,capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn('Ran 1 test',result.stderr)
            case.write_text(case.read_text().replace('assertTrue(True)','assertTrue(False)'))
            result=subprocess.run(argv,env=env,capture_output=True,text=True,timeout=30)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('FAILED (failures=1)',result.stderr)
            (tools/'bwrap').symlink_to(sys.executable)
            result=subprocess.run(argv,env=env,capture_output=True,text=True,timeout=30)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('bubblewrap leaked',result.stderr)

    def test_rejected_inputs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            deny = {'private-host', 'private-repo', 'private-org', 'docs'+'/pm'}
            for value in (*deny, '/ho'+'me/sample/file'):
                with self.subTest(value=value):
                    (root/'sample.txt').write_text(value)
                    with self.assertRaisesRegex(ValueError,'Disclosure guard'):
                        builder.guard(root, deny)

    def test_address_policy(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            sample = root/'sample.txt'
            for value in ('127.0.0.1', '127.255.255.255', '0.0.0.0', 'http://[::1]:8080/'):
                sample.write_text(value)
                builder.guard(root, set())
            for value in ('126.255.255.255', '128.0.0.0', '0.0.0.1', '192.0.2.1',
                          'http://[2001:db8::1]:80', 'fe80::a%dev', '::ffff:127.0.0.1',
                          '1:2:3:4:5:6:7:8', 'address:2001:db8::1', '::'):
                with self.subTest(value=value):
                    sample.write_text(value)
                    with self.assertRaisesRegex(ValueError, 'Disclosure guard'):
                        builder.guard(root, set())

    def test_markdown_and_non_test_guard(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            tests = root/builder.SKILL/'tests'
            tests.mkdir(parents=True)
            (tests/'test_case.py').write_text('"""WP-4 test fixture."""')
            for rel in ('README.md', 'demo/notes.MD', builder.SKILL+'/examples/README.md',
                        builder.SKILL+'/references/workflow.md', builder.SKILL+'/tests/notes.md'):
                doc = root/rel
                doc.parent.mkdir(parents=True,exist_ok=True)
                doc.write_text('## WP-3b changes\nThe WP-4 per-symbol CSV remains available.\n')
            builder.neutralize_markdown(root)
            for doc in builder.files(root):
                if doc.suffix.lower() == '.md':
                    self.assertEqual(doc.read_text(), '## v1.5.2 changes\nThe v1.5.3 per-symbol CSV remains available.\n')
            builder.guard(root,set())
            (root/'demo/notes.txt').write_text('Inline WP-4 reference')
            with self.assertRaisesRegex(ValueError,'demo/notes.txt'):
                builder.guard(root,set())
            (root/'README.md').write_text('WP-999')
            with self.assertRaisesRegex(ValueError,'Missing release mapping'):
                builder.neutralize_markdown(root)

    def test_t_markdown_clean(self):
        from demo.scenarios import check_markdown
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            (work/'home').mkdir()
            shutil.copytree(builder.SOURCE, work/builder.SKILL, ignore=shutil.ignore_patterns('__pycache__'))
            shutil.copytree(Path(__file__).parent/'demo', work/'demo')
            builder.sandbox(work, ['bash', 'demo/run_demo.sh', '/work/result'])
            result = work/'result'
            summary = (result/'resources/summary.md').read_text()
            self.assertIn('Mixed C++ runtimes: baseline 0, candidate 0 (0 already on baseline)', summary)
            self.assertIn('Closure coverage (image available set): baseline 1 verified / 0 incomplete of 1', summary)
            for residue in ('&quot;', '&#x27;', '&amp;quot;', '{"field": 3}', "{'field': 3}"):
                with self.subTest(residue=residue):
                    (result/'unexpected.md').write_text(residue)
                    with self.assertRaisesRegex(ValueError, 'T-MARKDOWN-CLEAN'):
                        check_markdown(result)

    def test_scripts_match_pinned_git_blobs(self):
        commit = builder.git('rev-parse','HEAD').decode().strip()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            scripts = root/builder.SKILL/'scripts'
            prefix = builder.SOURCE+'/scripts/'
            for path in builder.git('ls-tree','-rz','--name-only',commit,'--',prefix).decode().split('\0'):
                if path and not builder.omit(path[len(builder.SOURCE)+1:]):
                    target = scripts/path[len(prefix):]
                    target.parent.mkdir(parents=True,exist_ok=True)
                    target.write_bytes(builder.git('show',commit+':'+path))
            builder.verify_scripts(commit,root)
            script = scripts/'compat/report_browser.py'
            script.write_bytes(script.read_bytes()+b'\n')
            with self.assertRaisesRegex(ValueError,'Script bytes differ'):
                builder.verify_scripts(commit,root)
            script.unlink()
            with self.assertRaisesRegex(ValueError,'Script inventory mismatch'):
                builder.verify_scripts(commit,root)
            (scripts/'unexpected.py').touch()
            with self.assertRaisesRegex(ValueError,'unexpected.py'):
                builder.verify_scripts(commit,root)

    def test_f4_neutralized_anchors_resolve(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            (root/'README.md').write_text('[Policies](policies.md#wp-4-export-policies)\n')
            (root/'policies.md').write_text('## WP-4 export policies\n')
            builder.neutralize_markdown(root)
            self.assertIn('#v153-export-policies',(root/'README.md').read_text())
            builder.verify_anchors(root)
            (root/'README.md').write_text('[Invalid](policies.md#missing)')
            with self.assertRaisesRegex(ValueError,'anchor'):
                builder.verify_anchors(root)

    def test_f1_tracked_publication_guard(self):
        import subprocess
        subprocess.run(['python3','tools/check_publication.py'],check=True)
        import runpy
        rule=runpy.run_path('tools/check_publication.py')['PERSONAL']
        for account in ('fixture+domain','unicode-fixture-用户','First Last'):
            self.assertIsNotNone(rule.search(('/'+'home/'+account+'/file').encode()))

    def test_f5_issue_status_and_optional_skip_register(self):
        text=Path('docs/pm/ISSUE_REGISTER.md').read_text()
        rows={line.split('|')[1].strip():line.split('|')[-2].strip()
              for line in text.splitlines() if line.startswith('|')}
        for issue in ('OBJ-1','AGT-1','F-24','F-22 + K-F08','K-11','PUB-2'):
            self.assertIn('Closed',rows[issue])
        self.assertIn('PARTIAL',rows['F-16'])
        self.assertIn('REPORT-PAGING',text)
        self.assertEqual(sum(line.startswith('| test_') for line in text.splitlines()),13)
