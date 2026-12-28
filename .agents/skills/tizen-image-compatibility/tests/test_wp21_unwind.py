import io,struct
from unittest.mock import patch
from test_wp21_support import ReplacementFixture
from compat.elf_struct import Reader,read_structure
from compat.replacement_unwind import collect,unwind
class UnwindTests(ReplacementFixture):
    def test_both_endiannesses_count_exact_cantunwind_words(self):
        for endian,label in (('<','little'),('>','big')):
            raw=struct.pack(endian+'IIII',0,1,4,0x80000001);reader=Reader(io.BytesIO(raw),len(raw),100,100)
            value=collect(reader,{'header':{'machine':40,'endianness':label},'sections':[{'name':'.ARM.exidx','size':16,'offset':0}]})
            self.assertEqual((value['entries'],value['cantunwind']),(2,1));self.assertEqual(value['ratio'],.5)
    def test_legacy_content_is_unknown_and_ratio_is_not_invented(self):
        a=self.object(sections=[self.section('.ARM.exidx',size=16)]);rows,findings=unwind(self.pair(a,a),{})
        self.assertEqual(findings,[]);self.assertEqual(rows[0]['baseline']['entries'],2);self.assertIsNone(rows[0]['baseline']['cantunwind'])
    def test_ratio_increase_is_unknown_observation_and_budget_failure_is_isolated(self):
        pair=self.pair(self.object(),self.object());a,b=pair.details;a['arm_unwind']={'status':'COMPLETE','entries':10,'cantunwind':1};b['arm_unwind']={'status':'COMPLETE','entries':10,'cantunwind':3}
        rows,findings=unwind(pair,{});self.assertEqual(findings[0]['reason_code'],'EXIDX_CANTUNWIND_INCREASED');self.assertEqual(findings[0]['status'],'UNKNOWN')
        value=collect(Reader(io.BytesIO(b''),0,0,10),{'header':{'machine':40,'endianness':'little'},'sections':[{'name':'.ARM.exidx','size':8,'offset':0}]})
        self.assertEqual(value['status'],'NOT_VERIFIED')
    def test_optional_exidx_read_does_not_replace_existing_structure_status(self):
        from test_elf_structure import image32
        path=self.base/'fixture';path.write_bytes(image32())
        with patch('compat.replacement_unwind.collect',return_value={'status':'NOT_VERIFIED'}):value=read_structure(path)
        self.assertEqual(value['status'],'COMPLETE');self.assertEqual(value['arm_unwind']['status'],'NOT_VERIFIED')
