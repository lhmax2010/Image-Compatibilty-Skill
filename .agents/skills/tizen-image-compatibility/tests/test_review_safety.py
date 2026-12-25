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
                 'finding_counts':{'INCOMPATIBLE':0},'resource_gate':'FAIL','ci_gate_status':'FAIL','provenance':{},'scope':'RUNTIME_ROOTFS'}
        result={'pairs':[report_fields(summary)]}
        self.assertEqual(exit_code(result),1)
        self.assertEqual(exit_code({'release_batch':result}),1)
        summary['resource_gate']='PASS';summary['ci_gate_status']='PASS'
        self.assertEqual(exit_code({'pairs':[report_fields(summary)]}),0)
        summary['resource_gate']='FAIL';summary['ci_gate_status']='FAIL';summary['objective_completion']='PARTIAL'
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

    def unterminated_tar(self,name,one_zero=False):
        source=self.base/(name+'.tar')
        with tarfile.open(source,'w') as archive:
            entry=tarfile.TarInfo('etc/content');entry.size=4;archive.addfile(entry,io.BytesIO(b'data'))
        raw=source.read_bytes();source.write_bytes(raw[:1024]+(b'\0'*512 if one_zero else b''))
        return source,raw
    def test_s5_unterminated_raw_tar_carries_partial_inventory_and_reason(self):
        from compat.collect import collect
        from compat.report import build_results
        from compat.run_summary import make_summary
        from test_static_fixes import elf
        self.config['analysis']['modes']=['abi','elf']
        for i,one_zero in enumerate((False,True)):
            source,_=self.unterminated_tar('raw'+str(i),one_zero)
            image=Image(source,self.workspace,self.tools,'raw'+str(i));m=collect(image,'synthetic','baseline','static',self.tools,self.workspace)
            self.assertFalse(m['filesystem_path_inventory_complete'])
            self.assertEqual(m['image']['input_validation']['status'],'PARTIAL')
            self.assertEqual(m['image']['input_validation']['reason_code'],'TAR_END_MARKER_MISSING')
            m['elf_objects']=[elf(export_inventory_status='COMPLETE')]
            result=build_results(m,m,[],[],[],self.config);result['scope']='RUNTIME_ROOTFS'
            summary=make_summary(m,m,result,self.config,objective='EXPORT_SYMBOLS')
            self.assertNotEqual(summary['objective_completion'],'COMPLETE')
            self.assertTrue(any(e.get('reason_code')=='TAR_END_MARKER_MISSING' for e in summary['errors']))
    def test_s5_complete_raw_and_compressed_tar_behavior_is_unchanged(self):
        import gzip
        source,raw=self.unterminated_tar('compressed-source')
        full=self.base/'full.tar';full.write_bytes(raw)
        compressed=self.base/'compressed.tar.gz';compressed.write_bytes(gzip.compress(source.read_bytes()))
        for i,path in enumerate((full,compressed)):
            image=Image(path,self.workspace,self.tools,'unchanged'+str(i))
            self.assertFalse(image.errors);self.assertNotEqual(getattr(image,'archive_validation',{}).get('status'),'PARTIAL')
            self.assertEqual((image.root/'etc/content').read_bytes(),b'data')
    def test_s5_preparation_and_release_plan_do_not_complete_missing_tar_ending(self):
        from compat.preparation import prepare
        from compat.release_plan import inspect
        from compat.core import InputError
        source,_=self.unterminated_tar('prepare-raw')
        record=prepare(source,self.base/'prepared',self.tools)
        self.assertEqual(record['status'],'PARTIAL');self.assertFalse(record['coverage']['complete'])
        self.assertEqual(record['failure']['code'],'TAR_END_MARKER_MISSING')
        entry={'source':str(source)}
        with self.assertRaisesRegex(InputError,'TAR_END_MARKER_MISSING'):inspect(entry,{},self.config)
        self.assertEqual(entry['input_validation']['status'],'PARTIAL')

    def test_s6_https_downgrade_is_rejected_before_plaintext_transport(self):
        from email.message import Message
        from urllib.response import addinfourl
        from compat.release_plan import source_stream
        from compat.core import InputError
        headers=Message();headers['Location']='http://localhost/plain'
        reply=addinfourl(io.BytesIO(b''),headers,'https://localhost/start',302);reply.msg='Found'
        with patch('urllib.request._opener',None),patch('urllib.request.HTTPSHandler.https_open',return_value=reply),patch('urllib.request.HTTPHandler.http_open',side_effect=AssertionError('PLAINTEXT_TRANSPORT_BLOCKED_BY_FIXTURE')) as plain:
            with self.assertRaisesRegex(InputError,'HTTPS|DOWNGRADE'):source_stream('https://localhost/start')
            plain.assert_not_called()
    def test_s6_verified_https_redirect_and_local_stream_remain_available(self):
        from email.message import Message
        from urllib.response import addinfourl
        from compat.release_plan import source_stream
        def reply(request):
            headers=Message();first=request.full_url.endswith('/start')
            if first:headers['Location']='https://localhost/final'
            out=addinfourl(io.BytesIO(b'' if first else b'valid'),headers,request.full_url,302 if first else 200);out.msg='Found' if first else 'OK'
            return out
        with patch('urllib.request._opener',None),patch('urllib.request.HTTPSHandler.https_open',side_effect=reply):
            with source_stream('https://localhost/start') as stream:self.assertEqual(stream.read(),b'valid')
        local=self.base/'local';local.write_bytes(b'local')
        with source_stream(str(local)) as stream:self.assertEqual(stream.read(),b'local')

    def candidate_collection_gap(self,kind):
        import errno
        from compat.collect import collect
        from compat.core import finding
        from compat.report import build_results
        from compat.run_summary import make_summary
        from test_static_fixes import elf
        roots=[]
        for side in ('baseline','candidate'):
            root=self.base/side;(root/'lib').mkdir(parents=True);(root/'lib/common').write_bytes(b'\x7fELF-common')
            roots.append(root)
        extra=roots[1]/'lib/extra';extra.write_bytes(b'\x7fELF-extra')
        self.config['analysis']['modes']=['elf','abi'];self.config['codegen']['enabled']=False
        self.config['ci']['minimum_coverage']={'elf':100}
        original=Path.open
        def opened(path,*args,**kwargs):
            if kind=='permission' and path==extra:raise PermissionError(errno.EACCES,'synthetic unreadable')
            return original(path,*args,**kwargs)
        def parsed(path,virtual,tools,mode,**kwargs):
            obj=elf(virtual,export_inventory_status='COMPLETE',error='',size=12)
            if kind=='limit' and path==extra:
                obj.update(complete=False,export_inventory_complete=False,export_inventory_status='UNKNOWN',
                    export_inventory_reason_code='OBJECT_INCOMPLETE',error='readelf output exceeded capture limit',
                    readelf_stdout_truncated=True)
            return obj
        manifests=[]
        walk=Image.walk
        def walked(image):
            for row in walk(image):
                if kind=='traversal' and image.source==roots[1] and row[0]=='/lib/extra':
                    image.errors.append(PermissionError(errno.EACCES,'synthetic inaccessible directory'));continue
                yield row
        with patch('compat.collect.collect_elf',side_effect=parsed),patch.object(Path,'open',opened),patch.object(Image,'walk',walked):
            for side,root in zip(('baseline','candidate'),roots):
                manifests.append(collect(Image(root,self.workspace,self.tools,side),'synthetic',side,'quick',self.tools,self.workspace))
        a,b=manifests
        observed=finding('elf','/lib/common','synthetic observed ELF headers','collected','same','IDENTICAL')
        result=build_results(a,b,[observed],[],[],self.config);result['scope']='RUNTIME_ROOTFS'
        summary=make_summary(a,b,result,self.config,objective='EXPORT_SYMBOLS')
        return a,b,result,summary
    def test_s7_candidate_permission_gap_cannot_earn_complete_or_full_elf_credit(self):
        a,b,result,summary=self.candidate_collection_gap('permission')
        self.assertEqual(len(b['elf_objects']),1)
        actual=(summary['objective_completion'],result['coverage']['elf']['coverage_percent'],result['quality_gate']['status'])
        self.assertNotEqual(summary['objective_completion'],'COMPLETE',str(actual))
        self.assertLess(result['coverage']['elf']['coverage_percent'],100,str(actual))
        self.assertEqual(result['quality_gate']['status'],'FAIL',str(actual))
    def test_s7_candidate_output_limit_gap_cannot_earn_full_elf_credit(self):
        a,b,result,summary=self.candidate_collection_gap('limit')
        self.assertEqual(sum(not o['complete'] for o in b['elf_objects']),1)
        actual=(summary['objective_completion'],result['coverage']['elf']['coverage_percent'],result['quality_gate']['status'])
        self.assertNotEqual(summary['objective_completion'],'COMPLETE',str(actual))
        self.assertLess(result['coverage']['elf']['coverage_percent'],100,str(actual))
        self.assertEqual(result['quality_gate']['status'],'FAIL',str(actual))
    def test_s7_healthy_candidate_only_elf_does_not_change_directional_gate(self):
        a,b,result,summary=self.candidate_collection_gap('healthy')
        self.assertEqual(summary['objective_completion'],'COMPLETE')
        self.assertEqual(result['coverage']['elf']['coverage_percent'],100)
        self.assertEqual(result['quality_gate']['status'],'PASS')

    def test_s7_candidate_traversal_permission_gap_cannot_earn_full_elf_credit(self):
        a,b,result,summary=self.candidate_collection_gap('traversal')
        self.assertNotEqual(summary['objective_completion'],'COMPLETE')
        self.assertLess(result['coverage']['elf']['coverage_percent'],100)
        self.assertEqual(result['quality_gate']['status'],'FAIL')

    def test_s8_plan_blocks_bare_ext_with_the_run_reason(self):
        import contextlib,struct
        import compat_workflow
        from compat.core import InputError
        source=self.base/'bare.img';data=bytearray(8192)
        struct.pack_into('<I',data,1024,32);struct.pack_into('<I',data,1056,32);data[1080:1082]=b'\x53\xef';source.write_bytes(data)
        with self.assertRaises(InputError) as refused:Image(source,self.workspace,self.tools,'bare')
        job=self.base/'job.json';job.write_text(json.dumps({'baseline':str(source),'candidate':str(source),'output':str(self.base/'run')}))
        options=compat_workflow.options(job);plan=compat_workflow.plan(options,{name:True for name in compat_workflow.TOOLS})
        self.assertEqual(plan['status'],'BLOCKED')
        self.assertTrue(any(item['reason']==str(refused.exception) for item in plan['input_failures']))
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):code=compat_workflow.main(['run','--config',str(job)])
        summary=json.loads((self.base/'run/run-summary.json').read_text())
        from compat.agent_view import bounded
        expected=bounded({'errors':[{'reason':str(refused.exception)}]})['errors'][0]['reason']
        self.assertEqual(code,2);self.assertEqual(summary['errors'][0]['reason'],expected)
        self.assertEqual(summary['errors'][0]['reason_code'],plan['input_failures'][0]['reason_code'])
    def test_s8_supported_local_sources_are_still_ready_without_extraction(self):
        import compat_workflow
        root=self.base/'root';(root/'etc').mkdir(parents=True);(root/'etc/config').write_bytes(b'data')
        job=self.base/'job.json';job.write_text(json.dumps({'baseline':str(root),'candidate':str(root),'output':str(self.base/'run')}))
        plan=compat_workflow.plan(compat_workflow.options(job),{name:True for name in compat_workflow.TOOLS})
        self.assertEqual(plan['status'],'READY_TO_ATTEMPT')
        self.assertFalse((self.base/'run').exists())

    def test_s8_other_known_rejections_and_compressed_tar_admission_agree(self):
        import compat_workflow,gzip,bz2
        from compat.core import InputError
        empty=self.base/'empty';empty.write_bytes(b'')
        unknown=self.base/'unknown';unknown.write_bytes(b'unrecognized data')
        oci=self.base/'oci';oci.mkdir();(oci/'oci-layout').write_text('{}')
        for i,source in enumerate((empty,unknown,oci)):
            with self.subTest(case=i),self.assertRaises(InputError) as refused:Image(source,self.workspace,self.tools,'invalid'+str(i))
            job=self.base/('job'+str(i)+'.json');job.write_text(json.dumps({'baseline':str(source),'candidate':str(source),'output':str(self.base/('run'+str(i)))}))
            plan=compat_workflow.plan(compat_workflow.options(job),{name:True for name in compat_workflow.TOOLS})
            self.assertEqual(plan['status'],'BLOCKED');self.assertEqual(plan['input_failures'][0]['reason'],str(refused.exception))
        source,raw=self.unterminated_tar('supported');source.write_bytes(raw)
        for i,data in enumerate((gzip.compress(raw),bz2.compress(raw))):
            compressed=self.base/('compressed'+str(i));compressed.write_bytes(data)
            job=self.base/('compressed'+str(i)+'.json');job.write_text(json.dumps({'baseline':str(compressed),'candidate':str(compressed),'output':str(self.base/('out'+str(i)))}))
            self.assertEqual(compat_workflow.plan(compat_workflow.options(job),{name:True for name in compat_workflow.TOOLS})['status'],'READY_TO_ATTEMPT')

    def test_s3_report_only_budget_violation_does_not_invent_child_ci_failure(self):
        from compat.release_batch import report_fields,exit_code
        summary={'objective_completion':'COMPLETE','report_status':'COMPLETE','verdicts':{},
                 'statistics':{side:{'export_coverage':{}} for side in ('baseline','candidate')},
                 'finding_counts':{'INCOMPATIBLE':0},'resource_gate':'FAIL','resource':{'gate':'FAIL'},
                 'ci_gate_status':'PASS','provenance':{},'scope':'RUNTIME_ROOTFS'}
        self.assertEqual(exit_code({'pairs':[report_fields(summary)]}),0)
        summary['ci_gate_status']='FAIL'
        self.assertEqual(exit_code({'pairs':[report_fields(summary)]}),1)
