"""Read-only triage projection from existing risk/importer/review evidence."""
import copy,csv
from test_wp5 import ReplayFixture
from test_static_fixes import elf,symbol
from compat.core import finding
from compat.observation import Importers
from compat.report_triage import library_rows,triage_html
from compat.report import build_results,generate

class LibraryTriageTests(ReplayFixture):
    def sample(self):
        names=[symbol('first'),symbol('second')]
        a=self.manifest(elf('/lib/demo.so',exports=names),elf('/bin/one',imports=names),elf('/bin/two',imports=[names[0]]))
        b=self.manifest(elf('/lib/demo.so'),elf('/bin/one',imports=names),elf('/bin/two',imports=[names[0]]))
        rows=[]
        for name in names:
            f=finding('abi','/lib/demo.so',name['name'],name,None,'INCOMPATIBLE','HIGH',reason_code='EXPORT_REMOVED')
            f['removal_context']=Importers(a['elf_objects'],b['elf_objects']).removal(name,'/lib/demo.so','/lib/demo.so');rows.append(f)
        return a,b,rows
    def test_unique_importers_and_review_groups_do_not_double_count(self):
        a,b,rows=self.sample();rows+=[{'component':'/lib/demo.so','status':'UNKNOWN','review':{'path':'/lib/demo.so','group_review_id':'group','review_decision':'','package':'fixture'}}]*2
        original=copy.deepcopy(rows);out=library_rows(rows,a,b)
        self.assertEqual(out[0]['confirmed_risks'],2);self.assertEqual(out[0]['affected_importers'],2);self.assertEqual(out[0]['review_groups'],1)
        self.assertEqual(rows,original);self.assertEqual(out[0]['package'],'fixture')
    def test_missing_importer_inventory_and_html_are_explicit(self):
        a,b,rows=self.sample();a['elf_objects']=[];out=library_rows(rows,a,b)
        self.assertEqual(out[0]['importer_coverage'],'PARTIAL');out[0]['library']='<script>fixture</script>'
        text=triage_html(out);self.assertNotIn('<script>',text);self.assertIn('&lt;script&gt;',text);self.assertNotIn('<details open',text)
    def test_csv_and_both_report_front_pages_use_existing_rows(self):
        a,b,rows=self.sample();result=build_results(a,b,rows,[],[],self.config);result['scope']='RUNTIME_ROOTFS';original=copy.deepcopy(rows)
        generate(self.output,a,b,result,self.config)
        with (self.output/'triage.csv').open() as f:values=list(csv.DictReader(f))
        self.assertEqual(values[0]['affected_importers'],'2')
        self.assertTrue((self.output/'summary.md').read_text().startswith('# Analysis conclusions'))
        self.assertIn('id="library-triage"',(self.output/'index.html').read_text())
        self.assertEqual(rows,original)
        from compat.report_paging import index
        catalog={k:{'total':0,'pages':0} for k in ('findings','missing','normalized','packages')}
        index(self.output,result,catalog);self.assertIn('id="library-triage"',(self.output/'index.html').read_text())

    def test_rows_rank_by_distinct_importers_before_risk_count(self):
        a,b,rows=self.sample();extra=copy.deepcopy(rows[1]);extra['component']='/lib/other.so';extra['removal_context']['observed_importers']['baseline']=1
        rows.extend([extra]*3);out=library_rows(rows,a,b)
        self.assertEqual([r['library'] for r in out],['/lib/demo.so','/lib/other.so'])
        self.assertEqual([r['affected_importers'] for r in out],[2,1])
