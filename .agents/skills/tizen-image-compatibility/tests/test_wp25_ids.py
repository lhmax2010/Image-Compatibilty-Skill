"""Finding IDs depend on evidence preimages, not report order or row indices."""
from test_framework import Environment
from test_static_fixes import elf
from compat.compare import compare_elf
from compat.requirements import check_available_set

class FindingIdentityTests(Environment):
    def identical(self,evidence,**kw):
        obj=elf('/lib/fixture.so',sha256='a'*64,evidence=evidence,**kw)
        return compare_elf({'elf_objects':[obj]},{'elf_objects':[dict(obj)]})[0]
    def incomplete(self,evidence,owner='synthetic',component='/fixture'):
        obj=elf('/fixture',complete=False,evidence=evidence)
        _,rows=check_available_set([{obj['path']:obj},{obj['path']:obj}],
            {obj['path']:(owner,owner+'-1')},{obj['path']:component},[True,True])
        return rows[0]
    def test_identical_bytes_keep_id_despite_advisory_inventory_change(self):
        a=self.identical(['evidence/fixture']);b=self.identical(['evidence/fixture'],export_inventory_complete=False)
        self.assertEqual(a['id'],b['id']);self.assertNotEqual(a['incomplete_inventory'],b['incomplete_inventory'])
    def test_identical_bytes_evidence_hash_change_changes_id_without_verdict_change(self):
        a=self.identical(['evidence/first']);b=self.identical(['evidence/second'])
        self.assertNotEqual(a['id'],b['id']);self.assertEqual(a['reason_code'],b['reason_code']);self.assertEqual(a['status'],b['status'])
    def test_consumer_owner_annotations_do_not_enter_id_but_evidence_does(self):
        a=self.incomplete(['evidence/first']);b=self.incomplete(['evidence/first'],owner='other')
        self.assertEqual(a['id'],b['id']);self.assertNotEqual(a['package_id'],b['package_id'])
        c=self.incomplete(['evidence/second']);self.assertNotEqual(a['id'],c['id'])
        self.assertEqual(a['reason_code'],'CONSUMER_INVENTORY_INCOMPLETE');self.assertEqual(c['status'],'UNKNOWN')
    def test_component_identity_changes_id_but_independent_report_order_does_not(self):
        a=self.incomplete([]);b=self.incomplete([],component='/other')
        self.assertNotEqual(a['id'],b['id']);self.assertEqual(self.incomplete([])['id'],a['id'])
