import io
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_static_fixes import elf
from compat.release_plan import create


class BatchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)

    def archive(self,name,data=b'fixture',member='etc/config'):
        path = self.base/(name+'.tar')
        with tarfile.open(path,'w') as tar:
            info = tarfile.TarInfo(member)
            info.size = len(data)
            tar.addfile(info,io.BytesIO(data))
        return str(path)

    def test_t_plan(self):
        ok = self.archive('both')
        missing = self.archive('one')
        unsupported = self.archive('unsupported',member='rootfs.img')
        sources = {'baseline':[ok,missing,unsupported],'candidate':[ok,unsupported]}
        p = create(sources,self.base/'plan',self.base)
        self.assertEqual([r['status'] for r in p['pairs']],['READY','BLOCKED','BLOCKED'])
        with patch('compat.release_plan.shutil.disk_usage') as usage:
            usage.return_value.free = 1
            self.assertEqual(create(sources,self.base/'low',self.base)['pairs'][0]['status'],'BLOCKED')

    def test_t_resume(self):
        from compat.release_stages import Stages
        root = self.base/'stages'
        def chain(source):
            stage = Stages(root)
            def build(path):
                (path/'item').write_text(source)
            output,key = stage.run('archive',source,0,build)
            stage.run('filesystem',key,0,build)
            return output,[e['action'] for e in stage.events]
        first,events = chain('1')
        self.assertEqual(events,['COMPLETED']*2)
        self.assertEqual(chain('1')[1],['SKIPPED']*2)
        first.joinpath('item').write_text('damage')
        self.assertEqual(chain('1')[1],['COMPLETED']*2)
        self.assertEqual(chain('2')[1],['COMPLETED']*2)

    def test_t_batch(self):
        from compat.release_batch import batch
        import json
        sources = [self.archive('a'),self.archive('b')]
        plan = create(dict(baseline=sources,candidate=sources),self.base/'plan',self.base)
        Path(sources[0]).write_bytes(b'changed')
        def report(roots,out,config):
            (out/'report').mkdir()
            summary = dict(report_status='COMPLETE',verdicts={},statistics={s:dict(export_coverage={})
                for s in ('baseline','candidate')},finding_counts={},scope='RUNTIME_ROOTFS',provenance={})
            (out/'report'/'run-summary.json').write_text(json.dumps(summary))
        with patch('compat.release_batch.collect_report',side_effect=report):
            index = batch(plan,self.base/'batch')
        self.assertEqual(index['totals']['reports'],1)
        self.assertEqual(index['pairs'][0]['failure_stage'],'baseline/preflight')
        self.assertTrue((self.base/'batch'/'batch-index.html').is_file())
