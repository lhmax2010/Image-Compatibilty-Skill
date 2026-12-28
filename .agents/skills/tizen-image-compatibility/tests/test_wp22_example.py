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
        root=SKILL/'examples/synthetic-report';actual,expected=self.facts(root);self.assertEqual(actual,expected)
        import hashlib,gzip
        from compat.artifacts import load_integrity
        summary=json.loads((root/'run-summary.json').read_text());ledger=load_integrity(root,summary['artifact_integrity'])
        data=json.loads((root/'results.json').read_text())
        self.assertEqual(data['artifact_integrity'],summary['artifact_integrity'])
        if 'run_summary' in data:self.assertEqual(data['run_summary']['artifact_integrity'],summary['artifact_integrity'])
        for name,record in ledger.items():
            path=root/name;raw=path.read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),record['sha256'])
            if path.suffix=='.gz':self.assertEqual(len(gzip.decompress(raw)),record['uncompressed_bytes'])
            else:self.assertEqual(len(raw),record['bytes'])
    def test_synthetic_replay_preserves_objective_execution_coverage_and_populations(self):
        config=self.base/'config.json';config.write_text(json.dumps({'tools':{'llvm-objdump':False,'c++filt':False,'llvm-cxxfilt':False},'report':{'evidence_storage':'files'}}))
        dest=self.base/'replayed'
        result=subprocess.run([sys.executable,str(SKILL/'scripts/tizen_compat.py'),'--reuse',str(SKILL/'examples/synthetic-report'),'--objective','STATIC_REPORT','--mode','static','--config',str(config),'--output',str(dest)],capture_output=True,text=True,timeout=120)
        self.assertEqual(result.returncode,1,result.stderr)
        actual,expected=self.facts(dest);self.assertEqual(actual,expected)
