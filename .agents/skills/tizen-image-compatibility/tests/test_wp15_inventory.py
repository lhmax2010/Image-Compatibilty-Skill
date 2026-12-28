"""Anonymized readelf-shaped controls for the supplied native inventory diagnosis."""
import copy
import struct
from unittest.mock import patch

from test_framework import Environment
from compat.elf import collect_elf,parse_readelf
from compat.compare import compare_elf
from compat.core import hash_file


HEADER="""Class: ELF32
Data: 2's complement, little endian
Type: DYN (Shared object file)
Machine: ARM
Flags: 0x5000200, Version5 EABI, soft-float ABI
Number of section headers: 16
"""


def table(*rows):
    values=['  0: 00000000 0 NOTYPE LOCAL DEFAULT UND',*rows]
    return "Symbol table '.dynsym' contains "+str(len(values))+" entries:\n"+'\n'.join(values)+'\n\n'


NEEDS="""Version needs section '.gnu.version_r' contains 1 entry:
  000000: Version: 1 File: fixture.so Cnt: 1
  0x0010: Name: FIXTURE_1 Flags: none Version: 2

"""


class NativeInventoryTests(Environment):
    def setUp(self):
        super().setUp();self.binary=self.base/'object';self.binary.write_bytes(b'synthetic payload')

    def response(self,text,stderr='',code=0):
        return dict(stdout=text,stderr=stderr,returncode=code,error='',stdout_truncated=False,stderr_truncated=False,
            stdout_evidence='evidence/out.txt',stderr_evidence='evidence/err.txt')

    def collect(self,text,relocations='There are no relocations in this file.\n',stderr='',code=0):
        def run(argv,**kwargs):return self.response(relocations if '-r' in argv else text,'' if '-r' in argv else stderr,0 if '-r' in argv else code)
        with patch.object(self.tools,'path',return_value='readelf'),patch.object(self.tools,'run',side_effect=run):
            return collect_elf(self.binary,'/fixture',self.tools,'static')

    def test_g9a_os_specific_unique_and_unknown_binding(self):
        for token in ('<OS specific>: 10','<processor specific>: 10'):
            with self.subTest(binding=token):
                obj=self.collect(HEADER+table('  1: 00001000 4 OBJECT '+token+' DEFAULT 12 _ZN6sample5valueE'))
                self.assertTrue(obj['export_inventory_complete'])
                self.assertEqual(obj['exports'][0]['binding'],'GNU_UNIQUE')
                self.assertEqual(obj['exports'][0]['binding_raw'],token)
                peer=self.collect(HEADER+table('  1: 00001000 4 OBJECT UNIQUE DEFAULT 12 _ZN6sample5valueE'))
                self.assertEqual(peer['exports'][0]['binding'],'UNIQUE')
                self.assertFalse(any(r.get('reason_code')=='SYMBOL_BINDING_CHANGED' for r in
                    compare_elf({'elf_objects':[obj]},{'elf_objects':[peer]})))
        unknown=self.collect(HEADER+table('  1: 00001000 4 OBJECT <OS specific>: 13 DEFAULT 12 fixture'))
        self.assertEqual(unknown['unknown_binding_symbols'][0]['binding'],'BINDING_13')
        self.assertEqual(unknown['unknown_binding_symbols'][0]['binding_class'],'UNKNOWN')
        self.assertFalse(unknown['export_inventory_complete'])
        self.assertNotIn('DYNSYM_ROWS_INCONSISTENT',unknown['export_inventory_diagnostics'])
        self.assertIn('UNKNOWN_SYMBOL_BINDING',unknown['export_inventory_diagnostics'])
        text=HEADER+table('  1: 00001000 4 OBJECT <OS specific>: 10 DEFAULT 12 _ZN6sample5valueE',
                         '  2: 00001010 4 FUNC GLOBAL DEFAULT 12 api')
        before=self.collect(text);after=self.collect(text.replace('3 entries','2 entries').replace('  2: 00001010 4 FUNC GLOBAL DEFAULT 12 api\n',''))
        removed=[r for r in compare_elf({'elf_objects':[before]},{'elf_objects':[after]}) if r.get('reason_code')=='EXPORT_REMOVED']
        self.assertEqual([(r['interface'],r['status']) for r in removed],[('api','INCOMPATIBLE')])
        from compat.weak_review import Review
        empty=self.collect(HEADER+table())
        observations=compare_elf({'elf_objects':[after]},{'elf_objects':[empty]},review=Review())
        self.assertTrue(any(r.get('review',{}).get('review_kind')=='UNIQUE_CXX' and r['status']=='UNKNOWN' for r in observations))

    def test_g9a_symtab_is_not_dynsym_and_relocation_columns_are_unchanged(self):
        text=HEADER+table('  1: 00001000 4 FUNC GLOBAL DEFAULT 12 fixture')
        text+="Symbol table '.symtab' contains 2 entries:\n  0: 00000000 0 NOTYPE LOCAL DEFAULT UND\n  1: 00001000 4 OBJECT <OS specific>: 10 DEFAULT 12 private_fixture\n\n"
        obj=self.collect(text)
        self.assertEqual([s['name'] for s in obj['exports']],['fixture'])
        self.assertTrue(obj['export_inventory_complete'])

    def test_g9b_defined_required_version_global_weak_and_local_definition(self):
        text=HEADER.replace('DYN (Shared object file)','EXEC (Executable file)')+table(
            '  1: 00001000 4 OBJECT GLOBAL DEFAULT 12 first@FIXTURE_1 (2)',
            '  2: 00001004 4 OBJECT WEAK DEFAULT 12 second@FIXTURE_1')+NEEDS
        reloc="""Relocation section '.rel.dyn' at offset 0x200 contains 2 entries:
00001000 00000114 R_ARM_COPY 00001000 first@FIXTURE_1
00001004 00000214 R_ARM_COPY 00001004 second@FIXTURE_1
"""
        obj=self.collect(text,reloc)
        self.assertTrue(obj['export_inventory_complete'])
        self.assertFalse(obj['exports'])
        self.assertEqual({r['name'] for r in obj['copy_relocations']},{'first','second'})
        self.assertEqual({r['version_file'] for r in obj['defined_version_imports']},{'fixture.so'})
        self.assertTrue(all(r['defined_in_object'] for r in obj['defined_version_imports']))
        self.assertFalse(obj['imports'])  # Existing stronger COPY requirements are not counted twice.
        defined=self.collect(text,'There are no relocations in this file.\n')
        self.assertTrue(defined['export_inventory_complete']);self.assertFalse(defined['exports'])
        self.assertEqual(len(defined['imports']),2)
        self.assertFalse(defined['copy_relocations'])
        bad=self.collect(text.replace('File: fixture.so ',''),reloc)
        self.assertFalse(bad['export_inventory_complete'])

    def test_g9b_real_export_version_still_requires_definition(self):
        obj=self.collect(HEADER+table('  1: 00001000 4 FUNC GLOBAL DEFAULT 12 api@@MISSING'))
        self.assertFalse(obj['export_inventory_complete'])
        self.assertIn('VERSION_RECORDS_INCONSISTENT',obj['export_inventory_diagnostics'])

    def test_g9c_optional_attributes_retry_and_warning_controls(self):
        # This contract tests inventory/cache behavior, not optional decoder discovery.
        self.config['tools']['llvm-objdump']=None
        text=HEADER+table('  1: 00001000 4 FUNC GLOBAL DEFAULT 12 fixture')
        for both in (False,True):
            calls=[]
            def run(argv,**kw):
                calls.append(argv)
                if '-r' in argv:return self.response('There are no relocations in this file.\n')
                return self.response(text,code=1 if '-A' in argv or both and '-n' in argv else 0)
            with patch.object(self.tools,'path',return_value='readelf'),patch.object(self.tools,'run',side_effect=run):
                obj=collect_elf(self.binary,'/fixture',self.tools,'static')
            self.assertTrue(obj['export_inventory_complete'])
            self.assertEqual(obj['arch_attributes_status'],'NOT_VERIFIED')
            self.assertEqual(len(calls),5 if both else 4)  # Optional attempts + ARM relocation + separate internal inventory.
            if both:self.assertEqual(obj['notes_status'],'NOT_VERIFIED')
        obj=self.collect(text,stderr='readelf: Warning: unexpected diagnostic',code=1)
        self.assertFalse(obj['export_inventory_complete'])
        self.assertIn('READELF_DIAGNOSTIC',obj['export_inventory_diagnostics'])
        for problem in ('warning','truncated','timeout'):
            calls=[]
            def failed_retry(argv,**kw):
                calls.append(argv)
                if '-r' in argv:return self.response('There are no relocations in this file.\n')
                if '-A' in argv:return self.response(text,code=1)
                if problem=='warning':return self.response(text,stderr='readelf: Warning: fixture',code=0)
                if problem=='truncated':return self.response(text)|{'stdout_truncated':True}
                return self.response(text,code=-1)|{'error':'timeout','reason_code':'TOOL_TIMEOUT'}
            with patch.object(self.tools,'path',return_value='readelf'),patch.object(self.tools,'run',side_effect=failed_retry):
                obj=collect_elf(self.binary,'/fixture',self.tools,'static')
            self.assertFalse(obj['export_inventory_complete'])
            self.assertEqual(len(calls),4)  # Two interface attempts, ARM relocations, internal symbols.
            if problem=='timeout':self.assertEqual(obj['export_inventory_reason_code'],'TOOL_TIMEOUT')

    def malformed(self,valid=False):
        data=bytearray(1464);data[:16]=b'\x7fELF\x01\x01\x01'+bytes(9)
        struct.pack_into('<HHI',data,16,0xffff,40,1)
        struct.pack_into('<II',data,28,52 if valid else 4096,84 if valid else 8192)
        struct.pack_into('<HHHHHH',data,40,52,32,1 if valid else 99,40 if valid else 1,1,0)
        self.binary.write_bytes(data)
        text=HEADER.replace('DYN (Shared object file)','<unknown>: ffff')
        stderr='readelf: Error: Reading section headers extends past end of file\nreadelf: Error: Too many program headers\nreadelf: Warning: The e_shentsize field is invalid\n'
        return self.collect(text,stderr=stderr,code=1)

    def test_g9d_malformed_elf_is_counted_excluded_and_byte_identical(self):
        from compat.image_verdicts import export_coverage
        obj=self.malformed();obj['sha256']=hash_file(self.binary)
        self.assertEqual(obj['elf_runtime_role'],'MALFORMED_ELF')
        self.assertEqual(obj['export_inventory_status'],'NOT_APPLICABLE')
        self.assertFalse(obj['complete']);self.assertTrue(obj['classification_complete'])
        coverage=export_coverage([obj])
        self.assertEqual(coverage['malformed_elf_files'],1)
        self.assertEqual(coverage['paths']['applicable'],0)
        rows=compare_elf({'elf_objects':[obj]},{'elf_objects':[copy.deepcopy(obj)]})
        self.assertEqual([r['status'] for r in rows],['IDENTICAL'])
        self.assertNotEqual(self.malformed(valid=True)['export_inventory_status'],'NOT_APPLICABLE')

    def test_g9d_classified_malformed_file_is_not_a_collector_failure(self):
        from compat.collect import collect
        from compat.images import Image
        from compat.core import Tools
        obj=self.malformed();root=self.base/'rootfs';(root/'etc').mkdir(parents=True)
        (root/'etc/object').write_bytes(self.binary.read_bytes())
        self.config['analysis']['modes']=['elf','abi']
        with patch('compat.collect.collect_elf',return_value=obj):
            m=collect(Image(root,self.workspace,self.tools,'malformed'), 'fixture','baseline','static',self.tools,self.workspace)
        self.assertEqual(m['collector_execution']['readelf']['status'],'COMPLETE')
        self.assertEqual(m['collector_execution']['readelf']['malformed_elf_files'],1)
        self.assertFalse(m['collector_execution']['readelf']['errors'])

    def test_g9_combined_export_and_collector_checks_are_complete(self):
        from compat.collect import collect
        from compat.images import Image
        from compat.report import build_results
        from compat.run_summary import make_summary
        objects={
            'binding':self.collect(HEADER+table('  1: 00001000 4 OBJECT <OS specific>: 10 DEFAULT 12 fixture')),
            'copy':self.collect(HEADER+table('  1: 00001000 4 OBJECT WEAK DEFAULT 12 copied@FIXTURE_1')+NEEDS,
                "Relocation section '.rel.dyn' at offset 0x200 contains 1 entry:\n00001000 00000114 R_ARM_COPY 00001000 copied@FIXTURE_1\n"),
            'malformed':self.malformed()}
        root=self.base/'combined';(root/'etc').mkdir(parents=True)
        for name in objects:(root/'etc'/name).write_bytes(b'\x7fELF synthetic '+name.encode())
        self.config['analysis']['modes']=['elf','abi']
        with patch('compat.collect.collect_elf',side_effect=lambda path,*args:copy.deepcopy(objects[path.name])):
            a=collect(Image(root,self.workspace,self.tools,'combined'),'fixture','baseline','static',self.tools,self.workspace)
        b=copy.deepcopy(a);result=build_results(a,b,[],[],[],self.config);result['scope']='RUNTIME_ROOTFS'
        summary=make_summary(a,b,result,self.config,'STATIC_REPORT')
        self.assertEqual(summary['checks']['export_inventory']['status'],'COMPLETE')
        self.assertEqual(summary['checks']['collectors']['status'],'COMPLETE')
        for side in ('baseline','candidate'):
            coverage=summary['statistics'][side]['export_coverage']
            self.assertEqual(coverage['malformed_elf_files'],1)
            self.assertEqual(coverage['unique_content']['complete'],coverage['unique_content']['applicable'])
