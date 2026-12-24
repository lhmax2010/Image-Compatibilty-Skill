"""Synthetic specialist requests never create specialist PASS."""
import copy
from test_framework import Environment
from compat.external_referral import rows
from compat.core import finding
from compat.report import build_results,generate
from compat.report_io import csv_reader


class ReferralTests(Environment):
    def test_x01_06_all_specialties_are_external_even_with_success_receipts(self):
        source={'findings':[finding('performance','fixture','budget',1,2,'INCOMPATIBLE','HIGH','fixture')],
            'tests':[{'id':str(i),'test_type':kind,'status':'PASS'} for i,kind in enumerate(
                ('performance','security_strength','long_stability','full_product'))]}
        before=copy.deepcopy(source);records=list(rows(source))
        self.assertEqual(source,before);self.assertEqual(len(records),5)
        self.assertEqual({r['category'] for r in records},{'PERFORMANCE','SECURITY','ENDURANCE','PRODUCT_SYSTEM'})
        self.assertTrue(all(r['status']=='EXTERNAL_REFERRAL' and r['specialist_result']=='NOT_VERIFIED' for r in records))

    def test_abi_runtime_probe_is_not_a_specialist_pass_or_blanket_referral(self):
        self.assertEqual(list(rows({'tests':[{'test_type':'c_abi','status':'PASS'}]})),[])

    def test_summary_mappings_do_not_crash_or_certify_specialties(self):
        source={'tests':{'compiled':3,'performance':{'status':'PASS'}}}
        before=copy.deepcopy(source);items=list(rows(source));self.assertEqual(source,before)
        self.assertEqual(len(items),1);self.assertEqual(items[0]['category'],'PERFORMANCE')
        self.assertEqual(items[0]['status'],'EXTERNAL_REFERRAL')

    def test_report_links_referral_without_regrading_findings(self):
        a=self.blank();b=self.blank();f=finding('security','fixture','mode','a','b','UNKNOWN','LOW','fixture')
        result=build_results(a,b,[f],[],[],self.config);before=copy.deepcopy(result['findings'])
        generate(self.output,a,b,result,self.config,tools=self.tools)
        self.assertEqual(result['findings'],before)
        with (self.output/'external-referrals.csv').open() as stream:records=list(csv_reader(stream))
        self.assertEqual(records[0]['status'],'EXTERNAL_REFERRAL')
        self.assertIn('external-referrals.csv',(self.output/'summary.md').read_text())
        self.assertIn('external-referral',str(result['observation_reports']).replace('_','-'))
