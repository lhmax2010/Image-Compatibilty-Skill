"""D1 priorities use complete populations and never alter static grading."""
import copy, json
from test_framework import Environment
from test_wp5 import ReplayFixture
from compat.core import digest
from compat.plan_exchange import create_exchange, validate_plan


class D1SelectionTests(Environment):
    def plan(self, counts, reverse=False):
        objects=[]; rows=[]
        for reason, count in counts:
            for n in range(count):
                path='/synthetic/'+reason+'/'+str(n)
                objects.append(dict(path=path, sha256=digest(path.encode()), size=16))
                rows.append(dict(id='TC-'+digest(path.encode())[:16], component=path,
                    consumer=path, status='UNKNOWN', reason_code=reason, kind='UNVERSIONED_IMPORT'))
        original=copy.deepcopy(rows)
        manifest={'image':{}, 'elf_objects':objects}
        plan=create_exchange(manifest,manifest,list(reversed(rows)) if reverse else rows,
                             created='2026-12-09T00:00:00Z')
        self.assertEqual(rows,original); validate_plan(plan)
        return plan

    def reasons(self,p):
        return [i['expected']['unknown_reason'] for i in p['items'] if i['category']=='UNKNOWN_REQUIREMENTS']

    def test_closure_and_incomplete_consumers_precede_other_and_baseline_samples(self):
        counts=[('ALSO_UNSATISFIED_IN_BASELINE',30),('PROVIDER_AMBIGUOUS',2),
                ('UNVERSIONED_SYMBOL_NOT_IN_CLOSURE',3),('CONSUMER_INVENTORY_INCOMPLETE',2)]
        p=self.plan(counts); reasons=self.reasons(p)
        self.assertEqual(len(reasons),12)
        self.assertEqual(set(reasons[:5]),{'UNVERSIONED_SYMBOL_NOT_IN_CLOSURE','CONSUMER_INVENTORY_INCOMPLETE'})
        self.assertEqual(reasons[5:7],['PROVIDER_AMBIGUOUS']*2)
        self.assertEqual(reasons[7:],['ALSO_UNSATISFIED_IN_BASELINE']*5)
        self.assertEqual(p['selection']['deferred_by_category']['UNKNOWN_REQUIREMENTS'],25)
        self.assertEqual(p['items'],self.plan(counts,reverse=True)['items'])

    def test_priority_saturation_does_not_reserve_preexisting_slots(self):
        p=self.plan([('ALSO_UNSATISFIED_IN_BASELINE',30),('UNVERSIONED_SYMBOL_NOT_IN_CLOSURE',30),
                     ('REQUIREMENT_INVENTORY_INCOMPLETE',30)])
        reasons=self.reasons(p)
        self.assertEqual(len(reasons),20)
        self.assertNotIn('ALSO_UNSATISFIED_IN_BASELINE',reasons)
        self.assertEqual(set(reasons),{'UNVERSIONED_SYMBOL_NOT_IN_CLOSURE','REQUIREMENT_INVENTORY_INCOMPLETE'})

    def test_only_preexisting_is_capped_at_five_without_refill(self):
        p=self.plan([('ALSO_UNSATISFIED_IN_BASELINE',60)])
        self.assertEqual(len(self.reasons(p)),5)
        self.assertEqual(p['selection']['unknown_requirements_sampled'],5)
        self.assertEqual(p['selection']['deferred_by_category']['UNKNOWN_REQUIREMENTS'],55)


class D1PopulationTests(ReplayFixture):
    def test_full_population_share_in_json_markdown_html_and_counter_view(self):
        from compat.report import build_results, generate
        from compat.layer_summary import summarize
        m=self.manifest();r=build_results(m,m,[],[],[],self.config);r['scope']='RUNTIME_ROOTFS'
        r['image_requirements']={'by_kind':{'UNVERSIONED_IMPORT':{'unknown':16412,'satisfied':0,'failed':0}},
            'by_reason':{'ALSO_UNSATISFIED_IN_BASELINE':16057,'UNVERSIONED_SYMBOL_NOT_IN_CLOSURE':327,
                         'CONSUMER_INVENTORY_INCOMPLETE':28}}
        generate(self.output,m,m,r,self.config)
        from compat.run_summary import save
        save(self.output,r['run_summary'])
        summary=json.loads((self.output/'run-summary.json').read_text())
        population=summary['unknown_requirement_population']
        self.assertEqual(population['unknown'],16412)
        self.assertEqual(population['baseline_preexisting'],16057)
        self.assertEqual(population['other_unknown'],355)
        self.assertAlmostEqual(population['baseline_preexisting_percent'],97.83694857421399)
        self.assertEqual(summarize(summary)['unknown_requirement_population']['baseline_preexisting'],16057)
        for file in ('summary.md','index.html'):
            text=(self.output/file).read_text()
            self.assertIn('16,057 of 16,412',text);self.assertIn('98%',text)
            self.assertIn('97.84%',text);self.assertIn('full requirement population',text)
            self.assertIn('B3 cancelled for this release',text)
        self.assertEqual(summary['image_default_refinement']['status'],'NOT_EXECUTED')
        self.assertIn('IMAGE_DEFAULT_CONTEXT_REFINEMENT_CANCELLED_FOR_RELEASE',
                      summary['image_default_refinement']['reason_counts'])

    def test_missing_invalid_and_zero_population_are_not_sample_percentages(self):
        from compat.plan_selection import unknown_population
        for value in (None,{}, {'by_kind':{},'by_reason':{}},
                      {'by_kind':{'x':{'unknown':True}},'by_reason':{}},
                      {'by_kind':{'x':{'unknown':2}},'by_reason':{'ALSO_UNSATISFIED_IN_BASELINE':3}}):
            p=unknown_population(value)
            self.assertEqual(p['status'],'UNKNOWN');self.assertIsNone(p['baseline_preexisting_percent'])
        p=unknown_population({'by_kind':{'x':{'satisfied':9}},'by_reason':{}})
        self.assertEqual(p['status'],'NOT_APPLICABLE');self.assertIsNone(p['baseline_preexisting_percent'])
