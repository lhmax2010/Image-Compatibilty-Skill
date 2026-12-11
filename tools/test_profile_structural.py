"""Host-only controls for count-only measurement; no image programs execute."""
import io,json,os,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from profile_structural import Measurement,ReadProxy


class MeasurementTests(unittest.TestCase):
    def test_nested_stage_times_are_exclusive_and_queue_not_in_denominator(self):
        p=Measurement();p.period='STRUCTURAL'
        with patch('profile_structural.time.perf_counter',side_effect=[0.,2.,5.,10.]),patch('profile_structural.time.thread_time',side_effect=[0.,1.,2.,3.]):
            with p.span('parse'):
                with p.span('tool_execution'):pass
        s=p.snapshot()['stages_exclusive']['STRUCTURAL']
        self.assertEqual(s['parse']['seconds'],7);self.assertEqual(s['tool_execution']['seconds'],3)
        self.assertEqual(s['parse']['percent_active_cost'],70)
    def test_proxy_preserves_bytes_context_seek_and_fd_while_counting(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);path=root/'synthetic';path.write_bytes(b'abcdef')
            p=Measurement();p.root(root,'baseline');key=p.key(path);p.rows[key].update(elf=True,object_index=0,size=6)
            with path.open('rb') as raw:
                stream=p.wrap_stream(raw,path,'rb');self.assertEqual(stream.fileno(),raw.fileno())
                self.assertEqual(stream.read(2),b'ab');stream.seek(1);buf=bytearray(3);self.assertEqual(stream.readinto(buf),3);self.assertEqual(bytes(buf),b'bcd')
            row=p.snapshot()['objects'][0];self.assertEqual(row['logical_read_bytes']['STARTUP'],5);self.assertEqual(row['read_sessions']['STARTUP'],1)
            data=json.dumps(p.snapshot());self.assertNotIn(str(root),data);self.assertNotIn('synthetic',data)
    def test_distribution_is_counted_and_empty_is_unknown(self):
        self.assertIsNone(Measurement.distribution([])['max']);v=Measurement.distribution(range(1,101));self.assertEqual((v['p50'],v['p95'],v['max']),(50,95,100))


class IntegrationTests(unittest.TestCase):
    def test_optional_measurement_preserves_csv_and_detail_bytes(self):
        import sys,hashlib
        from contextlib import ExitStack
        repo=Path(__file__).resolve().parents[1];skill=repo/'.agents/skills/tizen-image-compatibility'
        sys.path[:0]=[str(skill/'scripts'),str(skill/'tests')]
        import tizen_compat
        from make_structured_fixture import arm_isa_fixture
        from compat.core import Tools
        descriptor=Tools.__dict__['capture_bounded']
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp);roots=[base/n for n in ('baseline','candidate')]
            for index,root in enumerate(roots):
                root.mkdir();raw=arm_isa_fixture();raw=raw.replace(b'fixture\0',b'renamed\0') if index else raw;(root/'synthetic-object').write_bytes(raw)
            config=base/'config.json';config.write_text(json.dumps({'codegen':{'enabled':False},'analysis':{'modes':['elf','abi'],'workers':1}}))
            results=[];details=[]
            for observed in (False,True):
                out=base/('observed' if observed else 'control');p=Measurement()
                if observed:p.install()
                try:
                    code=tizen_compat.main(['--baseline',str(roots[0]),'--candidate',str(roots[1]),'--config',str(config),'--mode','static','--output',str(out)])
                    self.assertIn(code,(0,1,3));results.append((out/'findings.csv').read_bytes())
                    details.append({str(path.relative_to(out)):path.read_bytes() for family in ('structure','symbols','relocations') for path in (out/family).glob('*.gz')})
                    if observed:
                        snap=p.snapshot();self.assertEqual(len(snap['objects']),2);self.assertNotIn(str(base),json.dumps(snap));self.assertNotIn('synthetic-object',json.dumps(snap));self.assertGreater(snap['stages_exclusive']['STRUCTURAL']['tool_execution']['seconds'],0)
                finally:
                    if observed:p.close()
            self.assertEqual(results[0],results[1]);self.assertGreater(len(results[0].splitlines()),1);self.assertEqual(details[0],details[1]);self.assertIs(Tools.__dict__['capture_bounded'],descriptor)


if __name__=='__main__':unittest.main()
