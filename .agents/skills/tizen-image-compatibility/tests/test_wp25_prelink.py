"""One prelink observation, preserving the existing performance identity."""
from collections import Counter
from test_wp21_support import ReplacementFixture
from compat.replacement_sections import presence,view

class PrelinkDedupTests(ReplacementFixture):
    # Inherit the small synthetic Pair factory, not the historical tests.
    def test_removal_keeps_the_exact_existing_performance_record(self):
        a=self.object(sections=[self.section('.gnu.prelink_undo')]);b=self.object()
        pair=self.pair(a,b);_,rows=presence(pair,Counter());pre=[f for f in rows if f['reason_code']=='PRELINK_REMOVED']
        self.assertEqual(len(pre),1);self.assertEqual(pre[0]['dimension'],'performance')
        expected=pair.emit('PRELINK_REMOVED',view(pair.details[0]['sections']),[],severity='INFO',dimension='performance')
        self.assertEqual(pre[0],expected)
    def test_addition_is_only_performance_and_both_directions_keep_one_observation(self):
        cases=((self.object(),self.object(sections=[self.section('.gnu.prelink_undo')]),'PRELINK_ADDED'),
               (self.object(sections=[self.section('.gnu.prelink_undo')]),self.object(sections=[self.section('.gnu.liblist')]),'PRELINK_REMOVED'))
        for a,b,reason in cases:
            csv,rows=presence(self.pair(a,b),Counter());pre=[f for f in rows if f['reason_code'].startswith('PRELINK_')]
            self.assertEqual(len(pre),1);self.assertEqual(pre[0]['reason_code'],reason)
            self.assertEqual(pre[0]['dimension'],'performance');self.assertEqual(pre[0]['status'],'UNKNOWN')
