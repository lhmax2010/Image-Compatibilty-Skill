"""Host-only synthetic admission and confinement for trusted filesystem extractors."""
import copy
import json
import os
from pathlib import Path
import shutil
import struct
import sys
from unittest.mock import patch

from test_framework import Environment
from compat.flash import PreparationError


class TrustedExtractorTests(Environment):
    def setUp(self):
        super().setUp()
        self.bootstrap=self.base/'bootstrap'
        for name in ('bin','tmp','proc','dev'):(self.bootstrap/name).mkdir(parents=True,exist_ok=True)
        self.program=self.bootstrap/'bin/extract-fixture'
        shutil.copyfile(Path(sys.executable).resolve(),self.program);self.program.chmod(0o755)
        self.config['preparation']['trusted_extractor']={'enabled':True,'root':str(self.bootstrap),
            'formats':{kind:{'program':'/bin/extract-fixture','args':['--extract','{output}','{input}']}
                       for kind in ('erofs','vdfs','squashfs')}}
        self.source=self.base/'image.bin';self.source.write_bytes(b'image fixture data')
        self.work=self.base/'extract';self.work.mkdir()

    def capture(self,argv,env,stdout,stderr,timeout,limit,cwd=None,**kwargs):
        if '--version' in argv:stdout.write(b'Synthetic host extractor 1\n');return 0,'','VERIFIED'
        if '--list' in argv:stdout.write(b'{"files":2,"bytes":10}');return 0,'','VERIFIED'
        root=self.work/'rootfs';(root/'etc').mkdir(parents=True)
        (root/'etc/config').write_text('data')
        return 0,'','VERIFIED'

    def test_admit_host_and_refuse_foreign_elf_before_any_execution(self):
        from compat.trusted_extractor import admit_program
        info=admit_program(self.bootstrap,'/bin/extract-fixture')
        self.assertEqual(info['bytes'],self.program.stat().st_size)
        wrong=self.bootstrap/'bin/foreign';payload=bytearray(self.program.read_bytes())
        machine=struct.unpack_from('<H' if payload[5]==1 else '>H',payload,18)[0]
        struct.pack_into('<H' if payload[5]==1 else '>H',payload,18,40 if machine!=40 else 62)
        wrong.write_bytes(payload);wrong.chmod(0o755)
        with self.assertRaisesRegex(PreparationError,'NON_HOST_EXTRACTOR'):
            admit_program(self.bootstrap,'/bin/foreign')

    def test_symlink_escape_and_setuid_are_refused(self):
        from compat.trusted_extractor import admit_program
        (self.bootstrap/'bin/escape').symlink_to(Path(sys.executable).resolve())
        with self.assertRaisesRegex(PreparationError,'EXTRACTOR_PATH_UNSAFE'):
            admit_program(self.bootstrap,'/bin/escape')
        self.program.chmod(0o4755)
        with self.assertRaisesRegex(PreparationError,'EXTRACTOR_PRIVILEGED'):
            admit_program(self.bootstrap,'/bin/extract-fixture')

    def test_exact_sandbox_argv_has_only_one_writable_bind(self):
        from compat.trusted_extractor import sandbox
        argv=sandbox(self.bootstrap,'/bin/extract-fixture',['--extract','/tmp/rootfs','/tmp/in.img'],
                     self.work,self.tools,self.source)
        expected=[self.tools.path('bwrap'),'--unshare-all','--die-with-parent','--cap-drop','ALL',
                  '--ro-bind',str(self.bootstrap),'/', '--proc','/proc','--dev','/dev',
                  '--bind',str(self.work),'/tmp','--ro-bind',str(self.source),'/tmp/in.img',
                  '--chdir','/tmp','--clearenv','--setenv','PATH','/usr/bin:/bin:/usr/sbin:/sbin',
                  '--setenv','HOME','/tmp','--setenv','TMPDIR','/tmp','--setenv','LC_ALL','C',
                  '--','/bin/extract-fixture','--extract','/tmp/rootfs','/tmp/in.img']
        self.assertEqual(argv,expected)
        self.assertEqual(argv.count('--bind'),1)

    def test_writable_vdfs_copy_preserves_original_and_is_removed_on_success(self):
        from compat.trusted_extractor import extract
        original=self.source.read_bytes()
        def run(*args,**kwargs):
            if '--version' not in args[0]:
                copied=self.work/'in.img'
                self.assertEqual(copied.read_bytes(),original)
                copied.write_bytes(b'working copy changed')
            return self.capture(*args,**kwargs)
        with patch('compat.core.Tools.capture_bounded',side_effect=run):
            result=extract(self.source,'vdfs',self.work,self.tools)
        self.assertEqual(self.source.read_bytes(),original)
        self.assertFalse((self.work/'in.img').exists())
        self.assertTrue(result['extractor']['writable_copy']['deleted'])
        self.assertEqual(result['files'],2)
        self.assertEqual(result['evidence_scope']['uid_gid_mode'],'NOT_RESTORED')

    def test_listing_limit_blocks_before_extraction(self):
        from compat.trusted_extractor import extract
        self.config['analysis']['max_extract_bytes']=1
        self.config['preparation']['trusted_extractor']['formats']['erofs']['listing']={
            'program':'/bin/extract-fixture','args':['--list','{input}'],'parser':'json'}
        with patch('compat.core.Tools.capture_bounded',side_effect=self.capture):
            with self.assertRaisesRegex(PreparationError,'EXTRACT_LIMIT_EXCEEDED'):
                extract(self.source,'erofs',self.work,self.tools)
        self.assertFalse((self.work/'rootfs').exists())

    def test_post_limit_and_timeout_do_not_claim_success(self):
        from compat.trusted_extractor import extract
        self.config['analysis']['max_extract_files']=1
        with patch('compat.core.Tools.capture_bounded',side_effect=self.capture):
            with self.assertRaisesRegex(PreparationError,'EXTRACT_LIMIT_EXCEEDED'):
                extract(self.source,'erofs',self.work,self.tools)
        shutil.rmtree(self.work);self.work.mkdir()
        self.config['analysis']['max_extract_files']=100
        def timeout(*args,**kwargs):
            if '--version' in args[0]:return self.capture(*args,**kwargs)
            return -1,'timeout','VERIFIED'
        with patch('compat.core.Tools.capture_bounded',side_effect=timeout):
            audit={}
            with self.assertRaisesRegex(PreparationError,'TOOL_TIMEOUT'):
                extract(self.source,'vdfs',self.work,self.tools,record=audit)
        self.assertTrue((self.work/'in.img').exists())
        self.assertEqual(audit['extractor']['exit_code'],-1)
        self.assertEqual(len(audit['extractor']['evidence']),2)

    def test_original_metadata_requires_an_input_bound_receipt(self):
        from compat.trusted_extractor import extract
        from compat.core import hash_file
        self.config['preparation']['trusted_extractor']['formats']['erofs']['metadata_receipt']='metadata.json'
        def run(*args,**kwargs):
            value=self.capture(*args,**kwargs)
            if '--version' not in args[0]:
                entries=[dict(path='/etc',uid=0,gid=0,mode='0o755'),
                         dict(path='/etc/config',uid=123,gid=456,mode='0o640')]
                (self.work/'metadata.json').write_text(json.dumps(dict(schema='tizen-extractor-metadata/1',
                    input_sha256=hash_file(self.source),entries=entries)))
            return value
        with patch('compat.core.Tools.capture_bounded',side_effect=run):
            result=extract(self.source,'erofs',self.work,self.tools)
        self.assertEqual(result['metadata']['/etc/config']['uid'],123)
        self.assertEqual(result['metadata']['/etc/config']['gid'],456)
        self.assertEqual(result['evidence_scope']['uid_gid_mode'],'ARCHIVE_METADATA')
        self.assertEqual(result['evidence_scope']['file_capabilities'],'UNKNOWN')

    def test_mismatched_metadata_cannot_grant_original_ownership(self):
        from compat.trusted_extractor import extract
        self.config['preparation']['trusted_extractor']['formats']['erofs']['metadata_receipt']='metadata.json'
        def run(*args,**kwargs):
            value=self.capture(*args,**kwargs)
            if '--version' not in args[0]:
                (self.work/'metadata.json').write_text(json.dumps(dict(schema='tizen-extractor-metadata/1',
                    input_sha256='0'*64,entries=[])))
            return value
        with patch('compat.core.Tools.capture_bounded',side_effect=run):
            with self.assertRaisesRegex(PreparationError,'EXTRACTOR_METADATA_INVALID'):
                extract(self.source,'erofs',self.work,self.tools)
