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
        self.assertTrue((self.output/'summary.md').read_text().startswith('**Confirmed risks with observed baseline importers: 1**'))
