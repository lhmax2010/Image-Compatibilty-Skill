"""C04 observations use fabricated bytes, never target execution or grading."""
import copy
import gzip
import json
from pathlib import Path
import struct
from test_framework import Environment
from test_elf_structure import image32
from compat.elf_struct import read_structure
from compat.elf_inventory import arm_attributes,for_object,differences
from compat.analysis_detail import collect_structure,read_detail,publish
from compat.report_io import csv_reader


def arm_image(attrs=b'\x06\x0a\x0a\x04\x1c\x01'):
    data=bytearray(image32());struct.pack_into('<I',data,36,0x05000000)
    vendor=b'aeabi\0'+b'\x01'+struct.pack('<I',5+len(attrs))+attrs
    payload=b'A'+struct.pack('<I',4+len(vendor))+vendor
    struct.pack_into('<IIIIIIIIII',data,296,1,0x70000003,0,0,400,len(payload),0,0,1,0)
    data[400:400+len(payload)]=payload
    return data


def note_image():
    data=bytearray(image32(sections=False));struct.pack_into('<H',data,44,3)
    note=struct.pack('<III',4,4,3)+b'GNU\0'+bytes(range(4))
    struct.pack_into('<IIIIIIII',data,84,4,256,0,0,len(note),len(note),4,4)
    path=b'/lib/fixture-loader.so\0'
    struct.pack_into('<IIIIIIII',data,116,3,300,0,0,len(path),len(path),4,1)
    data[256:256+len(note)]=note;data[300:300+len(path)]=path
    return data


class C04Tests(Environment):
    def parse(self,data):
        p=self.base/'fixture';p.write_bytes(data)
        old=read_structure(p);new=read_structure(p,include_inventory=True)
        inventory=new.pop('inventory');self.assertEqual(new,old)
        return p,old,inventory

    def test_c04_02_all_identity_fields_and_failures_are_recorded(self):
        _,legacy,inv=self.parse(note_image());values={r['field']:r for r in inv['header_fields']}
        self.assertEqual(set(values),{'class','machine','endianness','type','osabi','abi_version','flags','entry','build_id'})
        self.assertEqual(values['build_id']['value'],bytes(range(4)).hex())
        self.assertTrue(all(r['status']=='OBSERVED' for r in values.values()))
        for data in (b'\x7fELF',image32()[:300],b'broken',b'\x7fELF'+bytes([9,1,1])+bytes(16)):
            with self.subTest(size=len(data)):
                _,legacy,inv=self.parse(data);self.assertEqual(inv['status'],'PARSE_ERROR');self.assertTrue(inv['reason_codes'])

    def test_c04_03_interpreter_and_roles_without_dyn_assumptions(self):
        _,_,inv=self.parse(note_image());self.assertEqual(inv['execution']['kind'],'PIE_EXECUTABLE')
        self.assertEqual(inv['execution']['interpreter']['value'],'/lib/fixture-loader.so')
        for kind,entry,dynamic,expected in ((2,0,False,'STATIC_EXECUTABLE'),(2,0,True,'NON_PIE_EXECUTABLE'),(3,0,True,'SHARED_LIBRARY'),(3,100,False,'UNCERTAIN')):
            data=bytearray(image32(kind=kind,dynamic=dynamic));struct.pack_into('<I',data,24,entry)
            _,_,inv=self.parse(data);self.assertEqual(inv['execution']['kind'],expected)
        data=note_image();data[300]=0
        _,legacy,inv=self.parse(data);self.assertEqual(inv['execution']['kind'],'UNCERTAIN')
        self.assertEqual(inv['execution']['interpreter']['reason_codes'],['PT_INTERP_STRING_INVALID'])

    def test_c04_04_arm_fields_unknowns_and_field_level_changes(self):
        _,_,a=self.parse(arm_image());fields={r['field']:r for r in a['architecture_fields']}
        self.assertEqual(fields['ARM_EABI_VERSION']['value'],5)
        self.assertEqual(fields['Tag_CPU_arch']['value'],10)
        self.assertEqual(fields['Tag_FP_arch']['value'],4)
        self.assertEqual(fields['Tag_ABI_VFP_args']['value'],1)
        _,_,b=self.parse(arm_image(b'\x06\x0a\x0a\x04\x1c\x00'))
        changes=list(differences(a,b));self.assertEqual([x['field'] for x in changes],['Tag_ABI_VFP_args'])
        self.assertFalse(changes[0]['finding_created'])
        _,_,missing=self.parse(image32());self.assertTrue(all(x['status']=='UNKNOWN' for x in missing['architecture_fields']))

    def test_c04_04_aarch64_properties_missing_is_unknown(self):
        data=bytearray(256);data[:16]=b'\x7fELF'+bytes([2,1,1,0])+bytes(8)
        struct.pack_into('<HHIQQQIHHHHHH',data,16,3,183,1,0,64,0,0,64,56,2,64,0,0)
        struct.pack_into('<IIQQQQQQ',data,64,1,5,0,0x400000,0x400000,256,256,4096)
        struct.pack_into('<IIQQQQQQ',data,120,4,4,176,0x4000b0,0x4000b0,32,32,8)
        struct.pack_into('<III4sIII4x',data,176,4,16,5,b'GNU\0',0xc0000000,4,3)
        _,_,inv=self.parse(data);self.assertEqual({r['field']:r['value'] for r in inv['architecture_fields']},{'aarch64_bti':True,'aarch64_pac':True})
        struct.pack_into('<I',data,196,1)
        _,_,missing=self.parse(data);self.assertTrue(all(r['status']=='UNKNOWN' for r in missing['architecture_fields']))

    def test_attribute_errors_do_not_rewrite_legacy_structure_or_raise_limits(self):
        _,legacy,inv=self.parse(arm_image(b'\x06\x80'))
        self.assertEqual(legacy['status'],'COMPLETE');self.assertIn('ARM_ATTRIBUTE_ULEB_INVALID',inv['architecture_reason_codes'])
        data=arm_image();p=self.base/'limited';p.write_bytes(data)
        baseline=read_structure(p,max_bytes=220)
        supplemented=read_structure(p,max_bytes=220,include_inventory=True);supplemented.pop('inventory')
        self.assertEqual(baseline,supplemented)

    def test_supplement_sidecar_preserves_legacy_hash_and_is_linked_from_report(self):
        p,legacy,_=self.parse(arm_image());ref=publish(self.tools,'structure',legacy)
        result=collect_structure(p,self.tools)
        self.assertEqual(result['detail_file'],ref)
        self.assertIn('inventory_file',result)
        inv=read_detail(self.output,result['inventory_file']);self.assertEqual(inv['schema'],'elf-observations/1')
        a=self.blank()|{'elf_objects':[{'path':'/lib/fixture.so','structure':result}]};b=copy.deepcopy(a)
        from compat.structured_report import write_csvs
        files=write_csvs(self.output,a,b,self.tools.artifact_integrity)
        self.assertEqual(files['structure-elf-identity.csv.gz'],2)
        with gzip.open(self.output/'structure-elf-identity.csv.gz','rt') as stream:
            rows=list(csv_reader(stream));self.assertEqual(len(json.loads(rows[0]['record'])['header_fields']),9)
        from compat.report import build_results,generate
        generated=build_results(a,b,[],[],[],self.config)
        generate(self.output,a,b,generated,self.config,tools=self.tools)
        self.assertIn('structure-elf-identity.csv.gz',(self.output/'summary.md').read_text())
        self.assertIn('structure-architecture-fields.csv.gz',(self.output/'index.html').read_text())
