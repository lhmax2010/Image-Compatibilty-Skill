"""Observable stage counters do not grant compatibility or extend budgets."""
import contextlib,json,os,copy
from pathlib import Path
import test_framework
from test_framework import Environment
from compat.progress import Progress,stage,advance
from compat.workflow_receipts import managed,status
from compat.run_summary import blocked_summary,save

class ProgressTests(Environment):
    def test_stage_count_budget_and_log_transition(self):
        p=Progress(self.output);p.stage('PRECOLLECT',2,1200,'object_pairs');p.advance('PRECOLLECT');p.advance('PRECOLLECT')
        row=json.loads((self.output/'run-progress.json').read_text())
        self.assertEqual((row['completed'],row['total'],row['budget_seconds']),(2,2,1200))
        p.stage('REPORT',1,None);self.assertEqual((self.output/'run.log').read_text().count('STAGE '),2)
        self.assertEqual(self.config['analysis']['phase1_budget_seconds'],1200)
    def test_status_observes_live_progress_then_receipt(self):
        output=self.base/'managed'
        def work(attempt):
            p=Progress(output,attempt);p.stage('COLLECTION',1,1200);p.advance('COLLECTION')
            self.assertEqual(status(output)['progress']['completed'],1)
            summary=blocked_summary('STATIC_REPORT','COMPLETE','synthetic');summary['report_status']='COMPLETE';save(output,summary)
            return 0
        self.assertEqual(managed(output,'run',work),0)
        row=status(output);self.assertEqual(row['exit']['code'],0);self.assertEqual(row['progress']['stage'],'COMPLETE')
    def test_redirected_stdout_cannot_overwrite_stage_lines(self):
        log=self.output/'run.log'
        with log.open('w') as stream,contextlib.redirect_stdout(stream):
            p=Progress(self.output);p.stage('COLLECTION',1,1200);print('terminal output',flush=True)
        text=log.read_text();self.assertIn('STAGE COLLECTION',text);self.assertIn('terminal output',text)
    def test_throttled_updates_do_not_publish_per_object(self):
        from unittest.mock import patch
        p=Progress(self.output)
        with patch.object(p,'_save',wraps=p._save) as publish:
            p.stage('COLLECTION',1000,1200)
            for _ in range(1000):p.advance('COLLECTION')
            self.assertEqual(publish.call_count,2)
        self.assertEqual(json.loads((self.output/'run-progress.json').read_text())['completed'],1000)
