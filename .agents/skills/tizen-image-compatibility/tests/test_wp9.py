"""Focused resource, RPM metadata and compiler-runtime regressions."""
import csv
import io
import json
from contextlib import redirect_stderr, redirect_stdout

from test_static_fixes import elf
from test_wp5 import ReplayFixture
from test_report_enhancement import FixtureGuard
from tizen_compat import main
from compat.core import finding
from compat.elf import elf_resource_bytes
from compat.report import build_results, generate
from compat.report_enhance import build as enhance
from compat.report_io import finding_cells
from compat.resources import resource_report, write_resource_csvs
from compat.test_scope import TestScope
from compat.packages import parse_rpm_xml
from compat.compare import compare_packages
from compat.package_fields import field_summary
from compat.compiler_runtime import family, runtime_summary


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
        self.assertEqual(summary['totals']['runtime']['file_bytes']['delta'],6001)
        self.assertEqual(summary['contributions']['added']['delta_bytes'],8000)
        self.assertEqual(summary['contributions']['removed']['delta_bytes'],-5000)
        self.assertEqual(detail['directories']['opt']['file_bytes']['delta'],0)
        self.assertEqual(detail['directories']['opt']['file_bytes']['removed_bytes'],5000)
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

    def test_t_res_totals(self):
        def manifest(objects, headers):
            result = self.manifest(*(elf('/usr/lib/'+path,resource_bytes={'load_mem_bytes':size})
                                     for path,size in objects))
            result['packages'] = [{'name':'fixture','arch':'synthetic','version':version,
                                   'files':['/usr/lib/'+path for path,_ in objects]} |
                                  ({} if size is None else {'size':size}) for version,size in headers]
            return result

        left = manifest([('paired',100),('partial',None),('removed',60)],[('1',100),('2',None),('3',45)])
        right = manifest([('paired',130),('partial',200),('added',70)],[('1',130),('2',200),('4',85)])
        summary,detail = resource_report(left,right,self.config,None,TestScope(self.config))
        expected = {'baseline':160,'candidate':400,'delta':30,'paired_delta':30,'paired_objects':1,
                    'measured_objects':{'baseline':2,'candidate':3},'unmeasured_objects':{'baseline':1,'candidate':0},
                    'added_bytes':70,'removed_bytes':60}
        for metric in (summary['totals']['runtime']['load_mem_bytes'],detail['directories']['usr']['load_mem_bytes'],
                       detail['packages'][0]['metrics']['load_mem_bytes']):
            self.assertEqual({key:metric[key] for key in expected},expected)
        expected_rpm = expected | {'baseline':145,'candidate':415,'added_bytes':85,'removed_bytes':45}
        for metric in (summary['package_totals']['size'],detail['packages'][0]['metrics']['size']):
            self.assertEqual({key:metric[key] for key in expected_rpm},expected_rpm)
        unknown = summary['totals']['runtime']['load_file_bytes']
        self.assertIsNone(unknown['baseline'])
        self.assertEqual(unknown['paired_objects'],0)
        self.assertEqual(unknown['unmeasured_objects'],{'baseline':3,'candidate':3})

        write_resource_csvs(self.output,summary,detail)
        with (self.output/'resource-summary.csv').open(newline='') as stream:
            row = next(row for row in csv.DictReader(stream)
                       if row['group']=='scope' and row['name']=='runtime' and row['metric']=='load_mem_bytes')
        self.assertEqual((row['baseline'],row['delta'],row['baseline_unmeasured_objects'],row['added_bytes']),
                         ('160','30','1','70'))
        with (self.output/'resource-packages.csv').open(newline='') as stream:
            row, = csv.DictReader(stream)
        self.assertEqual((row['size_baseline'],row['size_delta'],row['size_baseline_unmeasured_objects']),
                         ('145','30','1'))

    def test_t_res_csv(self):
        def manifest(size):
            result = self.manifest()
            result['packages'] = [{'name':name,'arch':'synthetic','size':size} for name in ('-cmd','=1+1')]
            return result

        summary,detail = resource_report(manifest(2000),manifest(766),self.config,None,TestScope(self.config))
        write_resource_csvs(self.output,summary,detail)
        with (self.output/'resource-packages.csv').open(newline='') as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual({row['package'] for row in rows},{"'-cmd:synthetic","'=1+1:synthetic"})
        self.assertEqual([int(row['size_delta']) for row in rows],[-1234,-1234])

        values = {'baseline':-1.25,'candidate':'-1.25','command':'=1+1','flag':False}
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream,fieldnames=values)
        writer.writeheader()
        writer.writerow(finding_cells(values,values))
        stream.seek(0)
        row, = csv.DictReader(stream)
        self.assertEqual(row,{'baseline':'-1.25','candidate':"'-1.25",'command':"'=1+1",'flag':'False'})

    def test_t_res_csv_legacy_reconciliation(self):
        manifest = self.manifest()
        findings = [finding('abi','/fixture','synthetic numeric values',-1234,'-1234')]
        result = build_results(manifest,manifest,findings,[],[],self.config)
        generate(self.output,manifest,manifest,result,self.config)
        path = self.output/'findings.csv'
        with path.open(newline='') as stream:
            row, = csv.DictReader(stream)
        self.assertEqual((row['baseline'],row['candidate']),('-1234',"'-1234"))

        def save_row():
            with path.open('w',newline='') as stream:
                writer = csv.DictWriter(stream,fieldnames=row)
                writer.writeheader()
                writer.writerow(row)

        row['baseline'] = "'-1234"
        save_row()
        self.assertEqual(enhance(self.output,self.base/'legacy-index',FixtureGuard)['status'],'PASS')
        row['candidate'] = '-1234'
        save_row()
        with self.assertRaisesRegex(ValueError,'Original JSON/CSV disagreement'):
            enhance(self.output,self.base/'changed-text-index',FixtureGuard)


