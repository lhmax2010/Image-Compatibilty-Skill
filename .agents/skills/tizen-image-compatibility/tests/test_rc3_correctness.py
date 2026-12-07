"""Synthetic export completeness and count-only completion/attribution checks."""
import copy
import csv
import json
from unittest.mock import patch

from test_framework import Environment
from test_static_fixes import elf,symbol
from compat.compare import compare_elf
from compat.core import expected_collectors
from compat.report import build_results
from compat.run_summary import make_summary


class ExportInventoryGuardTests(Environment):
    def pair(self):
        return (self.blank()|{'elf_objects':[elf('/lib/fixture.so',type='DYN',exports=[symbol('fixture@@V1')])]},
                self.blank()|{'elf_objects':[elf('/lib/fixture.so',type='DYN')]})

    def test_garbled_baseline_inventory_cannot_confirm_export_or_default_loss(self):
        a,b=self.pair();a['elf_objects'][0].update(export_inventory_complete=False,
            export_inventory_status='UNKNOWN',export_inventory_reason_code='DYNSYM_ROWS_INCONSISTENT')
        rows=compare_elf(a,b)
        changes=[f for f in rows if f.get('scope_original_reason') in ('EXPORT_REMOVED','DEFAULT_VERSION_LOOKUP_LOST')]
        self.assertEqual(len(changes),2)
        self.assertTrue(all(f['status']=='UNKNOWN' and f['reason_code']=='EXPORT_INVENTORY_INCOMPLETE' for f in changes))

    def test_readelf_garbled_rows_reproduce_baseline_false_removal(self):
        from compat.elf import collect_elf
        text="""ELF Header:
  Class: ELF64
  Data: 2's complement, little endian
  Type: DYN (Shared object file)
  Machine: Advanced Micro Devices X86-64
Dynamic section at offset 0x100 contains 1 entries:
Symbol table '.dynsym' contains 3 entries:
 Num: Value Size Type Bind Vis Ndx Name
 0: 0000000000000000 0 NOTYPE LOCAL DEFAULT UND
 1: 0000000000001000 4 FUNC GLOBAL DEFAULT 12 fixture_api
 2: row intentionally garbled
"""
        file=self.base/'elf-fixture';file.write_bytes(b'Never executed')
        captured=dict(returncode=0,stdout=text,stderr='',error='',stdout_truncated=False,
            stderr_truncated=False,stdout_evidence='evidence/fixture.txt',stderr_evidence='evidence/empty.txt')
        with patch.object(self.tools,'path',return_value='/synthetic/readelf'),patch.object(self.tools,'run',return_value=captured):
            before=collect_elf(file,'/lib/fixture.so',self.tools,'static')
        self.assertFalse(before['export_inventory_complete'])
        self.assertEqual(before['export_inventory_reason_code'],'DYNSYM_ROWS_INCONSISTENT')
        after=elf('/lib/fixture.so',type='DYN')
        rows=compare_elf(self.blank()|{'elf_objects':[before]},self.blank()|{'elf_objects':[after]})
        removed=next(f for f in rows if f.get('scope_original_reason')=='EXPORT_REMOVED')
        self.assertEqual((removed['status'],removed['reason_code']),('UNKNOWN','EXPORT_INVENTORY_INCOMPLETE'))

    def test_candidate_incomplete_also_guards_data_attributes(self):
        a,b=self.pair();a['elf_objects'][0]['exports']=[symbol('fixture',kind='OBJECT',size=8)]
        b['elf_objects'][0].update(export_inventory_complete=False,export_inventory_status='UNKNOWN',
            exports=[symbol('fixture',kind='TLS',size=4)])
        rows=compare_elf(a,b)
        changes=[f for f in rows if f.get('scope_original_reason') in ('TLS_KIND_CHANGED','DATA_SIZE_DECREASED')]
        self.assertEqual(len(changes),2);self.assertTrue(all(f['status']=='UNKNOWN' for f in changes))
        self.assertFalse(any(f['status']=='INCOMPATIBLE' for f in rows))

    def test_complete_pair_and_independent_target_abi_are_unchanged(self):
        a,b=self.pair()
        self.assertEqual(sum(f['status']=='INCOMPATIBLE' for f in compare_elf(a,b)),2)
        a['elf_objects'][0]['export_inventory_complete']=False;b['elf_objects'][0]['machine']='ARM'
        self.assertTrue(any(f['interface']=='machine' and f['status']=='INCOMPATIBLE' for f in compare_elf(a,b)))

    def test_summary_guard_counts_and_review_do_not_claim_confirmed_risk(self):
        from compat.weak_review import Review
        a,b=self.pair();a['elf_objects'][0].update(export_inventory_complete=False,export_inventory_status='UNKNOWN')
        # A measured unaffected peer keeps the prebuilt question applicable.
        for m in (a,b):
            m.update(collection_complete=True,filesystem_path_inventory_complete=True)
            m['elf_objects'].extend([elf('/lib/other.so',type='DYN',soname='other.so',exports=[symbol('observed')],sha256='a'*64),
                elf('/bin/consumer',imports=[symbol('observed')],needed=['other.so'])])
        rows=compare_elf(a,b,review=Review())
        result=build_results(a,b,rows,[],[],self.config);result['scope']='RUNTIME_ROOTFS'
        summary=make_summary(a,b,result,self.config)
        self.assertEqual(summary['guarded_findings'],{'DEFAULT_VERSION_LOOKUP_LOST':1,'EXPORT_REMOVED':1})
        self.assertEqual(summary['objects_with_incomplete_inventory'],{'baseline':1,'candidate':0})
        self.assertEqual(summary['verdicts']['prebuilt_binary_risk']['incompatible_exports'],0)
        self.assertEqual(summary['verdicts']['prebuilt_binary_risk']['coverage'],'PARTIAL')
        self.assertFalse(any(f.get('review') or f.get('review_state') for f in rows))
        self.assertNotEqual(summary['verdicts']['candidate_self_consistency']['status'],'FAILED')
        self.assertEqual(summary['verdicts']['candidate_self_consistency']['failed'],0)
        self.assertEqual(summary['verdicts']['candidate_self_consistency']['satisfied'],2)

    def test_not_applicable_is_not_an_incomplete_object(self):
        a,b=self.pair()
        for m in (a,b):m['elf_objects'][0].update(exports=[],export_inventory_complete=False,export_inventory_status='NOT_APPLICABLE')
        result=build_results(a,b,[],[],[],self.config);result['scope']='RUNTIME_ROOTFS'
        self.assertEqual(make_summary(a,b,result,self.config)['objects_with_incomplete_inventory'],{'baseline':0,'candidate':0})

    def test_version_definition_loss_and_pending_weak_removals_are_guarded(self):
        from compat.weak_review import Review
        a,b=self.pair()
        a['elf_objects'][0].update(version_definitions=[{'name':'V1','index':2,'flags':'none','parents':[]}],
            exports=[symbol('_ZN4demo3apiEv',binding='WEAK')])
        b['elf_objects'][0].update(export_inventory_complete=False,export_inventory_status='UNKNOWN')
        rows=compare_elf(a,b,review=Review())
        guarded=[f for f in rows if f.get('export_inventory_guarded')]
        self.assertTrue({'VERSION_DEFINITION_REMOVED','EXPORT_REMOVED'}<={f['scope_original_reason'] for f in guarded})
        self.assertTrue(all(f['status']=='UNKNOWN' and not f.get('review') for f in guarded))


