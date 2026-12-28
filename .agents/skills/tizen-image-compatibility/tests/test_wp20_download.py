"""Real loopback HTTP concurrency; no external servers or target execution."""
import copy,gzip,hashlib,json,tempfile,threading,time,unittest
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from unittest.mock import patch
from test_framework import SKILL
from compat.core import DEFAULTS,InputError,validate_config
from compat.repository_download import acquire_many
from compat.snapshot import DownloadBudget,SnapshotError

class ParallelDownloadTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.base=Path(temp.name)
        self.config=copy.deepcopy(DEFAULTS);self.config['snapshot'].update(http_allowed_hosts=['127.0.0.1'],retries=0,backoff_seconds=0)
        self.files={};self.calls=[];self.active=0;self.peak=0;self.sides=set();self.lock=threading.Lock();self.barrier=threading.Event();self.fail=None
        for side in ('baseline','candidate'):
            rows=[]
            for n in range(2):
                name=f'{n}.rpm';data=(side+str(n)).encode()*100;self.files[f'/{side}/packages/noarch/{name}']=data
                rows.append(f'<package><checksum type="sha256">{hashlib.sha256(data).hexdigest()}</checksum><size package="{len(data)}"/><location href="packages/noarch/{name}"/></package>')
            primary=gzip.compress(('<metadata>'+''.join(rows)+'</metadata>').encode(),mtime=0)
            self.files[f'/{side}/repodata/primary.xml.gz']=primary
            self.files[f'/{side}/repodata/repomd.xml']=(f'<repomd><data type="primary"><location href="repodata/primary.xml.gz"/><checksum type="sha256">{hashlib.sha256(primary).hexdigest()}</checksum></data></repomd>').encode()
        owner=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_GET(self):
                with owner.lock:owner.calls.append(self.path)
                data=owner.files.get(self.path)
                if data is None or self.path==owner.fail:self.send_response(500);self.end_headers();return
                rpm=self.path.endswith('.rpm')
                if rpm:
                    with owner.lock:
                        owner.active+=1;owner.peak=max(owner.peak,owner.active);owner.sides.add(self.path.split('/')[1])
                        if len(owner.sides)==2:owner.barrier.set()
                    owner.barrier.wait(3);time.sleep(.04 if '/0.rpm' in self.path else .005)
                try:
                    self.send_response(200);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
                finally:
                    if rpm:
                        with owner.lock:owner.active-=1
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler);self.addCleanup(self.server.server_close);self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever,daemon=True).start();self.url=f'http://127.0.0.1:{self.server.server_port}'
    def run_pair(self,name):return acquire_many({side:self.url+'/'+side+'/' for side in ('baseline','candidate')},self.base/name,self.config)
    def test_shared_pool_crosses_sides_but_observation_order_is_stable(self):
        import compat.repository_download as module
        original=module.ThreadPoolExecutor;created=[]
        def executor(**kw):created.append(kw['max_workers']);return original(**kw)
        signatures=[]
        with patch.object(module,'ThreadPoolExecutor',side_effect=executor),patch.object(module,'verify_signature',side_effect=lambda path,*a:(signatures.append((path.name,path.parent.name)) or {'status':'NOT_REQUESTED_NO_KEYS'})):
            self.run_pair('one')
        self.assertEqual(created,[4]);self.assertGreater(self.peak,1);self.assertLessEqual(self.peak,4);self.assertTrue(self.barrier.is_set())
        for side in ('baseline','candidate'):
            work=self.base/'one'/side
            journal=[json.loads(line) for line in (work/'requests.jsonl').read_text().splitlines()]
            self.assertEqual([r['url'].split('/')[-1] for r in journal],['repomd.xml','primary.xml.gz','0.rpm','1.rpm'])
            receipt=json.loads((work/'repository-source.json').read_text());self.assertEqual([r['location'].split('/')[-1] for r in receipt['artifacts']],['0.rpm','1.rpm'])
        self.assertEqual([v[0] for v in signatures],['0.rpm','1.rpm']*2)
        first_rpm=next(i for i,v in enumerate(self.calls) if v.endswith('.rpm'))
        self.assertTrue(all(self.calls.index('/'+s+'/repodata/primary.xml.gz')<first_rpm for s in ('baseline','candidate')))
    def test_one_package_failure_never_publishes_complete_receipts(self):
        self.fail='/candidate/packages/noarch/0.rpm'
        with self.assertRaises(SnapshotError) as caught:self.run_pair('failed')
        self.assertEqual(caught.exception.code,'REPOSITORY_HTTP_ERROR')
        self.assertFalse(list((self.base/'failed').rglob('repository-source.json')))
        actual=sum(v.endswith('.rpm') for v in self.calls)
        recorded=sum(json.loads(line)['url'].endswith('.rpm') for p in (self.base/'failed').rglob('requests.jsonl') for line in p.read_text().splitlines())
        self.assertEqual(recorded,actual)
    def test_metadata_failure_still_sends_zero_package_requests(self):
        self.fail='/candidate/repodata/primary.xml.gz'
        with self.assertRaises(SnapshotError):self.run_pair('preflight')
        self.assertFalse(any(v.endswith('.rpm') for v in self.calls))
    def test_worker_configuration_and_shared_retry_byte_budget_are_bounded(self):
        self.assertEqual(DEFAULTS['download']['workers'],4)
        for value in (0,17,True,1.5):
            config=copy.deepcopy(self.config);config['download']['workers']=value
            with self.assertRaises(InputError):validate_config(config)
        budget=DownloadBudget(10)
        with budget.reserve(9) as (n,used):self.assertEqual(n,9);used[0]=7
        with budget.reserve(9) as (n,used):self.assertEqual(n,3);used[0]=3
        with self.assertRaises(SnapshotError) as caught:
            with budget.reserve(1):pass
        self.assertEqual(caught.exception.code,'DOWNLOAD_BUDGET')

    def test_repository_deadline_keeps_the_specific_timeout_code(self):
        from compat.repository_download import repository_operation
        @repository_operation
        def timed():raise SnapshotError('DOWNLOAD_TIMEOUT','Synthetic absolute deadline')
        with self.assertRaises(SnapshotError) as caught:timed()
        self.assertEqual(caught.exception.code,'DOWNLOAD_TIMEOUT')
