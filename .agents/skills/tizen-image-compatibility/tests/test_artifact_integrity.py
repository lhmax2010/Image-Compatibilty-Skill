"""Compressed report publication, failure receipts, and read-only manifest reuse."""
from contextlib import redirect_stderr, redirect_stdout
import gzip
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import stat
from unittest.mock import patch

from test_framework import Environment
from compat.artifacts import ArtifactIntegrityError, record_report_artifact, load_integrity
from compat.core import read_manifest, write_json
from tizen_compat import main
import compat_workflow


def flip_crc(path):
    with path.open('r+b') as stream:
        stream.seek(-8, 2)
        original = stream.read(1)
        stream.seek(-1, 1)
        stream.write(bytes((original[0] ^ 1,)))


class ArtifactTests(Environment):
    def assert_record(self, path, record):
        stored = path.read_bytes()
        self.assertEqual(record['sha256'], sha256(stored).hexdigest())
        if path.suffix == '.csv':
            self.assertEqual(record['bytes'], len(stored))
            return
        self.assertEqual(record['compressed_bytes'], len(stored))
        self.assertEqual(record['uncompressed_bytes'], len(gzip.decompress(stored)))
        self.assertIs(record['crc_ok'], True)

    def test_plain_sidecar_hash_detects_changed_bytes(self):
        path = self.output/'resource-summary.csv'
        path.write_bytes(b'key,value\nfile,10\n')
        record = record_report_artifact(path)
        self.assert_record(path,record)
        path.write_bytes(b'key,value\nfile,20\n')
        with self.assertRaises(ArtifactIntegrityError):
            record_report_artifact(path,expected=record)

    def fixture(self):
        for side in ('baseline', 'candidate'):
            write_json(self.output / f'{side}-manifest.json.gz', self.blank(), compact=True)

    def invoke(self, output, *args):
        log = io.StringIO()
        with redirect_stderr(log), redirect_stdout(io.StringIO()):
            code = main([*args, '--output', str(output)])
        receipt = json.loads((output/'run-summary.json').read_text())
        self.assertNotIn('Traceback', log.getvalue())
        return code, receipt, log.getvalue()

    def test_durability_order(self):
        path = self.output/'coverage-details.json.gz'
        events = []
        sync, replace = os.fsync, Path.replace

        def sync_and_record(fd):
            events.append('directory' if stat.S_ISDIR(os.fstat(fd).st_mode) else 'file')
            sync(fd)

        def replace_and_record(staging, destination):
            events.append('replace')
            return replace(staging, destination)

        with patch('compat.artifacts.os.fsync',sync_and_record), patch.object(Path,'replace',replace_and_record):
            record = write_json(path, {'abi':[]})
        self.assertEqual(events,['file','replace','directory'])
        self.assertEqual(record['kind'],'coverage_details')
        self.assert_record(path,record)

    def test_workflow_summary_can_read_an_artifact_ledger_over_256_kib(self):
        receipt = {'schema':'tizen-compat-summary/1','artifact_integrity':{
            f'evidence/{i:064x}.txt.gz':{'sha256':'0'*64,'compressed_bytes':24,
                                        'uncompressed_bytes':4,'crc_ok':True}
            for i in range(2048)}}
        (self.output/'run-summary.json').write_text(json.dumps(receipt))
        with redirect_stdout(io.StringIO()) as result:
            self.assertEqual(compat_workflow.main(['summary','--output',str(self.output),'--full']),0)
        self.assertEqual(json.loads(result.getvalue()),receipt)

    def test_written_manifest_crc_fault_retries_once_then_succeeds(self):
        self.fixture()
        output = self.base/'retry'
        replace = Path.replace
        calls = []
        target = output/'baseline-manifest.json.gz'

        def publish(staged, path):
            dest = replace(staged, path)
            if path == target:
                calls.append(dest)
                if len(calls) == 1:
                    flip_crc(dest)
            return dest

        with patch.object(Path,'replace',publish):
            code, receipt, _ = self.invoke(output,'--reuse',str(self.output))
        self.assertIn(code,(0,1))
        # This rootfs replay checkpoints and subsequently publishes its final manifest.
        self.assertEqual(len(calls),3)
        for relative, record in load_integrity(output,receipt['artifact_integrity']).items():
            self.assert_record(output/relative, record)
        self.assertIn('baseline-manifest.json.gz',load_integrity(output,receipt['artifact_integrity']))

    def test_persistent_flip_stops_after_second_publication(self):
        self.fixture()
        output = self.base/'persistent'
        target = output/'baseline-manifest.json.gz'
        replace = Path.replace
        calls = []

        def publish(staged, path):
            dest = replace(staged, path)
            if path == target:
                calls.append(dest)
                flip_crc(dest)
            return dest

        with patch.object(Path,'replace',publish):
            code, receipt, log = self.invoke(output,'--reuse',str(self.output))
        self.assertEqual((code,len(calls)),(3,2))
        self.assertIn('ARTIFACT_INTEGRITY_FAILED: baseline_manifest',log)
        self.assertFalse(receipt['manifests_reusable'])
        self.assertEqual(receipt['errors'][0]['artifact_kind'],'baseline_manifest')
        self.assertIs(load_integrity(output,receipt['artifact_integrity'])[target.name]['crc_ok'],False)

    def test_reuse_rejects_crc_valid_replacement_and_bad_gzip_families(self):
        self.fixture()
        for relative, kind in (('baseline-manifest.json.gz','baseline_manifest'),
                               ('candidate-manifest.json.gz','candidate_manifest'),
                               ('coverage-details.json.gz','coverage_details'),
                               (f"evidence/{sha256(b'fixture').hexdigest()}.txt.gz",'evidence')):
            with self.subTest(kind=kind):
                path = self.output/relative
                existing = path.read_bytes() if path.is_file() else None
                path.parent.mkdir(exist_ok=True)
                if existing is None:
                    path.write_bytes(gzip.compress(b'fixture'))
                flip_crc(path)
                before = path.read_bytes()
                code, receipt, log = self.invoke(self.base/kind,'--reuse',str(self.output))
                self.assertEqual(code,3)
                self.assertEqual(receipt['failed_stage'],'reuse_integrity')
                self.assertEqual(receipt['errors'][0]['reason_code'],'ARTIFACT_INTEGRITY_FAILED')
                self.assertEqual(receipt['errors'][0]['artifact_kind'],kind)
                self.assertIn('ARTIFACT_INTEGRITY_FAILED',log)
                self.assertEqual(path.read_bytes(),before)
                if existing is not None:
                    path.write_bytes(existing)
                else:
                    path.unlink()

        path = self.output/'baseline-manifest.json.gz'
        original = path.read_bytes()
        payload = gzip.decompress(original)
        record = {'sha256':sha256(original).hexdigest(),'compressed_bytes':len(original),
                  'uncompressed_bytes':len(payload),'crc_ok':True}
        (self.output/'run-summary.json').write_text(json.dumps({'artifact_integrity':{path.name:record}}))
        path.write_bytes(gzip.compress(payload+b'\n'))
        code, receipt, _ = self.invoke(self.base/'valid-crc','--reuse',str(self.output))
        self.assertEqual(code,3)
        self.assertIn('recorded integrity mismatch',receipt['errors'][0]['reason'])

    def test_explicit_manifest_and_workflow_use_the_same_error(self):
        self.fixture()
        baseline = self.output/'baseline-manifest.json.gz'
        candidate = self.output/'candidate-manifest.json.gz'
        baseline.write_bytes(baseline.read_bytes()[:-5])
        with self.assertRaises(ArtifactIntegrityError):
            read_manifest(baseline)
        code, _, _ = self.invoke(self.base/'direct','--baseline-manifest',str(baseline),
                                  '--candidate-manifest',str(candidate))
        self.assertEqual(code,3)
        config = self.base/'workflow.json'
        config.write_text(json.dumps(dict(baseline_manifest=str(baseline),candidate_manifest=str(candidate),
                                         output=str(self.base/'workflow-reuse'))))
        with redirect_stderr(io.StringIO()):
            self.assertEqual(compat_workflow.main(['run','--config',str(config)]),3)
