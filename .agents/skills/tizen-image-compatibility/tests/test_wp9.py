"""Focused resource, RPM metadata and compiler-runtime regressions."""
import io
import json
from contextlib import redirect_stderr, redirect_stdout

from test_static_fixes import elf
from test_wp5 import ReplayFixture
from tizen_compat import main
from compat.elf import elf_resource_bytes
from compat.resources import resource_report, write_resource_csvs
from compat.test_scope import TestScope


class ResourceTests(ReplayFixture):
    def test_t_res_sep(self):
        path = '/usr/lib/libfixture.so'
        self.write_inputs(self.manifest(elf(path, size=12000)),
                          self.manifest(elf(path, size=18000)))
        snapshots = []
        for label, legacy, ci_gate, exclude, expected, status in (
                ('default', False, False, '', 'NOT_CONFIGURED', 0),
                ('legacy', True, False, '', 'FAIL', 0),
                ('gated', True, True, '', 'FAIL', 1),
                ('excluded', True, True, 'performance', 'NOT_CONFIGURED', 0)):
            with self.subTest(label=label):
                config = self.base/(label+'.json')
                config.write_text(json.dumps({'analysis':{'modes':['elf','performance']},
                    'performance':{'enabled':legacy},'resource':{'ci_gate':ci_gate}}))
                out = self.base/label
                console = io.StringIO()
                with redirect_stderr(console), redirect_stdout(console):
                    rc = main(['--reuse',str(self.output),'--config',str(config),'--output',str(out),'--exclude',exclude])
                self.assertEqual(rc,status,console.getvalue())
                summary = json.loads((out/'run-summary.json').read_text())
                self.assertEqual(summary['resource_gate'],expected)
                self.assertEqual(summary['ci_gate_status'],'FAIL' if status else 'PASS')
                snapshots.append((summary['compatibility_status'],summary['finding_counts'],summary['review_gate']))
                if legacy:
                    self.assertIn('deprecated',(out/'collection.log').read_text())
        self.assertEqual(snapshots,[snapshots[0]] * 4)

    def test_t_res_elf(self):
        rows = ('Number of section headers: 4\nNumber of program headers: 1\n'
                '  [ 0] NULL 000000 000000 000000 00 0 0 0\n'
                '  [ 1] .text PROGBITS 000800 000800 000100 00 AX 0 0 16\n'
                '  [ 2] .tbss NOBITS 001000 000900 000200 00 WAT 0 0 16\n'
                '  [ 3] .debug_info PROGBITS 000000 000900 000010 00 0 0 1\n'
                '  LOAD 0x000800 0x000800 0x000800 0x000100 0x000300 R E 0x1000\n')
        metadata = elf_resource_bytes(rows,2304,True)
        self.assertEqual((metadata['file_bytes'],metadata['load_file_bytes'],metadata['load_mem_bytes']),(2304,256,768))
        sections = metadata['section_bytes']
        self.assertEqual((sections['text'],sections['bss'],sections['debug']),(256,512,16))
        self.assertEqual(sum(sections.values()),metadata['section_total_bytes'])
        debug = elf('/usr/lib/fixture',elf_runtime_role='DEBUG_ONLY',resource_bytes=metadata,size=2304)
        manifest = self.manifest(debug)
        report,_ = resource_report(manifest,manifest,self.config,None,TestScope(self.config))
        self.assertEqual(report['totals']['debug']['file_bytes']['baseline'],2304)
        self.assertEqual(report['totals']['runtime']['file_bytes']['baseline'],0)

    def test_t_res_agg(self):
        paths = ['/usr/lib/a','/usr/lib/tiny','/opt/removed','/usr/lib/new']
        def manifest(indices,sizes):
            result = self.manifest(*(elf(paths[i],size=size) for i,size in zip(indices,sizes)))
            result['packages'] = [{'name':'fixture','arch':'synthetic','files':paths[:2]}]
            return result
        left = manifest((0,1,2),(10000,10000,5000))
        right = manifest((0,1,3),(16000,10001,8000))
        self.config['resource'].update(top_n=1,budgets={'object_growth_percent':10,'total_growth_percent':10})
        summary,detail = resource_report(left,right,self.config,None,TestScope(self.config))
        self.assertEqual(summary['totals']['runtime']['file_bytes']['delta'],9001)
        self.assertEqual(summary['contributions']['added']['delta_bytes'],8000)
        self.assertEqual(summary['contributions']['removed']['delta_bytes'],-5000)
        self.assertEqual(detail['directories']['opt']['file_bytes']['delta'],-5000)
        self.assertEqual(detail['packages'][0]['metrics']['file_bytes']['delta'],6001)
        self.assertEqual(detail['top_growth']['objects']['by_percent'][0]['name'],paths[0])
        self.assertEqual(summary['violation_counts'],{'object_growth_percent':1,'total_growth_percent':1})
        self.assertIsNone(summary['totals']['runtime']['load_mem_bytes']['baseline'])
        (self.output/'baseline-extraction-manifest.json').write_text(json.dumps({'layers':[
            {'format':'gpt','partitions':[{'name':'fixture','length':4096,'payload_format':'erofs'}]},
            {'format':'erofs','blocks':1,'block_size':4096}]}))
        files = write_resource_csvs(self.output,summary,detail)
        self.assertIn('resource-partitions.csv',files)
        self.assertIn('not recorded',(self.output/'resource-objects.csv').read_text())