class PartialReasonTests(Environment):
    def summary(self,modes=('abi','packages'),rpm_missing=False):
        self.config['analysis']['modes']=list(modes)
        a,b=self.blank(),self.blank()
        for m in (a,b):
            m.update(filesystem_path_inventory_complete=True,collection_complete=True,collector_execution={
                name:{'status':'COMPLETE'} for name in expected_collectors(self.config)})
            m['elf_objects']=[elf('/lib/fixture.so',type='DYN',exports=[symbol()])]
            if rpm_missing:m['collector_execution']['rpm']={'status':'NOT_EXECUTED','reason_code':'RPM_DATABASE_NOT_FOUND'}
        result=build_results(a,b,[],[],[],self.config);result['scope']='RUNTIME_ROOTFS'
        return a,b,result,make_summary(a,b,result,self.config)

    def test_unrequested_rpm_absence_is_informational_under_r18(self):
        a,b,result,summary=self.summary(rpm_missing=True)
        self.assertEqual(summary['execution_status'],'COMPLETE')
        reasons=summary['execution']['partial_reasons']
        self.assertNotIn('collectors',reasons)
        self.assertEqual(result['execution']['collectors']['baseline']['rpm']['status'],'NOT_APPLICABLE')
        self.assertEqual(summary['required_checks_not_executed'],[])

    def test_coverage_layout_unknown_has_its_own_counted_reason(self):
        a,b,result,summary=self.summary(modes=('abi',))
        self.assertEqual(summary['coverage_status'],'PARTIAL')
        reasons=summary['coverage']['partial_reasons']
        self.assertGreater(reasons['abi']['by_reason']['DWARF_EVIDENCE_MISSING'],0)
        self.assertEqual(summary['execution_status'],'COMPLETE')

    def test_virtual_exclusions_and_inapplicable_objects_do_not_create_gaps(self):
        from compat.core import finding
        a,b,result,_=self.summary(modes=('abi',))
        for m in (a,b):
            m['filesystem_exclusions']={'count':3,'reason_code':'VIRTUAL_FILESYSTEM_EXCLUDED'}
            m['elf_objects'][0].update(export_inventory_status='NOT_APPLICABLE',exports=[],
                export_inventory_complete=False,export_inventory_role='STATIC_EXECUTABLE')
        rows=[finding('abi','/lib/fixture.so','DWARF type/layout ABI','same','same','IDENTICAL','INFO')]
        result=build_results(a,b,rows,[],[],self.config);result['scope']='RUNTIME_ROOTFS'
        summary=make_summary(a,b,result,self.config)
        self.assertEqual(summary['coverage_status'],'COMPLETE')
        self.assertEqual(summary['coverage']['partial_reasons'],{})
        self.assertEqual(summary['execution_status'],'COMPLETE')

    def test_no_collectors_and_no_coverage_still_explain_not_executed(self):
        a,b,result,summary=self.summary(modes=())
        self.assertEqual(summary['execution_status'],'NOT_EXECUTED')
        self.assertEqual(summary['execution']['partial_reasons']['collectors']['by_reason'],{'NO_APPLICABLE_COLLECTORS':1})

    def test_failed_partial_missing_receipts_and_unrequested_sibling_have_reasons(self):
        for state,code in (('FAILED','TOOL_EXECUTION_FAILED'),('PARTIAL','DYNSYM_ROWS_INCONSISTENT'),('UNKNOWN','MISSING_RECEIPT')):
            with self.subTest(state=state):
                a,b,_,_=self.summary(modes=('abi',))
                a['collector_execution']['readelf']={'status':state,'reason_code':code}
                result=build_results(a,b,[],[],[],self.config);result['scope']='RUNTIME_ROOTFS'
                summary=make_summary(a,b,result,self.config)
                self.assertEqual(summary['execution']['partial_reasons']['collectors']['by_reason'][code],1)
        # A failed sibling is not part of this independently prepared system view.
        a,b,result,_=self.summary(modes=('abi',))
        for m in (a,b):m['image']['other_partition_status']='FAILED'
        summary=make_summary(a,b,result,self.config)
        self.assertEqual(summary['execution_status'],'COMPLETE')

    def test_unknown_linking_requirements_have_counted_coverage_reason(self):
        a,b,_,_=self.summary(modes=('linking',))
        for m in (a,b):m['elf_objects'][0]['needed']=['fixture-provider.so']
        result=build_results(a,b,[],[],[],self.config);result['scope']='RUNTIME_ROOTFS'
        summary=make_summary(a,b,result,self.config)
        self.assertTrue(summary['coverage']['partial_reasons']['linking']['by_reason'])
        self.assertEqual(summary['execution_status'],'COMPLETE')

    def test_proven_malformed_object_is_not_a_missing_elf_contract(self):
        a,b,_,_=self.summary(modes=('elf','abi','linking'))
        for m in (a,b):m['elf_objects'][0].update(elf_runtime_role='MALFORMED_ELF',classification_complete=True,
            export_inventory_status='NOT_APPLICABLE',export_inventory_reason_code='MALFORMED_ELF',exports=[])
        result=build_results(a,b,[],[],[],self.config);result['scope']='RUNTIME_ROOTFS'
        summary=make_summary(a,b,result,self.config)
        self.assertEqual(summary['coverage_status'],'COMPLETE')
        self.assertEqual(summary['coverage']['partial_reasons'],{})
        self.assertEqual(summary['statistics']['baseline']['malformed_elf_files'],1)

    def test_blocked_summary_also_has_counted_execution_and_coverage_causes(self):
        from compat.run_summary import blocked_summary
        summary=blocked_summary('STATIC_REPORT','FAILED',ValueError('INPUT_UNAVAILABLE: synthetic'))
        for kind in ('execution','coverage'):
            self.assertEqual(summary[kind]['partial_reasons']['blocker']['by_reason'],{'INPUT_UNAVAILABLE':1})

    def test_markdown_html_and_json_expose_the_same_gap_codes(self):
        from compat.report import generate
        a,b,result,_=self.summary(rpm_missing=True)
        generate(self.output,a,b,result,self.config,tools=self.tools,objective='STATIC_REPORT')
        from compat.run_summary import save
        save(self.output,result['run_summary'])
        value=json.loads((self.output/'run-summary.json').read_text())
        self.assertEqual(value['execution_status'],'COMPLETE')
        self.assertNotIn('collectors',value['execution']['partial_reasons'])
        self.assertEqual(value['execution']['informational_collectors']['baseline']['rpm']['reason_code'],'RPM_DATABASE_NOT_FOUND')
        for name in ('summary.md','index.html'):
            text=(self.output/name).read_text()
            self.assertIn('RPM_DATABASE_NOT_FOUND',text);self.assertIn('DWARF_EVIDENCE_MISSING',text)
