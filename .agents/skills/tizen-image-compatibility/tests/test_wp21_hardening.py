from test_wp21_support import ReplacementFixture
from compat.replacement_hardening import hardening
class HardeningTests(ReplacementFixture):
    def ph(self,kind,flags=4):return {'type':kind,'index':0,'offset':0,'vaddr':0,'filesz':0,'memsz':0,'flags':flags,'align':1}
    def test_all_six_mitigations_regress_as_one_unknown_security_observation(self):
        a=self.object(kind='PIE_EXECUTABLE',programs=[self.ph('GNU_RELRO'),self.ph('GNU_STACK',6)],tags={'FLAGS_1':[1]},imports=[{'name':'__stack_chk_fail'},{'name':'__memcpy_chk'}])
        b=self.object(kind='NON_PIE_EXECUTABLE',programs=[self.ph('GNU_STACK',7)],imports=[])
        rows,findings=hardening(self.pair(a,b),{});self.assertEqual(len(rows[0]['regressed']),6)
        self.assertEqual(findings[0]['status'],'UNKNOWN');self.assertEqual(findings[0]['dimension'],'security')
    def test_missing_import_inventory_does_not_prove_lost_protection(self):
        a=self.object(imports=[{'name':'__stack_chk_fail'}]);b=self.object(imports=[],complete=False)
        rows,findings=hardening(self.pair(a,b),{});self.assertEqual(findings,[]);self.assertIsNone(rows[0]['candidate']['stack_protector'])
    def test_improvements_and_shared_libraries_do_not_imply_pie_regression(self):
        a=self.object();b=self.object(tags={'BIND_NOW':[0]});rows,findings=hardening(self.pair(a,b),{})
        self.assertEqual(findings,[]);self.assertIsNone(rows[0]['baseline']['pie'])