class PackageFieldTests(ReplayFixture):
    def test_t_pkg_fields(self):
        def package(weak,body,interpreter,trigger, size=42):
            tags = {'name':'fixture','version':'1','release':'1','arch':'synthetic','size':str(size),
                    'recommendname':weak,'recommendflags':'8','recommendversion':'1',
                    'prein':body,'preinprog':interpreter,
                    'triggername':'fixture-condition','triggerflags':'8','triggerversion':'1',
                    'triggerindex':'0','triggerscripts':trigger,'triggerscriptprog':'/bin/sh',
                    'filetriggername':'/fixture','filetriggerflags':'0','filetriggerversion':'',
                    'filetriggerindex':'0','filetriggerscripts':trigger,'filetriggerscriptprog':'/bin/sh'}
            xml = '<rpmHeader>'+''.join(f'<rpmTag name="{key}"><string>{val}</string></rpmTag>'
                                       for key,val in tags.items())+'</rpmHeader>'
            return parse_rpm_xml(xml)[0]
        left = package('weak-old','old-body','/bin/sh','trigger-old')
        def compare(right):
            return compare_packages({'packages':[left]},{'packages':[right]})
        self.assertEqual(compare(left),[])
        for right in (package('weak-new','new-body','/bin/sh','trigger-new'),
                      package('weak-new','old-body','/bin/bash','trigger-new')):
            rows = compare(right)
            self.assertEqual({r['reason_code']:(r['status'],r['severity']) for r in rows},
                  {'WEAK_DEPENDENCY_CHANGED':('COMPATIBLE','INFO'),'SCRIPTLET_CHANGED':('UNKNOWN','LOW'),
                   'TRIGGER_CHANGED':('UNKNOWN','LOW')})
            self.assertIn('unverified statically',next(r for r in rows if r['reason_code']=='SCRIPTLET_CHANGED')['recommended_action'])
            serialized = json.dumps(right)
            for body in ('old-body','new-body','trigger-new'):
                self.assertNotIn(body,serialized)
            self.assertEqual(len(right['scriptlets']['prein']['sha256']),64)
            self.assertEqual(len(right['triggers']),2)
            self.assertEqual(right['size'],42)
        old = {k:v for k,v in left.items() if k not in ('recommends','suggests','supplements','enhances','scriptlets','triggers')}
        self.assertEqual(compare(old),[])
        note = field_summary({'packages':[left]},{'packages':[old]},None,[])
        self.assertIsInstance(note['coverage_note'],str)
        self.assertEqual(note['incomplete_pairs'],1)


class RuntimeSummaryTests(ReplayFixture):
    def test_t_rt_summary(self):
        examples = {'libgcc_s.so.1':'libgcc_s','libstdc++.so.6':'libstdcxx','libc++abi.so.1':'libcxx',
                    'libunwind.so.1':'libunwind','libatomic.so.1':'libatomic','libgomp.so.1':'openmp',
                    'libomp.so':'openmp','libclang_rt.builtins-arm.so':'compiler_rt',
                    'libclang_rt.asan-arm.so':'sanitizer','libasan.so.8':'sanitizer',
                    'libstdc++fixture.so':None}
        self.assertEqual({key:family(key) for key in examples},examples)
        cpp, llvm = 'libstdc++.so.6','libc++.so.1'
        def side(runtime):
            records = [
                elf('/lib/'+cpp, type='DYN',soname=cpp,needed=[]),
                elf('/lib/'+llvm,type='DYN',soname=llvm,needed=[]),
                elf('/lib/fixture-bridge.so',type='DYN',soname='fixture-bridge.so',needed=[llvm]),
                elf('/program-transition',type='EXEC',needed=[runtime]),
                elf('/program-mixed',type='EXEC',needed=[cpp,'fixture-bridge.so']),
                elf('/program-incomplete',type='EXEC',needed=[cpp,llvm,'libfixture-missing.so'])]
            return self.manifest(*records)|{'repository':{'scope':'RPM_REPOSITORY_PAYLOAD','inventory_complete':True,'archives':[]}}
        a,b = side(cpp),side(llvm)
        repository = {'elf_pairs':[
            {'component':obj['path'],'safe_pair':True,'baseline_object':obj['path'],'candidate_object':obj['path']}
            for obj in a['elf_objects']]}
        summary,rows,findings = runtime_summary(a,b,self.config,repository,TestScope(self.config))
        self.assertEqual(summary['transitions'],{'libstdcxx→libcxx':1})
        self.assertEqual(summary['mixed']['MIXED_CXX_RUNTIME'],{'baseline':1,'candidate':1,'already_on_baseline':1})
        self.assertEqual(summary['closure']['candidate']['incomplete'],1)
        finding, = findings
        self.assertEqual((finding['component'],finding['reason_code'],finding['status'],finding['severity']),
                         ('/program-mixed','MIXED_CXX_RUNTIME','UNKNOWN','MEDIUM'))
        self.assertEqual(sum(row['row_type']=='transition' for row in rows),1)
        summary,_,findings = runtime_summary(a,b,self.config,None,TestScope(self.config))
        self.assertEqual(summary['closure']['candidate']['verified'],0)
        self.assertEqual(findings,[])
