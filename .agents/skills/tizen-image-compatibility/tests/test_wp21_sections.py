"""Section removals are new UNKNOWN observations, never export decisions."""
import copy,csv
from collections import Counter
from test_wp21_support import ReplacementFixture
from compat.replacement_sections import presence,category,normalized,section_summary

class SectionPresenceTests(ReplacementFixture):
    def test_build_id_hash_and_unwind_are_additive_and_ignore_independent(self):
        left=self.object(sections=[self.section(n) for n in ('.note.gnu.build-id','.hash','.eh_frame')]);right=self.object(sections=[self.section('.gnu.hash')]);old=copy.deepcopy(left)
        rows,findings=presence(self.pair(left,right),Counter());self.assertEqual(left,old)
        self.assertEqual({f['reason_code'] for f in findings},{'BUILD_ID_REMOVED','DT_HASH_REMOVED','UNWIND_TABLE_REMOVED'})
        self.assertTrue(all(f['status']=='UNKNOWN' and f['analysis_origin']=='replacement_probes_v1' for f in findings))
        self.assertEqual(next(f for f in findings if f['reason_code']=='DT_HASH_REMOVED')['severity'],'LOW');self.assertEqual(len(rows),1)
    def test_prelink_and_loadable_linker_set_need_reference(self):
        names=('.gnu.liblist','.gnu.libstr','.gnu.conflict','.gnu.prelink_undo','.dynbss','.sdynbss','set_demo','unreferenced')
        left=self.object(sections=[self.section(n) for n in names],imports=[{'name':'__start_set_demo'}]);right=self.object()
        rows,findings=presence(self.pair(left,right),Counter())
        self.assertEqual(sum(f['reason_code']=='PRELINK_REMOVED' for f in findings),1)
        self.assertEqual(sum(f['reason_code']=='LINKER_SET_SECTION_REMOVED' for f in findings),1)
        self.assertEqual(category({'name':'other','type':'GNU_LIBLIST'}),'PRELINK')
        self.assertEqual(category(self.section('private_custom',flags=0)),'LINKER_LAYOUT')
    def test_incomplete_or_unpaired_never_claims_absence(self):
        left=self.object(sections=[self.section('.note.gnu.build-id')]);right=self.object();right['structure']={}
        rows,findings=presence(self.pair(left,right),Counter());self.assertEqual(findings,[]);self.assertEqual(rows[0]['status'],'NOT_VERIFIED')
        self.assertEqual(presence(self.pair(left,None),Counter())[1],[])
    def test_normalized_summary_and_duplicate_names_preserve_occurrences(self):
        counts=Counter();left=self.object(sections=[self.section('.text.a'),self.section('.text.b'),self.section('custom',flags=0)])
        rows,_=presence(self.pair(left,self.object()),counts);section_summary(self.output,counts)
        with (self.output/'section-presence-summary.csv').open() as f:data=list(csv.DictReader(f))
        row=next(r for r in data if r['section']=='.text.*');self.assertEqual(row['occurrences'],'2');self.assertEqual(row['file_bytes'],'32')
        self.assertEqual(normalized('custom'),'custom')
