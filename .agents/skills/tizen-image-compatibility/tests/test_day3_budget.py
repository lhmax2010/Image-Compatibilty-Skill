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

    def test_missing_budget_geometry_never_enters_debug_lookup(self):
        from compat.codegen import matched_debug
        from types import SimpleNamespace
        for structure in ({},{'status':'PARTIAL','reason_codes':['ANALYSIS_STAGE_TIMEOUT']},
                          {'status':'COMPLETE'}):
            with self.subTest(structure=structure),patch.object(self.tools,'path',return_value='readelf'),patch('compat.analysis_detail.read_detail') as read,patch.object(self.tools,'run') as run:
                value=matched_debug({'build_id':'12345678','path':'/fixture','structure':structure},SimpleNamespace(root=self.base),self.tools,'candidate')
                self.assertIsNone(value);read.assert_not_called();run.assert_not_called()

    def test_changed_pair_pipeline_keeps_partial_geometry_without_crash(self):
        from compat.analysis_pipeline import run_codegen_phase
        from compat.core import hash_file
        from types import SimpleNamespace
        file=self.base/'fixture';file.write_bytes(b'\x7fELF'+bytes(60))
        candidate=self.base/'candidate';candidate.write_bytes(b'\x7fELF'+bytes(59)+b'x')
        obj={'path':'/fixture','sha256':hash_file(file),'size':64,'build_id':'12345678',
             'structure':{'status':'PARTIAL','reason_codes':['ANALYSIS_STAGE_TIMEOUT']}}
        self.config['codegen']['enabled']=True
        images=(SimpleNamespace(root=self.base,resolve=lambda _:file),
                SimpleNamespace(root=self.base,resolve=lambda _:candidate))
        manifests=({'elf_objects':[dict(obj)]},{'elf_objects':[dict(obj,sha256=hash_file(candidate))]})
        with patch('compat.codegen.llvm_tool',return_value={'status':'COMPLETE'}),patch.object(self.tools,'path',return_value='readelf'),patch.object(self.tools,'run') as run:
            run_codegen_phase(manifests,images,self.tools,'static')
        run.assert_not_called()
        for manifest in manifests:
            self.assertEqual(manifest['elf_objects'][0]['functions']['status'],'PARTIAL')
            self.assertEqual(manifest['elf_objects'][0]['functions']['reason_codes'],['FUNCTION_GEOMETRY_UNAVAILABLE'])
        self.assertEqual(file.read_bytes(),b'\x7fELF'+bytes(60))
        self.assertEqual(candidate.read_bytes(),b'\x7fELF'+bytes(59)+b'x')
