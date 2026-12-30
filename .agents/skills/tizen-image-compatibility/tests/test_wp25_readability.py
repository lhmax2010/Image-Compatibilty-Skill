"""Named static risk previews and evidence requests never regrade findings."""
import copy,csv,json,re
from pathlib import Path
import test_wp25_assessment as assessment_tests
import test_wp18_reports as report_tests
from test_framework import Environment
from test_wp5 import ReplayFixture
from compat.assessment_reasons import needed,RUNTIME_ONLY_CODES
from compat.replacement_assessment import make,markdown,html,reason_rows
from compat.report_front import compact_summary


class ReadabilityTests(Environment):
    sample=assessment_tests.AssessmentTests.sample
    def test_named_confirmed_examples_sorted_by_consumers_unconsumed_counts_only(self):
        result,summary=self.sample();unused=copy.deepcopy(result['findings'][0])
        unused['id']='unused';unused['interface']='unused';unused.pop('removal_context')
        result['findings'].append(unused)
        result['triage']={'confirmed_symbol_groups':{'symbols':2,'provider_files':3,'examples':[
            {'symbol':'sample_a','provider_files':1,'baseline_importer_count':2},
            {'symbol':'sample_b','provider_files':2,'baseline_importer_count':9}]}}
        before=copy.deepcopy((result,summary));value=make(result,summary)
        self.assertEqual(before,(result,summary))
        self.assertEqual([r['baseline_importer_count'] for r in value['proven_failures']['examples']],[9,2])
        self.assertEqual(value['proven_failures']['without_observed_consumers_by_reason'],{'EXPORT_REMOVED':1})
        rendered='\n'.join(markdown(value))
        self.assertLess(rendered.index('sample_b'),rendered.index('sample_a'))
        self.assertIn('sample_b — removed from 2 file exports; 9 in-image consumers',rendered)
        self.assertNotIn('unused',rendered)

    def test_gap_and_unknown_populations_each_sort_by_count(self):
        result,summary=self.sample();prototype=result['findings'][1]
        result['findings']=[prototype|{'id':str(i),'reason_code':code} for code,n in [('AAA',1),('ZZZ',8),('MMM',3)] for i in range(n)]
        summary={'execution':{'partial_reasons':{'synthetic':{'by_reason':{'AAA':90,'MMM':2,'ZZZ':1}}}}}
        value=make(result,summary)
        self.assertEqual([k for k,_ in reason_rows(value,'required_check_gaps')],['AAA','MMM','ZZZ'])
        self.assertEqual([k for k,_ in reason_rows(value,'unknown_findings')],['ZZZ','MMM','AAA'])
        rendered='\n'.join(markdown(value))
        self.assertNotIn('gap occurrences',rendered);self.assertNotIn('overlapping populations',rendered)
        self.assertIn('Evidence-requiring UNKNOWN Findings: 12',rendered)

    def test_runtime_only_reasons_excluded_but_static_runtime_evidence_retained(self):
        result,summary=self.sample()
        result['findings'] += [result['findings'][1]|{'reason_code':code} for code in RUNTIME_ONLY_CODES]
        summary['execution']['partial_reasons']['runtime']={'by_reason':{
            'BEHAVIOR_NOT_VERIFIED':20746,'RUNTIME_EVIDENCE_MISSING':24,'COMPILER_RUNTIME_EVIDENCE_MISSING':12}}
        before=copy.deepcopy((result,summary));value=make(result,summary)
        self.assertEqual(before,(result,summary))
        self.assertEqual(value['runtime_only']['excluded_reason_codes'],['BEHAVIOR_NOT_VERIFIED','RUNTIME_EVIDENCE_MISSING'])
        self.assertEqual(sum(r['required_check_gaps'] for r in value['runtime_only']['by_reason'].values()),20770)
        self.assertEqual(value['cannot_determine']['unknown_findings'],1)
        self.assertIn('COMPILER_RUNTIME_EVIDENCE_MISSING',value['cannot_determine']['by_reason'])
        for rendered in ('\n'.join(markdown(value)),html(value),compact_summary({'replacement_assessment':value},Path('out'))):
            for code in RUNTIME_ONLY_CODES:self.assertNotRegex(rendered,r'(?<![A-Z_])'+re.escape(code)+r'(?![A-Z_])')

    def test_concrete_requests_and_unknown_named_check_fallback(self):
        self.assertIn('debuginfo',needed('DWARF_EVIDENCE_MISSING'))
        self.assertIn('Kernel configuration was not recorded',needed('KERNEL_INVENTORY_UNAVAILABLE'))
        self.assertEqual(needed('SYNTHETIC_NEW_REASON',['coverage.elf','execution.synthetic']),'See check coverage.elf, execution.synthetic.')
        self.assertNotIn('Complete evidence for this reason',needed('SYNTHETIC_NEW_REASON',['coverage.elf']))

    def test_escaping_and_long_names_keep_consumer_count(self):
        result,summary=self.sample();result['triage']={'confirmed_symbol_groups':{'symbols':1,'provider_files':1,'examples':[
            {'symbol':'<script>'+('x'*1000),'provider_files':1,'baseline_importer_count':123}]}}
        value=make(result,summary);md='\n'.join(markdown(value));page=html(value)
        self.assertIn('123 in-image consumers',md);self.assertIn('123 in-image consumers',page)
        self.assertNotIn('<script>',page);self.assertIn('&lt;script&gt;',page)
        self.assertNotIn('&quot;',md);self.assertNotIn('&#x27;',md)

    def test_compact_populated_view_bounded_with_names_and_separate_unknowns(self):
        result,summary=self.sample();value=make(result,summary)
        summary['replacement_assessment']=value
        raw=compact_summary(summary,Path('out'));data=json.loads(raw)['replacement_assessment']
        self.assertLessEqual(len(raw.encode()),3584)
        self.assertIn('export — removed from 1 file exports; 1 in-image consumers',data['proven_failures']['examples'])
        self.assertIn('unknown_by_reason',data['cannot_determine'])
        self.assertNotIn('required_check_gaps',data['cannot_determine'])

    def test_compact_wide_values_keep_count_suffix_and_budget(self):
        result,summary=self.sample();value=make(result,summary)
        value['proven_failures']['symbol_groups']['examples']=[{'symbol':'字'*1000,'provider_files':1,'baseline_importer_count':i} for i in range(5)]
        value['cannot_determine']['by_reason']={('SYNTHETIC_REASON_'+str(i)):dict(unknown_findings=i+1,required_check_gaps=i+2,checks=['coverage.synthetic']) for i in range(40)}
        summary.update(replacement_assessment=value,high_risk_findings=[{'id':'TC-synthetic','reason_code':'SYNTHETIC_REASON'}]*5,
                       errors=[{'reason_code':'SYNTHETIC','reason':'字'*1000}]*3)
        raw=compact_summary(summary,Path('字'*300));self.assertLessEqual(len(raw.encode()),3584)
        risks=json.loads(raw)['replacement_assessment']['proven_failures']['examples']
        self.assertEqual(len(risks),5);self.assertTrue(risks[0].endswith('4 in-image consumers'))

    def test_compact_keeps_empty_export_statistics_without_claiming_coverage(self):
        result,summary=self.sample();summary['replacement_assessment']=make(result,summary)
        summary['statistics']={side:{'exports':0,'export_coverage_percent':None,'export_objects_applicable':0,
            'export_inventories_complete':0} for side in ('baseline','candidate')}
        short=json.loads(compact_summary(summary,Path('out')))
        self.assertEqual(short['statistics'],summary['statistics'])


class TriageProjectionTests(ReplayFixture):
    sample=report_tests.TriageTests.sample
    render=report_tests.TriageTests.render
    def test_report_preview_uses_existing_confirmed_csv_rows_without_reordering_csv(self):
        _,_,result=self.render()
        with (self.output/'confirmed-risk.csv').open() as stream:rows=list(csv.DictReader(stream))
        expected=[{**{k:row[k] for k in ('finding_id','reason_code','library','symbol')},
            'baseline_importer_count':int(row['baseline_importer_count'])} for row in rows]
        self.assertEqual(result['triage']['confirmed_examples'],expected)
        grouped=result['run_summary']['replacement_assessment']['proven_failures']['symbol_groups']
        self.assertEqual(grouped['symbols'],1);self.assertEqual(grouped['provider_files'],1)
        self.assertEqual(grouped['examples'][0]['symbol'],expected[0]['symbol'])
        self.assertEqual(grouped['examples'][0]['baseline_importer_count'],expected[0]['baseline_importer_count'])
