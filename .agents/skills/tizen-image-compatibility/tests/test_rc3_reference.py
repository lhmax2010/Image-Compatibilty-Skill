"""Name-free per-object reference transitions from synthetic CSV/manifests."""
import csv
import gzip
import json
from unittest.mock import patch

from test_framework import Environment


class ReferenceAttributionTests(Environment):
    def report(self,name,rows,objects=()):
        root=self.base/name;root.mkdir()
        (root/'run-summary.json').write_text(json.dumps({'schema':'tizen-compat-summary/1'}))
        with (root/'findings.csv').open('w',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(['id','status','reason_code','component','interface','scope_original_reason'])
            writer.writerows(rows)
        for side in ('baseline','candidate'):
            with gzip.open(root/(side+'-manifest.json.gz'),'wt') as stream:
                json.dump({'elf_objects':objects,'filesystem':[{'path':'/synthetic'}]},stream)
        return root

    def test_absent_unknown_and_new_incompatible_are_attributed_without_names(self):
        from compat.validation_reference import attribute
        old=self.report('reference',[
            ['old-absent','INCOMPATIBLE','EXPORT_REMOVED','/lib/private-fixture.so','synthetic'*20000,''],
            ['old-unknown','INCOMPATIBLE','DATA_SIZE_DECREASED','/lib/private-fixture.so','',''],
            ['new-risk','UNKNOWN','CONTRACT_UNVERIFIED','/lib/private-fixture.so','',''],
            ['same','INCOMPATIBLE','EXPORT_REMOVED','/lib/private-fixture.so','','']],
            [{'path':'/lib/private-fixture.so','export_inventory_status':'UNKNOWN',
              'export_inventory_reason_code':'DYNSYM_ROWS_INCONSISTENT','export_inventory_complete':False}])
        new=self.report('new',[
            ['old-unknown','UNKNOWN','EXPORT_INVENTORY_INCOMPLETE','/lib/private-fixture.so','','DATA_SIZE_DECREASED'],
            ['new-risk','INCOMPATIBLE','EXPORT_REMOVED','/lib/private-fixture.so','',''],
            ['same','INCOMPATIBLE','EXPORT_REMOVED','/lib/private-fixture.so','','']],
            [{'path':'/lib/private-fixture.so','export_inventory_status':'COMPLETE','export_inventory_complete':True}])
        result=attribute(old,new,self.base)
        self.assertEqual(result['component_attribution'],'VERIFIED')
        decrease=result['no_longer_incompatible'];increase=result['new_incompatible']
        self.assertEqual(decrease['count'],2);self.assertEqual(increase['count'],1)
        self.assertEqual(decrease['by_reason'],{'EXPORT_REMOVED':1,'DATA_SIZE_DECREASED':1})
        self.assertEqual(decrease['counterpart_status'],{'ABSENT':1,'NOT_INCOMPATIBLE':1})
        row=decrease['objects'][0];self.assertEqual(row['object_index'],increase['objects'][0]['object_index'])
        self.assertEqual(row['reference_inventory']['baseline']['reason_code'],'DYNSYM_ROWS_INCONSISTENT')
        self.assertEqual(row['current_inventory']['baseline']['status'],'COMPLETE')
        public=json.dumps(result)
        for value in ('private-fixture','old-absent','new-risk',str(self.base)):self.assertNotIn(value,public)
        self.assertEqual(len(result['source_hashes']),6)

    def test_missing_manifest_or_unknown_component_is_partial_not_a_zero_delta(self):
        from compat.validation_reference import attribute
        old=self.report('old',[['a','INCOMPATIBLE','EXPORT_REMOVED','/unmapped','','']])
        new=self.report('new',[])
        (old/'baseline-manifest.json.gz').unlink()
        result=attribute(old,new,self.base)
        self.assertEqual(result['component_attribution'],'PARTIAL')
        self.assertEqual(result['no_longer_incompatible']['count'],1)
        self.assertEqual(result['no_longer_incompatible']['unattributed_findings'],1)
        self.assertTrue(result['reason_counts'])

    def test_duplicate_ids_are_rejected_and_corrupt_manifest_is_partial(self):
        from compat.validation_reference import attribute
        objects=[{'path':'/fixture','export_inventory_status':'COMPLETE','export_inventory_complete':True}]
        old=self.report('old',[['a','INCOMPATIBLE','EXPORT_REMOVED','/fixture','','']]*2,objects)
        new=self.report('new',[],objects)
        result=attribute(old,new,self.base)
        self.assertEqual(result['component_attribution'],'PARTIAL')
        self.assertIn('DUPLICATE_FINDING_ID',result['reason_counts'])
        with (old/'findings.csv').open('w') as stream:stream.write('id,status,reason_code,component\na,INCOMPATIBLE,EXPORT_REMOVED,/fixture\n')
        (old/'baseline-manifest.json.gz').write_bytes(b'broken gzip')
        result=attribute(old,new,self.base)
        self.assertEqual(result['component_attribution'],'PARTIAL')
        self.assertEqual(result['no_longer_incompatible']['count'],1)

    def test_new_object_is_explicitly_absent_from_reference_inventory(self):
        from compat.validation_reference import attribute
        old=self.report('old',[])
        new=self.report('new',[['new','INCOMPATIBLE','EXPORT_REMOVED','/fixture','','']],
            [{'path':'/fixture','export_inventory_status':'COMPLETE','export_inventory_complete':True}])
        result=attribute(old,new,self.base)
        self.assertEqual(result['component_attribution'],'VERIFIED')
        self.assertEqual(result['new_incompatible']['objects'][0]['reference_inventory']['baseline']['status'],'NOT_PRESENT')

    def test_input_changed_after_read_is_not_verified(self):
        from compat import validation_reference as ref
        old=self.report('old',[]);new=self.report('new',[])
        original=ref.inventories
        def inventory(*args):
            result=original(*args)
            if args[1]=='current':
                with (old/'findings.csv').open('a') as stream:stream.write('changed,UNKNOWN,CONTRACT_UNVERIFIED,/fixture,,\n')
            return result
        with patch.object(ref,'inventories',side_effect=inventory):result=ref.attribute(old,new,self.base)
        self.assertEqual(result['component_attribution'],'PARTIAL')
        self.assertIn('REFERENCE_INPUT_CHANGED',result['reason_counts'])

    def test_same_id_cannot_silently_change_its_component(self):
        from compat.validation_reference import attribute
        old=self.report('old',[['same','INCOMPATIBLE','EXPORT_REMOVED','/old','','']])
        new=self.report('new',[['same','INCOMPATIBLE','EXPORT_REMOVED','/new','','']])
        result=attribute(old,new,self.base)
        self.assertEqual(result['component_attribution'],'PARTIAL')
        self.assertIn('FINDING_ID_COMPONENT_MISMATCH',result['reason_counts'])

    def test_six_anonymous_objects_reconcile_all_96_synthetic_removals(self):
        from compat.validation_reference import attribute
        counts=(43,25,4,22,1,1);rows=[];objects=[]
        for i,count in enumerate(counts):
            path=f'/lib/fixture-{i}.so'
            objects.append({'path':path,'export_inventory_status':'UNKNOWN','export_inventory_complete':False,
                'export_inventory_reason_code':'DYNSYM_ROWS_INCONSISTENT' if i<3 else 'VERSION_RECORDS_INCONSISTENT'})
            rows.extend([[f'old-{i}-{j}','INCOMPATIBLE','EXPORT_REMOVED',path,'',''] for j in range(count)])
        old=self.report('old',rows,objects)
        new=self.report('new',[],[obj|{'export_inventory_status':'COMPLETE','export_inventory_complete':True} for obj in objects])
        result=attribute(old,new,self.base)
        self.assertEqual(result['component_attribution'],'VERIFIED')
        decreased=result['no_longer_incompatible']
        self.assertEqual(decreased['by_reason'],{'EXPORT_REMOVED':96})
        self.assertEqual(decreased['counterpart_status'],{'ABSENT':96})
        self.assertEqual(sorted(row['count'] for row in decreased['objects']),sorted(counts))
        self.assertEqual(result['new_incompatible']['count'],0)
