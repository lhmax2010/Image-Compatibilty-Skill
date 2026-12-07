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
        # These are argv/state unit tests: capture_bounded is mocked wherever
        # extraction is requested. Real confinement lives in NativeKitTests.
        fake_bwrap=self.base/'argv-only-bwrap'
        fake_bwrap.write_text('#!/usr/bin/python3\nraise SystemExit("Argv-only fixture must not execute")\n')
        fake_bwrap.chmod(0o755)
        self.config['tools']['bwrap']=str(fake_bwrap)
        self.bootstrap=self.base/'bootstrap'
        for name in ('bin','tmp','proc','dev'):(self.bootstrap/name).mkdir(parents=True,exist_ok=True)
        self.program=self.bootstrap/'bin/extract-fixture'
        shutil.copyfile(Path(sys.executable).resolve(),self.program);self.program.chmod(0o755)
        self.config['preparation']['trusted_extractor']={'enabled':True,'root':str(self.bootstrap),
            'formats':{kind:{'program':'/bin/extract-fixture','args':['--extract','{output}','{input}'],'version_args':['--version']}
                       for kind in ('erofs','vdfs','squashfs')}}
        self.source=self.base/'image.bin';self.source.write_bytes(b'image fixture data')
        self.work=self.base/'extract';self.work.mkdir()

    def test_mount_mapping_is_exact_and_does_not_guess_opaque_devices(self):
        from compat.assembly import discovered_layout,validate_layout
        root=self.base/'root';(root/'etc').mkdir(parents=True)
        (root/'etc/fstab').write_text('PARTLABEL=product.img /usr/product erofs ro 0 0\n/dev/mmcblk0p9 /opt vdfs ro 0 0\n')
        unit=root/'usr/lib/systemd/system';unit.mkdir(parents=True)
        (unit/'opt.mount').write_text('[Mount]\nWhat=/dev/disk/by-partlabel/data.img\nWhere=/opt\n')
        self.assertEqual(discovered_layout(root,{'product.img','data.img'}),{'product.img':'/usr/product','data.img':'/opt'})
        _,sources=discovered_layout(root,{'product.img','data.img'},with_sources=True)
        self.assertEqual(sources['product.img']['source'],'IMAGE_FSTAB')
        self.assertEqual(sources['data.img']['source'],'IMAGE_MOUNT_UNIT')
        self.assertTrue(all(len(item['layout_file_sha256'])==64 and item['image_proven'] for item in sources.values()))
        validate_layout({'partition_layout':{'a.img':'/','b.img':'/opt'}})
        with self.assertRaisesRegex(PreparationError,'PARTITION_LAYOUT_INVALID'):
            validate_layout({'partition_layout':{'a.img':'/opt/../etc'}})
        (root/'etc/fstab').unlink();(root/'etc/fstab').symlink_to(self.source)
        self.assertEqual(discovered_layout(root,{'product.img'}),{})

    def make_images(self):
        from compat.core import write_json
        images=self.base/'images';images.mkdir()
        for name in ('system.img','data.img','extra.img'):
            raw=bytearray(8192);raw[1024:1032]=b'VDFS0004';(images/name).write_bytes(raw)
        self.config['preparation'].update(system_partition='system.img',partition_layout={'data.img':'/opt'})
        return images

    def assembled_capture(self,argv,env,out,err,timeout,limit,cwd=None,**kw):
        if '--version' in argv:out.write(b'fixture 1');return 0,'','VERIFIED'
        part=int(Path(cwd).parent.name);root=Path(cwd)/'rootfs'
        (root/'etc').mkdir(parents=True)
        (root/'etc/config').write_text(str(part))
        # Sorted image names: data=0, extra=1, system=2.
        if part==2:(root/'etc/fstab').write_text('PARTLABEL=extra.img /usr/product vdfs ro 0 0\n')
        return 0,'','VERIFIED'

    def test_assembly_scope_metadata_and_resume_identity(self):
        from compat.assembly import prepare_assembled,resume
        from compat.images import Image
        images=self.make_images();out=self.base/'assembled'
        with patch('compat.core.Tools.capture_bounded',side_effect=self.assembled_capture):
            record=prepare_assembled(images,out,self.tools)
        self.assertEqual(record['status'],'READY')
        self.assertEqual({i['mount_point'] for i in record['partitions']},{'/','/opt','/usr/product'})
        self.assertTrue((out/'rootfs/opt/etc/config').is_file())
        prepared=Image(out,self.workspace,self.tools,'prepared')
        self.assertEqual(prepared.evidence_scope()['uid_gid_mode'],'NOT_RESTORED')
        self.assertIsNone(next(row for v,p,row in prepared.walk() if v=='/opt/etc/config')['uid'])
        self.assertEqual(resume(images,out,self.tools)['status'],'READY')
        original_tree=out/'partitions/2/extraction/rootfs/etc/config';previous=original_tree.read_bytes()
        original_tree.write_text('changed extraction')
        with self.assertRaisesRegex(PreparationError,'PREPARED_OUTPUT_MISMATCH'):resume(images,out,self.tools)
        original_tree.write_bytes(previous)
        (images/'data.img').write_bytes(b'changed')
        with self.assertRaisesRegex(PreparationError,'PREPARATION_RESUME_MISMATCH'):resume(images,out,self.tools)

    def test_unreadable_modes_survive_extraction_inventory_merge_and_collection(self):
        from compat.assembly import prepare_assembled
        from compat.images import Image
        from compat.collect import collect
        images=self.make_images();out=self.base/'unreadable'
        def capture(*args,**kwargs):
            result=self.assembled_capture(*args,**kwargs)
            if '--version' not in args[0] and Path(args[6]).parent.name=='2':
                root=Path(args[6])/'rootfs';(root/'private').mkdir();(root/'private/entry').write_text('fixture')
                (root/'etc/none').write_text('fixture');(root/'etc/write-only').write_text('fixture')
                (root/'etc/none').chmod(0);(root/'etc/write-only').chmod(0o200);(root/'private').chmod(0)
            return result
        with patch('compat.core.Tools.capture_bounded',side_effect=capture):record=prepare_assembled(images,out,self.tools)
        self.assertEqual(record['status'],'READY');self.assertFalse(record['entry_failure_counts'])
        from compat.preparation import METADATA
        metadata=json.loads((out/METADATA).read_text())
        self.assertEqual({name:metadata[name]['mode'] for name in ('/etc/none','/etc/write-only','/private')},
            {'/etc/none':'0o0','/etc/write-only':'0o200','/private':'0o0'})
        for name in ('etc/none','etc/write-only','private/entry'):self.assertEqual((out/'rootfs'/name).read_text(),'fixture')
        self.config['analysis']['modes']=['filesystem']
        image=Image(out,self.workspace,self.tools,'prepared')
        manifest=collect(image,'fixture','baseline','quick',self.tools,self.workspace)
        rows={row['path']:row for row in manifest['filesystem']}
        self.assertEqual(rows['/etc/none']['mode'],'0o0');self.assertEqual(rows['/etc/write-only']['mode'],'0o200')

    def test_copy_entry_failure_is_counted_without_aborting_other_partitions(self):
        from compat.assembly import prepare_assembled
        from compat.preparation import prepared_input
        images=self.make_images();original=shutil.copy2
        def copy(source,*args,**kwargs):
            if '/partitions/2/' in str(source) and Path(source).name=='config':raise PermissionError('Synthetic copy failure')
            return original(source,*args,**kwargs)
        with patch('compat.core.Tools.capture_bounded',side_effect=self.assembled_capture),patch('compat.assembly.shutil.copy2',side_effect=copy):
            record=prepare_assembled(images,self.base/'copy-failure',self.tools)
        self.assertEqual(record['status'],'PARTIAL');self.assertEqual(record['entry_failure_counts']['ASSEMBLY_ENTRY_COPY_FAILED'],1)
        self.assertTrue((self.base/'copy-failure/rootfs/opt/etc/config').is_file())
        with self.assertRaisesRegex(PreparationError,'ROOTFS_INCOMPLETE'):prepared_input(self.base/'copy-failure',self.config)

    def test_partial_partition_preserves_other_results_and_blocks_analysis(self):
        from compat.assembly import prepare_assembled
        from compat.preparation import prepared_input
        images=self.make_images();out=self.base/'partial'
        self.config['preparation']['optional_partitions']=['data.img']  # Provided failures still block.
        def fail(*args,**kw):
            if '--version' not in args[0] and Path(args[6]).parent.name=='0':return 2,'','VERIFIED'
            return self.assembled_capture(*args,**kw)
        with patch('compat.core.Tools.capture_bounded',side_effect=fail):record=prepare_assembled(images,out,self.tools)
        self.assertEqual(record['status'],'PARTIAL')
        self.assertTrue((out/'rootfs/etc/config').is_file())
        self.assertTrue((out/'partitions/2/extraction/rootfs/etc/config').is_file())
        self.assertIn('TRUSTED_EXTRACTION_FAILED',{x['reason_code'] for x in record['coverage']['excluded_partitions']})
        with self.assertRaisesRegex(PreparationError,'ROOTFS_INCOMPLETE'):prepared_input(out,self.config)

    def test_unmapped_partition_is_retained_not_silently_merged(self):
        from compat.assembly import prepare_assembled
        images=self.make_images();self.config['preparation']['partition_layout']={}
        with patch('compat.core.Tools.capture_bounded',side_effect=self.assembled_capture):record=prepare_assembled(images,self.base/'unmapped',self.tools)
        self.assertEqual(record['status'],'PARTIAL')
        item=next(i for i in record['partitions'] if i['name']=='data.img')
        self.assertEqual(item['assembly_status'],'UNMAPPED')
        self.assertEqual(item['status'],'EXTRACTED')

    def test_absent_optional_partition_is_not_provided_not_incomplete(self):
        from compat.assembly import prepare_assembled
        images=self.make_images()
        self.config['preparation'].update(optional_partitions=['optional.img'],
            partition_layout={'data.img':'/opt','optional.img':'/vendor'})
        with patch('compat.core.Tools.capture_bounded',side_effect=self.assembled_capture):
            record=prepare_assembled(images,self.base/'optional',self.tools)
        self.assertEqual(record['status'],'READY')
        self.assertTrue(record['coverage']['complete'])
        item=next(p for p in record['partitions'] if p['name']=='optional.img')
        self.assertEqual(item['status'],'NOT_PROVIDED')
        self.assertEqual(item['assembly_status'],'NOT_PROVIDED')
        self.config['preparation']['optional_partitions']=[]
        with self.assertRaisesRegex(PreparationError,'PARTITION_LAYOUT_INVALID'):
            prepare_assembled(images,self.base/'required',self.tools)

    def test_mount_symlink_and_ambiguous_layout_are_refused(self):
        from compat.assembly import merge,validate_layout
        root=self.base/'mounted';root.mkdir();(root/'opt').symlink_to('/outside')
        tree={'root':self.work,'metadata':{}}
        with self.assertRaisesRegex(PreparationError,'ASSEMBLY_PATH_UNSAFE'):merge(root,tree,'/opt/data',{})
        with self.assertRaisesRegex(PreparationError,'PARTITION_LAYOUT_INVALID'):
            validate_layout({'partition_layout':{'a':'/opt','b':'/opt'}})

    def test_bootstrap_outputs_and_external_hardlinks_are_refused_without_mutation(self):
        from compat.assembly import prepare_assembled
        from compat.trusted_extractor import inventory
        images=self.make_images();out=self.bootstrap/'unexpected-output'
        with self.assertRaisesRegex(PreparationError,'PREPARATION_OUTPUT_OVERLAP'):prepare_assembled(images,out,self.tools)
        self.assertFalse(out.exists())
        root=self.work/'tree';root.mkdir();outside=self.base/'outside-data'
        outside.write_text('fixture');outside.chmod(0o4755)
        os.link(outside,root/'hardlink')
        with self.assertRaisesRegex(PreparationError,'EXTRACTOR_HARDLINK_ESCAPE'):inventory(root,100,10,metadata=True)
        self.assertEqual(outside.stat().st_mode&0o7777,0o4755)
        (root/'hardlink').unlink()
        own=root/'first';own.write_text('fixture');own.chmod(0o4755);os.link(own,root/'second')
        info=inventory(root,100,10,metadata=True)
        self.assertEqual({r['mode'] for r in info['metadata'].values()},{'0o4755'})
        self.assertEqual(own.stat().st_mode&0o7777,0o755)

    def test_gpt_xz_bounds_and_trusted_erofs_unknown_features(self):
        import lzma
        from test_preparation import gpt
        from compat.assembly import prepare_assembled
        from compat.erofs import blocker,superblock
        data=bytearray(8192);data[1024:1028]=b'\xe2\xe1\xf5\xe0';data[1036]=12
        struct.pack_into('<I',data,1104,0x80000000)
        image=self.base/'disk';image.write_bytes(gpt(lzma.compress(bytes(data))))
        self.config['preparation']['system_partition']='pltf_t.img'
        def run(argv,env,out,err,timeout,limit,cwd=None,**kw):
            if '--version' in argv:out.write(b'fixture 1');return 0,'','VERIFIED'
            root=Path(cwd)/'rootfs';(root/'etc').mkdir(parents=True);(root/'etc/config').write_text('value')
            return 0,'','VERIFIED'
        with patch('compat.core.Tools.capture_bounded',side_effect=run):record=prepare_assembled(image,self.base/'gpt-output',self.tools)
        self.assertEqual(record['status'],'READY')
        part=record['partitions'][0]
        self.assertEqual(part['superblock']['unknown_incompat_mask'],0x80000000)
        self.assertEqual(blocker(part['superblock'],self.tools),'EROFS_FEATURE_UNSUPPORTED')
        self.assertTrue(record['layers'][0]['backup_crc_verified'])
        self.assertEqual(part['compression']['format'],'xz')
        bad=self.base/'bad-disk';bad.write_bytes(gpt(lzma.compress(bytes(data)),bad='bounds'))
        with patch('compat.core.Tools.capture_bounded') as capture:
            with self.assertRaisesRegex(PreparationError,'GPT_INVALID'):prepare_assembled(bad,self.base/'bad-gpt',self.tools)
            capture.assert_not_called()

    def test_rootfs_tar_keeps_existing_behavior_with_trust_enabled(self):
        from test_preparation import write_tar
        from compat.images import Image
        archive=self.base/'root.tar.gz';write_tar(archive,{'etc/config':b'fixture'},':gz')
        with patch('compat.core.Tools.capture_bounded') as capture:
            image=Image(archive,self.workspace,self.tools,'ordinary-root')
            capture.assert_not_called()
        self.assertEqual(image.format,'tar')
        self.assertEqual(image.metadata['/etc/config']['uid'],123)
        self.assertEqual((image.root/'etc/config').read_bytes(),b'fixture')

    def test_nested_flash_tar_assembly_retains_original_identity_on_partial_failure(self):
        from test_preparation import write_tar,gpt
        from compat.images import Image
        from compat.core import hash_file
        import lzma
        vdfs=bytes(1024)+b'VDFS0004'+bytes(7000)
        archive=self.base/'flash.tar.gz'
        write_tar(archive,{'images/platform.img':gpt(lzma.compress(vdfs)),'images/data.img':vdfs},':gz')
        self.config['preparation'].update(system_partition='pltf_t.img',partition_layout={'data.img':'/opt'})
        for failed in (False,True):
            def run(argv,env,out,err,timeout,limit,cwd=None,**kw):
                if '--version' in argv:out.write(b'fixture 1');return 0,'','VERIFIED'
                if failed and Path(cwd).parent.name=='0':return 2,'','VERIFIED'
                root=Path(cwd)/'rootfs';(root/'etc').mkdir(parents=True);(root/'etc/config').write_text('value')
                return 0,'','VERIFIED'
            label='flash-partial' if failed else 'flash-ready'
            with patch('compat.core.Tools.capture_bounded',side_effect=run):
                if failed:
                    with self.assertRaisesRegex(PreparationError,'ROOTFS_INCOMPLETE'):Image(archive,self.workspace,self.tools,label)
                else:self.assertTrue((Image(archive,self.workspace,self.tools,label).root/'opt/etc/config').is_file())
            record=json.loads((self.output/(label+'-extraction-manifest.json')).read_text())
            self.assertEqual(record['source']['sha256'],hash_file(archive))
            self.assertEqual(record['layers'][0]['format'],'tar')
            self.assertEqual(record['status'],'PARTIAL' if failed else 'READY')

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
        from compat.trusted_extractor import extract
        self.config['preparation']['trusted_extractor']['formats']['erofs']['program']='/bin/foreign'
        with patch('compat.core.Tools.capture_bounded') as capture:
            with self.assertRaisesRegex(PreparationError,'NON_HOST_EXTRACTOR'):
                extract(self.source,'erofs',self.work,self.tools)
            capture.assert_not_called()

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
        argv=sandbox(self.bootstrap,'/bin/extract-fixture',['--extract','/run/compat/work/rootfs','/run/compat/work/in.img'],
                     self.work,self.tools,self.source)
        expected=[self.tools.path('bwrap'),'--unshare-all','--die-with-parent','--cap-drop','ALL','--tmpfs','/',
                  '--ro-bind',str(self.bootstrap/'bin'),'/bin', '--proc','/proc','--dev','/dev',
                  '--dir','/run/compat','--bind',str(self.work),'/run/compat/work',
                  '--symlink','/run/compat/work','/tmp','--remount-ro','/',
                  '--ro-bind',str(self.source),'/run/compat/work/in.img',
                  '--chdir','/run/compat/work','--clearenv','--setenv','PATH','/usr/bin:/bin:/usr/sbin:/sbin',
                  '--setenv','HOME','/run/compat/work','--setenv','TMPDIR','/run/compat/work','--setenv','LC_ALL','C',
                  '--','/bin/extract-fixture','--extract','/run/compat/work/rootfs','/run/compat/work/in.img']
        self.assertEqual(argv,expected)
        self.assertEqual(argv.count('--bind'),1)

    def test_top_level_symlinks_are_recreated_not_followed_on_host(self):
        from compat.trusted_extractor import sandbox
        (self.bootstrap/'usr').mkdir();(self.bootstrap/'bin').rename(self.bootstrap/'usr/bin')
        (self.bootstrap/'bin').symlink_to('usr/bin')
        argv=sandbox(self.bootstrap,'/bin/extract-fixture',[],self.work,self.tools)
        index=argv.index('--symlink')
        self.assertEqual(argv[index:index+3],['--symlink','usr/bin','/bin'])
        self.assertNotIn(str(self.bootstrap/'bin'),argv)

    def test_stderr_preview_is_bounded_and_redacts_outside_paths(self):
        from compat.trusted_extractor import stderr_preview
        text='error "/outside/private input.img" '+str(self.work/'output')+'\nnext /run/compat/work/in.img\n'+('z'*500)+'\x1b'
        value=stderr_preview(text,self.work)
        self.assertLessEqual(len(value),300);self.assertNotIn('/outside',value);self.assertNotIn(str(self.base),value)
        self.assertIn('<work>/output',value);self.assertIn('<work>/in.img',value);self.assertNotIn('\x1b',value)

    def test_failure_diagnostics_keep_each_phase_and_cleanup_boundary(self):
        from compat.trusted_extractor import extract
        for stage in ('VERSION_PROBE','LISTING','EXTRACTION','CLEANUP'):
            with self.subTest(stage=stage):
                self.work=self.base/('failure-'+stage);self.work.mkdir()
                spec=self.config['preparation']['trusted_extractor']['formats']['erofs'];spec.pop('listing',None)
                if stage=='LISTING':spec['listing']={'program':'/bin/extract-fixture','args':['--list','{input}']}
                def fail(argv,env,out,err,*args,**kw):
                    current='VERSION_PROBE' if '--version' in argv else 'LISTING' if '--list' in argv else 'EXTRACTION'
                    if current==stage or stage=='CLEANUP' and current=='EXTRACTION':
                        err.write(b'cannot read /outside/private.img\nsecond diagnostic\n')
                        return (0,'','NOT_VERIFIED') if stage=='CLEANUP' else (-1,'timeout','VERIFIED')
                    return self.capture(argv,env,out,err,*args,**kw)
                audit={}
                with patch('compat.core.Tools.capture_bounded',side_effect=fail):
                    if stage=='VERSION_PROBE':
                        extract(self.source,'erofs',self.work,self.tools,record=audit)
                        self.assertEqual(audit['extractor']['version_status'],'VERSION_UNPARSED')
                    else:
                        with self.assertRaises(PreparationError):extract(self.source,'erofs',self.work,self.tools,record=audit)
                diagnostic=next(d for d in audit['extractor']['diagnostics'] if d['stage']==stage)
                self.assertEqual(diagnostic['stage'],stage)
                self.assertIn('second diagnostic',diagnostic['stderr_preview'])
                self.assertNotIn('/outside',diagnostic['stderr_preview'])

    def test_missing_bubblewrap_is_refused_before_execution(self):
        from compat.trusted_extractor import extract
        self.config['tools']['bwrap']=False
        with patch('compat.core.Tools.capture_bounded') as capture:
            with self.assertRaisesRegex(PreparationError,'TOOL_UNAVAILABLE'):
                extract(self.source,'erofs',self.work,self.tools)
            capture.assert_not_called()

    def test_root_overlap_has_distinct_code_without_execution(self):
        from compat.trusted_extractor import extract
        with patch('compat.core.Tools.capture_bounded') as capture:
            with self.assertRaisesRegex(PreparationError,'EXTRACTOR_ROOT_OVERLAP'):
                extract(self.source,'erofs',self.bootstrap/'work',self.tools)
            capture.assert_not_called()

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

    def test_vdfs_usage_version_is_informational_and_default_argv_omits_unverified_g(self):
        from vd_validate import defaults
        from compat.trusted_extractor import extract,GUEST_WORK
        shutil.copyfile(self.program,self.bootstrap/'bin/unpack.vdfs4');(self.bootstrap/'bin/unpack.vdfs4').chmod(0o755)
        spec=defaults(self.bootstrap)['vdfs'];self.config['preparation']['trusted_extractor']['formats']['vdfs']=spec
        self.assertEqual(spec['args'],['-o','{output}','{input}']);self.assertEqual(spec['version_args'],[])
        def run(argv,env,out,err,*args,**kwargs):
            command=argv[argv.index('--')+1:]
            if len(command)==1:
                out.write(b'vdfs tool version : 1.70-260519\n');err.write(b'Unrecognized option\nNo device or image name given\n')
                return 2,'','VERIFIED'
            self.assertEqual(command,['/bin/unpack.vdfs4','-o',GUEST_WORK+'/rootfs',GUEST_WORK+'/in.img'])
            return self.capture(argv,env,out,err,*args,**kwargs)
        audit={}
        with patch('compat.core.Tools.capture_bounded',side_effect=run):result=extract(self.source,'vdfs',self.work,self.tools,record=audit)
        self.assertTrue(result['complete']);self.assertEqual(audit['extractor']['version_status'],'VERSION_UNPARSED')
        self.assertEqual(audit['extractor']['parsed_version_line'],'vdfs tool version : 1.70-260519')
        self.assertFalse(spec['preserves_mode'])

    def test_explicitly_disabled_version_probe_never_dispatches(self):
        from compat.trusted_extractor import extract
        self.config['preparation']['trusted_extractor']['formats']['erofs']['version_args']=None
        audit={}
        with patch('compat.core.Tools.capture_bounded',side_effect=self.capture) as capture:
            extract(self.source,'erofs',self.work,self.tools,record=audit)
        self.assertEqual(capture.call_count,1);self.assertEqual(audit['extractor']['version_status'],'VERSION_UNPARSED')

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
        shutil.rmtree(self.work);self.work.mkdir()
        self.config['analysis']['max_extract_files']=1
        def live(*args,**kwargs):
            value=self.capture(*args,**kwargs)
            if '--version' not in args[0]:
                self.assertFalse(kwargs['keep_running']())
                return -1,'storage reserve exhausted','VERIFIED'
            return value
        with patch('compat.core.Tools.capture_bounded',side_effect=live):
            with self.assertRaisesRegex(PreparationError,'EXTRACT_LIMIT_EXCEEDED'):
                extract(self.source,'vdfs',self.work,self.tools)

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
