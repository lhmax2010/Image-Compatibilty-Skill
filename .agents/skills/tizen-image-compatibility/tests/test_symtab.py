"""Local/internal symbols never alter the dynamic export evidence contract."""
from test_framework import Environment
from compat.symtab import parse_symtab,clone_base,collect_symtab
from unittest.mock import patch
from test_elf_structure import image32
import shutil
import unittest


TEXT="""Symbol table '.dynsym' contains 1 entry:
   Num:    Value  Size Type    Bind   Vis      Ndx Name
     0: 00000000     0 NOTYPE  LOCAL  DEFAULT  UND

Symbol table '.symtab' contains 8 entries:
   Num:    Value  Size Type    Bind   Vis      Ndx Name
     0: 00000000     0 NOTYPE  LOCAL  DEFAULT  UND
     1: 00001001    12 FUNC    LOCAL  DEFAULT    2 fixture.isra.3
     2: 00001001    12 FUNC    GLOBAL DEFAULT    2 fixture_alias
     3: 00001000     0 NOTYPE  LOCAL  DEFAULT    2 $t.0
     4: 00001004     0 NOTYPE  LOCAL  DEFAULT    2 $d.0
     5: 00000000     4 OBJECT  LOCAL  DEFAULT  COM local_common
     6: 00000001     0 NOTYPE  LOCAL  DEFAULT  ABS local_absolute
     7: 00000000     0 FUNC    WEAK   DEFAULT  UND weak_import
"""


class SymtabTests(Environment):
    def test_dynsym_and_internal_symbols_are_kept_separate(self):
        result=parse_symtab(TEXT)
        self.assertEqual(result['status'],'COMPLETE')
        self.assertEqual(len(result['symbols']),8)
        self.assertEqual(result['counts']['by_binding']['LOCAL'],6)
        self.assertEqual(result['counts']['common'],1)
        self.assertEqual(result['counts']['absolute'],1)
        self.assertEqual(result['counts']['undefined_weak'],1)
        self.assertEqual(len(result['mapping_symbols']),2)

    def test_aliases_and_icf_are_candidates_without_double_counted_bytes(self):
        result=parse_symtab(TEXT)
        self.assertEqual(len(result['alias_groups']),1)
        self.assertEqual(len(result['icf_candidates']),1)
        self.assertEqual(result['counts']['function_bytes_unique'],12)
        self.assertEqual(result['symbols'][1]['clone_base'],'fixture')

    def test_stripped_is_distinct_from_failed_or_truncated_inventory(self):
        self.assertEqual(parse_symtab(TEXT.split("Symbol table '.symtab'")[0])['status'],'ABSENT_STRIPPED')
        for text in (TEXT.replace('8 entries','9 entries'),TEXT.replace('     7:','     9:'),TEXT+'\n'+TEXT):
            self.assertEqual(parse_symtab(text)['status'],'PARTIAL')
        self.assertEqual(parse_symtab(TEXT,complete=False)['status'],'PARTIAL')

    def test_unknown_binding_and_mapping_symbols_are_preserved(self):
        result=parse_symtab(TEXT.replace('GLOBAL DEFAULT','<OS specific>: 11 DEFAULT'))
        self.assertEqual(result['status'],'COMPLETE')
        self.assertEqual(result['symbols'][2]['binding'],'BINDING_11')
        self.assertEqual(result['mapping_symbols'][0]['mode'],'THUMB')

    def test_clone_suffixes_do_not_collapse_different_interfaces(self):
        self.assertEqual(clone_base('fixture.constprop.2.isra.5'),'fixture')
        self.assertEqual(clone_base('fixture.cold'),'fixture')
        self.assertEqual(clone_base('fixture.llvm.abcdef'),'fixture')
        self.assertNotEqual(clone_base('fixture_a'),clone_base('fixture_b'))

    def test_missing_tool_is_reported_not_counted_as_stripped(self):
        self.config['tools']['readelf']=False
        path=self.base/'fixture';path.write_bytes(b'\x7fELF')
        result=collect_symtab(path,self.tools)
        self.assertEqual(result['status'],'NOT_EXECUTED')
        self.assertEqual(result['reason_codes'],['TOOL_UNAVAILABLE'])

    def test_engine_adds_internal_inventory_without_changing_abi_evidence(self):
        from compat.elf import collect_elf
        path=self.base/'fixture';path.write_bytes(image32())
        with patch.object(self.tools,'path',return_value=None):
            before=collect_elf(path,'/lib/fixture.so',self.tools,'static')
        self.assertIn('symtab',before)
        self.assertEqual(before['symtab']['status'],'NOT_EXECUTED')
        self.assertEqual(before.get('evidence',[]),[])
        self.assertFalse(before['export_inventory_complete'])

    @unittest.skipUnless(shutil.which('gcc') and shutil.which('readelf'),'Cache integration needs host GCC/readelf for data only')
    def test_cached_internal_details_restore_without_running_collectors(self):
        # This contract tests inventory/cache behavior, not optional decoder discovery.
        self.config['tools']['llvm-objdump']=None
        from compat.collect import collect
        from compat.images import Image
        from compat.core import Tools
        from make_synthetic_fixture import create
        create(self.base/'images');self.config['analysis']['modes']=['elf']
        image=Image(self.base/'images/baseline',self.workspace,self.tools,'baseline');cache=self.base/'cache'
        first=collect(image,'fixture','baseline','static',self.tools,self.workspace,cache)
        out=self.base/'restored';tools=Tools(out,self.config)
        with patch.object(tools,'run',wraps=tools.run) as commands:
            restored=collect(image,'fixture','baseline','static',tools,self.workspace,cache)
        self.assertEqual(first,restored)
        self.assertEqual(commands.call_count,0)
        for kind in ('structure','symtab'):
            ref=restored['elf_objects'][0][kind]['detail_file']
            self.assertEqual((out/ref).read_bytes(),(self.output/ref).read_bytes())
            self.assertTrue(tools.artifact_integrity[ref]['crc_ok'])
        # Corruption affects the disposable cache only; recollect from the
        # unchanged source rather than granting cached inventory credit.
        cached=cache/restored['elf_objects'][0]['symtab']['detail_file']
        data=bytearray(cached.read_bytes());data[-8]^=1;cached.write_bytes(data)
        out2=self.base/'recollected';tools2=Tools(out2,self.config)
        with patch.object(tools2,'run',wraps=tools2.run) as commands:
            recollected=collect(image,'fixture','baseline','static',tools2,self.workspace,cache)
        self.assertGreater(commands.call_count,0)
        self.assertEqual(recollected,first)
