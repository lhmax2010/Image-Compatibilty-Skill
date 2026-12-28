from test_wp21_support import ReplacementFixture
from test_static_fixes import elf,symbol
from compat.replacement_closure import Context
from compat.replacement_unwinder import unwinder
class UnwinderTests(ReplacementFixture):
    def pair_for(self,second=True):
        root=elf('/bin/demo',needed=['libgcc_s.so.fixture']+(['libunwind.so.fixture'] if second else []))
        objects=[root,elf('/lib/g.so',type='DYN',soname='libgcc_s.so.fixture',exports=[symbol('_Unwind_RaiseException')]),elf('/lib/u.so',type='DYN',soname='libunwind.so.fixture',exports=[symbol('_Unwind_Resume')])]
        m={'elf_objects':objects,'filesystem_path_inventory_complete':True};pair=self.pair(root,root);pair.context=Context(m,m,self.config,None);return pair,m
    def test_mixed_families_with_distinct_exception_functions_are_unknown_high(self):
        pair,m=self.pair_for();rows,findings=unwinder(pair,{});self.assertTrue(rows[0]['conflict']);self.assertEqual(findings[0]['reason_code'],'UNWINDER_PROVIDER_CONFLICT');self.assertEqual(findings[0]['status'],'UNKNOWN')
    def test_unloaded_second_runtime_and_single_family_do_not_conflict(self):
        pair,m=self.pair_for(False);self.assertEqual(unwinder(pair,{})[1],[])
    def test_incomplete_provider_keeps_closure_unverified(self):
        pair,m=self.pair_for();m['elf_objects'][1]['export_inventory_complete']=False
        rows,findings=unwinder(pair,{});self.assertEqual(findings,[]);self.assertEqual(rows[0]['status'],'NOT_VERIFIED')
