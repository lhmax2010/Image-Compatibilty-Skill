from test_wp21_support import ReplacementFixture
from test_static_fixes import elf,symbol
from compat.replacement_closure import Context
from compat.replacement_cxx import boundary
class CxxBoundaryTests(ReplacementFixture):
    def fixture(self,name='_ZN4demo4takeENSt7__cxx1112basic_stringIcEE'):
        root=elf('/bin/demo',needed=['left.so','right.so']);left=elf('/lib/left.so',type='DYN',soname='left.so',needed=['libstdc++.so.fixture'],exports=[symbol(name)])
        right=elf('/lib/right.so',type='DYN',soname='right.so',needed=['libc++.so.fixture'],imports=[symbol(name)])
        runtimes=[elf('/lib/'+n,type='DYN',soname=n) for n in ('libstdc++.so.fixture','libc++.so.fixture')]
        m={'elf_objects':[root,left,right,*runtimes],'filesystem_path_inventory_complete':True};pair=self.pair(root,root);pair.context=Context(m,m,self.config,None)
        return pair,m
    def test_same_versioned_standard_signature_across_families_is_unknown_high(self):
        pair,m=self.fixture();rows,findings=boundary(pair,{})
        self.assertEqual(rows[0]['boundary_matches'],1);self.assertEqual(findings[0]['status'],'UNKNOWN');self.assertEqual(findings[0]['severity'],'HIGH')
    def test_version_mismatch_or_nonstandard_signature_is_not_a_boundary(self):
        pair,m=self.fixture('_ZN4demo4takeEi');self.assertEqual(boundary(pair,{})[1],[])
        pair,m=self.fixture();m['elf_objects'][1]['exports'][0]['name']+='@V1';m['elf_objects'][2]['imports'][0]['name']+='@V2'
        self.assertEqual(boundary(pair,{})[1],[])
    def test_ambiguous_or_incomplete_closure_is_not_reported_complete(self):
        pair,m=self.fixture();m['elf_objects'].append(dict(m['elf_objects'][1],path='/lib/duplicate.so'))
        rows,findings=boundary(pair,{});self.assertEqual(rows[0]['status'],'NOT_VERIFIED');self.assertEqual(findings,[])
