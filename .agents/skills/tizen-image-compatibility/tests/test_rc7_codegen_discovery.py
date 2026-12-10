"""Hermetic decoder discovery: fake host ELF files, mocked version calls."""
from pathlib import Path
import hashlib
from unittest.mock import patch
from test_framework import Environment
from compat.codegen import llvm_tool


class DecoderDiscoveryTests(Environment):
    def file(self,name,elf=True):
        p=self.base/name
        data=bytearray(20);data[:6]=b'\x7fELF\x02\x01';data[18]=62
        p.write_bytes(data if elf else b'#!/bin/sh\nexit 99\n');p.chmod(0o755);return str(p)

    def run_case(self,first,candidates,versions=None,explicit=False):
        calls=[]
        if explicit:self.tools.config['tools']['llvm-objdump']=first
        def run(argv,**kw):
            calls.append(argv[0]);return dict(returncode=0,error=None,stdout='LLVM version '+(versions or {}).get(argv[0],'22.0.0'))
        with patch('shutil.which',return_value=first),patch('platform.machine',return_value='x86_64'),\
             patch('compat.codegen._discovery_paths',return_value=candidates,create=True),patch.object(self.tools,'run',side_effect=run):
            result=llvm_tool(self.tools)
        return result,calls

    def test_script_first_chooses_highest_valid_elf_without_running_scripts(self):
        script=self.file('llvm-objdump',False);a=self.file('llvm-objdump-20');b=self.file('llvm-objdump-22')
        old=self.file('llvm-objdump-30');bad=self.file('llvm-objdump-99',False)
        result,calls=self.run_case(script,[a,b,old,bad],{a:'20.1.8',b:'22.0.0',old:'13.0.0'})
        self.assertEqual(result['status'],'COMPLETE');self.assertEqual(result['path'],b)
        self.assertEqual(result['sha256'],hashlib.sha256(Path(b).read_bytes()).hexdigest())
        self.assertNotIn(script,calls);self.assertNotIn(bad,calls)
        self.assertEqual(result['rejected_candidates_by_reason'],{'CODEGEN_TOOL_NOT_HOST_ELF':2,'CODEGEN_TOOL_VERSION_UNVERIFIED':1})

    def test_only_script_is_still_not_host_elf(self):
        p=self.file('llvm-objdump',False);v,calls=self.run_case(p,[])
        self.assertEqual(v['reason_codes'],['CODEGEN_TOOL_NOT_HOST_ELF']);self.assertEqual(calls,[])

    def test_explicit_bad_config_never_falls_back(self):
        p=self.file('llvm-objdump',False);b=self.file('llvm-objdump-22');v,calls=self.run_case(p,[b],explicit=True)
        self.assertEqual(v['reason_codes'],['CODEGEN_TOOL_NOT_HOST_ELF']);self.assertEqual(calls,[])

    def test_first_valid_preserves_original_selection_and_projection(self):
        p=self.file('llvm-objdump');b=self.file('llvm-objdump-99');v,calls=self.run_case(p,[b])
        self.assertEqual(v,dict(status='COMPLETE',path=p,sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest(),version='LLVM version 22.0.0',reason_codes=[],source='DEFAULT',rejected_candidates_by_reason={}))
        self.assertEqual(calls,[p])
