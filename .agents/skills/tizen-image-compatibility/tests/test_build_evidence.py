"""Compiler/linker declarations and observations never prove source identity."""
import unittest
import test_framework  # Register the installed scripts path without tool discovery.


class BuildEvidenceTests(unittest.TestCase):
    def test_comment_compiler_and_linker_are_separate_observations(self):
        from compat.build_evidence import parse_comment
        rows=parse_comment(b'\0GCC: (GNU) 14.2.0\0Linker: LLD 22.1.8\0clang version 22.1.8\0')
        self.assertEqual({(r['role'],r['family']) for r in rows},{('compiler','GCC'),('compiler','CLANG'),('linker','LLD')})
        self.assertTrue(all(r['source']=='ELF_COMMENT' for r in rows))
        self.assertTrue(all(r['status']=='OBSERVED' for r in rows))

    def test_dwarf_producers_remain_observations_and_do_not_become_build_options(self):
        from compat.build_evidence import parse_producers
        text='    <a> DW_AT_producer : (indirect string, offset: 0): GNU C17 14.2.0 -g -O2\n'+\
             '    <b> DW_AT_producer : clang version 22.1.8\n'
        rows=parse_producers(text)
        self.assertEqual({r['family'] for r in rows},{'GCC','CLANG'})
        self.assertTrue(all(r['source']=='DWARF_PRODUCER' for r in rows))
        self.assertTrue(all('options' not in r for r in rows))

    def test_image_toolchain_label_is_declared_and_conflict_is_unknown(self):
        from compat.build_evidence import parse_declarations,compare_build
        info=parse_declarations('Compiler: GCC 14.2.0\nLinker: GNU ld 2.43\n')
        self.assertTrue(all(r['status']=='DECLARED' for r in info))
        a={'image':{'toolchain':'gcc'},'elf_objects':[],'build_evidence':{'declarations':info}}
        b={'image':{'toolchain':'llvm'},'elf_objects':[],'build_evidence':{'declarations':info}}
        summary,findings=compare_build(a,b)
        self.assertTrue(any(r['reason_code']=='TOOLCHAIN_LABEL_MISMATCH' for r in findings))
        self.assertTrue(all(r['status']=='UNKNOWN' for r in findings))
        self.assertNotEqual(summary['factors']['TOOLCHAIN']['status'],'VERIFIED')

    def test_mixed_runtime_compilers_do_not_trigger_per_library_label_failures(self):
        from compat.build_evidence import compare_build
        m={'image':{'toolchain':'llvm'},'elf_objects':[
            {'build_evidence':{'observed':[{'family':'GCC','role':'compiler','source':'ELF_COMMENT'}]}},
            {'build_evidence':{'observed':[{'family':'CLANG','role':'compiler','source':'ELF_COMMENT'}]}}]}
        summary,rows=compare_build(m,m)
        self.assertFalse(any(r['reason_code']=='TOOLCHAIN_LABEL_MISMATCH' for r in rows))
        self.assertEqual(summary['observed']['candidate']['compiler_families'],{'CLANG':1,'GCC':1})

    def test_absent_build_or_source_proof_remains_unknown(self):
        from compat.build_evidence import compare_build
        m={'image':{},'elf_objects':[]}
        summary,rows=compare_build(m,m)
        self.assertEqual(set(summary['factors']),{'SOURCE','TOOLCHAIN','INSTRUMENTATION','UNKNOWN'})
        self.assertEqual(summary['factors']['SOURCE']['status'],'UNKNOWN')
        self.assertFalse(any(r['status']=='INCOMPATIBLE' for r in rows))


class BuildCollectionTests(test_framework.Environment):
    def test_real_elf_comment_and_producer_are_separate_from_historical_evidence(self):
        import shutil,subprocess
        from compat.elf import collect_elf
        from compat.build_evidence import collect_object
        from compat.analysis_detail import read_detail
        if not shutil.which('gcc') or not shutil.which('readelf'):self.skipTest('Build evidence integration needs host GCC and readelf')
        source=self.base/'fixture.c';source.write_text('int fixture(void){return 1;}')
        binary=self.base/'fixture.so'
        subprocess.run(['gcc','-g','-shared','-fPIC','-nostdlib',str(source),'-o',str(binary)],check=True,capture_output=True,timeout=30)
        obj=collect_elf(binary,'/lib/fixture.so',self.tools,'static');before=list(obj['evidence'])
        record=collect_object(binary,self.tools,obj)
        self.assertEqual(obj['evidence'],before)
        self.assertTrue(any(r['source']=='ELF_COMMENT' and r['family']=='GCC' for r in record['observed']))
        self.assertTrue(any(r['source']=='DWARF_PRODUCER' for r in record['observed']))
        detail=read_detail(self.output,record['detail_file'])
        self.assertTrue(any('GNU C' in r['text'] for r in detail['records']))
        self.assertTrue(all('text' not in r for r in record['observed']))

    def test_image_toolchain_info_is_declared_not_a_compiler_execution_receipt(self):
        from compat.images import Image
        from compat.build_evidence import collect_image
        root=self.base/'root';root.mkdir();(root/'toolchain_info.txt').write_text('Compiler: GCC 14.2.0\n')
        image=Image(root,self.workspace,self.tools,'baseline')
        record=collect_image(image,{'filesystem':[{'path':'/toolchain_info.txt','type':'file'}]},self.tools)
        self.assertEqual(record['status'],'COMPLETE')
        self.assertEqual(record['declarations'][0]['status'],'DECLARED')
        self.assertEqual(record['declarations'][0]['family'],'GCC')
        self.assertNotIn('text',record['declarations'][0])
