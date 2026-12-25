"""Defensive review invariants using only synthetic workspace-local inputs."""
import io,json,tarfile
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
from test_framework import Environment
from compat.images import Image

class ReviewSafetyTests(Environment):
    @contextmanager
    def no_outside_link_probe(self):
        original=Path.is_symlink
        def checked(path):
            if not path.is_relative_to(self.base):raise AssertionError('OUTSIDE_IMAGE_PROBE_BLOCKED_BY_FIXTURE')
            return original(path)
        with patch.object(Path,'is_symlink',checked):yield
    def test_s1_absolute_multislash_symlinks_resolve_inside_image(self):
        root=self.base/'root';(root/'etc').mkdir(parents=True);(root/'etc/x').write_bytes(b'image-only')
        image=Image(root,self.workspace,self.tools,'root')
        for i,target in enumerate(('//etc/x','///etc/x')):
            link=root/('alias'+str(i));link.symlink_to(target)
            with self.subTest(case=i),self.no_outside_link_probe():
                resolved=image.resolve('/'+link.name)
                self.assertEqual(resolved,root/'etc/x');self.assertTrue(resolved.is_relative_to(root))
                self.assertEqual(resolved.read_bytes(),b'image-only')
    def tar_link_fixture(self,name,target,via_alias):
        source=self.base/(name+'.tar')
        with tarfile.open(source,'w') as archive:
            info=tarfile.TarInfo('etc/x');raw=b'image-only';info.size=len(raw);archive.addfile(info,io.BytesIO(raw))
            if via_alias:
                info=tarfile.TarInfo('alias');info.type=tarfile.SYMTYPE;info.linkname=target;archive.addfile(info)
            info=tarfile.TarInfo('etc/copied');info.type=tarfile.LNKTYPE;info.linkname='alias' if via_alias else target;archive.addfile(info)
        with self.no_outside_link_probe():image=Image(source,self.workspace,self.tools,name)
        self.assertEqual((image.root/'etc/copied').read_bytes(),b'image-only')
        self.assertTrue(image.resolve('/etc/copied').is_relative_to(image.root))
    def test_s1_tar_link_resolution_cannot_follow_multislash_alias_outside(self):
        for i,target in enumerate(('//etc/x','///etc/x')):
            with self.subTest(case=i):self.tar_link_fixture('indirect'+str(i),target,True)
    def test_s1_tar_absolute_hardlink_targets_remain_root_relative(self):
        for i,target in enumerate(('//etc/x','///etc/x')):
            with self.subTest(case=i):self.tar_link_fixture('direct'+str(i),target,False)

    def test_s2_rounded_full_display_cannot_pass_incomplete_hundred_percent_gate(self):
        from compat.coverage import check,obligation,coverage_report
        units=[obligation(str(i),[check('measured','COMPATIBLE')]) for i in range(20000)]
        units.append(obligation('gap',[check('unmeasured')]))
        a,b=self.blank(),self.blank();a['elf_objects']=[{'path':'/fixture'}]
        self.config['analysis']['modes']=['abi'];self.config['ci']['minimum_coverage']={'abi':100}
        with patch('compat.coverage.assess_object',return_value=units):output,gate=coverage_report(a,b,[],[],[],self.config)
        self.assertEqual(output['abi']['coverage_percent'],100.0)
        self.assertEqual((output['abi']['completely_verified'],output['abi']['applicable']),(20000,20001))
        self.assertEqual(gate['coverage_status'],'FAIL');self.assertEqual(gate['status'],'FAIL')
        self.config['ci']['minimum_coverage']={'abi':99.99}
        with patch('compat.coverage.assess_object',return_value=units):output,gate=coverage_report(a,b,[],[],[],self.config)
        self.assertEqual(gate['coverage_status'],'PASS')

    def test_s3_batch_preserves_completed_child_resource_gate_failure(self):
        from compat.release_batch import report_fields,exit_code
        summary={'objective_completion':'COMPLETE','report_status':'COMPLETE','verdicts':{},
                 'statistics':{side:{'export_coverage':{}} for side in ('baseline','candidate')},
                 'finding_counts':{'INCOMPATIBLE':0},'quality_gates':{'resource_gate':'FAIL'},'provenance':{},'scope':'RUNTIME_ROOTFS'}
        result={'pairs':[report_fields(summary)]}
        self.assertEqual(exit_code(result),1)
        self.assertEqual(exit_code({'release_batch':result}),1)
        summary['quality_gates']['resource_gate']='PASS'
        self.assertEqual(exit_code({'pairs':[report_fields(summary)]}),0)
        summary['quality_gates']['resource_gate']='FAIL';summary['objective_completion']='PARTIAL'
        self.assertEqual(exit_code({'pairs':[report_fields(summary)]}),3)

    def test_s4_complete_export_marker_rejects_contradictory_inventory_status(self):
        from compat.core import read_manifest,SCHEMA,InputError
        manifest=self.blank();manifest['schema_version']=SCHEMA
        obj={'path':'/lib/fixture','complete':True,'exports':[],'export_inventory_complete':True,
             'export_inventory_status':'UNKNOWN','export_inventory_reason_code':'OBJECT_INCOMPLETE'}
        manifest['elf_objects']=[obj];path=self.base/'contradictory.json'
        for status in ('UNKNOWN','NOT_APPLICABLE','PARTIAL',None):
            if status is None:obj.pop('export_inventory_status',None)
            else:obj['export_inventory_status']=status
            path.write_text(json.dumps(manifest))
            with self.subTest(status=status),self.assertRaisesRegex(InputError,'export inventory'):
                read_manifest(path)
        obj['export_inventory_status']='COMPLETE';path.write_text(json.dumps(manifest))
        self.assertTrue(read_manifest(path)['elf_objects'][0]['export_inventory_complete'])
