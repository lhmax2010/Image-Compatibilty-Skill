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
