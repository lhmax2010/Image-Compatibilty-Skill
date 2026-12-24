"""Content-addressed detail and collection-boundary regression controls."""
import copy
import gzip
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from test_framework import Environment
from test_elf_structure import image32
from compat.analysis_detail import collect_structure
from compat.elf import collect_elf,ELF_INVENTORY_REVISION
from compat.coverage import summarize,obligation,check


class StructureIntegrationTests(Environment):
    def setUp(self):
        super().setUp();self.path=self.base/'object';self.path.write_bytes(image32())

    def test_content_addressed_gzip_is_verified_and_manifest_stays_small(self):
        facts=collect_structure(self.path,self.tools)
        self.assertEqual(facts['status'],'COMPLETE')
        rel=facts['detail_file'];data=gzip.decompress((self.output/rel).read_bytes())
        self.assertEqual(Path(rel).name,hashlib.sha256(data).hexdigest()+'.json.gz')
        detail=json.loads(data)
        self.assertEqual(detail['sections'][1]['name'],'.text')
        self.assertNotIn('sections',facts)
        self.assertLess(len(json.dumps(facts)),4096)
        self.assertTrue(self.tools.artifact_integrity[rel]['crc_ok'])
        self.assertEqual(collect_structure(self.path,self.tools),facts)
        refs={facts['detail_file'],facts['inventory_file']}
        self.assertEqual({str(p.relative_to(self.output)) for p in (self.output/'structure').glob('*.gz')},refs)
        for ref in refs:
            payload=gzip.decompress((self.output/ref).read_bytes())
            self.assertEqual(Path(ref).name,hashlib.sha256(payload).hexdigest()+'.json.gz')
            self.assertTrue(self.tools.artifact_integrity[ref]['crc_ok'])

    def test_elf_engine_integrates_structure_without_granting_export_credit(self):
        with patch.object(self.tools,'path',return_value=None):
            obj=collect_elf(self.path,'/lib/fixture.so',self.tools,'static')
        self.assertEqual(obj['structure']['status'],'COMPLETE')
        self.assertFalse(obj['complete'])
        self.assertFalse(obj['export_inventory_complete'])
        self.assertEqual(ELF_INVENTORY_REVISION,15)

    def test_mismatch_is_recorded_without_changing_raw_readelf_or_inventories(self):
        facts=collect_structure(self.path,self.tools,'Number of section headers: 9\nNumber of program headers: 1\n')
        self.assertEqual(facts['status'],'PARTIAL')
        self.assertIn('STRUCTURE_PARSE_MISMATCH',facts['reason_codes'])
        self.assertEqual(self.path.read_bytes(),image32())

    def test_budget_stop_is_not_silently_successful(self):
        self.config['analysis']['max_readelf_bytes']=32
        facts=collect_structure(self.path,self.tools)
        self.assertEqual(facts['status'],'PARTIAL')
        self.assertIn('STRUCTURE_BUDGET_EXCEEDED',facts['reason_codes'])

    def test_summary_has_stage_measurements_not_object_paths(self):
        collect_structure(self.path,self.tools)
        from compat.analysis_detail import stage_measurements
        metric=stage_measurements(self.tools)['structure']
        self.assertEqual(metric['objects'],1)
        self.assertGreaterEqual(metric['wall_seconds'],0)
        self.assertGreater(metric['process_peak_rss_bytes'],0)
        self.assertNotIn(str(self.path),json.dumps(metric))

    def test_invalid_output_directory_does_not_follow_symlinks(self):
        elsewhere=self.base/'elsewhere';elsewhere.mkdir()
        (self.output/'structure').symlink_to(elsewhere,target_is_directory=True)
        with self.assertRaises(ValueError):collect_structure(self.path,self.tools)
        self.assertFalse(list(elsewhere.iterdir()))

    def test_reuse_detects_corruption_in_new_detail_family(self):
        from compat.artifacts import reuse_integrity,ArtifactIntegrityError
        info=collect_structure(self.path,self.tools)
        (self.output/'run-summary.json').write_text(json.dumps({'artifact_integrity':self.tools.artifact_integrity}))
        artifact=self.output/info['detail_file'];data=bytearray(artifact.read_bytes());data[-8]^=1;artifact.write_bytes(data)
        with self.assertRaises(ArtifactIntegrityError):reuse_integrity([self.output/'baseline-manifest.json'])

    def test_manifest_reuse_copies_verified_details_without_source_paths(self):
        from compat import analysis_detail
        info=collect_structure(self.path,self.tools);source=self.output
        dest=self.base/'destination';dest.mkdir()
        from compat.core import Tools
        tools=Tools(dest,self.config)
        manifest={'elf_objects':[{'path':'/lib/fixture.so','structure':info}]}
        analysis_detail.restore_details(manifest,source,tools)
        self.assertEqual((dest/info['detail_file']).read_bytes(),(source/info['detail_file']).read_bytes())
        self.assertEqual(tools.artifact_integrity[info['detail_file']]['kind'],'structure')
        manifest['elf_objects'][0]['structure']['detail_file']='structure/../../outside.json.gz'
        with self.assertRaises(ValueError):analysis_detail.restore_details(manifest,source,tools)

    def test_coverage_exposes_all_three_rates_with_no_zero_denominator_pass(self):
        units=[obligation('/a',[check('a','COMPATIBLE')]),obligation('/b',[check('b','INCOMPATIBLE')]),
               obligation('/c',[check('c')])]
        info=summarize(units)
        self.assertEqual(info['analysis_counts'],{'D':3,'A':2,'P':1,'F':1})
        self.assertAlmostEqual(info['analysis_rates']['A_over_D'],2/3)
        self.assertEqual(info['analysis_rates']['P_over_P_plus_F'],0.5)
        self.assertAlmostEqual(info['analysis_rates']['P_over_D'],1/3)
        self.assertTrue(all(value is None for value in summarize([])['analysis_rates'].values()))

    def test_a_confirmed_observation_counts_as_analysis_even_beside_a_missing_check(self):
        from compat.core import finding
        row=finding('abi','/fixture','proved contract','old',None,'INCOMPATIBLE')
        info=summarize([obligation('/fixture',[check('other required evidence')],[row])])
        self.assertEqual(info['analysis_counts'],{'D':1,'A':1,'P':0,'F':1})
        self.assertLessEqual(info['confirmed_compatible']+info['confirmed_incompatible'],info['analysis_counts']['A'])

    def test_legacy_summary_status_readers_accept_additive_schema(self):
        from compat.core import REPORT_SCHEMA
        from compat.workflow_receipts import status
        from compat.report import build_results
        from compat.run_summary import make_summary
        self.assertEqual(REPORT_SCHEMA,'1.4')
        a,b=self.blank(),self.blank()
        results=build_results(a,b,[],[],[],self.config)
        results['scope']='RUNTIME_ROOTFS'
        summary=make_summary(a,b,results,self.config)
        self.assertEqual(results['schema_version'],'1.2')
        self.assertEqual(results['report_schema'],'1.4')
        self.assertEqual(summary['report_schema'],'1.4')
        legacy={k:v for k,v in summary.items() if k not in ('report_schema','structure','measurements')}
        for document in (summary,legacy):
            (self.output/'run-summary.json').write_text(json.dumps(document))
            view=status(self.output)
            self.assertEqual(view['compatibility_status'],summary['compatibility_status'])




    def test_time_budget_gives_partial_and_named_reason(self):
        from compat.elf_struct import read_structure
        with patch('compat.elf_struct.time.monotonic',side_effect=[0,2,2,2,2]):
            facts=read_structure(self.path,timeout_seconds=1)
        self.assertEqual(facts['status'],'PARTIAL')
        self.assertIn('STRUCTURE_TIME_BUDGET_EXCEEDED',facts['reason_codes'])

    def test_new_collectors_cannot_disappear_from_requested_work_status(self):
        from compat.run_summary import completion_checks
        from compat.report import build_results
        from test_static_fixes import elf
        obj=elf('/lib/synthetic.so')|{'structure':{'status':'PARTIAL','reason_codes':['STRUCTURE_BUDGET_EXCEEDED']},
            'relocations':{'status':'NOT_EXECUTED','reason_codes':['TOOL_UNAVAILABLE']}}
        a,b=(self.blank()|{'elf_objects':[obj]} for _ in range(2))
        result=build_results(a,b,[],[],[],self.config)
        checks=completion_checks(a,b,result,self.config)
        self.assertEqual(checks['elf_structure']['status'],'PARTIAL')
        self.assertEqual(checks['relocation_inventory']['status'],'PARTIAL')
        # Older manifests cannot inherit collection credit.
        for m in (a,b):m['elf_objects'][0]={k:v for k,v in obj.items() if k not in ('structure','relocations')}
        checks=completion_checks(a,b,result,self.config)
        self.assertEqual(checks['elf_structure']['status'],'NOT_REQUESTED')

    def test_detail_budget_is_partial_preserves_evidence_and_never_publishes_unreadable_data(self):
        from compat import analysis_detail
        payload={'status':'COMPLETE','reason_codes':[],'counts':{'symbols':20},
                 'evidence':['evidence/'+'a'*64+'.txt'],
                 'symbols':[{'name':'synthetic_'+str(i)+'x'*200} for i in range(20)]}
        with patch.object(analysis_detail,'MAX_DETAIL_BYTES',1024):
            ref=analysis_detail.publish(self.tools,'symbols',payload)
        self.assertEqual(payload['status'],'PARTIAL')
        self.assertIn('ANALYSIS_DETAIL_BUDGET_EXCEEDED',payload['reason_codes'])
        value=analysis_detail.read_detail(self.output,ref,limit=1024)
        self.assertEqual(value['counts']['symbols'],20)
        self.assertEqual(value['detail_omitted_counts']['symbols'],20)
        self.assertEqual(value['evidence'],['evidence/'+'a'*64+'.txt'])
        self.assertTrue(self.tools.artifact_integrity[ref]['crc_ok'])
