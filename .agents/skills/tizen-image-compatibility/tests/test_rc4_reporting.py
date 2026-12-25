"""Native-feedback reproductions from synthetic observations, not target execution."""
from test_support import subprocess_timeout
import copy
import json
from pathlib import Path
import shutil
import subprocess
import unittest

from test_framework import Environment
from test_static_fixes import elf,symbol
from compat.core import finding,expected_collectors
from compat.compare import compare_elf,finalize
from compat.report import build_results
from compat.run_summary import make_summary
from compat.test_scope import TestScope
from compat.weak_review import Review


class CoverageReasonTests(Environment):
    def manifests(self):
        self.config['analysis']['modes']=['abi','elf','api','security','services']
        a,b=self.blank(),self.blank()
        for m in (a,b):
            m.update(collection_complete=True,filesystem_path_inventory_complete=True,header_inventory_complete=True,
                collector_execution={name:{'status':'COMPLETE'} for name in expected_collectors(self.config)})
            m['elf_objects']=[elf('/lib/fixture.so',type='DYN',export_inventory_status='COMPLETE',
                                 exports=[symbol('_ZN4demo3apiEv',binding='WEAK')])]
        return a,b

    def summary(self,a,b,rows,scope=None):
        result=build_results(a,b,rows,[],[],self.config,test_scope=scope);result['scope']='RUNTIME_ROOTFS'
        return result,make_summary(a,b,result,self.config)

    def test_complete_inventories_keep_pending_review_and_test_scope_reasons_separate(self):
        a,b=self.manifests();b['elf_objects'][0]['exports']=[]
        a['elf_objects'].append(elf('/usr/lib/tests/fixture.so',type='DYN',export_inventory_status='COMPLETE',exports=[symbol('fixture')]))
        b['elf_objects'].append(elf('/usr/lib/tests/fixture.so',type='DYN',export_inventory_status='COMPLETE'))
        scope=TestScope(self.config);scope.consume_manifest(a,b)
        rows=finalize(compare_elf(a,b,review=Review(),test_scope=scope),self.config,scope)
        identities=[(f['id'],f['status'],f.get('reason_code')) for f in rows]
        self.assertTrue(any(f.get('reason_code')=='TEST_BINARY_SCOPE' for f in rows))
        pending=[f for f in rows if f.get('review')]
        self.assertTrue(pending)
        result,summary=self.summary(a,b,rows,scope)
        reasons=summary['coverage']['partial_reasons']['abi']['by_reason']
        self.assertEqual(reasons.get('EXPORT_INVENTORY_INCOMPLETE',0),0)
        self.assertGreater(reasons.get(pending[0]['reason_code'],0),0)
        self.assertNotIn('TEST_BINARY_SCOPE',reasons)
        self.assertEqual(summary['objects_with_incomplete_inventory'],{'baseline':0,'candidate':0})
        self.assertEqual(identities,[(f['id'],f['status'],f.get('reason_code')) for f in rows])

    def test_all_four_incomplete_dimensions_have_actual_observation_causes(self):
        a,b=self.manifests()
        for m in (a,b):
            m['public_headers']=[{'path':'/usr/include/fixture.h'}]
            m['security_interfaces']=[{'path':'/etc/fixture-policy'}]
            m['services']=[{'path':'/usr/lib/systemd/system/fixture.service'}]
        cases=(('api','/usr/include/fixture.h','API_SEMANTICS_UNVERIFIED'),('elf','/lib/fixture.so','ELF_METADATA_UNVERIFIED'),
            ('security','/etc/fixture-policy','SECURITY_BEHAVIOR_UNVERIFIED'),('services','/usr/lib/systemd/system/fixture.service','SERVICE_BEHAVIOR_UNVERIFIED'))
        rows=[finding(dim,path,'fixture observation','before','after','UNKNOWN',reason_code=reason) for dim,path,reason in cases]
        result,summary=self.summary(a,b,rows)
        for dim,path,reason in cases:
            self.assertGreater(summary['coverage']['partial_reasons'][dim]['by_reason'].get(reason,0),0)
            self.assertTrue(result['coverage'][dim]['partial_reasons'])

    def test_guard_code_is_reserved_for_guarded_findings(self):
        a,b=self.manifests();a['elf_objects'][0].update(export_inventory_status='UNKNOWN',export_inventory_complete=False)
        b['elf_objects'][0]['exports']=[]
        rows=compare_elf(a,b)
        result,summary=self.summary(a,b,rows)
        expected=sum(f.get('export_inventory_guarded',False) for f in rows)
        reasons=summary['coverage']['partial_reasons']['abi']['by_reason']
        self.assertEqual(reasons.get('EXPORT_INVENTORY_INCOMPLETE',0),expected)
        self.assertGreater(reasons.get('EXPORT_COLLECTION_INCOMPLETE',0),0)

    def test_unknown_outside_required_checks_retains_its_reason(self):
        from compat.coverage import obligation,check,summarize,gap_reasons
        f=finding('elf','/fixture','observation',None,None,'UNKNOWN',reason_code='ELF_METADATA_UNVERIFIED')
        info=summarize([obligation('/fixture',[check('collected','COMPATIBLE')],[f])])
        self.assertEqual(gap_reasons('elf',info,{f['id']:f['reason_code']}),{'ELF_METADATA_UNVERIFIED':1})

    def test_unknown_outside_checks_is_not_lost_beside_a_missing_check(self):
        from compat.coverage import obligation,check,summarize,gap_reasons
        f=finding('abi','/fixture','version node',None,None,'UNKNOWN',reason_code='EXPORT_INVENTORY_INCOMPLETE')
        f['export_inventory_guarded']=True
        info=summarize([obligation('/fixture',[check('collection')],[f])])
        reasons=gap_reasons('abi',info,{f['id']:'EXPORT_INVENTORY_INCOMPLETE'})
        self.assertEqual(reasons.get('EXPORT_INVENTORY_INCOMPLETE'),1)
        self.assertEqual(reasons.get('EXPORT_COLLECTION_INCOMPLETE'),1)

    def test_missing_details_are_explicit_and_inapplicable_checks_have_no_gap(self):
        from compat.coverage import obligation,check,summarize,gap_reasons
        info=summarize([obligation('/fixture',[check('inventory')])]);info['units']=[]
        self.assertEqual(gap_reasons('api',info),{'COVERAGE_DETAIL_UNAVAILABLE':1})
        for status in ('COMPATIBLE','NOT_APPLICABLE'):
            self.assertEqual(gap_reasons('elf',summarize([obligation('/fixture',[check('inventory',status)])])),{})


