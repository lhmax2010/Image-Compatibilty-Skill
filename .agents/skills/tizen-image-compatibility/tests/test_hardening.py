"""Synthetic external-review reproductions; no target execution or network services."""
from contextlib import redirect_stdout, redirect_stderr
import copy
import gzip
import http.client
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import threading
import unittest
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import urlopen, Request
from urllib.error import HTTPError

from test_framework import Environment, SKILL
from compat import artifacts, release_batch, release_plan, release_stages, run_summary
from compat.core import DEFAULTS, InputError, load_config
from compat.images import Image
from compat.collect import collect
from compat.report_browser import ReportBrowser


class Hardening(Environment):
    def test_a1_summary_budget_and_ledger_reuse(self):
        ledger = {f'evidence/{n:064x}.txt.gz':dict(kind='evidence',sha256='a'*64,
                  compressed_bytes=123,uncompressed_bytes=456,crc_ok=True) for n in range(12000)}
        from compat.report import build_results
        a,b=self.blank(),self.blank()
        result=build_results(a,b,[],[],[],self.config);result['scope']='RUNTIME_ROOTFS'
        summary=run_summary.make_summary(a,b,result,self.config)
        summary['artifact_integrity']=ledger
        run_summary.save(self.output,summary)
        self.assertLessEqual((self.output/'run-summary.json').stat().st_size,65536)
        receipt=json.loads((self.output/'run-summary.json').read_text())['artifact_integrity']
        self.assertEqual(receipt['files'],12000)
        self.assertEqual(receipt['verified'],12000)
        self.assertEqual(receipt['failed'],0)
        self.assertEqual(artifacts.load_integrity(self.output,receipt),ledger)
        (self.output/receipt['file']).write_bytes(b'changed')
        with self.assertRaises(artifacts.ArtifactIntegrityError):artifacts.load_integrity(self.output,receipt)

    def test_b1_tools_and_pair_exception_isolation(self):
        image=self.base/'image';image.touch()
        with patch('compat.release_stages.shutil.which',return_value=None):
            with self.assertRaisesRegex(InputError,'TOOL_UNAVAILABLE'):
                release_stages.ext_tree(image,self.base/'root',self.base/'log')
        pair=dict(profile='fixture',status='READY',inputs={'baseline':{'source':str(image)},'candidate':{'source':str(image)}},report_bytes=0)
        with patch('compat.release_batch.prepare_side',side_effect=TypeError('synthetic fault')):
            row=release_batch.run_pair(pair,self.base/'pair',None,'engine')
        self.assertEqual(row['status'],'FAILED')
        self.assertEqual(row['exception_type'],'TypeError')
        self.assertIn('Traceback',(self.base/'pair'/row['failure_log']).read_text())
        plan={'schema':'tizen-release-plan/1','pairs':[pair,pair|{'profile':'second'}]}
        with patch('compat.release_batch.run_pair',side_effect=TypeError('synthetic')):
            result=release_batch.batch(plan,self.base/'batch')
        self.assertEqual(len(result['blocked_pairs']),2)
        self.assertTrue((self.base/'batch/batch-index.html').is_file())
        # Trusted configured tools outside the standard read-only host subtree
        # must be explicitly projected, never silently replaced by host defaults.
        checker=self.base/'checker';debug=self.base/'debugger'
        for file in (checker,debug):file.write_text('synthetic tool identity')
        config=copy.deepcopy(self.config)
        config['tools'].update({'bwrap':'sandbox-override','e2fsck':str(checker),'debugfs':str(debug)})
        target=self.base/'configured-root'
        def run(argv,**kwargs):
            if '-R' in argv:(target/'payload').touch()
        def which(name):return '/usr/bin/bwrap' if name=='sandbox-override' else name
        with patch('compat.release_stages.shutil.which',side_effect=which),patch('compat.release_stages.subprocess.run',side_effect=run) as calls:
            release_stages.ext_tree(image,target,self.base/'configured.log',config)
        argv=calls.call_args_list[0].args[0]
        self.assertIn(str(checker),argv)
        self.assertIn('/tool-e2fsck',argv)

    def test_b2_batch_exit_truth_table(self):
        from compat.release_batch import exit_code
        for rows,expected in (([],3),([{'status':'FAILED'}],3),
            ([{'report_generated':True,'required_checks_completed':False,'incompatible':9}],3),
            ([{'report_generated':True,'required_checks_completed':True,'report_status':'COMPLETE','incompatible':1}],1),
            ([{'report_generated':True,'required_checks_completed':True,'report_status':'COMPLETE','incompatible':0}],0)):
            result={'pairs':rows,'blocked_pairs':[],'totals':{}}
            self.assertEqual(exit_code(result),expected)
            import compat_workflow
            source=self.base/'exit-plan.json';source.write_text('{}')
            with patch('compat.release_batch.batch',return_value=result),redirect_stdout(io.StringIO()):
                self.assertEqual(compat_workflow.main(['batch','--plan',str(source),'--output',str(self.base/'out')]),expected)

        import compat_workflow
        output=self.base/'empty-snapshot'
        with patch('compat.snapshot.plan',side_effect=InputError('Snapshot directory inventory contains no profiles')),redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):
            code=compat_workflow.main(['batch','--baseline-snapshot','https://127.0.0.1/baseline',
                '--candidate-snapshot','https://127.0.0.1/candidate','--work',str(self.base/'work'),
                '--output',str(output)])
        self.assertEqual(code,3)
        self.assertTrue((output/'batch-summary.json').is_file())
        self.assertTrue((output/'batch-index.html').is_file())

    def test_b3_remote_chunked_cut_is_per_input_failure(self):
        entry={'source':'https://127.0.0.1/fixture.tar.gz'}
        with patch('compat.release_plan.source_stream',side_effect=http.client.IncompleteRead(b'x',2)):
            result=release_plan.create({'baseline':[entry['source']],'candidate':[entry['source']]},self.base/'plan',self.base)
        self.assertEqual(result['pairs'][0]['status'],'BLOCKED')
        self.assertIn('IncompleteRead',str(result['pairs'][0]))

    def test_b4_remote_size_bound(self):
        destination=io.BytesIO()
        with patch('compat.release_plan.source_stream',return_value=io.BytesIO(b'x'*100)):
            with self.assertRaisesRegex(InputError,'DOWNLOAD_SIZE_MISMATCH'):
                release_plan.fingerprint('https://127.0.0.1/fixture',destination,expected_bytes=9)
        self.assertLessEqual(len(destination.getvalue()),9)

    def test_b5_sources_validate_before_walk(self):
        for value in ('/',{},42,[42],['/']):
            with self.subTest(value=value),patch('pathlib.Path.rglob',side_effect=AssertionError('walk before validation')):
                with self.assertRaises(InputError):
                    release_plan.create({'baseline':value,'candidate':[]},self.base/'plan',self.base)
        with patch.object(Path,'is_mount',return_value=True),patch.object(Path,'rglob',side_effect=AssertionError('mount walk')):
            with self.assertRaises(InputError):
                release_plan.create({'baseline':[str(self.base)],'candidate':[]},self.base/'mounted-plan',self.base)

    def test_b6_json_without_yaml(self):
        code="""import builtins
original=builtins.__import__
def guarded(name,*args,**kw):
 if name=='yaml':raise ImportError('blocked synthetic dependency')
 return original(name,*args,**kw)
builtins.__import__=guarded
import compat_workflow
from compat.core import load_config
assert load_config(None)['report']['json']
"""
        config=self.base/'json-config.json';config.write_text('{"analysis":{"modes":["filesystem"]}}')
        archive=self.base/'pair.tar'
        with tarfile.open(archive,'w') as out:
            info=tarfile.TarInfo('etc/config');info.size=1;out.addfile(info,io.BytesIO(b'x'))
        sources=self.base/'sources.json';sources.write_text(json.dumps({'baseline':[str(archive)],'candidate':[str(archive)]}))
        blocked=self.base/'blocked';blocked.mkdir();(blocked/'yaml.py').write_text("raise ImportError('blocked optional YAML')")
        code+='''
from pathlib import Path
import sys
base=Path(sys.argv[1])
assert load_config(base/'json-config.json')['analysis']['modes']==['filesystem']
assert compat_workflow.main(['plan','--sources',str(base/'sources.json'),'--output',str(base/'json-plan'),'--engine-config',str(base/'json-config.json')])==0
assert compat_workflow.main(['batch','--plan',str(base/'json-plan/plan.json'),'--output',str(base/'json-batch'),'--engine-config',str(base/'json-config.json')])==0
'''
        env=__import__('os').environ.copy();env['PYTHONPATH']=str(SKILL/'scripts')+':'+str(blocked)
        result=subprocess.run([sys.executable,'-c',code,str(self.base)],env=env,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_c2_virtual_exclusions_visible(self):
        root=self.base/'root';root.mkdir()
        for name in ('proc','sys','run','etc'):(root/name).mkdir()
        (root/'etc/config').write_text('value')
        image=Image(root,self.workspace,self.tools,'baseline')
        manifest=collect(image,'fixture','baseline','static',self.tools,self.workspace)
        excluded=manifest['filesystem_exclusions']
        self.assertEqual(excluded['count'],3)
        self.assertEqual(excluded['reason_code'],'VIRTUAL_FILESYSTEM_EXCLUDED')
        self.assertNotIn('/proc',[r['path'] for r in manifest['filesystem']])

    def test_d1_squashfs_listing_limit_prevents_extraction(self):
        image=self.base/'image';image.write_bytes(b'hsqs'+b'\0'*128)
        self.config['analysis']['max_extract_bytes']=1024**2
        listing='-rw-r--r-- root/root 2097152 2026-01-01 00:00 squashfs-root/payload\n'
        with patch.object(self.tools,'path',return_value='/usr/bin/unsquashfs'),patch.object(self.tools,'run',return_value={'returncode':0,'stdout':listing,'stderr':''}) as run:
            with self.assertRaisesRegex(InputError,'EXTRACT_LIMIT_EXCEEDED'):
                Image(image,self.workspace,self.tools,'fixture')
        self.assertEqual(run.call_count,1)
        self.assertIn('-lls',run.call_args.args[0])
        self.assertFalse((self.workspace/'fixture').exists())

    def test_d2_large_tar_metadata_before_parser(self):
        for kind,size in ((tarfile.GNUTYPE_LONGNAME,65537),(tarfile.GNUTYPE_LONGLINK,65537),
                          (tarfile.XHDTYPE,1048577),(tarfile.XGLTYPE,1048577)):
            with self.subTest(kind=kind):
                path=self.base/'crafted.tar'
                info=tarfile.TarInfo('metadata');info.type=kind;info.size=size
                path.write_bytes(info.tobuf()+b'\0'*size+b'\0'*1024)
                with self.assertRaisesRegex(InputError,'TAR_HEADER_LIMIT_EXCEEDED'):
                    Image(path,self.workspace,self.tools,'fixture')

        # The same configured limit applies in the release/snapshot partition stage.
        info=tarfile.TarInfo('metadata');info.type=tarfile.GNUTYPE_LONGNAME;info.size=512
        path=self.base/'configured.tar';path.write_bytes(info.tobuf()+b'x'*512+b'\0'*1024)
        config=copy.deepcopy(self.config);config['analysis']['max_tar_long_header_bytes']=256
        entry=dict(root_tree=False,partitions=[dict(name='rootfs.img',extractable=True,bytes=1,format='ext')])
        with self.assertRaisesRegex(InputError,'TAR_HEADER_LIMIT_EXCEEDED'):
            release_stages.select(entry,path,self.base,config)

    def test_e1_browser_token_cookie_and_host(self):
        browser=ReportBrowser.__new__(ReportBrowser)
        browser.output=self.output;browser.impact=browser.history=None
        (self.output/'index.html').write_text('safe')
        server=ThreadingHTTPServer(('127.0.0.1',0),browser.handler())
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        url=f'http://127.0.0.1:{server.server_port}/'
        with self.assertRaises(HTTPError) as denied:urlopen(url)
        self.assertEqual(denied.exception.code,403)
        with urlopen(url+'?token='+browser.access_token) as reply:
            cookie=reply.headers['Set-Cookie'].split(';')[0]
            self.assertIn('HttpOnly',reply.headers['Set-Cookie'])
            self.assertEqual(reply.read(),b'safe')
        with urlopen(Request(url,headers={'Cookie':cookie})) as reply:self.assertEqual(reply.status,200)
        with self.assertRaises(HTTPError):urlopen(Request(url,headers={'Host':'untrusted','Cookie':cookie}))


    def test_c1_default_static_and_explicit_semantics(self):
        inputs=self.base/'inputs'
        subprocess.run([sys.executable,str(SKILL/'scripts/make_synthetic_fixture.py'),str(inputs)],check=True,capture_output=True)
        cases=[({},1),({'cross_compilation':{'semantic_headers':True}},3),
               ({'ci':{'strict':True}},3),({'ci':{'minimum_coverage':{'abi':100}}},3)]
        for number,(config,expected) in enumerate(cases):
            cfg=self.base/('job-'+str(number)+'.json')
            engine=self.base/('engine-'+str(number)+'.json');engine.write_text(json.dumps(config))
            out=self.base/('static-'+str(number))
            cfg.write_text(json.dumps(dict(baseline=str(inputs/'baseline'),candidate=str(inputs/'candidate'),
                              output=str(out),objective='STATIC_REPORT',engine_config=str(engine))))
            process=subprocess.run([sys.executable,str(SKILL/'scripts/compat_workflow.py'),'run','--config',str(cfg)],capture_output=True,text=True)
            self.assertEqual(process.returncode,expected,process.stderr+process.stdout)
            summary=json.loads((out/'run-summary.json').read_text())
            self.assertEqual(summary['objective_completion'],'PARTIAL' if expected==3 else 'COMPLETE')
            self.assertEqual(summary['checks']['runtime']['status'],'NOT_REQUESTED')
            self.assertEqual(summary['checks']['loader_resolution']['status'],'NOT_REQUESTED')

        # A real failed RPM query is requested work, even if no count was recovered.
        from compat.report import build_results
        a,b=self.blank(),self.blank()
        for manifest in (a,b):
            manifest['filesystem_path_inventory_complete']=True
            manifest['package_inventory']={'status':'UNKNOWN','installed_count':None}
            manifest['collector_execution']={'rpm':{'status':'FAILED','reason_code':'RPM_QUERY_FAILED'}}
        cfg=copy.deepcopy(self.config);cfg['analysis']['modes']=['packages']
        result=build_results(a,b,[],[],[],cfg);result['scope']='RUNTIME_ROOTFS'
        checks=run_summary.completion_checks(a,b,result,cfg)
        self.assertEqual(checks['installed_package_inventory']['status'],'PARTIAL')
        cfg['analysis']['modes']=['api','headers','linking']
        cfg['analysis']['header_checks']=True
        for manifest in (a,b):
            manifest['header_inventory_complete']=False
            manifest['filesystem']=[{'path':'/usr/include/fixture.h','type':'file'}]
            manifest['loader_environment']={'model':'unknown'}
        cfg['cross_compilation'].update(enabled=False,compilers={'GCC':{'c':'cc'}})
        result=build_results(a,b,[],[],[],cfg);result['scope']='RUNTIME_ROOTFS'
        checks=run_summary.completion_checks(a,b,result,cfg)
        self.assertEqual(checks['lexical_headers']['status'],'PARTIAL')
        self.assertEqual(checks['loader_resolution']['status'],'PARTIAL')
        self.assertEqual(checks['sdk_headers']['status'],'NOT_REQUESTED')
        for manifest in (a,b):manifest['filesystem']=[]
        checks=run_summary.completion_checks(a,b,result,cfg)
        self.assertEqual(checks['lexical_headers']['status'],'NOT_APPLICABLE')

    def test_a2_agent_instructions_and_f2_current_docs(self):
        instructions=(SKILL/'SKILL.md').read_text()
        self.assertIn('never read index.html',instructions)
        version=(SKILL/'VERSION').read_text().strip().split('-')[0]
        guide=(SKILL/'references/USER_GUIDE.md').read_text()
        self.assertIn('Current release family: '+version,guide)
        repo=SKILL.parents[2]
        for name in ('QUICK_START.md','USER_GUIDE.md','RELEASE_NOTES.md','RELEASE_ACCEPTANCE.md'):
            if (repo/name).is_file():self.assertIn('Current release family: '+version,(repo/name).read_text())

    def test_f3_workflow_doctor_quote(self):
        text=(SKILL/'references/workflow.md').read_text()
        self.assertIn('"$SKILL/scripts/compat_workflow.py" doctor',text)

    def test_b3_actual_chunked_truncation_retries(self):
        from compat.snapshot import Client, download, SnapshotError
        import hashlib
        calls=[]
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_GET(self):
                calls.append(1)
                self.send_response(200)
                self.send_header('Content-Length','100')
                self.send_header('Transfer-Encoding','chunked')
                self.end_headers()
                self.wfile.write(b'64\r\nx');self.wfile.flush();self.close_connection=True
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        self.config['snapshot'].update(allowed_hosts=['127.0.0.1'],allow_http_loopback=True,retries=0,backoff_seconds=0)
        entry=dict(status='AVAILABLE',sha256=hashlib.sha256(b'x'*100).hexdigest(),bytes=100,
                   archive_url=f'http://127.0.0.1:{server.server_port}/fixture')
        with self.assertRaises(SnapshotError):download(Client(self.config,self.base/'requests'),entry,self.base/'cache')
        self.assertEqual(len(calls),2)

    def test_b1_snapshot_unexpected_exception_isolation(self):
        from compat.snapshot import batch
        rows=[dict(profile=str(n),status='PAIRED',inputs={'baseline':{'sha256':str(n)*64,'bytes':1}}) for n in (1,2)]
        snapshot=dict(pairs=rows,cache=str(self.base/'cache'),work=str(self.base))
        (self.base/'cache').mkdir()
        with patch('compat.snapshot.cached',return_value=None),patch('compat.snapshot.download',side_effect=TypeError('fault')):
            result=batch(snapshot,self.base/'batch',self.config)
        self.assertEqual(len(result['failed']),2)
        self.assertTrue(all(r['exception_type']=='TypeError' for r in result['failed']))
        self.assertTrue((self.base/'batch/reports/batch-summary.json').is_file())

    def test_d1_actual_squashfs_and_post_limit(self):
        import shutil
        if not shutil.which('mksquashfs') or not shutil.which('unsquashfs'):
            self.skipTest('Optional SquashFS fixture needs mksquashfs and unsquashfs')
        root=self.base/'squash';root.mkdir()
        (root/'payload').write_bytes(b'0'*(2*1024**2))
        image=self.base/'image.squashfs'
        subprocess.run(['mksquashfs',str(root),str(image),'-noappend','-processors','1'],check=True,capture_output=True)
        self.config['analysis']['max_extract_bytes']=1024**2
        with self.assertRaisesRegex(InputError,'EXTRACT_LIMIT_EXCEEDED'):
            Image(image,self.workspace,self.tools,'too-large')
        self.assertFalse((self.workspace/'too-large').exists())
        self.config['analysis']['max_extract_bytes']=4*1024**2
        good=Image(image,self.workspace,self.tools,'admitted')
        self.assertEqual((good.root/'payload').stat().st_size,2*1024**2)
        self.config['analysis']['max_extract_files']=0
        with self.assertRaisesRegex(InputError,'EXTRACT_LIMIT_EXCEEDED'):good._check_extracted_limits(self.tools)

    def test_b5_snapshot_metadata_keeps_multiple_cached_profiles(self):
        sources={'baseline':[],'candidate':[],'snapshot_metadata':{'baseline':{},'candidate':{}}}
        for side in ('baseline','candidate'):
            for profile in ('alpha','beta'):
                parent=self.base/(side+profile);parent.mkdir()
                path=parent/'archive.tar.gz'
                with tarfile.open(path,'w:gz') as out:
                    info=tarfile.TarInfo('etc/config');info.size=1;out.addfile(info,io.BytesIO(b'x'))
                source=str(path);sources[side].append(source)
                sources['snapshot_metadata'][side][source]=dict(source=source,profile=profile,
                    snapshot={'snapshot_id':side},sha256=__import__('hashlib').sha256(path.read_bytes()).hexdigest())
        plan=release_plan.create(sources,self.base/'plan',self.base)
        self.assertEqual([p['profile'] for p in plan['pairs']],['alpha','beta'])

    def test_a1_ledger_write_failure_is_exit_three(self):
        from tizen_compat import main
        from compat.core import write_json
        from test_artifact_integrity import flip_crc
        for side in ('baseline','candidate'):
            write_json(self.output/(side+'-manifest.json.gz'),self.blank())
        target=self.base/'replay';replace=Path.replace
        def corrupt(staging,path):
            result=replace(staging,path)
            if path.name==artifacts.INTEGRITY_FILE:flip_crc(path)
            return result
        with patch.object(Path,'replace',corrupt),redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):
            code=main(['--reuse',str(self.output),'--output',str(target)])
        self.assertEqual(code,3)
        summary=json.loads((target/'run-summary.json').read_text())
        self.assertEqual(summary['report_status'],'INCOMPLETE')
        self.assertEqual(summary['errors'][0]['reason_code'],'ARTIFACT_INTEGRITY_FAILED')
