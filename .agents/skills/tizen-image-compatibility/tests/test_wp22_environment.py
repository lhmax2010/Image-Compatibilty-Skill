"""Alternate host environments are fabricated; image programs are never run."""
import os,shutil,sys,unittest
from pathlib import Path
from unittest.mock import patch
from test_framework import Environment

class AlternateHostTests(Environment):
    def host_decoder(self):
        directory=self.base/'tools';directory.mkdir()
        # Host ELF admission is real. Its deliberately non-LLVM version output
        # exercises discovery without creating or running a target executable.
        path=directory/'llvm-objdump';path.symlink_to(Path(sys.executable).resolve())
        return path

    def nested(self,case,decoder):
        original=Environment.setUp
        def setup(instance):
            original(instance);instance.config['tools']['llvm-objdump']=str(decoder)
        result=unittest.TestResult()
        with patch.object(Environment,'setUp',setup),patch.dict(os.environ,{'PATH':str(decoder.parent)+os.pathsep+os.environ['PATH']}):case.run(result)
        self.assertFalse(result.errors,result.errors);self.assertFalse(result.failures,result.failures)
        return result

    @unittest.skipUnless(shutil.which('gcc') and shutil.which('readelf'),'HOST_GCC_READELF_UNAVAILABLE')
    def test_cache_build_evidence_on_host_with_decoder(self):
        from test_build_evidence import BuildCollectionTests
        self.nested(BuildCollectionTests('test_image_collection_wires_compact_build_evidence_and_reuses_verified_details'),self.host_decoder())

    @unittest.skipUnless(shutil.which('gcc') and shutil.which('readelf'),'HOST_GCC_READELF_UNAVAILABLE')
    def test_cache_symtab_on_host_with_decoder(self):
        from test_symtab import SymtabTests
        self.nested(SymtabTests('test_cached_internal_details_restore_without_running_collectors'),self.host_decoder())

    def test_optional_retry_is_independent_of_decoder_presence(self):
        from test_wp15_inventory import NativeInventoryTests
        self.nested(NativeInventoryTests('test_g9c_optional_attributes_retry_and_warning_controls'),self.host_decoder())

    @unittest.skipUnless(shutil.which('readelf'),'HOST_READELF_UNAVAILABLE')
    def test_sectionless_static_relocations_on_strict_binutils(self):
        from test_relocations import RelocationTests
        from compat.core import Tools
        original=Tools.run
        def run(tools,argv,**kwargs):
            result=original(tools,argv,**kwargs)
            if '--use-dynamic' in argv:
                result=dict(result,returncode=1,stderr='readelf: Error: no dynamic section in synthetic static object\n')
            return result
        result=unittest.TestResult()
        with patch.object(Tools,'run',run):RelocationTests('test_engine_collects_non_arm_without_replacing_abi_evidence').run(result)
        self.assertFalse(result.errors,result.errors);self.assertFalse(result.failures,result.failures)

    def test_erofs_requires_both_extraction_capabilities(self):
        from compat import erofs
        from compat.core import Tools
        tool=self.base/'fsck.erofs'
        self.config['tools']['fsck.erofs']=str(tool)
        for help_text,expected in (('--check',False),('--extract',False),('--extract --no-preserve',True),('--extract --[no-]preserve',True)):
            tool.write_text('#!/bin/sh\ncase "$1" in --version) echo "synthetic tool 1";; --help) echo "'+help_text+'";; *) exit 9;; esac\n');tool.chmod(0o700)
            record=erofs.extractor_capabilities(self.tools)
            self.assertEqual(record['status']=='COMPLETE',expected)

    def test_decoder_identity_is_still_checked_before_function_cache_reuse(self):
        from compat.codegen import llvm_tool
        from compat.core import Tools
        decoder=self.host_decoder();self.config['tools']['llvm-objdump']=str(decoder)
        with patch.object(self.tools,'run',wraps=self.tools.run) as calls:
            first=llvm_tool(self.tools);self.assertGreater(calls.call_count,0)
            llvm_tool(self.tools);self.assertEqual(calls.call_count,1)
        # A new collection cannot trust a previous collection's tool identity.
        other=Tools(self.base/'other',self.config)
        with patch.object(other,'run',wraps=other.run) as calls:llvm_tool(other);self.assertEqual(calls.call_count,1)
        self.assertNotEqual(first['status'],'COMPLETE')

    def test_failed_non_arm_relocation_capture_still_fails_closed(self):
        from compat.relocations import collect_relocations
        path=self.base/'data';path.write_bytes(b'synthetic data')
        def failed(argv,**kw):
            return dict(stdout='There are no relocations in this file.',stderr='',returncode=1,
                        stdout_evidence='synthetic',stderr_evidence='synthetic')
        with patch.object(self.tools,'path',return_value='synthetic-readelf'),patch.object(self.tools,'run',side_effect=failed):
            result=collect_relocations(path,self.tools,{})
        self.assertEqual(result['status'],'PARTIAL')
        self.assertIn('RELOCATION_COLLECTION_INCOMPLETE',result['reason_codes'])

    @unittest.skipUnless(all(shutil.which(x) for x in ('fsck.erofs','mkfs.erofs','bwrap','gcc','readelf')),'EROFS_INTEGRATION_PREREQUISITES_UNAVAILABLE')
    def test_old_erofs_on_path_has_named_capability_rejection(self):
        from test_rpm_payload import ErofsTests
        directory=self.base/'old-tools';directory.mkdir();tool=directory/'fsck.erofs'
        tool.write_text('#!/bin/sh\ncase "$1" in --version) echo "synthetic old tool";; --help) echo --check;; *) exit 9;; esac\n');tool.chmod(0o700)
        result=unittest.TestResult()
        with patch.dict(os.environ,{'PATH':str(directory)+os.pathsep+os.environ['PATH']}):
            ErofsTests('test_real_erofs_images_extract_and_collect_elf').run(result)
        self.assertFalse(result.failures,result.failures);self.assertFalse(result.errors,result.errors)
        self.assertEqual(len(result.skipped),1)
        self.assertIn('EROFS_EXTRACT_CAPABILITY_UNAVAILABLE',result.skipped[0][1])