class RpmAbsenceTests(Environment):
    def setUp(self):
        super().setUp();self.config['analysis']['modes']=['elf','packages']

    def manifest(self):
        return self.blank()|{'image':{'name':'fixture','scope':'RUNTIME_ROOTFS'},
            'collection_complete':True,'filesystem_path_inventory_complete':True,
            'elf_objects':[elf('/lib/fixture.so',type='DYN')],
            'package_inventory':{'status':'UNKNOWN','installed_count':None,'archive_status':'NOT_APPLICABLE','archive_count':0},
            'collector_execution':{'readelf':{'status':'COMPLETE'},
                'rpm':{'status':'NOT_EXECUTED','reason_code':'RPM_DATABASE_NOT_FOUND'}}}

    def summary(self,a,b):
        result=build_results(a,b,[],[],[],self.config);result['scope']='RUNTIME_ROOTFS'
        return result,make_summary(a,b,result,self.config)

    def test_proven_absence_without_requested_inventory_is_informational(self):
        a,b=self.manifest(),self.manifest();original=copy.deepcopy(a)
        result,summary=self.summary(a,b)
        self.assertEqual(summary['checks']['installed_package_inventory']['status'],'NOT_REQUESTED')
        self.assertEqual(summary['execution_status'],'COMPLETE')
        for side in ('baseline','candidate'):
            slot=result['execution']['collectors'][side]['rpm']
            self.assertEqual(slot['status'],'NOT_APPLICABLE');self.assertFalse(slot['applicable']);self.assertTrue(slot['informational'])
            self.assertIsNone(summary['statistics'][side]['installed_rpm_count'])
            self.assertEqual(summary['execution']['informational_collectors'][side]['rpm']['reason_code'],'RPM_DATABASE_NOT_FOUND')
        self.assertNotIn('collectors',summary['execution']['partial_reasons'])
        self.assertFalse(any(e.get('collector')=='rpm' for e in summary['errors']))
        self.assertEqual(a,original)

    def test_database_on_peer_requests_inventory_and_keeps_missing_side_unknown(self):
        a,b=self.manifest(),self.manifest()
        b['package_inventory'].update(status='COMPLETE',installed_count=0,execution='COMPLETE')
        b['collector_execution']['rpm']={'status':'COMPLETE'}
        result,summary=self.summary(a,b)
        self.assertEqual(summary['checks']['installed_package_inventory']['status'],'PARTIAL')
        self.assertEqual(summary['execution_status'],'PARTIAL')
        self.assertEqual(result['execution']['collectors']['baseline']['rpm']['status'],'NOT_EXECUTED')

    def test_query_failure_missing_receipt_and_incomplete_paths_are_not_inapplicable(self):
        for case in ('failed','missing_receipt','incomplete_paths','archive_failure','disabled','inconsistent_failure'):
            with self.subTest(case=case):
                a,b=self.manifest(),self.manifest()
                if case=='failed':a['collector_execution']['rpm']={'status':'FAILED','reason_code':'TOOL_EXECUTION_FAILED'}
                elif case=='missing_receipt':a['collector_execution'].pop('rpm')
                elif case=='incomplete_paths':a['filesystem_path_inventory_complete']=False
                elif case=='archive_failure':a['package_inventory']['archive_status']='PARTIAL'
                elif case=='disabled':a['collector_execution']['rpm']={'status':'NOT_EXECUTED','reason_code':'DISABLED'}
                else:a['package_inventory']['execution']='FAILED'
                result,summary=self.summary(a,b)
                self.assertNotEqual(result['execution']['collectors']['baseline']['rpm']['status'],'NOT_APPLICABLE')
                self.assertNotEqual(summary['execution_status'],'COMPLETE')
                if case=='failed':self.assertEqual(result['quality_gate']['execution_status'],'FAIL')

    def test_repository_absence_is_not_a_rootfs_exemption(self):
        a,b=self.manifest(),self.manifest()
        for m in (a,b):m['repository']={'scope':'RPM_REPOSITORY_METADATA'}
        result,summary=self.summary(a,b)
        self.assertNotEqual(result['execution']['collectors']['baseline']['rpm']['status'],'NOT_APPLICABLE')

    @unittest.skipUnless(shutil.which('rpm') and shutil.which('readelf'),'Real scoped RPM database query needs host rpm and readelf')
    def test_real_database_under_opt_is_queried_via_virtual_alias_without_source_writes(self):
        from compat.images import Image
        from compat.collect import collect
        from compat.core import hash_file
        root=self.base/'assembled';database=root/'opt/scoped-rpmdb';database.mkdir(parents=True)
        subprocess.run(['rpm','--dbpath',str(database),'--initdb'],check=True,capture_output=True,timeout=subprocess_timeout(30))
        (root/'var/lib').mkdir(parents=True);(root/'var/lib/rpm').symlink_to('/opt/scoped-rpmdb')
        (root/'usr/bin').mkdir(parents=True);shutil.copyfile('/bin/true',root/'usr/bin/fixture')  # Inspect bytes only.
        before={p.name:hash_file(p) for p in database.iterdir() if p.is_file()}
        manifest=collect(Image(root,self.workspace,self.tools,'fixture'),'fixture','baseline','static',self.tools,self.workspace)
        self.assertEqual(manifest['package_inventory']['status'],'EMPTY')
        self.assertIsNone(manifest['package_inventory']['installed_count'])
        self.assertEqual(manifest['package_inventory']['query_status'],'COMPLETE')
        self.assertEqual(manifest['package_inventory']['reason_code'],'RPM_DATABASE_EMPTY')
        result,summary=self.summary(manifest,manifest)
        self.assertEqual(summary['checks']['installed_package_inventory']['status'],'PARTIAL')
        self.assertEqual(result['execution']['collectors']['baseline']['rpm']['status'],'PARTIAL')
        self.assertEqual(before,{p.name:hash_file(p) for p in database.iterdir() if p.is_file()})
