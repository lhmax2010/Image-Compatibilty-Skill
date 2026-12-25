"""Synthetic assembly provenance; no extractor or target program executes."""
import json,shutil,sys
from pathlib import Path
from unittest.mock import patch
from test_framework import Environment
import test_trusted_preparation as trusted_fixture
from compat.assembly import prepare_assembled,resume,MANIFEST
from compat.core import canonical,digest

class RootSourceTests(Environment):
    def setUp(self):
        super().setUp()
        stub=self.base/'argv-only-bwrap'
        stub.write_text('#!/usr/bin/python3\nraise SystemExit("Argv-only fixture must not execute")\n');stub.chmod(0o755)
        self.config['tools']['bwrap']=str(stub)
        bootstrap=self.base/'bootstrap';(bootstrap/'bin').mkdir(parents=True)
        program=bootstrap/'bin/extract-fixture';shutil.copyfile(Path(sys.executable).resolve(),program);program.chmod(0o755)
        self.config['preparation']['trusted_extractor']={'enabled':True,'root':str(bootstrap),
            'formats':{kind:{'program':'/bin/extract-fixture','args':['--extract','{output}','{input}'],'version_args':['--version']}
                       for kind in ('erofs','vdfs','squashfs')}}
    def assemble(self,explicit_root=False,infer_root=False):
        images=trusted_fixture.TrustedExtractorTests.make_images(self)
        if explicit_root:self.config['preparation']['partition_layout']['system.img']='/'
        if infer_root:self.config['preparation'].pop('system_partition',None)
        self.config['preparation']['partition_layout_sha256']='a'*64
        self.mapping_hash=digest(canonical(self.config['preparation']['partition_layout']).encode())
        out=self.base/'assembled'
        with patch('compat.core.Tools.capture_bounded',side_effect=lambda *a,**kw:trusted_fixture.TrustedExtractorTests.assembled_capture(self,*a,**kw)):
            record=prepare_assembled(images,out,self.tools)
        self.assertEqual(record['status'],'READY')
        saved=json.loads((out/MANIFEST).read_text())
        self.assertEqual(saved['layout_provenance'],record['layout_provenance'])
        self.assertEqual(resume(images,out,self.tools)['layout_provenance'],record['layout_provenance'])
        self.assertEqual(resume(images,out,self.tools)['system_root_selection'],record['system_root_selection'])
        from compat.images import Image
        from compat.collect import collect
        from compat.report import build_results
        from compat.run_summary import make_summary
        self.config['analysis']['modes']=['packages']
        manifest=collect(Image(out,self.workspace,self.tools,'prepared'),'synthetic','baseline','static',self.tools,self.workspace)
        result=build_results(manifest,manifest,[],[],[],self.config);result['scope']='RUNTIME_ROOTFS'
        summary=make_summary(manifest,manifest,result,self.config)
        self.assertEqual(summary['layout_provenance']['baseline'],record['layout_provenance'])
        return record,{m['partition']:m for m in record['layout_provenance']['mounts']}
    def test_tool_selected_root_is_separate_from_operator_and_image_mounts(self):
        record,mounts=self.assemble()
        self.assertEqual(record['system_root_selection'],{'partition':'system.img','mount_point':'/','basis':'SYSTEM_PARTITION_CONFIG'})
        root=mounts['system.img'];self.assertEqual(root['source'],'SYSTEM_ROOT_SELECTED')
        self.assertEqual(root['selection_basis'],'SYSTEM_PARTITION_CONFIG');self.assertIsNone(root['layout_file_sha256'])
        self.assertFalse(root['image_proven'])
        self.assertEqual(record['layout_provenance']['operator_declared_mounts'],1)
        self.assertEqual(record['layout_provenance']['source_counts'],{'OPERATOR_DECLARED':1,'IMAGE_FSTAB':1,'SYSTEM_ROOT_SELECTED':1})
        data=mounts['data.img'];self.assertEqual(data['source'],'OPERATOR_DECLARED')
        self.assertEqual(data['layout_file_sha256'],'a'*64);self.assertEqual(data['mapping_sha256'],self.mapping_hash)
        self.assertEqual(mounts['extra.img']['source'],'IMAGE_FSTAB')
        root_part=next(p for p in record['partitions'] if p['name']=='system.img')
        self.assertEqual(root_part['layout_selection_basis'],'SYSTEM_PARTITION_CONFIG')
    def test_explicit_layout_root_keeps_operator_source_and_file_identity(self):
        record,mounts=self.assemble(explicit_root=True,infer_root=True)
        self.assertEqual(record['system_root_selection']['basis'],'PARTITION_LAYOUT_ROOT')
        self.assertEqual(record['layout_provenance']['operator_declared_mounts'],2)
        for name in ('system.img','data.img'):
            self.assertEqual(mounts[name]['source'],'OPERATOR_DECLARED')
            self.assertEqual(mounts[name]['layout_file_sha256'],'a'*64)
            self.assertEqual(mounts[name]['mapping_sha256'],self.mapping_hash)
        self.assertEqual(mounts['system.img']['selection_basis'],'PARTITION_LAYOUT_ROOT')
    def test_configured_and_explicit_root_is_still_operator_declared(self):
        record,mounts=self.assemble(explicit_root=True)
        self.assertEqual(record['system_root_selection']['basis'],'SYSTEM_PARTITION_CONFIG')
        self.assertEqual(mounts['system.img']['source'],'OPERATOR_DECLARED')
        self.assertEqual(mounts['system.img']['layout_file_sha256'],'a'*64)
        self.assertEqual(record['layout_provenance']['operator_declared_mounts'],2)
