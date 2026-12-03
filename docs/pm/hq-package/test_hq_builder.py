"""Acceptance controls for the distribution-only source substitutions and guards."""
from contextlib import redirect_stdout
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from io import StringIO
from ipaddress import IPv4Address
from pathlib import Path
from socket import INADDR_LOOPBACK
import sys
import tempfile
from threading import Thread
import types
import unittest
from unittest.mock import patch

import build_hq_package as builder


class DeliveryTests(unittest.TestCase):
    def test_rejected_inputs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for value in (str(IPv4Address(INADDR_LOOPBACK))+'.', '/ho'+'me/sample/file',
                          'private-host', 'private-repo', 'private-org', 'docs'+'/pm'):
                with self.subTest(value=value):
                    (root/'sample.txt').write_text(value)
                    with self.assertRaisesRegex(ValueError,'Disclosure guard'):
                        builder.guard(root, {'private-host','private-repo','private-org','docs'+'/pm'})
            (root/'sample.txt').write_text('A synthetic observation')
            builder.guard(root, set())

    def test_source_and_packaged_loopback_behavior(self):
        skill = Path(builder.SOURCE).resolve()
        sys.path.insert(0, str(skill/'scripts'))
        self.addCleanup(sys.path.remove, str(skill/'scripts'))
        from compat import report_browser, report_enhance
        addr = str(IPv4Address(INADDR_LOOPBACK))
        for source, name in ((report_browser,'report_browser'), (report_enhance,'report_enhance')):
            path = 'scripts/compat/'+name+'.py'
            staged = types.ModuleType('compat.'+name)
            staged.__package__ = 'compat'
            staged.__file__ = str(skill/path)
            exec(compile(builder.neutral_addresses(path,(skill/path).read_bytes()),path,'exec'),staged.__dict__)
            self.assertEqual(staged._HQ_LOOPBACK, addr)
            with tempfile.TemporaryDirectory() as temp:
                output = Path(temp)
                if name == 'report_enhance':
                    data = dict(notice='',original_overall='',original_verification='',finding_count=0,
                                status_counts={},images={},linking={},source_directory='fixture')
                    source.assets(output,data)
                    expected = (output/'README.md').read_bytes()
                    staged.assets(output,data)
                    self.assertEqual(expected,(output/'README.md').read_bytes())
                    self.assertIn(f'http://{addr}:8765/'.encode(), expected)
                    continue
                (output/'index.html').write_text('fixture')
                for module in (source, staged):
                    browser = module.ReportBrowser.__new__(module.ReportBrowser)
                    browser.output, browser.impact, browser.history = output, None, None
                    with ThreadingHTTPServer((addr,0),browser.handler()) as server:
                        worker = Thread(target=server.serve_forever, daemon=True)
                        worker.start()
                        try:
                            for host, status in ((addr,200),('localhost',200),('invalid',403)):
                                conn = HTTPConnection(*server.server_address, timeout=3)
                                try:
                                    conn.request('GET','/',headers={'Host':host})
                                    self.assertEqual(conn.getresponse().status,status)
                                finally:
                                    conn.close()
                        finally:
                            server.shutdown()
                            worker.join()
                    buffer = StringIO()
                    with patch.object(module,'ReportBrowser',return_value=browser), \
                         patch.object(module,'ThreadingHTTPServer') as factory, redirect_stdout(buffer):
                        factory.return_value.server_port=12345
                        module.serve(output,0,impact='fixture',history='fixture')
                    self.assertEqual(factory.call_args.args[0],(addr,0))
                    urls = [line.split()[-1] for line in buffer.getvalue().splitlines()]
                    self.assertEqual(urls,[f'http://{addr}:12345/'+suffix for suffix in ('','impact','history')])
