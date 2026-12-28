from test_wp21_support import ReplacementFixture
from test_static_fixes import elf,symbol
from compat.replacement_closure import Context
from compat.replacement_modes import infer,modes
class ModeTests(ReplacementFixture):
    def test_known_time_and_large_file_imports_and_unknown_are_distinguished(self):
        obj=elf(imports=[symbol('__clock_gettime64'),symbol('open64')],**{'class':'ELF32'})
        self.assertEqual(infer(obj)['time'],'WIDE_API');self.assertEqual(infer(obj)['large_file'],'WIDE_API')
        obj['imports']=[symbol('synthetic64')];self.assertEqual(infer(obj)['large_file'],'UNKNOWN')
        obj['imports']=[symbol('open'),symbol('open64')];self.assertEqual(infer(obj)['large_file'],'MIXED_API')
    def test_32_bit_consumed_provider_edge_with_different_hints_is_unknown(self):
        root=elf('/bin/demo',needed=['demo.so'],imports=[symbol('call_demo'),symbol('open')],**{'class':'ELF32'})
        provider=elf('/lib/demo.so',soname='demo.so',type='DYN',exports=[symbol('call_demo')],imports=[symbol('open64')],**{'class':'ELF32'})
        m={'elf_objects':[root,provider],'filesystem_path_inventory_complete':True};pair=self.pair(root,root);pair.context=Context(m,m,self.config,None)
        rows,findings=modes(pair,{});self.assertEqual(findings[0]['reason_code'],'TIME64_LFS_MODE_MISMATCH');self.assertEqual(findings[0]['status'],'UNKNOWN')
        root['imports']=[symbol('open')];self.assertEqual(modes(pair,{})[1],[])
    def test_64_bit_and_missing_evidence_do_not_imply_a_mismatch(self):
        obj=elf(imports=[symbol('open64')]);self.assertIsNone(infer(obj));self.assertEqual(modes(self.pair(obj,obj),{})[1],[])
        obj['class']='ELF32';obj['complete']=False;self.assertEqual(infer(obj)['status'],'NOT_VERIFIED')
    def test_public_api_identity_is_used_as_data_without_a_host_file_operation(self):
        import os
        from unittest.mock import patch
        from compat.replacement_modes import LFS
        self.assertIn(os.truncate.__name__,LFS)
        api_name=os.truncate.__name__
        with patch('compat.replacement_modes.os.truncate',side_effect=AssertionError('No host file operation')) as operation:
            self.assertEqual(infer(elf(imports=[symbol(api_name+'64')],**{'class':'ELF32'}))['large_file'],'WIDE_API')
            operation.assert_not_called()
