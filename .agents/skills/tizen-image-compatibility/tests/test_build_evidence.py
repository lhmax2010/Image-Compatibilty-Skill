"""Compiler/linker declarations and observations never prove source identity."""
from test_support import subprocess_timeout
import unittest
import test_framework  # Register the installed scripts path without tool discovery.


class BuildEvidenceTests(unittest.TestCase):
    def test_bounded_version_preview_still_detects_a_toolchain_change_beyond_preview(self):
        from compat.build_evidence import compare_build
        a={'image':{},'elf_objects':[{'build_evidence':{'observed':[{'role':'compiler','family':'GCC',
            'version':'14.2.'+str(n),'source':'ELF_COMMENT'}]}} for n in range(80)]}
        import copy
        b=copy.deepcopy(a);b['elf_objects'][-1]['build_evidence']['observed'][0]['version']='99.9.9'
        summary,_=compare_build(a,b)
        self.assertLessEqual(len(summary['observed']['baseline']['versions']),32)
        self.assertEqual(summary['observed']['baseline']['version_kinds_omitted'],48)
        self.assertEqual(summary['factors']['TOOLCHAIN']['status'],'OBSERVED_DIFFERENCE')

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
        subprocess.run(['gcc','-g','-shared','-fPIC','-nostdlib',str(source),'-o',str(binary)],check=True,capture_output=True,timeout=subprocess_timeout(30))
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

    def test_image_collection_wires_compact_build_evidence_and_reuses_verified_details(self):
        # This contract tests inventory/cache behavior, not optional decoder discovery.
        self.config['tools']['llvm-objdump']=None
        import shutil,subprocess
        from compat.images import Image
        from compat.collect import collect
        from compat.analysis_detail import read_detail
        if not shutil.which('gcc') or not shutil.which('readelf'):self.skipTest('Build evidence workflow needs host GCC and readelf')
        root=self.base/'image';(root/'lib').mkdir(parents=True)
        (root/'toolchain_info.txt').write_text('Compiler: GCC 14.2.0\n')
        source=self.base/'fixture.c';source.write_text('int fixture(void){return 3;}')
        subprocess.run(['gcc','-g','-shared','-nostdlib','-fPIC',str(source),'-o',str(root/'lib/fixture.so')],check=True,capture_output=True,timeout=subprocess_timeout(30))
        self.config['analysis']['modes']=['elf'];cache=self.base/'cache'
        first=collect(Image(root,self.workspace,self.tools,'baseline'),'fixture','baseline','static',self.tools,self.workspace,cache)
        self.assertEqual(first['build_evidence']['declarations'][0]['status'],'DECLARED')
        self.assertTrue(first['elf_objects'][0]['build_evidence']['observed'])
        from compat.core import Tools
        destination=self.base/'reused';destination.mkdir();tools=Tools(destination,self.config)
        from unittest.mock import patch
        with patch.object(tools,'run',side_effect=AssertionError('Cache must not rerun ELF collectors')):
            second=collect(Image(root,self.workspace,tools,'baseline'),'fixture','baseline','static',tools,self.workspace,cache)
        self.assertEqual(first['elf_objects'],second['elf_objects'])
        self.assertTrue(read_detail(destination,second['elf_objects'][0]['build_evidence']['detail_file'])['records'])

    def test_object_count_changes_alone_do_not_prove_a_toolchain_change(self):
        from compat.build_evidence import compare_build
        row={'build_evidence':{'observed':[{'role':'compiler','family':'GCC','version':'14.2.0','source':'ELF_COMMENT'}]}}
        a={'image':{},'elf_objects':[row]};b={'image':{},'elf_objects':[row,row]}
        summary,_=compare_build(a,b)
        self.assertEqual(summary['factors']['TOOLCHAIN']['status'],'NO_OBSERVED_DIFFERENCE')

    def test_build_records_have_csv_and_separate_hashed_sqlite_projection(self):
        import gzip
        from compat.analysis_detail import publish
        from compat.structured_report import write_csvs,index_object
        from compat.report_store import Store,unpack
        from compat.report_io import csv_reader
        record={'role':'compiler','family':'GCC','source':'ELF_COMMENT','status':'OBSERVED','version':'14.2.0'}
        obj={'path':'/lib/fixture.so','sha256':'a'*64,'build_evidence':{'status':'COMPLETE',
            'detail_file':publish(self.tools,'structure',{'format':'BUILD_EVIDENCE','status':'COMPLETE','records':[record]})}}
        a=self.blank()|{'elf_objects':[obj]}
        outputs=write_csvs(self.output,a,self.blank(),self.tools.artifact_integrity)
        self.assertEqual(outputs['structure-build-evidence.csv.gz'],1)
        with gzip.open(self.output/'structure-build-evidence.csv.gz','rt',newline='') as stream:
            self.assertEqual(next(csv_reader(stream))['object_path'],obj['path'])
        destination=self.base/'build-index';destination.mkdir();store=Store(destination,self.output,lambda:None)
        self.addCleanup(store.db.close);index_object(store,'baseline','runtime',obj)
        value=store.db.execute("SELECT payload FROM analysis_records WHERE kind='build-evidence'").fetchone()
        self.assertEqual(unpack(value['payload']),record)

    def test_rendered_build_factors_are_readable_and_keep_html_as_data(self):
        from compat.build_evidence import render_summary
        value={'observed':{'baseline':{'compiler_families':{'GCC':1},'linker_families':{},'versions':[]},
                           'candidate':{'compiler_families':{'CLANG':2},'linker_families':{'LLD':1},'versions':[]}},
               'factors':{'SOURCE':{'status':'UNKNOWN','counts':{'version_changed':2}},
                         'TOOLCHAIN':{'status':'OBSERVED_DIFFERENCE','label_conflicts':1},
                         'INSTRUMENTATION':{'status':'UNKNOWN'},'UNKNOWN':{'status':'UNKNOWN'}}}
        value['declared']={'baseline':{'user_toolchain':'GCC','image':[{'role':'compiler','family':'GCC','version':'14.2.0'}]}}
        rows=render_summary(value)
        self.assertTrue(any('operator GCC' in row[1] and 'DECLARED' in row[1] for row in rows))
        self.assertTrue(any('GCC' in row[1] and 'CLANG' in row[1] for row in rows))
        self.assertTrue(any('2 package' in row[1] for row in rows))
        self.assertTrue(all(isinstance(cell,str) and '{' not in cell and '&quot;' not in cell for row in rows for cell in row))

    def test_unrecognized_notes_are_retained_without_granting_tool_identity(self):
        from compat.build_evidence import parse_comment,parse_producers,compare_build
        notes=parse_comment(b'custom synthetic producer\0')
        producers=parse_producers('DW_AT_producer : custom synthetic frontend\n')
        self.assertEqual(notes[0]['text'],'custom synthetic producer')
        self.assertEqual(producers[0]['family'],'UNKNOWN')
        m={'image':{},'elf_objects':[{'build_evidence':{'observed':notes+producers}}]}
        summary,_=compare_build(m,m)
        self.assertEqual(summary['factors']['TOOLCHAIN']['status'],'UNKNOWN')
