"""Release checks for the installed script bytes and disclosure policy."""
from pathlib import Path
import tempfile
import unittest

import build_hq_package as builder


class DeliveryTests(unittest.TestCase):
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
                          '1:2:3:4:5:6:7:8', '::'):
                with self.subTest(value=value):
                    sample.write_text(value)
                    with self.assertRaisesRegex(ValueError, 'Disclosure guard'):
                        builder.guard(root, set())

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
