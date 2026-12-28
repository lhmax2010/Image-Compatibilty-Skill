"""Synthetic report-only improvements preserve detector records."""
import csv,json,copy
from test_wp5 import ReplayFixture
from test_static_fixes import elf,symbol
from compat.core import finding
from compat.report import build_results,generate
from compat.run_summary import make_summary
from compat.observation import Importers

class TriageTests(ReplayFixture):
    def sample(self):
        provider=elf('/lib/synthetic.so',exports=[symbol('sample')]);consumer=elf('/bin/consumer',imports=[symbol('sample')])
        a=self.manifest(provider,consumer);b=self.manifest(elf('/lib/synthetic.so'),consumer)
        first=finding('abi','/lib/synthetic.so','sample',symbol('sample'),None,'INCOMPATIBLE','HIGH',reason_code='EXPORT_REMOVED')
        first['removal_context']=Importers(a['elf_objects'],b['elf_objects']).removal(symbol('sample'),provider['path'],provider['path'])
        other=finding('abi','/lib/synthetic.so','unused',symbol('unused'),None,'INCOMPATIBLE','HIGH',reason_code='EXPORT_REMOVED')
        unknown=finding('abi','/lib/synthetic.so','partial',None,None,'UNKNOWN','HIGH',reason_code='EXPORT_INVENTORY_INCOMPLETE')
        unknown['removal_context']=dict(first['removal_context'],observed_importers={'baseline':2,'candidate':0})
        return a,b,[first,other,unknown]
    def render(self):
        a,b,rows=self.sample();snapshot=copy.deepcopy(rows)
        result=build_results(a,b,rows,[],[],self.config);result['scope']='RUNTIME_ROOTFS'
        generate(self.output,a,b,result,self.config)
        self.assertEqual([(x['id'],x['status'],x['reason_code']) for x in rows],[(x['id'],x['status'],x['reason_code']) for x in snapshot])
        return a,b,result
    def test_confirmed_csv_first_summary_count_and_importer_example(self):
        a,b,result=self.render()
        with (self.output/'confirmed-risk.csv').open() as f:rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['baseline_importer_count'],'1');self.assertIn('/bin/consumer',rows[0]['example_importers'])
        summary=result['run_summary'];self.assertEqual(next(iter(summary)),'confirmed_risk_count');self.assertEqual(summary['confirmed_risk_count'],1)
        text=(self.output/'summary.md').read_text()
        self.assertTrue(text.startswith('# Analysis conclusions'))
        self.assertIn('**Confirmed risks with observed baseline importers: 1**',text)

    def test_pre_split_csvs_reconcile_with_original_cells(self):
        self.render()
        def rows(name):
            with (self.output/name).open() as f:return list(csv.DictReader(f))
        all_rows=rows('findings.csv')
        for status in ('INCOMPATIBLE','UNKNOWN'):
            self.assertEqual(rows('findings-'+status.lower()+'.csv'),[r for r in all_rows if r['status']==status])
    def test_high_risk_limit_default_override_and_bounds(self):
        from compat.core import validate_config,InputError,load_config
        a,b,rows=self.sample()
        for index in range(8):rows.append(finding('abi','/lib/synthetic.so','extra_'+str(index),None,None,'UNKNOWN','HIGH',reason_code='SYNTHETIC_COVERAGE_GAP'))
        for count in (5,1,200):
            self.config['report']['high_risk_findings']=count
            result=build_results(a,b,copy.deepcopy(rows),[],[],self.config);result['scope']='RUNTIME_ROOTFS'
            summary=make_summary(a,b,result,self.config)
            self.assertEqual(len(summary['high_risk_findings']),min(count,len(rows)))
        for value in (0,201,True):
            self.config['report']['high_risk_findings']=value
            with self.assertRaises(InputError):validate_config(self.config)

    def test_needed_add_remove_fields_preserve_existing_identity(self):
        from compat.compare import compare_elf
        from compat.core import finding
        a=self.manifest(elf(needed=['old','shared']));b=self.manifest(elf(needed=['new','shared']))
        changes=compare_elf(a,b)
        row=next(f for f in changes if f['interface']=='DT_NEEDED')
        self.assertEqual(row['needed_added'],['new']);self.assertEqual(row['needed_removed'],['old'])
        self.assertEqual(row['status'],'UNKNOWN');self.assertEqual(row['reason_code'],'DT_NEEDED_CHANGED')
        original=finding('linking','/bin/app','DT_NEEDED',['old','shared'],['new','shared'],'UNKNOWN','MEDIUM',evidence=[],impact='Runtime implementation/dependency changed; dependency availability is checked separately.')
        self.assertEqual(row['id'],original['id'])

    def test_absent_database_has_same_build_repository_guidance(self):
        a,b,rows=self.sample()
        for m in (a,b):m['collector_execution']={'rpm':{'status':'NOT_APPLICABLE','applicable':False,'reason_code':'RPM_DATABASE_NOT_FOUND'}}
        result=build_results(a,b,rows,[],[],self.config);result['scope']='RUNTIME_ROOTFS'
        generate(self.output,a,b,result,self.config)
        self.assertEqual(set(result['run_summary']['package_inventory_hints']),{'baseline','candidate'})
        self.assertIn('same build',(self.output/'summary.md').read_text());self.assertIn('same build',(self.output/'index.html').read_text())
        self.assertEqual(result['run_summary']['checks']['installed_package_inventory']['status'],'NOT_REQUESTED')

    def test_sanitizer_observations_group_symbols_without_regrading(self):
        from compat.sanitizer_report import summarize
        a,b,rows=self.sample()
        a['elf_objects'][0]['exports']+=[symbol('__asan_probe')]
        b['elf_objects'][0]['needed']=['libubsan.so.1']
        b['elf_objects'][0]['imports']=[symbol('__ubsan_probe')]
        snapshot=[(f['id'],f['status'],f['reason_code']) for f in rows]
        result=build_results(a,b,rows,[],[],self.config);result['scope']='RUNTIME_ROOTFS'
        generate(self.output,a,b,result,self.config)
        data=result['run_summary']['sanitizer'];self.assertEqual(data['sides']['baseline']['by_kind']['ASAN']['symbols'],1)
        self.assertEqual(data['sides']['candidate']['by_kind']['UBSAN']['needed_objects'],1)
        self.assertEqual(data['size_comparability'],'NOT_DIRECTLY_COMPARABLE')
        self.assertIn('SANITIZER BUILD EVIDENCE',(self.output/'summary.md').read_text())
        with (self.output/'sanitizer-symbols.csv').open() as f:self.assertEqual(len(list(csv.DictReader(f))),2)
        self.assertEqual(snapshot,[(f['id'],f['status'],f['reason_code']) for f in rows])

    def test_unexecuted_confirmed_risk_count_is_unmeasured(self):
        from compat.run_summary import blocked_summary
        row=blocked_summary('STATIC_REPORT','RUNNING','synthetic')
        self.assertEqual(next(iter(row)),'confirmed_risk_count');self.assertIsNone(row['confirmed_risk_count'])
        self.assertEqual(row['compatibility_status'],'UNKNOWN')
