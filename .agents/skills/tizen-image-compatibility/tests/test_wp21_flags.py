from test_wp21_support import ReplacementFixture
from compat.replacement_flags import flags,options
class FlagTests(ReplacementFixture):
    def build(self,text):
        return self.object(debug_info=True,build_evidence={'sources':{'producer':'COMPLETE'},'observed':[{'source':'DWARF_PRODUCER','text':text}]})
    def test_explicit_flags_compare_and_missing_flags_are_not_assumed_disabled(self):
        a=self.build('synthetic -O2 -ffast-math -fno-strict-aliasing -fwrapv -funsigned-char -fstack-protector-strong')
        b=self.build('synthetic -O3 -fno-fast-math -fstrict-aliasing -fno-wrapv -fno-unsigned-char -fno-stack-protector')
        rows,findings=flags(self.pair(a,b),{});self.assertEqual(findings,[]);self.assertEqual(rows[0]['status'],'COMPLETE');self.assertEqual(len(rows[0]['changed_options']),6)
        self.assertIsNone(options('synthetic -O2')['fast_math'])
    def test_no_debug_producers_marks_the_entire_pair_not_executed(self):
        rows,_=flags(self.pair(self.object(),self.object()),{});self.assertEqual(rows[0]['status'],'NOT_EXECUTED')
    def test_mixed_translation_units_and_partial_producer_capture_stay_partial(self):
        a=self.build('synthetic -O2');a['build_evidence']['observed'].append({'source':'DWARF_PRODUCER','text':'synthetic -O3'})
        rows,_=flags(self.pair(a,self.build('synthetic -O2')),{});self.assertEqual(rows[0]['status'],'PARTIAL');self.assertIsInstance(rows[0]['baseline']['flags']['optimization'],list)
