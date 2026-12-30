"""Symbol previews use complete importer sets, never sums of row counts."""
import copy,json
from pathlib import Path
from test_framework import Environment
from test_static_fixes import elf,symbol
from compat.core import finding
from compat.report_triage import confirmed_symbol_groups,confirmed_rows
from compat.replacement_assessment import make,markdown,html,risk_examples
from compat.report_front import compact_summary
from compat.coverage import obligation,check,gap_reasons


def removal(path,name='sample',consumers=2):
    value=finding('abi',path,name,symbol(name),None,'INCOMPATIBLE',reason_code='EXPORT_REMOVED')
    value['removal_context']={'observed_importers':{'baseline':consumers}}
    return value


class SymbolGroupingTests(Environment):
    def fixture(self):
        # Both providers also import the symbol: removing each provider's own
        # path leaves equally sized but different consumer sets.
        objects=[elf(path,exports=[symbol('sample')],imports=[symbol('sample')])
                 for path in ('/lib/synthetic-a','/lib/synthetic-b')]
        objects += [elf('/bin/synthetic-consumer',imports=[symbol('sample')])]
        a={'elf_objects':objects};b={'elf_objects':[]}
        rows=[removal(path) for path in ('/lib/synthetic-a','/lib/synthetic-b')]
        return a,b,rows

    def test_equal_size_different_provider_sets_are_unioned_not_summed_or_maxed(self):
        a,b,rows=self.fixture();before=copy.deepcopy((a,b,rows))
        groups=confirmed_symbol_groups(rows,a,b)
        self.assertEqual(groups['symbols'],1);self.assertEqual(groups['provider_files'],2)
        row=groups['examples'][0]
        self.assertEqual(row['provider_files'],2);self.assertEqual(row['baseline_importer_count'],3)
        self.assertEqual((a,b,rows),before)

    def test_union_uses_full_importer_inventory_not_five_csv_examples(self):
        a,b,rows=self.fixture()
        a['elf_objects'] += [elf('/bin/synthetic-'+str(i),imports=[symbol('sample')]) for i in range(6)]
        for row in rows:row['removal_context']['observed_importers']['baseline']=8
        csv_before=list(confirmed_rows(rows,a,b));self.assertEqual(len(csv_before[0]['example_importers']),5)
        group=confirmed_symbol_groups(rows,a,b)['examples'][0]
        self.assertEqual(group['baseline_importer_count'],9)
        self.assertEqual(list(confirmed_rows(rows,a,b)),csv_before)

    def test_rank_by_consumers_then_provider_files_and_cap_at_five(self):
        values=[{'symbol':'sample_'+str(i),'provider_files':i+1,'baseline_importer_count':3 if i<5 else 4}
                for i in range(8)]
        value={'proven_failures':{'symbol_groups':{'examples':values}}}
        ranked=risk_examples(value)
        self.assertEqual([r['symbol'] for r in ranked],['sample_7','sample_6','sample_5','sample_4','sample_3'])
        value['proven_failures']['symbol_groups']['examples'].reverse()
        self.assertEqual(risk_examples(value),ranked)

    def test_distinct_symbol_versions_are_not_merged(self):
        a={'elf_objects':[elf('/bin/synthetic',imports=[symbol('sample@V1'),symbol('sample@V2')])]}
        rows=[removal('/lib/synthetic','sample@V1',1),removal('/lib/synthetic','sample@V2',1)]
        value=confirmed_symbol_groups(rows,a,{'elf_objects':[]})
        self.assertEqual(value['symbols'],2)

    def test_rendered_views_show_one_symbol_and_provider_count_with_escaping(self):
        a,b,rows=self.fixture();groups=confirmed_symbol_groups(rows,a,b)
        groups['examples'][0]['symbol']='<symbol>'
        result={'findings':rows,'coverage':{},'triage':{'confirmed_symbol_groups':groups}}
        value=make(result,{})
        for text in ('\n'.join(markdown(value)),html(value),compact_summary({'replacement_assessment':value},Path('out'))):
            self.assertIn('removed from 2 file exports; 3 in-image consumers',text)
        self.assertNotIn('<symbol>',html(value));self.assertIn('&lt;symbol&gt;',html(value))
        self.assertEqual(value['proven_failures']['symbol_groups']['symbols'],1)

    def test_without_importer_identities_does_not_invent_a_multi_provider_union(self):
        _,_,rows=self.fixture();value=make({'findings':rows,'coverage':{}},{})
        self.assertIsNone(risk_examples(value)[0]['baseline_importer_count'])
        self.assertIn('consumer union not recorded','\n'.join(markdown(value)))


