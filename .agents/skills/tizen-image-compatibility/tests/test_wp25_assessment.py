"""Static result grouping is presentation, never a new verdict policy."""
import copy,json
from pathlib import Path
from test_framework import Environment
from compat.core import finding
from compat.replacement_assessment import make,markdown,html,DISCLAIMER
from compat.report_front import compact_summary

class AssessmentTests(Environment):
    def sample(self):
        failure=finding('abi','synthetic','export',None,None,'INCOMPATIBLE',reason_code='EXPORT_REMOVED')
        failure['removal_context']={'observed_importers':{'baseline':1}}
        unknown=finding('abi','synthetic','types',None,None,reason_code='DWARF_ABI_UNAVAILABLE')
        reference=finding('elf','synthetic','probe',None,None,reason_code='SYNTHETIC_PROBE')|{'analysis_origin':'replacement_probes_v1'}
        low=finding('abi','synthetic','weak',None,None,severity='LOW',reason_code='OWNER_REVIEW')
        result={'findings':[failure,unknown,reference,low],'observations_by_reason':{'REFERENCE_ONLY':2},
            'coverage':{'abi':{'units':[{'verification':'COMPLETE','status':'COMPATIBLE'},
                {'verification':'COMPLETE','status':'IDENTICAL'},{'verification':'PARTIAL','status':'COMPATIBLE'},
                {'verification':'COMPLETE','status':'INCOMPATIBLE'}]}}}
        summary={'coverage':{'partial_reasons':{'elf':{'by_reason':{'SYNTHETIC_PROBE':1}},'abi':{'by_reason':{'DWARF_ABI_UNAVAILABLE':1,'OWNER_REVIEW':1}}}},
                 'execution':{'partial_reasons':{'collector':{'by_reason':{'COLLECTION_INCOMPLETE':1}}}}}
        return result,summary

    def test_three_groups_reconcile_without_mutating_findings_or_checks(self):
        result,summary=self.sample();before=copy.deepcopy((result,summary));value=make(result,summary)
        self.assertEqual((result,summary),before)
        self.assertEqual(value['proven_failures']['count'],1);self.assertEqual(value['proven_failures']['confirmed_risks'],1)
        self.assertEqual(value['cannot_determine']['unknown_findings'],1)
        self.assertEqual(value['cannot_determine']['required_check_gaps'],2)
        self.assertEqual(value['reference_observations']['count'],4)
        self.assertEqual(value['checked_without_issues']['COMPATIBLE'],1);self.assertEqual(value['checked_without_issues']['IDENTICAL'],1)

    def test_high_unknown_requires_evidence_but_reference_probe_does_not(self):
        result,summary=self.sample();result['findings'][2]['severity']='HIGH'
        value=make(result,summary);self.assertNotIn('SYNTHETIC_PROBE',value['cannot_determine']['by_reason'])
        self.assertIn('debuginfo',value['cannot_determine']['by_reason']['DWARF_ABI_UNAVAILABLE']['needed'])

    def test_unknown_and_gap_counts_are_explicitly_overlapping(self):
        result,summary=self.sample();value=make(result,summary)
        self.assertEqual(value['cannot_determine']['by_reason']['DWARF_ABI_UNAVAILABLE']['unknown_findings'],1)
        self.assertEqual(value['cannot_determine']['by_reason']['DWARF_ABI_UNAVAILABLE']['required_check_gaps'],1)
        self.assertIn('do not add',value['cannot_determine']['count_note'])

    def test_markdown_and_html_have_three_groups_collapsed_references_and_boundaries(self):
        result,summary=self.sample();value=make(result,summary)
        md='\n'.join(markdown(value));page=html(value)
        for text in ('Proven failures','Cannot determine','Checked without issues','Reference observations',*DISCLAIMER):
            self.assertIn(text,md);self.assertIn(text,page)
        self.assertIn('<details>',page);self.assertNotIn('<details open',page)
        value['cannot_determine']['by_reason']['<script>']=value['cannot_determine']['by_reason'].pop('DWARF_ABI_UNAVAILABLE')
        self.assertNotIn('<script>',html(value));self.assertIn('&lt;script&gt;',html(value))

    def test_examples_are_at_most_five_and_compact_view_stays_small(self):
        result,summary=self.sample();result['findings']*=30
        value=make(result,summary);self.assertEqual(len(value['proven_failures']['examples']),1)
        self.assertEqual(value['proven_failures']['examples'][0]['provider_files'],1)
        summary.update(replacement_assessment=value,high_risk_findings=[{'id':'fixture','component':'x'*1000,'interface':'y'*1000}]*20)
        data=compact_summary(summary,Path('synthetic-output'));self.assertLessEqual(len(data.encode()),3584)
        self.assertEqual(len(json.loads(data)['high_risk_findings']),5)
        self.assertEqual(json.loads(data)['replacement_assessment']['proven_failures']['count'],30)

    def test_incomplete_and_not_applicable_checks_never_become_checked_without_issues(self):
        result,summary=self.sample();result['coverage']={'abi':{'units':[{'verification':'PARTIAL','status':'UNKNOWN'},{'verification':'NOT_APPLICABLE','status':'NOT_APPLICABLE'}]}}
        value=make(result,summary)['checked_without_issues'];self.assertEqual(value['COMPATIBLE']+value['IDENTICAL'],0)
