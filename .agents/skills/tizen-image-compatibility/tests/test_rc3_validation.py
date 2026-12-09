"""Synthetic host extractor results, never execution of image programs."""
import json
import shutil
import sys
from pathlib import Path
from unittest.mock import patch

from test_framework import Environment
from compat.flash import PreparationError


class VdfsMetadataLossTests(Environment):
    def setUp(self):
        super().setUp()
        self.bootstrap=self.base/'bootstrap';(self.bootstrap/'bin').mkdir(parents=True)
        shutil.copyfile(Path(sys.executable).resolve(),self.bootstrap/'bin/extract-fixture')
        (self.bootstrap/'bin/extract-fixture').chmod(0o755)
        fake=self.base/'argv-only-bwrap';fake.write_text('#!/bin/sh\nexit 99\n');fake.chmod(0o755)
        self.config['tools']['bwrap']=str(fake)
        self.config['preparation']['trusted_extractor']={'enabled':True,'root':str(self.bootstrap),'formats':{
            'vdfs':{'program':'/bin/extract-fixture','args':['-o','{output}','{input}'],'version_args':['--version']}}}
        self.source=self.base/'image.bin';self.source.write_bytes(b'synthetic image')
        self.work=self.base/'extract';self.work.mkdir()
        self.spec=self.config['preparation']['trusted_extractor']['formats']['vdfs']
        self.spec['preserves_mode']=False
        self.spec['listing']={'program':'/bin/extract-fixture','args':['--list','{input}'],'parser':'vdfs-info'}

    def run_extract(self,errors='',code=0,listing='Regular files: 1\nTotal regular file bytes: 4\n',error='',cleanup='VERIFIED',guard_stop=False):
        from compat.trusted_extractor import extract
        def capture(argv,env,out,err,timeout,limit,cwd=None,**kw):
            if '--version' in argv:out.write(b'fixture version 1.0');return 0,'','VERIFIED'
            if '--list' in argv:out.write(listing.encode());return 0,'','VERIFIED'
            root=Path(cwd)/'rootfs';(root/'etc').mkdir(parents=True)
            (root/'etc/config').write_bytes(b'data');(root/'link').symlink_to('etc/config')
            err.write(errors.encode())
            if guard_stop:self.assertFalse(kw['keep_running']())
            return code,error,cleanup
        self.record={}
        with patch('compat.core.Tools.capture_bounded',side_effect=capture):
            return extract(self.source,'vdfs',self.work,self.tools,record=self.record)

    def test_xattr_only_nonzero_and_matching_regular_inventory_is_accepted(self):
        tree=self.run_extract('[VDFS-ERROR]: cannot set xattr security.SMACK64 for file /etc/config (err:1)\n',255)
        self.assertEqual(tree['extraction_status'],'EXTRACTED_WITH_METADATA_LOSS')
        self.assertEqual(tree['metadata_loss'],{'security_xattrs_unset':1,'system_xattrs_unset':0,'xattr_names':[{'name':'SMACK64','count':1}],'system_xattr_names':[]})
        self.assertEqual(tree['regular_files'],1);self.assertEqual(tree['bytes'],4)
        self.assertEqual(tree['files'],3)  # Includes directory and symlink; listing excludes both.
        self.assertTrue(tree['complete']);self.assertFalse((self.work/'in.img').exists())
        self.assertEqual(tree['evidence_scope']['smack'],'NOT_RESTORED')
        self.assertEqual(tree['evidence_scope']['xattrs'],'NOT_RESTORED')
        self.assertFalse(tree['metadata']['/etc/config']['metadata_available']['smack'])
        self.assertEqual(self.record['extractor']['exit_code'],255)

    def test_other_error_fails_and_keeps_writable_copy(self):
        with self.assertRaisesRegex(PreparationError,'TRUSTED_EXTRACTION_FAILED'):
            self.run_extract('[VDFS-ERROR]: cannot set xattr security.SMACK64 for file /etc/config (err:1)\n[VDFS-ERROR]: cannot read data\n',255)
        self.assertTrue((self.work/'in.img').exists())
        self.assertEqual(self.record['extractor']['vdfs_errors']['by_reason']['OTHER'],1)

    def test_listing_mismatch_fails(self):
        with self.assertRaisesRegex(PreparationError,'EXTRACTOR_LISTING_MISMATCH'):
            self.run_extract('[VDFS-ERROR]: cannot set xattr security.SMACK64 for file /etc/config (err:1)\n',255,
                             listing='Regular files: 2\nTotal regular file bytes: 4\n')
        self.assertTrue((self.work/'in.img').exists())

    def test_clean_zero_exit_retains_normal_success(self):
        tree=self.run_extract()
        self.assertEqual(tree['extraction_status'],'EXTRACTED');self.assertNotIn('metadata_loss',tree)
        self.assertEqual(tree['extractor']['listing']['inventory_match'],True)

    def test_zero_exit_other_error_is_not_success(self):
        with self.assertRaisesRegex(PreparationError,'TRUSTED_EXTRACTION_FAILED'):
            self.run_extract('[VDFS-ERROR]: cannot set xattr security.SMACK64 for file /etc/config (err:13)\n')

    def test_missing_listing_cannot_admit_nonzero_xattr_result(self):
        self.spec.pop('listing')
        with self.assertRaisesRegex(PreparationError,'EXTRACTOR_LISTING_UNVERIFIED'):
            self.run_extract('[VDFS-ERROR]: cannot set xattr security.SMACK64 for file /etc/config (err:1)\n',255)

    def test_timeout_output_limit_and_cleanup_failure_cannot_be_excused(self):
        import shutil
        for error,cleanup in (('timeout','VERIFIED'),('output_limit','VERIFIED'),('','NOT_VERIFIED')):
            with self.subTest(error=error,cleanup=cleanup):
                shutil.rmtree(self.work);self.work.mkdir()
                with self.assertRaises(PreparationError):
                    self.run_extract('[VDFS-ERROR]: cannot set xattr security.SMACK64 for file /etc/config (err:1)\n',255,error=error,cleanup=cleanup)

    def test_nonzero_without_classified_errors_remains_failure(self):
        with self.assertRaisesRegex(PreparationError,'TRUSTED_EXTRACTION_FAILED'):self.run_extract(code=255)

    def test_live_guard_cannot_be_overridden_by_metadata_loss(self):
        self.config['analysis']['max_extract_files']=1
        # Listing cannot itself exceed the admission limit in this control.
        with self.assertRaisesRegex(PreparationError,'EXTRACT_LIMIT_EXCEEDED'):
            self.run_extract('[VDFS-ERROR]: cannot set xattr security.SMACK64 for file /etc/config (err:1)\n',255,guard_stop=True)

    def test_ambiguous_listing_cannot_verify_metadata_loss(self):
        with self.assertRaisesRegex(PreparationError,'EXTRACTOR_LISTING_UNVERIFIED'):
            self.run_extract('[VDFS-ERROR]: cannot set xattr security.SMACK64 for file /etc/config (err:1)\n',255,
                listing='Regular files: 1\nRegular files: 2\nTotal regular file bytes: 4\n')

    def test_exact_error_grammar_and_counted_labels(self):
        from compat.trusted_extractor import vdfs_errors
        a='[VDFS-ERROR]: cannot set xattr security.SMACK64 for file /synthetic path (err:1)\n'
        result=vdfs_errors(a+a,'[VDFS-ERROR]: cannot set xattr security.CAPABILITY for file /fixture (err:1)\n')
        self.assertEqual(result['by_reason'],{'XATTR_SECURITY_UNSET':3})
        self.assertEqual(result['xattr_names'],[{'name':'CAPABILITY','count':1},{'name':'SMACK64','count':2}])
        for line in (a.rstrip()+' trailing','prefix '+a,a.replace('security.','user.'),a.replace('(err:1)','(err:2)')):
            self.assertEqual(vdfs_errors(line,'')['by_reason'],{'OTHER':1})

    def test_metadata_loss_survives_assembly_resume_and_summary(self):
        from compat.assembly import prepare_assembled,resume
        from compat.images import Image
        from compat.collect import collect
        from compat.run_summary import make_summary
        from compat.report import build_results
        images=self.base/'images';images.mkdir();raw=bytearray(8192);raw[1024:1032]=b'VDFS0004'
        (images/'system.img').write_bytes(raw)
        self.config['preparation']['system_partition']='system.img'
        def capture(argv,env,out,err,timeout,limit,cwd=None,**kw):
            if '--version' in argv:out.write(b'fixture version 1.0');return 0,'','VERIFIED'
            if '--list' in argv:out.write(b'Regular files: 1\nTotal regular file bytes: 4\n');return 0,'','VERIFIED'
            root=Path(cwd)/'rootfs';(root/'etc').mkdir(parents=True);(root/'etc/config').write_bytes(b'data')
            err.write(b'[VDFS-ERROR]: cannot set xattr security.SMACK64 for file /etc/config (err:1)\n')
            return 255,'','VERIFIED'
        output=self.base/'assembled'
        with patch('compat.core.Tools.capture_bounded',side_effect=capture):record=prepare_assembled(images,output,self.tools)
        self.assertEqual(record['status'],'READY')
        self.assertEqual(record['partitions'][0]['status'],'EXTRACTED_WITH_METADATA_LOSS')
        self.assertEqual(resume(images,output,self.tools)['metadata_loss']['security_xattrs_unset'],1)
        self.config['analysis']['modes']=['filesystem']
        image=Image(output,self.workspace,self.tools,'prepared')
        self.assertEqual(image.evidence_scope({'smack':True,'xattrs':True})['smack'],'NOT_RESTORED')
        manifest=collect(image,'fixture','baseline','quick',self.tools,self.workspace)
        self.assertEqual(manifest['image']['input_evidence_scope']['smack'],'NOT_RESTORED')
        result=build_results(manifest,manifest,[],[],[],self.config);result['scope']='RUNTIME_ROOTFS'
        summary=make_summary(manifest,manifest,result,self.config)
        self.assertEqual(summary['extraction_metadata']['baseline']['metadata_loss'],record['metadata_loss'])
        (output/'partitions/0/extraction/rootfs/etc/config').write_text('modified')
        with self.assertRaisesRegex(PreparationError,'PREPARED_OUTPUT_MISMATCH'):resume(images,output,self.tools)
