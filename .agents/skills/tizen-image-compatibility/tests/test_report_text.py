"""Presentation checks for compiler runtime counts and output escaping."""
import html
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from compat.report_text import runtime_observations
from compat.runtime_summary import collect


class ReportTextTests(unittest.TestCase):
    def test_mixed_counts_and_different_closure_scopes(self):
        runtime = {
            'scope': 'MIXED_SCOPES',
            'transitions': {'A→B': 2},
            'mixed': {'MIXED_CXX_RUNTIME': dict(baseline=2, candidate=3, already_on_baseline=1),
                      'MIXED_UNWINDER': dict(baseline=0, candidate=1, already_on_baseline=0)},
            'closure': {'baseline': dict(scope='IMAGE_AVAILABLE_SET', objects=5, verified=3, incomplete=2),
                        'candidate': dict(scope='STATIC_LOADER_ENVIRONMENT', objects=8, verified=1, incomplete=7)}
        }
        notes = dict(runtime_observations(runtime))
        self.assertEqual(notes['Transitions'], 'A→B: 2')
        self.assertEqual(notes['Mixed C++ runtimes'], 'baseline 2, candidate 3 (1 already on baseline)')
        self.assertEqual(notes['Mixed unwinders'], 'baseline 0, candidate 1 (0 already on baseline)')
        self.assertEqual(notes['Closure coverage'],
                         'baseline (image available set) 3 verified / 2 incomplete of 5; '
                         'candidate (static loader environment) 1 verified / 7 incomplete of 8')

    def test_untrusted_text_is_escaped_once_on_each_surface(self):
        note = """Owner's "A&B" <sample>"""
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            collect({'runtime_run_note': note}, output)
            self.assertEqual(json.loads((output/'results.json').read_text())['runtime_run_note'], note)
            markdown = (output/'summary.md').read_text()
            self.assertIn(html.escape(note, quote=False), markdown)
            page = (output/'index.html').read_text()
            self.assertIn(html.escape(note), page)
            self.assertNotIn('<sample>', page)
            self.assertNotIn('{&quot;', page)
