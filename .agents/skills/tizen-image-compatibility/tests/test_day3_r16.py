"""R16 host-only extraction classification; all subprocesses are mocked."""
import unittest
import test_rc3_validation as fixtures
from compat.flash import PreparationError

SEC='[VDFS-ERROR]: cannot set xattr security.SMACK64 for file /etc/fixture (err:1)\n'
SYS='[VDFS-ERROR]: cannot set xattr system.posix_acl_access for file /etc/fixture (err:{})\n'


class R16Tests(unittest.TestCase):
    def fixture(self):
        f=fixtures.VdfsMetadataLossTests();f.setUp();self.addCleanup(f.doCleanups);return f

    def test_mixed_xattr_loss_matches_listing_and_marks_acl_unrestored(self):
        f=self.fixture();tree=f.run_extract(SEC+SYS.format(22),255)
        self.assertEqual(tree['metadata_loss']['security_xattrs_unset'],1)
        self.assertEqual(tree['metadata_loss']['system_xattrs_unset'],1)
        for key in ('smack','xattrs','acl'):self.assertEqual(tree['evidence_scope'][key],'NOT_RESTORED')
        self.assertFalse(tree['metadata']['/etc/config']['metadata_available']['acl'])
        self.assertFalse((f.work/'in.img').exists());self.assertTrue(tree['complete'])

    def test_system_errno_allowlist_and_unrecognized_error(self):
        for code in (22,95):
            with self.subTest(code=code):self.assertEqual(self.fixture().run_extract(SYS.format(code),255)['metadata_loss']['system_xattrs_unset'],1)
        for text in (SYS.format(1),SYS.format(22)+'[VDFS-ERROR]: cannot read data\n'):
            with self.subTest(text=text):
                with self.assertRaisesRegex(PreparationError,'TRUSTED_EXTRACTION_FAILED'):self.fixture().run_extract(text,255)

    def test_system_loss_listing_mismatch_is_not_accepted(self):
        with self.assertRaisesRegex(PreparationError,'EXTRACTOR_LISTING_MISMATCH'):
            self.fixture().run_extract(SEC+SYS.format(22),255,listing='Regular files: 2\nTotal regular file bytes: 4\n')

    def test_capture_at_exact_limit_and_unverified_cleanup_refuse(self):
        f=self.fixture();f.config['analysis']['max_text_bytes']=len(SEC.encode())
        with self.assertRaisesRegex(PreparationError,'TRUSTED_EXTRACTION_FAILED'):f.run_extract(SEC,255)
        with self.assertRaisesRegex(PreparationError,'TRUSTED_EXTRACTION_FAILED'):
            self.fixture().run_extract(SEC+SYS.format(22),255,cleanup='NOT_VERIFIED')

    def test_listing_without_bytes_has_explicit_unmeasured_bytes(self):
        tree=self.fixture().run_extract(SEC+SYS.format(22),255,listing='Regular files: 1\n')
        self.assertTrue(tree['extractor']['listing']['inventory_match'])
        self.assertEqual(tree['extractor']['listing']['bytes_status'],'NOT_PROVIDED')

    def test_signal_exit_cannot_be_excused_by_xattr_lines(self):
        with self.assertRaisesRegex(PreparationError,'TRUSTED_EXTRACTION_FAILED'):self.fixture().run_extract(SEC,-11)

    def test_metadata_loss_cannot_be_overridden_and_collection_explains_unknown(self):
        import json
        from compat.images import Image
        from compat.collect import collect
        f=self.fixture();tree=f.run_extract(SEC+SYS.format(22),255)
        receipt=f.base/'extraction.json';receipt.write_text(json.dumps({'metadata_loss':tree['metadata_loss']}))
        image=Image(tree['root'],f.workspace,f.tools,'prepared');image.extraction_manifest=receipt
        f.config['analysis']['modes']=['security']
        f.config['analysis']['input_scope']={'baseline':{'acl':True,'smack':True,'xattrs':True}}
        manifest=collect(image,'fixture','baseline','quick',f.tools,f.workspace)
        self.assertEqual(manifest['image']['security_metadata_status']['status'],'UNKNOWN')
        self.assertEqual(manifest['image']['security_metadata_status']['reason_code'],'EXTRACTION_SECURITY_METADATA_NOT_RESTORED')
        for key in ('acl','smack','xattrs'):self.assertEqual(manifest['image']['input_evidence_scope'][key],'NOT_RESTORED')
        self.assertTrue(any(x['reason'].startswith('EXTRACTION_SECURITY_METADATA_NOT_RESTORED') for x in manifest['limitations']))
