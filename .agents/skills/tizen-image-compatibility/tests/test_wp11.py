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

    def test_t_review_priority(self):
        from compat.review_priority import prioritize
        def finding(n):
            return dict(id=n,component='/'+n,review=dict(symbol='_Z1fv',package='public',group_review_id=n))
        a = dict(packages=[{'name':'public-devel'}])
        b = dict(elf_objects=[elf('/a',exports=[{'name':'_Z1fIvEvT_','binding':'GLOBAL','visibility':'DEFAULT'}])])
        rows = [finding('a'),finding('b'),dict(id='c',component='/a',status='INCOMPATIBLE',
                reason_code='EXPORT_REMOVED',baseline={'name':'_Z1fv'})]
        with patch('compat.review_priority.demangle',return_value=({'_Z1fv':'f()','_Z1fIvEvT_':'f()'},None)):
            prioritize(rows,a,b,[],None,self.base)
        self.assertEqual([r['review']['priority_tier'] for r in rows[:2]],[2,1])
        self.assertEqual(rows[2]['mangling_change']['tag'],'MANGLING_CHANGED')
        without = [finding('a')]
        self.assertTrue(prioritize(without,a,b,[],None,self.base)['coverage_note'])
        self.assertEqual(without[0]['review']['priority_tier'],3)

    def test_t_status_wording(self):
        from compat.run_summary import completion_text, confirm_outputs
        s = dict(report_paths={'file':'file'},coverage_status='PARTIAL',
                 verdicts={'requirements':{'status':'NOT_EXECUTED','reason':'no provider set'}},
                 statistics={k:dict(export_coverage={'paths':{'complete':1,'applicable':3},
                 'unique_content':{'complete':1,'applicable':2}}) for k in ('baseline','candidate')})
        self.assertIn('Report complete. Analysis coverage: partial.',completion_text(s))
        self.assertIn('2 incomplete paths, 1 known unique contents',completion_text(s))
        with self.assertRaises(OSError):
            confirm_outputs(self.base,s)
        self.assertNotIn('report_status',s)
        (self.base/'file').touch()
        confirm_outputs(self.base,s)
        self.assertEqual(s['report_status'],'COMPLETE')

    def test_demangler_observes_equivalent_encodings(self):
        import shutil
        from compat.core import Tools, DEFAULTS
        from compat.review_priority import demangle
        if not shutil.which('c++filt'):
            self.skipTest('GNU c++filt unavailable')
        first,second = '_Z1fPKiS0_', '_Z1fPKiPKi'
        labels,note = demangle({first,second},Tools(self.base,DEFAULTS),self.base)
        self.assertIsNone(note)
        self.assertEqual(labels[first],labels[second])
        self.assertNotEqual(labels[first],first)

    def test_partial_archive_uses_original_checksum(self):
        from compat.release_plan import entries, inspect, PlanTools
        from compat.core import DEFAULTS, InputError
        p = Path(self.archive('alpha'))
        part = p.with_name(p.name+'.part')
        p.rename(part)
        (self.base/'SHA256SUMS').write_text('0'*64+'  '+p.name+'\n')
        entry = entries([{'profile':'alpha','source':str(part)}],self.base)['alpha']
        with self.assertRaisesRegex(InputError,'checksum mismatch'):
            inspect(entry,{},DEFAULTS)
        self.assertEqual(entry['checksum'],'MISMATCH')

    def test_restrictive_working_copy_modes_remain_hashable(self):
        from compat.release_stages import normalize_copy_modes
        from compat.preparation import identity
        from compat.core import DEFAULTS
        import json
        root = self.base/'copy'
        child = root/'private'
        child.mkdir(parents=True)
        item = child/'payload'
        item.write_bytes(b'fixture')
        item.chmod(0)
        child.chmod(0)
        outside = self.base/'original'
        outside.write_bytes(b'original')
        outside.chmod(0o640)
        (root/'link').symlink_to(outside)
        record = self.base/'modes.json'
        normalize_copy_modes(root,record)
        self.assertEqual(identity(root,DEFAULTS)['bytes'],7)
        self.assertEqual(json.loads(record.read_text())['private/payload'],{'extracted':0,'working_copy':0o400})
        self.assertEqual(outside.stat().st_mode & 0o777,0o640)
