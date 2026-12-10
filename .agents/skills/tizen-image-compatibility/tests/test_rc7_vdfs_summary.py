"""Fabricated vendor summaries; host fixtures only, no vendor inputs or tools."""
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch
import test_rc3_validation as fixtures
from compat.trusted_extractor import listing_counts,extract
from compat.flash import PreparationError


def summary(files=1,folders=1,inodes=77):
    return ('- log blk size(page) : 12 (4096 byte)\n'
            '- img inode cnt : '+str(inodes)+'\n'
            '- files cnt : '+str(files)+'\n'
            '- folders cnt : '+str(folders)+'\n'
            '+ volume_begins(1) (len : 0x200) +\n'
            '* reported size : synthetic units\n')

LOSS='[VDFS-ERROR]: cannot set xattr security.FIXTURE for file /etc/item (err:1)\n'


class VendorSummaryTests(unittest.TestCase):
    def fixture(self):
        f=fixtures.VdfsMetadataLossTests();f.setUp();self.addCleanup(f.doCleanups);return f

    def run_fixture(self,listing,*,layout='regular',errors=LOSS,code=255,cleanup='VERIFIED'):
        f=self.fixture();self.current=f
        def capture(argv,env,out,err,timeout,limit,cwd=None,**kw):
            if '--version' in argv:out.write(b'fixture version 1.0');return 0,'','VERIFIED'
            if '--list' in argv:out.write(listing.encode());return 0,'','VERIFIED'
            root=Path(cwd)/'rootfs';(root/'etc').mkdir(parents=True)
            target=root/'etc/item';target.write_bytes(b'data')
            if layout in ('paths','unique'):(root/'alias').symlink_to('etc/item')
            if layout=='unique':
                os.link(target,root/'etc/second');os.link(target,root/'etc/third')
            err.write(errors.encode());return code,'',cleanup
        f.record={}
        with patch('compat.core.Tools.capture_bounded',side_effect=capture):
            return extract(f.source,'vdfs',f.work,f.tools,record=f.record)

    def test_vendor_summary_parses_without_inventing_byte_totals(self):
        self.assertEqual(listing_counts(summary(),'vdfs-info'),(1,None))
        value=listing_counts(summary(),'vdfs-info',details=True)
        self.assertEqual(value['folders'],1);self.assertEqual(value['image_inodes'],77)
        self.assertEqual(value['bytes_status'],'NOT_PROVIDED');self.assertIsNone(value['bytes'])

    def test_three_exact_bases_and_both_root_folder_rules(self):
        for layout,count,basis,folders,rule in (
            ('regular',1,'REGULAR_PATHS',1,'ROOT_EXCLUDED'),
            ('paths',2,'NON_DIRECTORY_PATHS',2,'ROOT_INCLUDED'),
            ('unique',2,'NON_DIRECTORY_UNIQUE_INODES',1,'ROOT_EXCLUDED')):
            with self.subTest(basis=basis):
                tree=self.run_fixture(summary(count,folders),layout=layout)
                listing=tree['extractor']['listing']
                self.assertTrue(listing['inventory_match'])
                self.assertEqual(listing['count_basis_matched'],basis)
                self.assertEqual(listing['folder_count_rule'],rule)
                self.assertEqual(tree['extraction_status'],'EXTRACTED_WITH_METADATA_LOSS')
                self.assertFalse((self.current.work/'in.img').exists())
                self.assertEqual(tree['evidence_scope']['smack'],'NOT_RESTORED')

    def test_folder_mismatch_fails_even_with_matching_files_and_inode_count(self):
        with self.assertRaisesRegex(PreparationError,'EXTRACTOR_LISTING_MISMATCH'):
            self.run_fixture(summary(1,9,3))
        listing=self.current.record['extractor']['listing']
        self.assertFalse(listing['inventory_match']);self.assertIsNone(listing['count_basis_matched'])
        self.assertTrue((self.current.work/'in.img').exists())

    def test_missing_duplicate_conflicting_or_malformed_required_lines_are_unknown(self):
        base=summary()
        for text in (base.replace('- files cnt : 1\n',''),base.replace('- folders cnt : 1\n',''),
                     base+'- files cnt : 1\n',base+'- files cnt : 2\n',base+'- folders cnt : 1\n',
                     base+'- files cnt : bad\n',base+'- img inode cnt : 77\n'):
            with self.subTest(text=text):
                with self.assertRaisesRegex(PreparationError,'EXTRACTOR_LISTING_UNVERIFIED'):self.run_fixture(text)
                self.assertEqual(self.current.record['extractor']['listing']['status'],'UNKNOWN')

    def test_size_only_and_inode_only_do_not_establish_listing_completeness(self):
        for text in ('* reported size : 4 blocks\n','- img inode cnt : 3\n',
                     '- folders cnt : 1\n- img inode cnt : 3\n'):
            with self.subTest(text=text),self.assertRaises(ValueError):listing_counts(text,'vdfs-info')
        with self.assertRaisesRegex(PreparationError,'EXTRACTOR_LISTING_MISMATCH'):
            self.run_fixture(summary(77,1,3))

    def test_optional_inode_and_legacy_forms_are_preserved(self):
        self.assertEqual(listing_counts(summary().replace('- img inode cnt : 77\n',''),'vdfs-info'),(1,None))
        for label in ('Regular files','Files','File count','Total files'):
            self.assertEqual(listing_counts(label+': 1\nTotal regular file bytes: 4\n','vdfs-info'),(1,4))
        self.assertEqual(listing_counts('Regular files: 1\n- img inode cnt : 77\n','vdfs-info'),(1,None))
        self.assertEqual(listing_counts('Regular files: 1\n- folders cnt : 1\n','vdfs-info'),(1,None))
        self.assertEqual(listing_counts('{"files": 2, "bytes": 4}','json'),(2,4))
        self.assertEqual(listing_counts('-rw-r--r-- fixture 4 item\n','erofs-list'),(1,4))
        tree=self.run_fixture('Regular files: 1\nTotal regular file bytes: 4\n',errors='',code=0)
        self.assertEqual(tree['extractor']['listing']['count_basis_matched'],'REGULAR_PATHS')
        self.assertEqual(tree['extractor']['listing']['folder_count_rule'],'NOT_PROVIDED')

    def test_matching_summary_does_not_bypass_other_error_or_cleanup_gates(self):
        for errors,code,cleanup in ((LOSS+'[VDFS-ERROR]: cannot read data\n',255,'VERIFIED'),
                                    (LOSS,255,'NOT_VERIFIED'),('',255,'VERIFIED')):
            with self.subTest(cleanup=cleanup),self.assertRaises(PreparationError):
                self.run_fixture(summary(),errors=errors,code=code,cleanup=cleanup)
        tree=self.run_fixture(summary(),errors='',code=0)
        self.assertEqual(tree['extraction_status'],'EXTRACTED');self.assertNotIn('metadata_loss',tree)

    def test_listing_projection_is_count_only_with_basis_and_folder_rule(self):
        from vd_validate import listing_projection
        tree=self.run_fixture(summary(2,1),layout='unique')
        info=tree['extractor']['listing']|{'program':'/private-fixture/tool','name':'private-fixture'}
        value=listing_projection(info)
        self.assertEqual(value['count_basis_matched'],'NON_DIRECTORY_UNIQUE_INODES')
        self.assertEqual(value['folder_count_rule'],'ROOT_EXCLUDED')
        self.assertEqual(value['folders'],1);self.assertIsNone(value['bytes'])
        self.assertNotIn('private-fixture',json.dumps(value));self.assertNotIn('program',value)
        value=listing_projection({'count_basis_matched':'private-fixture','folder_count_rule':'/private-fixture'})
        self.assertIsNone(value['count_basis_matched']);self.assertIsNone(value['folder_count_rule'])

    def test_listing_counts_survive_collection_summary_and_summary_cli(self):
        import hashlib,subprocess,sys
        from compat.images import Image
        from compat.collect import collect
        from compat.report import build_results
        from compat.run_summary import make_summary
        from compat.layer_summary import read_summary
        tree=self.run_fixture(summary(2,1),layout='unique');f=self.current
        receipt=f.base/'extraction.json';receipt.write_text(json.dumps({'extractor':tree['extractor']}))
        f.config['analysis']['modes']=['filesystem']
        image=Image(tree['root'],f.workspace,f.tools,'prepared');image.extraction_manifest=receipt
        manifest=collect(image,'fixture','baseline','quick',f.tools,f.workspace)
        result=build_results(manifest,manifest,[],[],[],f.config);result['scope']='RUNTIME_ROOTFS'
        handoff=make_summary(manifest,manifest,result,f.config)
        (f.output/'run-summary.json').write_text(json.dumps(handoff))
        expected={'NON_DIRECTORY_UNIQUE_INODES':1}
        value=read_summary(f.output)
        self.assertEqual(value['extraction_metadata']['baseline']['listing']['count_basis_matched'],expected)
        self.assertEqual(value['extraction_metadata']['candidate']['listing']['folder_count_rule'],{'ROOT_EXCLUDED':1})
        from compat.plan_exchange import create_exchange,save_block
        save_block(f.output/'plan-exchange.json',create_exchange({'elf_objects':[]},{'elf_objects':[]},[]))
        from test_framework import SKILL
        before=hashlib.sha256((f.output/'run-summary.json').read_bytes()).hexdigest()
        command=[sys.executable,str(SKILL/'scripts/analysis_summary.py'),
            '--report',str(f.output),'--plan-exchange']
        p=subprocess.run(command,capture_output=True,text=True,timeout=10)
        self.assertEqual(p.returncode,0)
        self.assertEqual(json.loads(p.stdout.splitlines()[0])['extraction_metadata']['baseline']['listing']['count_basis_matched'],expected)
        self.assertNotIn('private-fixture',p.stdout)
        self.assertEqual(before,hashlib.sha256((f.output/'run-summary.json').read_bytes()).hexdigest())
