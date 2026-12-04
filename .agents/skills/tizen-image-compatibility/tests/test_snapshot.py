"""Loopback-only synthetic snapshot discovery, download and handoff."""
from collections import Counter
import copy
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
from pathlib import Path
import tarfile
import tempfile
import threading
import unittest
from unittest.mock import patch

from test_framework import SKILL
from compat.core import DEFAULTS, InputError
from compat.snapshot import Client, SnapshotError, plan, batch, cached, download, sources_for
from compat.release_plan import create

P = 'tizen-headless-armv7l'
Q = 'tizen-headless-aarch64'


def archive(text):
    out = io.BytesIO()
    with tarfile.open(fileobj=out,mode='w:gz') as tar:
        info = tarfile.TarInfo('etc/config')
        info.size = len(text)
        tar.addfile(info,io.BytesIO(text))
    return out.getvalue()


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.files, self.calls, self.modes = {},[],{}
        fixture = self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):
                pass

            def do_HEAD(self):
                self.handle_file(True)

            def do_GET(self):
                self.handle_file(False)

            def handle_file(self,head):
                path = self.path
                call = dict(method=self.command,path=path,range=self.headers.get('Range'),
                            if_range=self.headers.get('If-Range'))
                fixture.calls.append(call)
                if path=='/redirect':
                    self.send_response(302)
                    self.send_header('Location',fixture.url.replace('127.0.0.1','127.0.0.2')+'/target')
                    self.end_headers()
                    return
                if path not in fixture.files:
                    self.send_response(404);self.end_headers();return
                data = fixture.files[path]
                mode = fixture.modes.get(path,'')
                offset = int(call['range'].split('=')[1].split('-')[0]) if call['range'] else 0
                version = '"new"' if mode=='changed' and offset else '"old"'
                if mode=='error':
                    self.send_response(500);self.end_headers();return
                ranged = offset and mode!='ignored'
                self.send_response(206 if ranged else 200)
                self.send_header('Content-Length',str(len(data)-offset if ranged else len(data)))
                self.send_header('ETag',version)
                if ranged:self.send_header('Content-Range',f'bytes {offset}-{len(data)-1}/{len(data)}')
                self.end_headers()
                if head:return
                gets = sum(c['path']==path and c['method']=='GET' for c in fixture.calls)
                if mode=='interrupt' and gets==1:
                    self.wfile.write(data[:len(data)//2]);self.wfile.flush()
                    self.close_connection=True
                    return
                self.wfile.write(data[offset:] if ranged else data)
        self.server = ThreadingHTTPServer(('127.0.0.1',0),Handler)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever,daemon=True).start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'
        self.config = copy.deepcopy(DEFAULTS)
        self.config['snapshot'].update(allowed_hosts=['127.0.0.1'],allow_http_loopback=True,
                                       retries=1,backoff_seconds=0)
        self.work = self.base/'work'
        self.output = self.base/'plan'
        for side in ('baseline','candidate'):
            self.add_side(side,[P])
            self.add_archive(side,P)

    def add_side(self,side,profiles):
        self.files[f'/{side}/images/standard/'] = ('<a href="../">parent</a>'+
            ''.join(f'<a href="{p}/">{p}</a>' for p in profiles)).encode()

    def add_archive(self,side,profile):
        directory=f'/{side}/images/standard/{profile}/'
        data=archive((side+profile).encode())
        name=f'{side}_{profile}.tar.gz'
        self.files[directory+name]=data
        self.files[directory+'SHA256SUMS']=(hashlib.sha256(data).hexdigest()+'  '+name+'\n').encode()
        self.files[directory+'manifest.json']=b'{}'
        return directory+name

    def planning(self, candidate=True, profiles=None):
        return plan(self.url+'/baseline/',self.url+'/candidate/' if candidate else None,
                    self.output,self.work,self.config,profiles)

    def test_pairing_and_plan_has_no_archive_get(self):
        data=self.planning()
        self.assertEqual(data['pairs'][0]['status'],'PAIRED')
        self.assertEqual(data['pairs'][0]['architecture'],'armv7l')
        self.assertTrue(data['space_sufficient'])
        self.assertTrue(data['download_bytes']>0)
        self.assertTrue(all(c['method']=='HEAD' for c in self.calls if c['path'].endswith('.tar.gz')))
        self.assertTrue(all(set(('url','method','status','bytes','seconds','started_at'))<=r.keys() for r in data['requests']))
        self.assertEqual(len((self.output/'requests.jsonl').read_text().splitlines()),len(data['requests']))

    def test_empty_snapshot_cannot_succeed_as_an_empty_batch(self):
        self.add_side('baseline',[]);self.add_side('candidate',[])
        with self.assertRaisesRegex(InputError,'contains no profiles'):
            self.planning()
        self.assertFalse((self.output/'plan.json').exists())

    def test_one_side_subset_and_only_in_candidate(self):
        data=self.planning(False,profiles=P)
        self.assertEqual(data['pairs'][0]['status'],'ONLY_IN_BASELINE')
        self.output=self.base/'subset'
        self.add_side('candidate',[Q]);self.add_archive('candidate',Q)
        data=self.planning()
        self.assertEqual({r['profile']:r['status'] for r in data['pairs']},
                         {P:'ONLY_IN_BASELINE',Q:'ONLY_IN_CANDIDATE'})

    def test_profile_failure_statuses(self):
        for case,expected in [('none','NO_ARCHIVE'),('missing','CHECKSUM_MISSING'),
                              ('entry','CHECKSUM_ENTRY_MISSING'),('multiple','MULTIPLE_ARCHIVES'),
                              ('unsafe','NAME_REJECTED'),('http','HTTP_ERROR')]:
            with self.subTest(case=case):
                path=self.add_archive('candidate',P)
                sums=path.rsplit('/',1)[0]+'/SHA256SUMS'
                if case=='none':
                    self.files.pop(path);self.files.pop(sums)
                elif case=='missing':self.files.pop(sums)
                elif case=='entry':self.files[sums]=b'0'*64+b'  another.packages\n'
                elif case=='multiple':self.files[sums]+=b'0'*64+b'  extra.tar.gz\n'
                elif case=='http':self.modes[sums]='error'
                else:self.files[sums]=b'0'*64+b'  ../escape.tar.gz\n'
                self.output=self.base/case
                self.assertEqual(self.planning()['pairs'][0]['status'],expected)

    def test_reject_directory_paths_and_control_names(self):
        self.add_side('candidate',[P,'../../escape','bad%2Fname','bad%0Aname'])
        data=self.planning()
        self.assertEqual(Counter(r['status'] for r in data['pairs']),
                         Counter(PAIRED=1,NAME_REJECTED=3))

    def test_https_rewrite_and_cross_host_redirect(self):
        public=Client(DEFAULTS,self.base/'public.log')
        self.assertEqual(public.url('http://download.tizen.org/fixture/'),
                         'https://download.tizen.org/fixture/')
        self.assertEqual(public.url('http://download.tizen.org:80/fixture/'),
                         'https://download.tizen.org/fixture/')
        for value in ('http://user:pass@127.0.0.1:8080','user:pass@127.0.0.1:8080'):
            with patch('compat.snapshot.getproxies',return_value={'https':value}):
                with self.assertRaisesRegex(InputError,'Credential-bearing proxies'):
                    Client(self.config,self.base/'proxy.log')
        for url in ('https://user@download.tizen.org/x','https://download.tizen.org/../x',
                    'https://127.0.0.2/x'):
            with self.assertRaises(SnapshotError):public.url(url)
        client=Client(self.config,self.base/'redirect.log')
        with self.assertRaises(SnapshotError):client.metadata(self.url+'/redirect')
        self.assertEqual(client.requests[0]['status'],302)
        self.assertEqual(len(self.calls),1)

    def test_interrupted_download_resumes_and_cache_has_no_body_get(self):
        data=self.planning()
        entry=data['pairs'][0]['inputs']['baseline']
        self.modes[entry['archive_url'].removeprefix(self.url)]='interrupt'
        client=Client(self.config,self.base/'download.log')
        path,action=download(client,entry,Path(data['cache']))
        self.assertEqual(action,'DOWNLOADED')
        calls=[c for c in self.calls if c['path'].endswith(entry['name']) and c['method']=='GET']
        self.assertEqual(len(calls),2)
        self.assertTrue(calls[1]['range'])
        self.assertEqual(calls[1]['if_range'],'"old"')
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),entry['sha256'])
        before=len(self.calls)
        self.assertEqual(download(client,entry,Path(data['cache']))[1],'REUSED')
        self.assertEqual(len(self.calls),before)

    def test_ignored_range_and_changed_validator_restart(self):
        for mode in ('ignored','changed'):
            self.work=self.base/mode;self.output=self.base/(mode+'-plan')
            data=self.planning();entry=data['pairs'][0]['inputs']['baseline']
            folder=Path(data['cache'])/entry['sha256'];folder.mkdir()
            body=self.files[entry['archive_url'].removeprefix(self.url)]
            (folder/'archive.tar.gz.part').write_bytes(body[:10])
            (folder/'partial.json').write_text(json.dumps(dict(sha256=entry['sha256'],url=entry['archive_url'],etag='"old"')))
            self.modes[entry['archive_url'].removeprefix(self.url)]=mode
            path,_=download(Client(self.config,self.base/(mode+'.log')),entry,Path(data['cache']))
            self.assertEqual(path.read_bytes(),body)
            if mode=='changed':
                self.assertIsNone(self.calls[-1]['range'])

    def test_checksum_retries_once_and_other_pairs_complete(self):
        self.add_side('baseline',[P,Q]);self.add_side('candidate',[P,Q])
        self.add_archive('baseline',Q);self.add_archive('candidate',Q)
        data=self.planning()
        bad=data['pairs'][0]['inputs']['baseline']
        path=bad['archive_url'].removeprefix(self.url)
        self.files[path]=b'x'*bad['bytes']
        with patch('compat.release_plan.create',return_value={}),patch('compat.release_batch.batch',return_value={}):
            result=batch(data,self.base/'batch',self.config)
        self.assertEqual(sum(c['path']==path and c['method']=='GET' for c in self.calls),2)
        self.assertEqual(result['failed'][0]['reason'],'CHECKSUM_MISMATCH')
        self.assertEqual(len(result['downloads']),2)
        self.assertFalse((Path(data['cache'])/bad['sha256']/'archive.tar.gz.part').exists())

    def test_space_refusal_budget_and_cache_validation(self):
        data=self.planning()
        with patch('compat.snapshot.shutil.disk_usage') as disk:
            disk.return_value.free=1
            with self.assertRaisesRegex(InputError,'Insufficient download space'):
                batch(data,self.base/'low',self.config)
        result=batch(data,self.base/'limited',self.config,max_download_bytes=1)
        self.assertEqual(result['failed'][0]['reason'],'DOWNLOAD_BUDGET')
        self.assertEqual(result['download_bytes'],0)
        self.assertFalse(any(c['method']=='GET' and c['path'].endswith('.tar.gz') for c in self.calls))

    def test_byte_budget_admits_a_smaller_complete_pair(self):
        self.add_side('baseline',[P,Q]);self.add_side('candidate',[P,Q])
        self.add_archive('baseline',Q);self.add_archive('candidate',Q)
        data=self.planning()
        needed=sum(e['bytes'] for e in data['pairs'][0]['inputs'].values())
        with patch('compat.snapshot.shutil.disk_usage') as disk, \
             patch('compat.release_plan.create',return_value={}), \
             patch('compat.release_batch.batch',return_value={}):
            disk.return_value.free=needed+1
            result=batch(data,self.base/'budget',self.config,max_download_bytes=needed)
        self.assertEqual(result['download_bytes'],needed)
        self.assertEqual(len(result['downloads']),2)
        self.assertEqual(result['failed'][0]['reason'],'DOWNLOAD_BUDGET')

    def test_sources_export_round_trips_to_existing_batch(self):
        data=self.planning()
        for entry in data['pairs'][0]['inputs'].values():
            download(Client(self.config,self.base/'get.log'),entry,Path(data['cache']))
        sources=sources_for(data['pairs'],Path(data['cache']))
        normal=create(sources,self.base/'local-plan',self.base,engine_config=None)
        self.assertEqual(normal['pairs'][0]['status'],'READY')
        from compat.release_batch import batch as existing_batch
        # Execute the original static-only controller on the safely extracted synthetic rootfs.
        result=existing_batch(normal,self.base/'existing-batch')
        self.assertEqual(result['totals']['reports'],1)
        report=self.base/'existing-batch'/result['pairs'][0]['report']
        summary=json.loads((report.parent/'run-summary.json').read_text())
        self.assertEqual(summary['provenance']['snapshots']['baseline']['snapshot_id'],'baseline')
