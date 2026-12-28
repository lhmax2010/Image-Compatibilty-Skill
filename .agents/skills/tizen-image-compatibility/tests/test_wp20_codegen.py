"""Scheduling observations; no target code is executed."""
import copy,hashlib
from types import SimpleNamespace
from unittest.mock import patch
from test_framework import Environment
from compat.analysis_pipeline import priority_paths,run_codegen_phase

class CodegenPriorityTests(Environment):
    def fixture(self):
        names=('ordinary','uncertain','review','other_risk','confirmed_risk','identical')
        manifests=[];roots=[]
        for side in range(2):
            root=self.base/str(side);root.mkdir();objects=[]
            for name in names:
                value=(name+('' if name=='identical' else str(side))).encode();(root/name).write_bytes(value)
                objects.append(dict(path='/'+name,size=len(value),sha256=hashlib.sha256(value).hexdigest(),exports=[]))
            manifests.append({'elf_objects':objects,'packages':[]});roots.append(SimpleNamespace(format='directory',resolve=lambda name,root=root:root/name.lstrip('/')))
        findings=[dict(component='/confirmed_risk',status='INCOMPATIBLE',severity='MEDIUM',removal_context={'observed_importers':{'baseline':1}}),
                  dict(component='/other_risk',status='INCOMPATIBLE',severity='HIGH'),
                  dict(component='/review',status='UNKNOWN',severity='LOW',review={'group_review_id':'synthetic'}),
                  dict(component='/uncertain',status='UNKNOWN',severity='HIGH')]
        return manifests,roots,findings
    def test_confirmed_and_review_precede_uncertain_and_ordinary_deterministically(self):
        manifests,roots,findings=self.fixture();before=copy.deepcopy(findings);calls=[]
        def decode(path,obj,tools,**kw):
            calls.append(obj['path']);return {'status':'COMPLETE','detail_file':'functions/synthetic.json.gz'}
        with patch('compat.codegen.collect_functions',side_effect=decode),patch('compat.codegen.llvm_tool',return_value={}):
            run_codegen_phase(manifests,roots,self.tools,'static',priorities=priority_paths(findings))
        self.assertEqual(calls,[name for name in ('/confirmed_risk','/other_risk','/review','/uncertain','/ordinary') for _ in range(2)])
        self.assertEqual(findings,before);self.assertEqual(manifests[0]['codegen_pair_counts']['same_content'],1)
        schedule=manifests[0]['codegen_scheduling'];self.assertEqual(schedule['budget_seconds'],1800)
        self.assertTrue(all(row['completed']==1 and row['deferred']==0 for row in schedule['categories'].values()))
    def test_deadline_defers_ordinary_after_priority_and_counts_every_pair(self):
        manifests,roots,findings=self.fixture();calls=[]
        def decode(path,obj,tools,**kw):
            calls.append(obj['path']);return {'status':'COMPLETE','detail_file':'functions/synthetic.json.gz'}
        def clock(*args):return 0 if len(calls)>=4 else 1800
        with patch('compat.codegen.collect_functions',side_effect=decode),patch('compat.codegen.llvm_tool',return_value={}),patch('compat.analysis_pipeline.remaining',side_effect=clock):
            run_codegen_phase(manifests,roots,self.tools,'static',priorities=priority_paths(findings))
        self.assertEqual(calls,['/confirmed_risk']*2+['/other_risk']*2)
        schedule=manifests[0]['codegen_scheduling'];self.assertEqual(schedule['categories']['ordinary']['deferred'],1)
        self.assertEqual(schedule['categories']['confirmed_risk']['completed'],1)
        self.assertEqual(sum(v['pairs'] for v in schedule['categories'].values()),5)
    def test_legacy_reuse_does_not_invent_a_fresh_scheduling_measurement(self):
        from compat.codegen import compare_codegen
        manifest={'elf_objects':[],'codegen_pair_counts':{'same_content':7,'compared':2,'deferred':1}}
        summary,_=compare_codegen(manifest,manifest,self.config,self.output)
        self.assertEqual(summary['scheduling']['status'],'NOT_EXECUTED');self.assertEqual(summary['pair_scheduling']['compared'],2)
