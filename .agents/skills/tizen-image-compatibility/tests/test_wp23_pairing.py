"""One comparison pairing, not three inconsistent SONAME heuristics."""
import copy
from unittest.mock import patch
from test_framework import Environment
from test_static_fixes import elf, symbol
from compat.elf_pairing import image_pairs, peers, write
from compat.compare import compare_elf
from compat.coverage import coverage_report
from compat.resources import paired_objects, resource_report
from compat.test_scope import TestScope
from compat.report_io import csv_reader


class SharedPairingTests(Environment):
    def fixture(self):
        x=elf('/old/fixture.so',type='DYN',soname='fixture.so',exports=[symbol()])
        y=elf('/new/fixture.so',type='DYN',soname='fixture.so',exports=[symbol()])
        for o,size in ((x,100),(y,120)):o['size']=size
        return self.blank()|{'elf_objects':[x]},self.blank()|{'elf_objects':[y]}

    def test_moved_library_has_one_shared_pair_for_comparison_coverage_and_resources(self):
        a,b=self.fixture();plan=image_pairs(a,b);before=copy.deepcopy((a,b))
        self.assertEqual(plan[0]['match'],'UNIQUE_SONAME_ABI')
        findings=compare_elf(a,b,pairing=plan)
        self.assertFalse(any(f['interface']=='ELF availability' for f in findings))
        captured=[]
        import compat.coverage as coverage
        original=coverage.assess_object
        def observe(dim,path,obj,peer,*args):
            if dim=='abi':captured.append(peer)
            return original(dim,path,obj,peer,*args)
        with patch('compat.coverage.assess_object',side_effect=observe):
            coverage_report(a,b,findings,[],[],self.config,pairing=plan)
        self.assertIs(captured[0],b['elf_objects'][0])
        pairs=list(paired_objects(a,b,None,pairing=plan))
        self.assertEqual(len(pairs),1);self.assertIs(pairs[0][2],captured[0])
        self.assertEqual((a,b),before)

    def test_same_path_wins_even_if_metadata_changes_and_consumes_candidate(self):
        a,b=self.fixture();b['elf_objects'][0]['path']=a['elf_objects'][0]['path']
        b['elf_objects'][0]['machine']='other'
        plan=image_pairs(a,b);self.assertEqual(len(plan),1);self.assertEqual(plan[0]['match'],'PATH')
        self.assertTrue(any(f['interface']=='machine' and f['status']=='INCOMPATIBLE' for f in compare_elf(a,b,pairing=plan)))

    def test_ambiguous_soname_on_either_side_is_never_paired(self):
        for side in (0,1):
            a,b=self.fixture();target=(a,b)[side]
            target['elf_objects'].append(target['elf_objects'][0]|{'path':'/extra/fixture.so'})
            plan=image_pairs(a,b)
            self.assertTrue(any(p['match']=='AMBIGUOUS_SONAME_ABI' for p in plan))
            self.assertFalse(any(p['baseline_object'] and p['candidate_object'] for p in plan))
            self.assertTrue(any(f['interface']=='ELF availability' for f in compare_elf(a,b,pairing=plan)))

    def test_abi_mismatch_unknown_abi_debug_and_one_sided_objects(self):
        for update in ({'machine':'other'},{'endianness':None},{'elf_runtime_role':'DEBUG_ONLY'}):
            a,b=self.fixture();b['elf_objects'][0].update(update)
            self.assertIsNone(peers(a,b)['/old/fixture.so'])
        a,b=self.fixture();b['elf_objects']=[]
        self.assertEqual(image_pairs(a,b)[0]['match'],'BASELINE_ONLY')
        self.assertEqual(image_pairs(b,a)[0]['match'],'CANDIDATE_ONLY')

    def test_audit_csv_and_order_are_deterministic(self):
        a,b=self.fixture();a['elf_objects'].append(elf('/one-sided'))
        plan=image_pairs(a,b);write(self.output,a,b,plan);first=(self.output/'elf-pairing.csv').read_bytes()
        a['elf_objects'].reverse();self.assertEqual(plan,image_pairs(a,b));write(self.output,a,b,plan)
        self.assertEqual(first,(self.output/'elf-pairing.csv').read_bytes())
        with (self.output/'elf-pairing.csv').open() as stream:rows=list(csv_reader(stream))
        self.assertEqual({r['match'] for r in rows},{'BASELINE_ONLY','UNIQUE_SONAME_ABI'})
        self.assertTrue(all('baseline_abi' in r for r in rows))

    def test_repository_supplied_pairs_remain_authoritative(self):
        a,b=self.fixture();row={'component':'synthetic','baseline_object':a['elf_objects'][0]['path'],
            'candidate_object':b['elf_objects'][0]['path'],'safe_pair':True,'match':'EXISTING_REPOSITORY_RULE'}
        self.assertEqual(list(paired_objects(a,b,{'elf_pairs':[row]},pairing=[]))[0][0],'synthetic')
        row['safe_pair']=False
        split=list(paired_objects(a,b,{'elf_pairs':[row]}));self.assertEqual(len(split),2)
        self.assertIsNone(split[0][2]);self.assertIsNone(split[1][1])

    def test_full_image_result_registers_auditable_plan(self):
        from compat.report import build_results,generate
        a,b=self.fixture();plan=image_pairs(a,b);findings=compare_elf(a,b,pairing=plan)
        result=build_results(a,b,findings,[],[],self.config,pairing=plan)
        self.assertIs(result['_elf_pairing'],plan)
        self.assertEqual(result['elf_pairing']['by_basis'],{'UNIQUE_SONAME_ABI':1})
        generate(self.output,a,b,result,self.config,tools=self.tools)
        self.assertTrue((self.output/'elf-pairing.csv').is_file())
        self.assertEqual(result['elf_pairing_file'],'elf-pairing.csv')
