"""Native-feedback reproductions from synthetic observations, not target execution."""
import copy
import json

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

    def test_missing_details_are_explicit_and_inapplicable_checks_have_no_gap(self):
        from compat.coverage import obligation,check,summarize,gap_reasons
        info=summarize([obligation('/fixture',[check('inventory')])]);info['units']=[]
        self.assertEqual(gap_reasons('api',info),{'COVERAGE_DETAIL_UNAVAILABLE':1})
        for status in ('COMPATIBLE','NOT_APPLICABLE'):
            self.assertEqual(gap_reasons('elf',summarize([obligation('/fixture',[check('inventory',status)])])),{})
