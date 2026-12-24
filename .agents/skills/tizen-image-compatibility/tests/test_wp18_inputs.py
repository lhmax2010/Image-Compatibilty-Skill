"""Synthetic input preparation regressions; no image programs are executed."""
import copy
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import test_framework
from compat.core import DEFAULTS
from compat.flash import PreparationError
from compat.preparation import tar_payload

class TarSelectionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.meta={};self.kinds={}
    def entry(self,name,kind):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'fixture')
        self.meta['/'+name]={'type':'file'};self.kinds[p]=kind;return p
    def choose(self,member=None):
        layer={};image=SimpleNamespace(root=self.root,metadata=self.meta)
        with patch('compat.preparation.file_format',side_effect=lambda p:self.kinds[p]):
            return tar_payload(image,layer,member),layer
    def test_configured_member_is_exact_and_signature_checked(self):
        self.entry('one.img','ext');chosen=self.entry('two.img','erofs')
        result,layer=self.choose('two.img');self.assertEqual(result,(chosen,'erofs'))
        self.assertEqual(layer['selection'],'CONFIGURED_MEMBER')
        with self.assertRaisesRegex(PreparationError,'available: one.img, two.img'):self.choose('missing.img')
    def test_unique_ext_rootfs_role_and_ambiguous_control(self):
        chosen=self.entry('rootfs.img','ext');self.entry('data.img','ext')
        result,layer=self.choose();self.assertEqual(result[0],chosen);self.assertEqual(layer['selection'],'DEFAULT_ROLE')
        self.kinds[chosen]='erofs'
        with self.assertRaisesRegex(PreparationError,'preparation.tar_member'):self.choose()
    def test_two_default_basenames_and_rootfs_tar_behavior(self):
        self.entry('a/rootfs.img','ext');self.entry('b/rootfs.img','ext')
        with self.assertRaises(PreparationError):self.choose()
        (self.root/'etc').mkdir();self.assertIsNone(self.choose()[0])
    def test_single_member_remains_supported(self):
        chosen=self.entry('platform.img','gpt');result,layer=self.choose()
        self.assertEqual(result,(chosen,'gpt'));self.assertEqual(layer['selection'],'UNIQUE_PAYLOAD')

class ExtListingTests(unittest.TestCase):
    def test_debugfs_rows_are_strict_and_special_entries_fail(self):
        from compat.ext_extract import listing_rows
        self.assertEqual(listing_rows('/2/040755/0/0/.//\n/3/100644/0/0/item/8/\n'),[('item',0o100644,8,3)])
        for text in ('garbled','/3/100644/0/0/item//','/3/020600/0/0/device/0/'):
            with self.assertRaises(PreparationError):listing_rows(text)
        with self.assertRaises(PreparationError):listing_rows('/3/100644/0/0/a/8/\n/4/100644/0/0/a/8/')

from test_framework import Environment
class RealExtTests(Environment):
    def fixture(self):
        import shutil,subprocess
        from test_support import subprocess_timeout
        needed=('mke2fs','debugfs','e2fsck','bwrap')
        if not all(shutil.which(t) for t in needed):self.skipTest('WP18_EXT_HOST_TOOLS_UNAVAILABLE')
        probe=subprocess.run(['bwrap','--unshare-all','--ro-bind','/','/','--','/bin/true'],capture_output=True,timeout=10)
        if probe.returncode:self.skipTest('WP18_EXT_USER_NAMESPACE_UNAVAILABLE')
        root=self.base/'original';(root/'etc').mkdir(parents=True);(root/'etc/config').write_bytes(b'fixture\n')
        (root/'etc/link').symlink_to('config')
        image=self.base/'filesystem.img'
        subprocess.run(['mke2fs','-q','-t','ext4','-F','-d',str(root),str(image),'8192'],check=True,capture_output=True,timeout=30)
        return image
    def test_real_ext_prepare_inventory_and_immutable_input(self):
        from compat.preparation import prepare,prepared_input
        from compat.core import hash_file
        image=self.fixture();before=hash_file(image)
        record=prepare(image,self.base/'prepared',self.tools)
        self.assertEqual(record['status'],'READY');self.assertEqual(hash_file(image),before)
        self.assertEqual(record['metadata_loss']['ownership'],'NOT_RESTORED')
        self.assertEqual(record['extractor']['listing']['files'],1)
        root,meta,fmt,marker=prepared_input(self.base/'prepared',self.config)
        self.assertEqual((root/'etc/config').read_bytes(),b'fixture\n')
        self.assertIsNone(meta['/etc/config']['uid']);self.assertFalse(meta['/etc/config']['metadata_available']['gid'])
    def test_real_ext_listing_mismatch_and_limits_fail_closed(self):
        from compat.ext_extract import extract,listing_rows
        image=self.fixture()
        with patch('compat.ext_extract.listing_rows',side_effect=lambda s:[r for r in listing_rows(s) if r[0]!='config']):
            with self.assertRaisesRegex(PreparationError,'EXTRACTOR_LISTING_MISMATCH'):
                extract(image,self.base/'mismatch',self.tools,{})
        self.config['analysis']['max_extract_bytes']=4
        with self.assertRaisesRegex(PreparationError,'EXTRACT_LIMIT_EXCEEDED'):
            extract(image,self.base/'limited',self.tools,{})

class ErofsHintTests(unittest.TestCase):
    def test_unknown_feature_retains_code_and_actionable_bootstrap_hint(self):
        from compat.erofs import extract
        info={'extra_devices':0,'unknown_compat_mask':0,'unknown_incompat_mask':1,'unknown_compression_mask':0}
        with self.assertRaisesRegex(PreparationError,'--preparation-config') as caught:
            extract(None,None,None,{},info)
        self.assertEqual(caught.exception.code,'EROFS_FEATURE_UNSUPPORTED')

class ExtResumeIdentityTests(test_framework.Environment):
    def test_ext_extractor_and_sandbox_source_are_pinned_in_preparation_identity(self):
        from compat.assembly import plan_identity
        from compat.core import hash_file
        source=self.base/'image.img';source.write_bytes(b'synthetic image identity')
        before=plan_identity(source,self.tools)
        for name in ('ext_extract.py','release_stages.py'):
            with patch('compat.assembly.hash_file',side_effect=lambda p:('0'*64 if p.name==name else hash_file(p))):
                self.assertNotEqual(before['implementation_sha256'],plan_identity(source,self.tools)['implementation_sha256'])
