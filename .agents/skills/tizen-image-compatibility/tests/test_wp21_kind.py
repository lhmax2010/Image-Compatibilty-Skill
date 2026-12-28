from test_wp21_support import ReplacementFixture
from compat.replacement_kind import kind
class KindTests(ReplacementFixture):
    def test_executable_to_library_is_unknown_high(self):
        a=self.object(kind='NON_PIE_EXECUTABLE');b=self.object()
        rows,findings=kind(self.pair(a,b),{});self.assertEqual(findings[0]['reason_code'],'ELF_KIND_CHANGED');self.assertEqual(findings[0]['severity'],'HIGH');self.assertEqual(findings[0]['status'],'UNKNOWN')
    def test_pie_transition_and_lost_interpreter_are_medium(self):
        a=self.object(kind='PIE_EXECUTABLE');b=self.object(kind='NON_PIE_EXECUTABLE')
        self.assertEqual(kind(self.pair(a,b),{})[1][0]['severity'],'MEDIUM')
        p={'type':'INTERP','index':0,'offset':1,'vaddr':1,'filesz':1,'memsz':1,'flags':4,'align':1}
        a=self.object(kind='NON_PIE_EXECUTABLE',programs=[p]);self.assertEqual(len(kind(self.pair(a,b),{})[1]),1)
    def test_uncertain_or_same_never_claims_transition(self):
        a=self.object(kind='UNCERTAIN');b=self.object();self.assertEqual(kind(self.pair(a,b),{})[1],[])
        self.assertEqual(kind(self.pair(b,b),{})[1],[])
