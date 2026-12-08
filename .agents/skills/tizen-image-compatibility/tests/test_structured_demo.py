"""Reproducible byte fixtures exercise static reporting, never target execution."""
from test_framework import Environment


class StructuredDemoTests(Environment):
    def test_arm_isa_fixture_is_real_elf_with_a_complete_dynamic_symbol_inventory(self):
        from make_structured_fixture import arm_isa_fixture
        from compat.elf import collect_elf
        from compat.analysis_detail import read_detail
        import shutil
        if not shutil.which('readelf'):self.skipTest('Static fixture inspection needs host readelf')
        path=self.base/'fixture';path.write_bytes(arm_isa_fixture());before=path.read_bytes()
        self.config['codegen']['enabled']=False
        obj=collect_elf(path,'/bin/fixture',self.tools,'static')
        self.assertTrue(obj['export_inventory_complete'],obj.get('export_inventory_reason_code'))
        self.assertEqual(obj['machine'],'ARM')
        self.assertEqual(obj['exports'][0]['name'],'fixture_isa')
        geometry=read_detail(self.output,obj['structure']['detail_file'])
        self.assertEqual(geometry['status'],'COMPLETE')
        self.assertEqual(path.read_bytes(),before)
