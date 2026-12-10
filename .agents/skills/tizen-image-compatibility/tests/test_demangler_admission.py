"""Host-only scheduling and tool-admission contracts; no target execution."""
import copy
import hashlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from test_framework import Environment


class ToolAdmissionTests(Environment):
    def file(self,name,elf=True):
        p=self.base/name;data=bytearray(20);data[:6]=b'\x7fELF\x02\x01';data[18]=62
        p.write_bytes(data if elf else b'#!/bin/sh\nexit 99\n');p.chmod(0o700);return str(p)

    def selection(self,paths,versions=None,override=None):
        from compat.review_priority import select_demangler
        self.tools.config['tools']={} if override is None else {'demangler':override}
        calls=[]
        def run(argv,**kw):
            calls.append(argv[0]);return dict(returncode=0,stdout=(versions or {}).get(argv[0],'LLVM version 22.0.0'))
        with patch.object(self.tools,'path',side_effect=lambda key:paths.get(key)),patch.object(self.tools,'run',side_effect=run),patch('platform.machine',return_value='x86_64'),patch('compat.review_priority.os.get_exec_path',return_value=[str(self.base)]),patch('glob.glob',return_value=[]):
            selected=select_demangler(self.tools)
        return selected,calls

    def test_script_first_falls_back_to_verified_host_elf(self):
        script=self.file('llvm-cxxfilt',False);elf=self.file('llvm-cxxfilt-22')
        selected,calls=self.selection({'llvm-cxxfilt':script,'llvm-cxxfilt-22':elf})
        self.assertEqual(selected,elf);self.assertEqual(calls,[elf])
        self.assertEqual(self.tools.demangler_selection['source'],'DISCOVERED')
        self.assertEqual(self.tools.demangler_selection['rejected_candidates_by_reason'],{'DEMANGLER_NOT_HOST_ELF':1})

    def test_only_scripts_unavailable_without_executing_them(self):
        script=self.file('llvm-cxxfilt',False)
        selected,calls=self.selection({'llvm-cxxfilt':script})
        self.assertIsNone(selected);self.assertFalse(calls)

    def test_invalid_explicit_never_falls_back(self):
        script=self.file('explicit',False);elf=self.file('llvm-cxxfilt-22')
        selected,calls=self.selection({'demangler':script,'llvm-cxxfilt-22':elf},override=script)
        self.assertIsNone(selected);self.assertFalse(calls)
        self.assertEqual(self.tools.demangler_selection['source'],'EXPLICIT')

    def test_unverified_version_and_target_elf_are_not_accepted(self):
        elf=self.file('llvm-cxxfilt');selected,calls=self.selection({'llvm-cxxfilt':elf},{elf:'not a version'})
        self.assertIsNone(selected);self.assertEqual(calls,[elf])
        p=Path(elf);data=bytearray(p.read_bytes());data[18]=40;p.write_bytes(data)
        selected,calls=self.selection({'llvm-cxxfilt':elf})
        self.assertIsNone(selected);self.assertFalse(calls)
