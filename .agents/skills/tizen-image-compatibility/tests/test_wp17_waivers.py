"""Scoped waiver annotations never alter compatibility or CI status."""
import copy
import datetime as dt
from test_framework import Environment


class WaiverTests(Environment):
    def entry(self):
        return dict(finding_id_pattern='TC-01234567*',reason='Synthetic bounded owner acceptance',approver='SYNTHETIC_OWNER',
                    image_scope={s:dict(kind='archive_or_image',sha256=c*64) for s,c in [('baseline','a'),('candidate','b')]},expires_utc='2099-01-01T00:00:00Z')

    def result(self):
        return dict(status='INCOMPATIBLE',provenance=dict(inputs=copy.deepcopy(self.entry()['image_scope'])),findings=[dict(id='TC-0123456789abcdef',status='INCOMPATIBLE',reason_code='EXPORT_REMOVED',component='/lib/sample.so')])

    def test_global_wildcards_empty_review_and_expired_waivers_are_rejected(self):
        from compat.waivers import validate
        from compat.core import InputError
        for pattern in ('*','TC-*','TC-012*','TC-????????????????'):
            with self.subTest(pattern=pattern),self.assertRaises(InputError):validate([self.entry()|dict(finding_id_pattern=pattern)])
        with self.assertRaisesRegex(InputError,'WAIVER_EXPIRED'):validate([self.entry()|dict(expires_utc='2000-01-01T00:00:00Z')])
        with self.assertRaisesRegex(InputError,'WAIVER_EXPIRY_INVALID'):validate([self.entry()|dict(expires_utc='2099-01-01T00:00:00')])
        with self.assertRaises(InputError):validate([self.entry()|dict(approver=' ')])
        malformed=self.entry();malformed['image_scope']['baseline']['kind']=[]
        with self.assertRaises(InputError):validate([malformed])

    def test_matching_waiver_adds_annotations_and_retains_every_original_core_field(self):
        from compat.waivers import apply
        result=self.result();old=copy.deepcopy(result['findings'][0]);apply(result,[self.entry()])
        self.assertEqual(result['status'],'INCOMPATIBLE');self.assertEqual({k:result['findings'][0][k] for k in old},old)
        self.assertTrue(result['findings'][0]['waived']);self.assertEqual(result['waivers']['waived_by_status'],{'INCOMPATIBLE':1})
        self.assertEqual(result['waivers']['waived'],1)

    def test_image_scope_and_optional_reason_must_match(self):
        from compat.waivers import apply
        result=self.result();bad=copy.deepcopy(self.entry());bad['image_scope']['candidate']['sha256']='c'*64
        apply(result,[bad]);self.assertNotIn('waived',result['findings'][0]);self.assertEqual(result['waivers']['scope_mismatches'],1)
        result=self.result();apply(result,[self.entry()|dict(reason_code='OTHER')]);self.assertEqual(result['waivers']['waived'],0)
        result=self.result();result.pop('provenance');apply(result,[self.entry()]);self.assertEqual(result['waivers']['waived'],0)

    def test_validation_integrates_with_configuration_and_no_waiver_is_implicit(self):
        from compat.core import validate_config,InputError
        from compat.waivers import apply
        config=copy.deepcopy(self.config);config['waivers']={'entries':[self.entry()]};validate_config(config)
        config['waivers']['entries'][0]['finding_id_pattern']='*'
        with self.assertRaises(InputError):validate_config(config)
        result=self.result();apply(result,[]);self.assertNotIn('waived',result['findings'][0]);self.assertEqual(result['waivers']['status'],'NOT_REQUESTED')

    def test_report_counts_and_csv_are_separate_and_exit_grading_is_unchanged(self):
        import json
        from compat.report import build_results,generate
        from compat.core import finding
        a=self.blank();b=self.blank();f=finding('abi','/lib/sample.so','sample',1,None,'INCOMPATIBLE','HIGH',reason_code='EXPORT_REMOVED');f['id']='TC-0123456789abcdef'
        self.config['waivers']={'entries':[self.entry()|dict(reason_code='EXPORT_REMOVED')]};result=build_results(a,b,[f],[],[],self.config)
        result['provenance']={'inputs':self.entry()['image_scope']}
        generate(self.output,a,b,result,self.config,tools=self.tools)
        self.assertEqual(result['status'],'INCOMPATIBLE');self.assertEqual(result['summary']['by_status']['INCOMPATIBLE'],1)
        self.assertIn('Waived findings: 1',(self.output/'summary.md').read_text());self.assertIn('Waived findings: 1',(self.output/'index.html').read_text())
        self.assertTrue((self.output/'waived-findings.csv').is_file());self.assertEqual(json.loads((self.output/'results.json').read_text())['waivers']['waived'],1)