class GapCountTests(Environment):
    def fixture(self):
        code='DWARF_EVIDENCE_MISSING';path='/lib/synthetic'
        units=[obligation(path+suffix,[check('layout',reason=code)]) for suffix in (':exports',':type-layout')]
        coverage={'abi':{'excluded':False,'units':units}}
        coverage['abi']['partial_reasons']=gap_reasons('abi',coverage['abi'])
        result={'scope':'RUNTIME_ROOTFS','findings':[],'coverage':coverage}
        summary={'coverage':{'partial_reasons':{'abi':{'by_reason':{code:2}}}}}
        manifests=({'elf_objects':[{'path':path}]},{'elf_objects':[{'path':path}]})
        return code,result,summary,manifests

    def test_checks_deduplicate_by_obligation_and_objects_by_inventory_path(self):
        code,result,summary,manifests=self.fixture();before=copy.deepcopy((result,summary,manifests))
        value=make(result,summary,manifests)
        row=value['cannot_determine']['by_reason'][code]
        self.assertEqual(row['affected_check_groups'],1);self.assertEqual(row['affected_required_checks'],2)
        self.assertEqual(row['deduplicated_object_paths'],1)
        self.assertEqual((result,summary,manifests),before)
        rendered='\n'.join(markdown(value))
        self.assertIn('2 affected required-check instances',rendered)
        self.assertIn('1 distinct inventory object paths',rendered)
        self.assertIn('2 affected required-check instances',html(value))

    def test_unattributed_aggregate_omits_object_number_and_names_the_check_unit(self):
        code,result,summary,manifests=self.fixture()
        summary['execution']={'partial_reasons':{'collector':{'by_reason':{code:7}}}}
        value=make(result,summary,manifests);row=value['cannot_determine']['by_reason'][code]
        self.assertEqual(row['affected_check_groups'],2)
        self.assertIsNone(row['affected_required_checks']);self.assertIsNone(row['deduplicated_object_paths'])
        rendered='\n'.join(markdown(value));self.assertIn('2 affected named check groups',rendered)
        self.assertNotIn('distinct inventory object paths',rendered)

    def test_unknown_object_or_incomplete_accounting_never_becomes_a_zero_count(self):
        code,result,summary,manifests=self.fixture()
        for inventory in ((),({'elf_objects':[{'path':'/other/synthetic'}]},)):
            value=make(result,summary,inventory)
            self.assertIsNone(value['cannot_determine']['by_reason'][code]['deduplicated_object_paths'])
        summary['coverage']['partial_reasons']['abi']['by_reason'][code]=3
        value=make(result,summary,manifests)
        self.assertIsNone(value['cannot_determine']['by_reason'][code]['deduplicated_object_paths'])
        self.assertIsNone(value['cannot_determine']['by_reason'][code]['affected_required_checks'])

    def test_compact_preserves_count_units_and_stays_bounded(self):
        code,result,summary,manifests=self.fixture()
        summary['replacement_assessment']=make(result,summary,manifests)
        data=compact_summary(summary,Path('out'));self.assertLessEqual(len(data.encode()),3584)
        row=json.loads(data)['replacement_assessment']['cannot_determine']['unfinished_static_checks'][0]
        self.assertIn('2 affected required-check instances',row);self.assertIn('1 distinct inventory object paths',row)
