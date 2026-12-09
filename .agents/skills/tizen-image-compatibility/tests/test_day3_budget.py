"""An exhausted added-layer budget leaves a readable, reasoned partial report."""
import json,shutil
from unittest.mock import patch
from test_framework import Environment


class BudgetReportTests(Environment):
    def test_budget_refusal_has_partial_reasoned_report_without_crash(self):
        if not shutil.which('readelf'):self.skipTest('Requires host readelf for byte-only fixture inspection')
        from test_elf_structure import image32
        import tizen_compat
        roots=[self.base/s for s in ('baseline','candidate')]
        for root in roots:root.mkdir();(root/'fixture').write_bytes(image32())
        with patch('compat.analysis_budget.gate',return_value='ANALYSIS_STAGE_TIMEOUT'):
            code=tizen_compat.main(['--baseline',str(roots[0]),'--candidate',str(roots[1]),'--mode','static','--output',str(self.base/'partial')])
        self.assertIn(code,(0,1,3))
        summary=json.loads((self.base/'partial/run-summary.json').read_text())
        for side in ('baseline','candidate'):
            self.assertEqual(summary['structure'][side]['by_status']['PARTIAL'],1)
            self.assertEqual(summary['structure'][side]['by_reason']['ANALYSIS_STAGE_TIMEOUT'],1)
        for root in roots:self.assertEqual((root/'fixture').read_bytes(),image32())
