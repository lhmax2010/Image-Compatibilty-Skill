"""Alternative-provider prioritization does not relax compatibility contracts."""
import copy
import test_wp20_triage as old
from test_static_fixes import elf,symbol
from compat.report_triage import library_rows
class AlternativeTriageTests(old.ReplayFixture):
    sample=old.LibraryTriageTests.sample
    def setup_alternatives(self):
        a,b,findings=self.sample()
        for o in a['elf_objects'][1:]:o['needed']=['replacement.so']
        b['elf_objects'].append(elf('/lib/other.so',type='DYN',soname='replacement.so',exports=[symbol('first'),symbol('second')]))
        return a,b,findings
    def test_alternative_in_each_observed_consumer_graph_is_only_possible(self):
        a,b,f=self.setup_alternatives();before=copy.deepcopy(f);rows=library_rows(f,a,b)
        self.assertEqual(rows[0]['alternative_provider'],'POSSIBLE');self.assertEqual(rows[0]['alternative_risks'],2)
        self.assertEqual(rows[0]['alternative_importer_associations'],3);self.assertIn('NOT_RUNTIME_BINDING',rows[0]['provider_scope']);self.assertEqual(f,before)
    def test_outside_closure_or_wrong_abi_or_incomplete_exports_does_not_demote(self):
        for case in ('outside','abi','incomplete'):
            a,b,f=self.setup_alternatives()
            if case=='outside':
                for obj in a['elf_objects'][1:]:obj['needed']=[]
            elif case=='abi':b['elf_objects'][-1]['machine']='synthetic-other-machine'
            else:b['elf_objects'][-1]['export_inventory_complete']=False
            self.assertNotEqual(library_rows(f,a,b)[0]['alternative_provider'],'POSSIBLE')
    def test_wrong_version_or_hidden_export_is_not_an_alternative(self):
        for replacement in (symbol('first@OTHER'),symbol('first',visibility='HIDDEN')):
            a,b,f=self.setup_alternatives();b['elf_objects'][-1]['exports']=[replacement,symbol('second')]
            r=library_rows(f,a,b)[0];self.assertEqual(r['alternative_provider'],'PARTIAL');self.assertEqual(r['alternative_risks'],1)
    def test_incomplete_path_inventory_never_becomes_verified_runtime_scope(self):
        a,b,f=self.setup_alternatives();b['filesystem_path_inventory_complete']=False
        r=library_rows(f,a,b)[0];self.assertEqual(r['alternative_provider'],'POSSIBLE');self.assertIn('AVAILABLE_SET_NOT_RUNTIME',r['provider_scope'])
    def test_uncovered_confirmed_risks_rank_before_possible_alternatives(self):
        a,b,f=self.setup_alternatives();extra=copy.deepcopy(f[0]);extra['component']='/lib/uncovered.so';extra['baseline']=symbol('missing');extra['removal_context']['observed_importers']['baseline']=1
        a['elf_objects'].append(elf('/bin/three',imports=[symbol('missing')]))
        f.append(extra);r=library_rows(f,a,b)
        self.assertEqual(r[0]['library'],'/lib/uncovered.so');self.assertEqual(r[1]['alternative_provider'],'POSSIBLE')
    def test_losing_default_lookup_needs_a_default_alternative(self):
        a,b,f=self.setup_alternatives();f=f[:1];f[0]['baseline']=symbol('first@@V1');f[0]['reason_code']='DEFAULT_VERSION_LOOKUP_LOST'
        b['elf_objects'][-1]['exports']=[symbol('first@V1')]
        self.assertNotEqual(library_rows(f,a,b)[0]['alternative_provider'],'POSSIBLE')
        b['elf_objects'][-1]['exports']=[symbol('first@@V1')]
        self.assertEqual(library_rows(f,a,b)[0]['alternative_provider'],'POSSIBLE')
