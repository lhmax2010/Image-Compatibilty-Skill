"""The checked-in synthetic example freezes meaning rather than HTML bytes."""
import csv,json,subprocess,sys
from collections import Counter
from test_framework import Environment,SKILL
class SyntheticExampleSemanticsTests(Environment):
    def facts(self,root):
        s=json.loads((root/'run-summary.json').read_text());e=json.loads((SKILL/'examples/synthetic-report/SEMANTIC_EXPECTATIONS.json').read_text())
        value={k:s[k] for k in e if k not in ('coverage_partial_reasons','finding_reason_counts')}
        value['coverage_partial_reasons']=s['coverage']['partial_reasons']
        with (root/'findings.csv').open(newline='') as f:value['finding_reason_counts']=dict(Counter(r['reason_code'] or 'NONE' for r in csv.DictReader(f)))
        return value,e
    def test_checked_example_has_current_semantic_expectations(self):
        actual,expected=self.facts(SKILL/'examples/synthetic-report');self.assertEqual(actual,expected)
    def test_synthetic_replay_preserves_objective_execution_coverage_and_populations(self):
        config=self.base/'config.json';config.write_text(json.dumps({'tools':{'llvm-objdump':False,'c++filt':False,'llvm-cxxfilt':False},'report':{'evidence_storage':'files'}}))
        dest=self.base/'replayed'
        result=subprocess.run([sys.executable,str(SKILL/'scripts/tizen_compat.py'),'--reuse',str(SKILL/'examples/synthetic-report'),'--objective','STATIC_REPORT','--mode','static','--config',str(config),'--output',str(dest)],capture_output=True,text=True,timeout=120)
        self.assertEqual(result.returncode,1,result.stderr)
        actual,expected=self.facts(dest);self.assertEqual(actual,expected)
