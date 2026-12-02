"""Focused resource, RPM metadata and compiler-runtime regressions."""
import io
import json
from contextlib import redirect_stderr, redirect_stdout

from test_static_fixes import elf
from test_wp5 import ReplayFixture
from tizen_compat import main


class ResourceTests(ReplayFixture):
    def test_t_res_sep(self):
        path = '/usr/lib/libfixture.so'
        self.write_inputs(self.manifest(elf(path, size=12000)),
                          self.manifest(elf(path, size=18000)))
        snapshots = []
        for label, legacy, ci_gate, exclude, expected, status in (
                ('default', False, False, '', 'NOT_CONFIGURED', 0),
                ('legacy', True, False, '', 'FAIL', 0),
                ('gated', True, True, '', 'FAIL', 1),
                ('excluded', True, True, 'performance', 'NOT_CONFIGURED', 0)):
            with self.subTest(label=label):
                config = self.base/(label+'.json')
                config.write_text(json.dumps({'analysis':{'modes':['elf','performance']},
                    'performance':{'enabled':legacy},'resource':{'ci_gate':ci_gate}}))
                out = self.base/label
                console = io.StringIO()
                with redirect_stderr(console), redirect_stdout(console):
                    rc = main(['--reuse',str(self.output),'--config',str(config),'--output',str(out),'--exclude',exclude])
                self.assertEqual(rc,status,console.getvalue())
                summary = json.loads((out/'run-summary.json').read_text())
                self.assertEqual(summary['resource_gate'],expected)
                self.assertEqual(summary['ci_gate_status'],'FAIL' if status else 'PASS')
                snapshots.append((summary['compatibility_status'],summary['finding_counts'],summary['review_gate']))
                if legacy:
                    self.assertIn('deprecated',(out/'collection.log').read_text())
        self.assertEqual(snapshots,[snapshots[0]] * 4)
