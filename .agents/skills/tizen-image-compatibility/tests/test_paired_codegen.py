"""Host-only scheduling and tool-admission contracts; no target execution."""
import copy
import hashlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from test_framework import Environment


class PairedDecodingTests(Environment):
    def test_priority_uses_risk_not_every_ordinary_inventory_finding(self):
        from compat.analysis_pipeline import priority_paths
        priorities=priority_paths([dict(component='/ordinary',status='COMPATIBLE',severity='HIGH'),
            dict(component='/risk',status='INCOMPATIBLE',severity='HIGH'),
            dict(component='/uncertain',status='UNKNOWN',severity='MEDIUM')])
        self.assertNotIn('/ordinary',priorities)
        self.assertLess(priorities['/risk'],priorities['/uncertain'])

    def fixture(self, same=False):
        roots=[];manifests=[]
        for index in range(2):
            root=self.base/str(index);root.mkdir();p=root/'fixture'
            p.write_bytes(b'first' if same or index==0 else b'second')
            roots.append(SimpleNamespace(format='directory',resolve=lambda _,p=p:p))
            manifests.append({'elf_objects':[dict(path='/fixture',size=p.stat().st_size,
                sha256=hashlib.sha256(p.read_bytes()).hexdigest(),structure={'status':'COMPLETE'},
                exports=[{'name':'synthetic','type':'FUNC'}])], 'packages':[]})
        return manifests,roots

    def run_pair(self, manifests, roots, decoder):
        from compat.analysis_pipeline import run_codegen_phase
        with patch('compat.codegen.collect_functions',side_effect=decoder),patch('compat.codegen.llvm_tool',return_value={'status':'NOT_EXECUTED'}):
            run_codegen_phase(manifests,roots,self.tools,'static')

    def test_same_content_skips_both_without_claiming_runtime_compatibility(self):
        manifests,roots=self.fixture(True)
        def decode(*a,**kw):raise AssertionError('Identical bytes must not be decoded')
        self.run_pair(manifests,roots,decode)
        self.assertEqual(manifests[0]['codegen_pair_counts']['same_content'],1)
        for manifest in manifests:
            self.assertEqual(manifest['elf_objects'][0]['functions']['status'],'SAME_CONTENT')
            self.assertNotIn('COMPATIBLE',str(manifest['elf_objects'][0]['functions']))

    def test_changed_pair_decodes_both_and_new_layer_retains_original_evidence(self):
        manifests,roots=self.fixture();original=copy.deepcopy(manifests);calls=[]
        def decode(path,obj,tools,**kw):
            calls.append(path);return dict(status='COMPLETE',detail_file='functions/synthetic.json.gz',counts={'functions':1})
        self.run_pair(manifests,roots,decode)
        self.assertEqual(len(calls),2)
        self.assertEqual(manifests[0]['codegen_pair_counts']['compared'],1)
        for old,new in zip(original,manifests):
            self.assertEqual(old['elf_objects'][0],{k:v for k,v in new['elf_objects'][0].items() if k!='functions'})
        self.assertEqual(self.tools.phase_measurements['PHASE2_CODEGEN']['budget_seconds'],1800)

    def test_shared_deadline_defers_without_synthesizing_comparison(self):
        from compat.analysis_pipeline import run_codegen_phase
        manifests,roots=self.fixture()
        with patch('compat.analysis_pipeline.remaining',return_value=0),patch('compat.codegen.collect_functions') as decode,patch('compat.codegen.llvm_tool',return_value={}):
            run_codegen_phase(manifests,roots,self.tools,'static')
        decode.assert_not_called()
        self.assertEqual(manifests[0]['codegen_pair_counts']['deferred'],1)
        self.assertEqual(manifests[0]['codegen_pair_counts']['deferred_by_reason'],{'ANALYSIS_STAGE_TIMEOUT':1})

    def test_unsafe_repository_pair_is_not_used_as_same_content_proof(self):
        from compat.analysis_pipeline import run_codegen_phase
        manifests,roots=self.fixture(True)
        repo={'elf_pairs':[dict(component='pair',baseline_object='/fixture',candidate_object='/fixture',safe_pair=False)]}
        with patch('compat.codegen.collect_functions') as decode,patch('compat.codegen.llvm_tool',return_value={}):
            run_codegen_phase(manifests,roots,self.tools,'static',repository=repo)
        decode.assert_not_called()
        self.assertEqual(manifests[0]['codegen_pair_counts']['unpaired'],2)
        self.assertEqual(manifests[0]['codegen_pair_counts']['same_content'],0)

    def test_partial_inventory_does_not_hide_a_real_executed_function_comparison(self):
        from compat.codegen import compare_codegen
        manifest={'elf_objects':[dict(path='/fixture',functions={'status':'NOT_EXECUTED','counts':{}})]}
        with patch('compat.codegen.function_pairs',return_value=iter([dict(match='MATCHED',component='/fixture',function_key='synthetic')])):
            summary,_=compare_codegen(manifest,manifest,self.config,self.output)
        self.assertEqual(summary['function_layer']['status'],'PARTIAL')
        self.assertIsNone(summary['function_layer']['D'])
        self.assertEqual(summary['function_layer']['A'],1)
        self.assertEqual(summary['function_layer']['P'],0)
