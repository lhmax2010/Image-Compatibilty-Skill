"""Bounded, byte-only ELF geometry fixtures; no target program execution."""
import copy
from pathlib import Path
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from compat.elf_struct import read_structure, decode_relr, classify_exec_kind


def image32(*, endian='<', kind=3, sections=True, load_align=4096, dynamic=False,
            extended=False, nobits=False):
    """Minimal independent ELF32 fixture with valid file and virtual geometry."""
    data=bytearray(512)
    data[:16]=b'\x7fELF'+bytes([1,1 if endian=='<' else 2,1,0])+bytes(8)
    phnum=2 if dynamic else 1
    struct.pack_into(endian+'HHIIIIIHHHHHH',data,16,kind,40,1,0,52,256 if sections else 0,
                     0,52,32,65535 if extended else phnum,40,0 if extended or not sections else 3,
                     65535 if extended else 2 if sections else 0)
    struct.pack_into(endian+'IIIIIIII',data,52,1,0,4096,4096,256,288,5,load_align)
    if dynamic:
        struct.pack_into(endian+'IIIIIIII',data,84,2,128,4224,4224,24,24,6,4)
        struct.pack_into(endian+'iIiIiI',data,128,5,4256,10,8,0,0)
    if sections:
        names=b'\0.text\0.shstrtab\0'
        data[192:192+len(names)]=names
        if extended:
            struct.pack_into(endian+'IIIIIIIIII',data,256,0,0,0,0,0,3,2,phnum,0,0)
        struct.pack_into(endian+'IIIIIIIIII',data,296,1,8 if nobits else 1,3 if nobits else 6,
                         4320,224,16,0,0,4,0)
        struct.pack_into(endian+'IIIIIIIIII',data,336,7,3,0,0,192,len(names),0,0,1,0)
    return bytes(data)


class StructureTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/'fixture'

    def parse(self,data,**kwargs):
        self.path.write_bytes(data)
        return read_structure(self.path,**kwargs)

    def test_sections_segments_entry_and_mapping(self):
        result=self.parse(image32())
        self.assertEqual(result['status'],'COMPLETE')
        self.assertEqual(result['header']['entry'],0)
        self.assertEqual(result['sections'][1]['name'],'.text')
        self.assertEqual(result['sections'][1]['category'],'text')
        self.assertEqual(result['sections'][1]['segments'],[0])
        self.assertEqual(result['program_headers'][0]['type'],'LOAD')
        self.assertEqual(result['load']['file_bytes'],256)
        self.assertEqual(result['load']['zero_fill_bytes'],32)
        self.assertEqual(self.path.read_bytes(),image32())

    def test_big_endian_and_extended_counts(self):
        for endian in ('<','>'):
            with self.subTest(endian=endian):
                result=self.parse(image32(endian=endian,extended=True))
                self.assertEqual(result['status'],'COMPLETE')
                self.assertEqual(len(result['sections']),3)
                self.assertEqual(len(result['program_headers']),1)

    def test_sectionless_dynamic_is_recovered_from_program_headers(self):
        result=self.parse(image32(sections=False,dynamic=True))
        self.assertEqual(result['status'],'COMPLETE')
        self.assertEqual(result['sections'],[])
        self.assertEqual(result['dynamic']['source'],'PT_DYNAMIC')
        self.assertEqual(result['dynamic']['tags']['STRTAB'],[4256])
        self.assertEqual(result['dynamic']['file_offsets']['STRTAB'],160)

    def test_nobits_has_no_file_bytes(self):
        result=self.parse(image32(nobits=True))
        self.assertEqual(result['sections'][1]['file_bytes'],0)
        self.assertEqual(result['sections'][1]['memory_bytes'],16)

    def test_truncated_and_invalid_tables_remain_explicit(self):
        for data in (b'\x7fELF',image32()[:300],b'not an ELF'):
            result=self.parse(data)
            self.assertEqual(result['status'],'PARSE_ERROR')
            self.assertTrue(result['reason_codes'])

    def test_read_and_entry_budgets_are_bounded(self):
        for kwargs in ({'max_bytes':32},{'max_entries':1}):
            result=self.parse(image32(),**kwargs)
            self.assertEqual(result['status'],'PARTIAL')
            self.assertIn('STRUCTURE_BUDGET_EXCEEDED',result['reason_codes'])

    def test_invalid_load_alignment_is_not_a_confirmed_break(self):
        result=self.parse(image32(load_align=3))
        self.assertIn('LOAD_ALIGNMENT_NOT_POWER_OF_TWO',result['load']['reason_codes'])
        self.assertEqual(result['status'],'PARTIAL')

    def test_nobits_outside_file_does_not_require_reading_it(self):
        data=bytearray(image32(nobits=True))
        struct.pack_into('<I',data,296+16,1024*1024)
        self.assertEqual(self.parse(data)['status'],'COMPLETE')

    def test_relr_encoded_and_decoded_counts_and_malformed_bitmap(self):
        self.assertEqual(decode_relr([4096,0b1011],4),[4096,4100,4108])
        self.assertEqual(decode_relr([4096,3],8),[4096,4104])
        for rows in ([3],[4097],[4096,4096]):
            with self.assertRaises(ValueError):decode_relr(rows,4)
        with self.assertRaises(ValueError):decode_relr([4096,0xffffffff],4,max_relocations=2)

    def test_exec_kind_never_assumes_every_dyn_is_pie(self):
        def kind(t,entry=0,segments=(),tags=None,dynsym=False):
            return classify_exec_kind({'type':t,'entry':entry},[{'type':x} for x in segments],
                                      {'tags':tags or {}},dynsym=dynsym)
        self.assertEqual(kind('DYN',tags={'SONAME':[1]}),'SHARED_LIBRARY')
        self.assertEqual(kind('DYN',entry=100),'UNCERTAIN')
        self.assertEqual(kind('DYN',segments=('INTERP',)),'PIE_EXECUTABLE')
        self.assertEqual(kind('DYN',tags={'FLAGS_1':[0x8000000]}),'PIE_EXECUTABLE')
        self.assertEqual(kind('EXEC'),'STATIC_EXECUTABLE')
        self.assertEqual(kind('EXEC',segments=('DYNAMIC',)),'NON_PIE_EXECUTABLE')
        self.assertEqual(kind('EXEC',dynsym=True),'NON_PIE_EXECUTABLE')

    def test_ambiguous_dyn_roles_do_not_become_proved_pie_or_shared_library(self):
        self.assertEqual(classify_exec_kind({'type':'DYN','entry':0},[],{'tags':{}}),'UNCERTAIN')
        self.assertEqual(classify_exec_kind({'type':'DYN','entry':0},[{'type':'INTERP'}],
            {'tags':{'SONAME':[1]}}),'UNCERTAIN')

    def test_existing_gnu_property_helper_and_truncated_note(self):
        data=bytearray(256);data[:16]=b'\x7fELF'+bytes([2,1,1,0])+bytes(8)
        struct.pack_into('<HHIQQQIHHHHHH',data,16,3,183,1,0,64,0,0,64,56,2,64,0,0)
        struct.pack_into('<IIQQQQQQ',data,64,1,5,0,0x400000,0x400000,256,256,4096)
        struct.pack_into('<IIQQQQQQ',data,120,4,4,176,0x4000b0,0x4000b0,32,32,8)
        struct.pack_into('<III4sIII4x',data,176,4,16,5,b'GNU\0',0xc0000000,4,3)
        self.assertEqual(self.parse(data)['gnu_properties'],{'aarch64_bti':True,'aarch64_pac':True})
        struct.pack_into('<I',data,180,100)
        result=self.parse(data)
        self.assertEqual(result['status'],'PARSE_ERROR')
        self.assertIn('ELF_NOTE_TRUNCATED',result['reason_codes'])
        self.assertEqual(result['observed']['header']['machine'],183)

    def test_elf64_geometry(self):
        data=bytearray(128);data[:16]=b'\x7fELF'+bytes([2,1,1,0])+bytes(8)
        struct.pack_into('<HHIQQQIHHHHHH',data,16,2,183,1,0x400000,64,0,0,64,56,1,64,0,0)
        struct.pack_into('<IIQQQQQQ',data,64,1,5,0,0x400000,0x400000,128,160,4096)
        result=self.parse(data)
        self.assertEqual(result['status'],'COMPLETE')
        self.assertEqual(result['header']['class'],'ELF64')
        self.assertEqual(result['load']['zero_fill_bytes'],32)


if __name__=='__main__':unittest.main()
