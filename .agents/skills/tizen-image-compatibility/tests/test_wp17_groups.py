"""Synthetic grouping is additive; it never regrades an observation."""
import copy
import json
from test_framework import Environment
from test_static_fixes import elf, symbol


class RootCauseTests(Environment):
    def rows(self):
        return [dict(id='old'+str(i),component='/lib/sample.so',status='INCOMPATIBLE',
                     reason_code='EXPORT_REMOVED',baseline=symbol('api'+str(i)+'@@V1')) for i in range(3)] + [
            dict(id='default'+str(i),component='/lib/sample.so',status='INCOMPATIBLE',
                 reason_code='DEFAULT_VERSION_LOOKUP_LOST',baseline='api'+str(i)+'@@V1') for i in range(3)]

    def test_version_loss_needs_majority_defaults_and_complete_inventory(self):
        from compat.root_cause import group
        old=elf('/lib/sample.so',exports=[symbol('api'+str(i)+'@@V1') for i in range(4)])
        new=elf('/lib/sample.so',exports=[symbol('api3@@V1')])
        rows=self.rows();before=copy.deepcopy(rows)
        result=group(rows,{'elf_objects':[old]},{'elf_objects':[new]})
        self.assertEqual(result['groups'][0]['kind'],'LIBRARY_VERSION_SCRIPT_LOSS')
        self.assertEqual(result['groups'][0]['finding_count'],6)
        self.assertEqual(rows,before)
        minority=copy.deepcopy(old)
        minority['exports'] += [symbol('retained'+str(i)+'@@V1') for i in range(6)]
        remaining=copy.deepcopy(new)
        remaining['exports'] += [symbol('retained'+str(i)+'@@V1') for i in range(6)]
        self.assertEqual(group(rows,{'elf_objects':[minority]},{'elf_objects':[remaining]})['groups'][0]['kind'],'UNGROUPED')
        new['export_inventory_complete']=False
        self.assertTrue(all(g['kind']=='UNGROUPED' for g in group(rows,{'elf_objects':[old]},{'elf_objects':[new]})['groups']))
        new['export_inventory_complete']=True
        rows=[r for r in rows if r['reason_code']=='EXPORT_REMOVED']
        self.assertEqual(group(rows,{'elf_objects':[old]},{'elf_objects':[new]})['groups'][0]['kind'],'UNGROUPED')

    def test_vague_runtime_and_negative_controls_are_distinct(self):
        from compat.root_cause import group
        rows=[dict(id='v',component='/lib/sample.so',status='UNKNOWN',reason_code='OWNER_REVIEW',
                   review=dict(demangled='typeinfo for std::sample<int>',cxx_class='typeinfo',symbol='_Zsynthetic')),
              dict(id='r',component='/lib/sample.so',status='INCOMPATIBLE',reason_code='EXPORT_REMOVED',baseline=symbol('__asan_sample')),
              dict(id='n',component='/lib/sample.so',status='INCOMPATIBLE',reason_code='EXPORT_REMOVED',baseline=symbol('ordinary')),
              dict(id='ignored',component='/lib/sample.so',status='COMPATIBLE',reason_code='ADDED')]
        rows.append(dict(id='global_vtable',component='/lib/sample.so',status='INCOMPATIBLE',reason_code='EXPORT_REMOVED',baseline=symbol('_ZTVSt6sample')))
        result=group(rows,{}, {})
        self.assertEqual({g['kind'] for g in result['groups']},{'CXX_VAGUE_LINKAGE_EXPORT','TOOLCHAIN_RUNTIME_SYMBOL','UNGROUPED'})
        self.assertEqual(result['eligible_findings'],4)
        rows.pop()
        rows[0]['review']['demangled']='typeinfo for demo::sample'
        self.assertNotIn('CXX_VAGUE_LINKAGE_EXPORT',{g['kind'] for g in group(rows,{}, {})['groups']})
        rows[0]['review']['demangled']='typeinfo for std::sample<int>'
        obj=elf('/lib/sample.so',runtime_symbol_provider=True)
        self.assertNotIn('CXX_VAGUE_LINKAGE_EXPORT',{g['kind'] for g in group(rows,{'elf_objects':[obj]}, {})['groups']})

    def test_group_ids_are_stable_unique_and_original_payloads_untouched(self):
        from compat.root_cause import group
        rows=self.rows();snapshot=json.dumps(rows,sort_keys=True)
        a=group(rows,{},{});b=group(list(reversed(rows)),{},{})
        self.assertEqual(a,b);self.assertEqual(len({g['id'] for g in a['groups']}),len(a['groups']))
        self.assertEqual(json.dumps(rows,sort_keys=True),snapshot)
        self.assertTrue(all(g['evidence_level']=='GROUPING_ONLY' for g in a['groups']))

    def test_report_surfaces_csv_and_summary_without_regrading(self):
        from compat.report import build_results,generate
        from compat.root_cause import group
        a=self.blank();b=self.blank();rows=self.rows()
        for row in rows:row.update(dimension='abi',interface='sample',severity='HIGH',confidence='high',candidate=None,evidence=[],detection_method='fixture',potential_impact='fixture',recommended_action='review')
        result=build_results(a,b,rows,[],[],self.config)
        core=[(f['id'],f['status'],f['reason_code']) for f in rows]
        generate(self.output,a,b,result,self.config,tools=self.tools)
        self.assertTrue((self.output/'root-cause-groups.csv').is_file())
        self.assertIn('Top root-cause groups',(self.output/'summary.md').read_text())
        self.assertIn('root_cause_groups',json.loads((self.output/'results.json').read_text()))
        self.assertEqual(core,[(f['id'],f['status'],f['reason_code']) for f in rows])
