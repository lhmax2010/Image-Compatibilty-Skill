"""Original structural layers cannot be starved by later interface work."""
import json,copy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from test_framework import Environment


class StructureSchedulingTests(Environment):
    def local_gap(self, reason, layer='relocations'):
        from compat.analysis_pipeline import precollect_structural_pair,STRUCTURAL_LAYERS
        from compat.analysis_budget import phase
        roots=self.roots([('fixture',(b'a',b'b'))]);self.config['analysis']['workers']=1
        def observe(path,tools):
            layers={k:{'status':'COMPLETE','reason_codes':[],'evidence':['evidence/fixed.txt']} for k in STRUCTURAL_LAYERS}
            if path.parent.name=='baseline':layers[layer].update(status='PARTIAL',reason_codes=[reason])
            return layers
        with patch('compat.elf.collect_structural_layers',side_effect=observe):
            with phase(self.tools,'PHASE1_CHEAP'):precollect_structural_pair(roots,self.tools,'static')
        return {side:self.tools.structural_precollection[side]['/fixture']['layers'] for side in ('baseline','candidate')}

    def test_detail_byte_cap_is_local_to_one_layer_and_one_side(self):
        rows=self.local_gap('ANALYSIS_DETAIL_BUDGET_EXCEEDED')
        for side,layers in rows.items():
            for name,row in layers.items():
                self.assertEqual(row['status'],'PARTIAL' if side=='baseline' and name=='relocations' else 'COMPLETE')
                self.assertEqual(row['reason_codes'],['ANALYSIS_DETAIL_BUDGET_EXCEEDED'] if side=='baseline' and name=='relocations' else [])
                self.assertEqual(row['evidence'],['evidence/fixed.txt'])

    def test_unlisted_analysis_reason_does_not_invalidate_pair(self):
        rows=self.local_gap('ANALYSIS_SYNTHETIC_LOCAL_FAILURE')
        self.assertEqual(rows['baseline']['structure']['status'],'COMPLETE')
        self.assertTrue(all(row['status']=='COMPLETE' for row in rows['candidate'].values()))
        self.assertEqual(rows['baseline']['relocations']['reason_codes'],['ANALYSIS_SYNTHETIC_LOCAL_FAILURE'])

    def test_local_parse_reason_stays_on_its_layer(self):
        rows=self.local_gap('STRUCTURE_PARSE_MISMATCH',layer='structure')
        self.assertEqual(rows['baseline']['structure']['status'],'PARTIAL')
        self.assertTrue(all(row['status']=='COMPLETE' for name,row in rows['baseline'].items() if name!='structure'))
        self.assertTrue(all(row['status']=='COMPLETE' for row in rows['candidate'].values()))

    def test_shared_rss_stop_still_invalidates_both_members(self):
        rows=self.local_gap('ANALYSIS_RSS_BUDGET_EXCEEDED')
        for layers in rows.values():
            for row in layers.values():
                self.assertEqual(row['status'],'PARTIAL')
                self.assertIn('ANALYSIS_RSS_BUDGET_EXCEEDED',row['reason_codes'])

    def test_slow_interfaces_do_not_starve_precollected_layers(self):
        from test_elf_structure import image32
        from compat.core import read_manifest
        from compat.collect import collect_elf as original
        import tizen_compat
        clock=[0.0];roots=[self.base/s for s in ('baseline','candidate')]
        for root in roots:root.mkdir();(root/'fixture').write_bytes(image32())
        config=self.base/'config.json';config.write_text(json.dumps({'analysis':{'workers':1},'codegen':{'enabled':False}}))
        calls=[]
        def slow(*args,**kwargs):
            calls.append(str(args[0]));clock[0]+=1201
            return original(*args,**kwargs)
        out=self.base/'scheduled'
        with patch('compat.analysis_budget.time.monotonic',side_effect=lambda:clock[0]),patch('compat.collect.collect_elf',side_effect=slow):
            code=tizen_compat.main(['--baseline',str(roots[0]),'--candidate',str(roots[1]),'--config',str(config),'--mode','static','--output',str(out)])
        self.assertIn(code,(0,1,3));self.assertEqual(len(calls),2)
        for side in ('baseline','candidate'):
            obj=read_manifest(out/(side+'-manifest.json.gz'))['elf_objects'][0]
            for key in ('structure','relocations','symtab','build_evidence'):
                self.assertNotIn('ANALYSIS_STAGE_TIMEOUT',obj[key]['reason_codes'])
        self.assertEqual(json.loads((out/'run-summary.json').read_text())['analysis_phases']['PHASE1_CHEAP']['budget_seconds'],1200)

    def roots(self,rows):
        result=[]
        for side in ('baseline','candidate'):
            root=self.base/side;root.mkdir(exist_ok=True);entries=[]
            for name,values in rows:
                path=root/name;path.write_bytes(b'\x7fELF'+values[side=='candidate']);entries.append(('/'+name,path,{'type':'file'}))
            result.append(SimpleNamespace(format='directory',walk=lambda entries=entries:iter(entries)))
        return result

    def test_deadline_marks_both_members_and_all_following_pairs(self):
        from compat.analysis_pipeline import precollect_structural_pair
        from compat.analysis_budget import phase
        clock=[0.0];calls=[];roots=self.roots([('z',(b'a',b'b')),('a',(b'c',b'd'))])
        self.config['analysis']['workers']=1
        def observe(path,tools):
            calls.append(path.parent.name+'/'+path.name);clock[0]+=1201
            return {k:{'status':'COMPLETE','reason_codes':[],'evidence':['evidence/fixed.txt']} for k in ('structure','symtab','relocations','build_evidence')}
        with patch('compat.analysis_budget.time.monotonic',side_effect=lambda:clock[0]),patch('compat.elf.collect_structural_layers',side_effect=observe):
            with phase(self.tools,'PHASE1_CHEAP'):precollect_structural_pair(roots,self.tools,'static')
        self.assertEqual(calls,['baseline/a'])
        for side in ('baseline','candidate'):
            for record in self.tools.structural_precollection[side].values():
                for value in record['layers'].values():self.assertIn('ANALYSIS_STAGE_TIMEOUT',value['reason_codes']);self.assertEqual(value['status'],'PARTIAL')
        self.assertEqual(self.tools.structural_precollection['baseline']['/a']['layers']['structure']['evidence'],['evidence/fixed.txt'])

    def test_changed_first_pair_order_is_deterministic(self):
        from compat.analysis_pipeline import precollect_structural_pair
        from compat.analysis_budget import phase
        roots=self.roots([('a-same',(b'a',b'a')),('z-changed',(b'b',b'c'))]);self.config['analysis']['workers']=1
        seen=[]
        def observe(path,tools):
            seen.append(path.parent.name+'/'+path.name)
            return {k:{'status':'COMPLETE','reason_codes':[]} for k in ('structure','symtab','relocations','build_evidence')}
        for _ in range(2):
            with patch('compat.elf.collect_structural_layers',side_effect=observe):
                with phase(self.tools,'PHASE1_CHEAP'):precollect_structural_pair(roots,self.tools,'static')
        self.assertEqual(seen[:4],['baseline/z-changed','candidate/z-changed','baseline/a-same','candidate/a-same'])
        self.assertEqual(seen[:4],seen[4:])

    def test_pair_deadline_does_not_mutate_completed_duplicate_paths(self):
        from compat.analysis_pipeline import precollect_structural_pair
        from compat.analysis_budget import phase
        roots=self.roots([('a',(b'a',b'b')),('z',(b'a',b'c'))]);self.config['analysis']['workers']=1;clock=[0.0]
        def observe(path,tools):
            if path.name=='z':clock[0]=1201
            return {k:{'status':'COMPLETE','reason_codes':[]} for k in ('structure','symtab','relocations','build_evidence')}
        with patch('compat.analysis_budget.time.monotonic',side_effect=lambda:clock[0]),patch('compat.elf.collect_structural_layers',side_effect=observe):
            with phase(self.tools,'PHASE1_CHEAP'):precollect_structural_pair(roots,self.tools,'static')
        for side in ('baseline','candidate'):
            self.assertEqual(self.tools.structural_precollection[side]['/a']['layers']['structure']['status'],'COMPLETE')
            self.assertEqual(self.tools.structural_precollection[side]['/z']['layers']['structure']['reason_codes'],['ANALYSIS_STAGE_TIMEOUT'])

    def test_changed_input_is_not_given_precollected_completeness(self):
        from compat.analysis_pipeline import precollect_structural_pair,precollected_layers
        from compat.analysis_budget import phase
        from compat.core import hash_file
        roots=self.roots([('fixture',(b'a',b'b'))])
        value={k:{'status':'COMPLETE','reason_codes':[]} for k in ('structure','symtab','relocations','build_evidence')}
        with patch('compat.elf.collect_structural_layers',return_value=value):
            with phase(self.tools,'PHASE1_CHEAP'):precollect_structural_pair(roots,self.tools,'static')
        path=self.base/'candidate/fixture';path.write_bytes(b'changed')
        result=precollected_layers(self.tools,'candidate','/fixture',path,hash_file(path),consume=True)
        for record in result.values():self.assertEqual(record['reason_codes'],['STRUCTURE_INPUT_CHANGED'])
        self.assertEqual(self.tools.structural_precollection['candidate'],{})

    def test_preliminary_walk_does_not_duplicate_original_traversal_errors(self):
        from compat.analysis_pipeline import precollect_structural_pair
        from compat.analysis_budget import phase
        from compat.images import Image
        roots=[]
        for side in ('baseline','candidate'):
            root=self.base/side;root.mkdir()
            roots.append(Image(root,self.workspace,self.tools,side))
        def walk(root,**kwargs):
            kwargs['onerror'](PermissionError('synthetic unreadable directory'))
            return iter(())
        with patch('compat.images.os.walk',side_effect=walk):
            with phase(self.tools,'PHASE1_CHEAP'):precollect_structural_pair(roots,self.tools,'static')
        self.assertEqual([image.errors for image in roots],[[],[]])
