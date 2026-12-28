"""Trickled loopback bodies must not reset the absolute request deadline."""
import copy,hashlib,tempfile,threading,time,unittest
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from test_framework import SKILL
from compat.core import DEFAULTS
from compat.snapshot import Client,SnapshotError,download

class AbsoluteDeadlineTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.base=Path(temp.name)
        self.config=copy.deepcopy(DEFAULTS);self.config['snapshot'].update(http_allowed_hosts=['127.0.0.1'],timeout_seconds=.2,download_timeout_seconds=.2,retries=2,backoff_seconds=0)
        self.payload=b'x'*128;self.calls=[];owner=self;self.stop=threading.Event();self.addCleanup(self.stop.set)
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_GET(self):
                owner.calls.append(self.path);self.send_response(200);self.send_header('Content-Length',str(len(owner.payload)));self.end_headers()
                try:
                    for value in owner.payload:
                        self.wfile.write(bytes([value]));self.wfile.flush()
                        if owner.stop.wait(.025):break
                except (BrokenPipeError,ConnectionResetError):pass
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler);self.addCleanup(self.server.server_close);self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever,daemon=True).start();self.url=f'http://127.0.0.1:{self.server.server_port}/slow'
    def test_continuously_sending_metadata_obeys_absolute_deadline(self):
        client=Client(self.config,self.base/'requests.jsonl');started=time.monotonic()
        with self.assertRaises(SnapshotError) as caught:client.metadata(self.url)
        self.assertEqual(caught.exception.code,'DOWNLOAD_TIMEOUT');self.assertLess(time.monotonic()-started,1)
    def test_package_deadline_is_not_retried_or_published(self):
        client=Client(self.config,self.base/'requests.jsonl');entry={'status':'AVAILABLE','sha256':hashlib.sha256(self.payload).hexdigest(),'archive_url':self.url,'bytes':len(self.payload)}
        started=time.monotonic()
        with self.assertRaises(SnapshotError) as caught:download(client,entry,self.base/'cache')
        self.assertEqual(caught.exception.code,'DOWNLOAD_TIMEOUT');self.assertLess(time.monotonic()-started,1)
        self.assertEqual(len(self.calls),1);self.assertFalse(list((self.base/'cache').rglob('archive.tar.gz')))
    def test_exhausted_deadline_does_not_read_a_body(self):
        from unittest.mock import Mock
        client=Client(self.config,self.base/'requests.jsonl');reply=Mock()
        with self.assertRaises(SnapshotError):client.read_body(reply,1,time.monotonic()-1)
        reply.read.assert_not_called();reply.read1.assert_not_called()
