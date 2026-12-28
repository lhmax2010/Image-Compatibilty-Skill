"""Cross-architecture relocation inventories and explicit loader prerequisites."""
from test_framework import Environment
from compat.relocations import parse_relocations,classify_relocation,loader_support
import shutil
import struct
import unittest


TEXT="""Relocation section '.rela.dyn' at offset 0x200 contains 3 entries:
 Offset             Info             Type               Symbol's Value  Symbol's Name + Addend
0000000000003000  0000000000000008 R_X86_64_RELATIVE                         1100
0000000000003008  0000000100000006 R_X86_64_GLOB_DAT      0000000000000000 fixture@V1 + 0
0000000000003010  0000000200000005 R_X86_64_COPY          0000000000004000 fixture_data@V1 + 0
"""


class RelocationTests(Environment):
    def test_all_architectures_preserve_offsets_names_and_addends(self):
        result=parse_relocations(TEXT)
        self.assertEqual(result['status'],'COMPLETE')
        self.assertEqual(result['counts']['total'],3)
        self.assertEqual(result['records'][0]['offset'],0x3000)
        self.assertEqual(result['records'][0]['addend'],0x1100)
        self.assertEqual(result['records'][1]['symbol'],'fixture@V1')
        self.assertEqual(result['counts']['by_class']['COPY'],1)
        for name in ('R_ARM_JUMP_SLOT','R_AARCH64_JUMP_SLOT','R_386_JUMP_SLOT'):
            self.assertEqual(classify_relocation(name),'PLT_GOT')

    def test_rel_has_no_invented_addend_and_tls_is_classified(self):
        result=parse_relocations("""Relocation section '.rel.dyn' at offset 0x100 contains 1 entry:
00002000 00000112 R_ARM_TLS_TPOFF32 00000000 fixture_tls
""")
        self.assertEqual(result['status'],'COMPLETE')
        self.assertIsNone(result['records'][0]['addend'])
        self.assertEqual(result['counts']['by_class']['TLS'],1)

    def test_truncation_warning_and_unparsed_rows_cannot_claim_complete(self):
        for text,complete in ((TEXT.replace('3 entries','4 entries'),True),(TEXT,False),('',True)):
            self.assertEqual(parse_relocations(text,complete=complete)['status'],'PARTIAL')

    def test_global_row_total_cannot_hide_an_incomplete_section(self):
        text="""Relocation section '.rel.one' at offset 0x100 contains 1 entry:
00002000 00000112 R_ARM_TLS_TPOFF32 00000000 fixture_tls
00002004 00000112 R_ARM_TLS_TPOFF32 00000000 fixture_tls
Relocation section '.rel.two' at offset 0x200 contains 1 entry:
"""
        self.assertEqual(parse_relocations(text)['status'],'PARTIAL')

    def test_zero_relocations_are_distinct_from_no_evidence(self):
        result=parse_relocations('There are no relocations in this file.')
        self.assertEqual(result['status'],'COMPLETE')
        self.assertEqual(result['counts']['total'],0)

    def test_relr_counts_encoded_and_expanded_separately(self):
        result=parse_relocations('There are no relocations in this file.',relr={'encoded_entries':2,'tables':[{'offsets':[4096,4100,4108]}]})
        self.assertEqual(result['counts']['relr_encoded_entries'],2)
        self.assertEqual(result['counts']['relr_decoded_relocations'],3)
        self.assertEqual(result['counts']['total'],3)

    def test_loader_capability_requires_known_machine_and_version(self):
        self.assertEqual(loader_support('RELR',40,'2.35')['status'],'UNSUPPORTED')
        self.assertEqual(loader_support('RELR',183,'2.36')['status'],'SUPPORTED')
        for machine,version in ((40,None),(0,'2.35'),(40,'unverified')):
            self.assertEqual(loader_support('RELR',machine,version)['status'],'UNKNOWN')
        self.assertEqual(loader_support('R_ARM_PRIVATE_UNKNOWN',40,'2.40')['status'],'UNKNOWN')

    def test_irelative_textrel_and_unknown_types_are_not_assumed_supported(self):
        self.assertEqual(classify_relocation('R_AARCH64_IRELATIVE'),'IRELATIVE')
        self.assertEqual(classify_relocation('R_X86_64_TLSDESC'),'TLS')
        self.assertEqual(classify_relocation('R_ARM_PRIVATE_UNKNOWN'),'OTHER')

    def test_sectionless_dynamic_byte_count_needs_word_size_and_format(self):
        text="""'PLT' relocation section at offset 0x100 contains 8 bytes:
00002000 00000116 R_ARM_JUMP_SLOT 00001001 fixture
"""
        result=parse_relocations(text,word_bytes=4,dynamic_formats={'PLT':'REL'})
        self.assertEqual(result['status'],'COMPLETE')
        self.assertEqual(result['counts']['total'],1)
        self.assertEqual(result['records'][0]['format'],'REL')
        self.assertEqual(parse_relocations(text)['status'],'PARTIAL')

    def test_engine_collects_non_arm_without_replacing_abi_evidence(self):
        from compat.elf import collect_elf
        data=bytearray(128);data[:16]=b'\x7fELF'+bytes([2,1,1,0])+bytes(8)
        struct.pack_into('<HHIQQQIHHHHHH',data,16,2,183,1,0x400000,64,0,0,64,56,1,64,0,0)
        struct.pack_into('<IIQQQQQQ',data,64,1,5,0,0x400000,0x400000,128,160,4096)
        path=self.base/'fixture';path.write_bytes(data)
        from unittest.mock import patch
        # The collection wiring contract must not assume optional flag behavior
        # from whichever binutils release happens to be installed.
        from compat.core import digest
        def run(argv,**kw):
            text=('There are no relocations in this file.\n' if '-r' in argv else
                  "Symbol table '.symtab' contains 0 entries:\n" if '-s' in argv else
                  "ELF Header:\n  Class: ELF64\n  Data: 2's complement, little endian\n  Type: EXEC (Executable file)\n  Machine: AArch64\n")
            refs=[self.tools.store_evidence(__import__('io').BytesIO(text.encode()),digest(text.encode())),self.tools.store_evidence(__import__('io').BytesIO(b''),digest(b''))]
            return dict(stdout=text,stderr='',returncode=0,error='',stdout_truncated=False,stderr_truncated=False,
                        stdout_evidence=refs[0],stderr_evidence=refs[1])
        self.config['tools']['llvm-objdump']=None
        with patch.object(self.tools,'path',side_effect=lambda name:'synthetic-readelf' if name=='readelf' else None),patch.object(self.tools,'run',side_effect=run):
            obj=collect_elf(path,'/bin/fixture',self.tools,'static')
        self.assertEqual(obj['relocations']['status'],'COMPLETE')
        self.assertEqual(obj['relocations']['counts']['total'],0)
        self.assertNotIn(obj['relocations']['evidence'][0],obj['evidence'])
