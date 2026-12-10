"""Cheap evidence precedes bounded paired static code reading."""
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from test_framework import Environment


class Day2SchedulingTests(Environment):
    def test_independent_phase_budgets_do_not_charge_codegen_to_cheap_work(self):
        from compat.analysis_budget import phase,gate
        clock=[0.0]
        self.config['analysis']['phase1_budget_seconds']=1200
        self.config['codegen']['budget_seconds']=1800
        with patch('compat.analysis_budget.time.monotonic',side_effect=lambda:clock[0]):
            with phase(self.tools,'PHASE1_CHEAP'):
                clock[0]=600
                self.assertIsNone(gate(self.tools,'structure'))
            with phase(self.tools,'PHASE2_CODEGEN'):
                clock[0]=2401
                self.assertEqual(gate(self.tools,'codegen'),'ANALYSIS_STAGE_TIMEOUT')
        self.assertEqual(self.tools.phase_measurements['PHASE1_CHEAP']['wall_seconds'],600)
        self.assertEqual(self.tools.phase_measurements['PHASE2_CODEGEN']['wall_seconds'],1801)
        self.assertEqual(self.tools.phase_measurements['PHASE1_CHEAP']['budget_seconds'],1200)

    def test_changed_pair_risks_precede_ordinary_pairs_and_defer_both_sides(self):
        from compat.analysis_pipeline import run_codegen_phase
        clock=[0.0];calls=[]
        self.config['codegen']['budget_seconds']=2;self.config['codegen']['workers']=1
        a={'elf_objects':[{'path':'/small','size':1},{'path':'/risk','size':100}]}
        b={'elf_objects':[{'path':'/small','sha256':'a'*64,'size':1},{'path':'/risk','sha256':'b'*64,'size':100}]}
        import hashlib
        for label,m in (('baseline',a),('candidate',b)):
            folder=self.base/label;folder.mkdir()
            for obj in m['elf_objects']:
                raw=(b'x' if label=='baseline' else b'y')*obj['size'];(folder/obj['path'].lstrip('/')).write_bytes(raw);obj['sha256']=hashlib.sha256(raw).hexdigest()
        roots=[SimpleNamespace(resolve=lambda p:self.base/'baseline'/p.lstrip('/')),
               SimpleNamespace(resolve=lambda p:self.base/'candidate'/p.lstrip('/'))]
        def collect(path,obj,tools,**kwargs):
            calls.append('/'+str(path.relative_to(self.base)));clock[0]+=1.1
            return {'status':'COMPLETE','reason_codes':[],'counts':{'functions':1}}
        with patch('compat.analysis_budget.time.monotonic',side_effect=lambda:clock[0]),patch('compat.codegen.collect_functions',side_effect=collect),patch('compat.codegen.matched_debug',return_value=None),patch('compat.codegen.llvm_tool',return_value={}):
            run_codegen_phase((a,b),roots,self.tools,'static',priorities={'/risk'})
        self.assertEqual(calls,['/baseline/risk','/candidate/risk'])
        self.assertEqual(a['elf_objects'][0]['functions']['status'],'NOT_EXECUTED')
        self.assertEqual(a['elf_objects'][0]['functions']['reason_codes'],['ANALYSIS_STAGE_TIMEOUT'])

    def test_parsed_sections_without_symtab_skip_the_host_tool(self):
        from compat.symtab import collect_symtab
        from compat.analysis_detail import publish
        detail={'status':'COMPLETE','header':{'type':'DYN'},'sections':[{'name':'.dynsym','type':'DYNSYM'}]}
        geometry={'status':'COMPLETE','detail_file':publish(self.tools,'structure',detail)}
        with patch.object(self.tools,'run',side_effect=AssertionError('Stripped inventory must not spawn readelf')):
            result=collect_symtab(self.base/'not-opened',self.tools,geometry)
        self.assertEqual(result['status'],'ABSENT_STRIPPED')
        self.assertEqual(result['counts']['symbols'],0)

    def test_cli_collects_both_cheap_sides_before_any_function_decode(self):
        from make_structured_fixture import arm_isa_fixture
        import tizen_compat
        roots=[self.base/s for s in ('baseline','candidate')]
        for index,root in enumerate(roots):
            (root/'usr/lib').mkdir(parents=True);(root/'usr/lib/fixture').write_bytes(arm_isa_fixture()+b'x'*index)
        calls=[]
        def collect(path,obj,tools,**kwargs):
            calls.append((str(path),getattr(tools,'analysis_phase',None)))
            return {'status':'PARTIAL','reason_codes':['FUNCTION_GEOMETRY_UNAVAILABLE'],'counts':{}}
        out=self.base/'phased-report'
        with patch('compat.codegen.collect_functions',side_effect=collect),patch('compat.codegen.llvm_tool',return_value={'status':'NOT_EXECUTED','reason_codes':['TOOL_UNAVAILABLE']}),patch('compat.codegen.matched_debug',return_value=None):
            code=tizen_compat.main(['--baseline',str(roots[0]),'--candidate',str(roots[1]),'--mode','static','--output',str(out)])
        self.assertIn(code,(0,1));self.assertEqual(len(calls),2)
        self.assertIn('baseline',calls[0][0]);self.assertTrue(all(p=='PHASE2_CODEGEN' for _,p in calls))
        summary=json.loads((out/'run-summary.json').read_text())
        self.assertIn('PHASE1_CHEAP',summary['analysis_phases']);self.assertIn('PHASE2_CODEGEN',summary['analysis_phases'])

    def test_payload_phase_reopens_verified_bytes_without_recollecting_exports(self):
        from compat.analysis_pipeline import collect_payload_function
        from compat.core import hash_file
        archive=self.base/'fixture.rpm';archive.write_bytes(b'synthetic archive')
        elf=self.base/'fixture';elf.write_bytes(b'synthetic ELF bytes')
        obj={'path':'/@rpm/fixture/usr/lib/fixture','package_path':'/usr/lib/fixture','rpm_archive_id':'fixture',
             'sha256':hash_file(elf),'exports':[{'name':'fixture'}]}
        manifest={'repository':{'archives':[{'id':'fixture','archive':'fixture.rpm','sha256':hash_file(archive)}]}}
        def reopen(*args,observer=None,**kwargs):observer(elf,'/usr/lib/fixture');return [],[],1
        with patch('compat.rpm_payload.extraction',side_effect=reopen),patch('compat.codegen.collect_functions',return_value={'status':'COMPLETE','counts':{'functions':1}}):
            collect_payload_function(obj,manifest,SimpleNamespace(root=archive),self.tools,'static')
        self.assertEqual(obj['functions']['counts']['functions'],1);self.assertEqual(obj['exports'],[{'name':'fixture'}])
