"""Report-scoped deferred durability; host synthetic inputs only."""
from contextlib import redirect_stderr, redirect_stdout
import copy, errno, hashlib, io, json, os, stat, subprocess, sys
from pathlib import Path
from unittest.mock import patch
from test_framework import Environment
from compat import artifacts
from compat.core import Tools, write_json
from tizen_compat import main


class ArtifactBatchTests(Environment):
    def batch(self, root=None):
        root = root or self.output
        root.mkdir(exist_ok=True)
        return Tools(root, copy.deepcopy(self.tools.config), compress_evidence=True, batch_evidence=True).artifact_integrity

    def write(self, root, records, count=3):
        for i in range(count):
            payload = (json.dumps({'synthetic':i},sort_keys=True,separators=(',',':'))+'\n').encode()
            name = 'structure/' + hashlib.sha256(payload).hexdigest() + '.json.gz'
            write_json(root/name, {'synthetic': i}, compact=True, artifacts=records, relative=name)

    def test_evidence_files_defer_individual_fsync(self):
        records = self.batch()
        with patch('compat.artifacts.os.fsync', wraps=os.fsync) as sync:
            self.write(self.output, records, 12)
        self.assertEqual(sync.call_count, 0)
        self.assertFalse((self.output/artifacts.INTEGRITY_FILE).exists())

    def test_legacy_and_batch_evidence_and_ledger_bytes_are_identical(self):
        legacy = self.base/'legacy'; legacy.mkdir(); old = {}
        records = self.batch()
        self.write(legacy, old); self.write(self.output, records)
        old_pointer = artifacts.publish_integrity(legacy, old)
        pointer = artifacts.publish_integrity(self.output, records)
        self.assertEqual(old_pointer, pointer)
        self.assertEqual(old, records)
        for name in [*old, artifacts.INTEGRITY_FILE]:
            self.assertEqual((legacy/name).read_bytes(), (self.output/name).read_bytes())
        artifacts.reuse_integrity([legacy/'baseline-manifest.json.gz'])

    def test_crash_before_publication_is_incomplete_to_existing_reader(self):
        records = self.batch(); self.write(self.output, records)
        summary = json.loads((self.output/'run-summary.json').read_text())
        self.assertNotEqual(summary['report_status'], 'COMPLETE')
        self.assertFalse((self.output/artifacts.INTEGRITY_FILE).exists())
        with self.assertRaises(artifacts.ArtifactIntegrityError):
            artifacts.reuse_integrity([self.output/'baseline-manifest.json.gz'])

    def test_sync_failure_is_sticky_and_never_publishes_ledger(self):
        records = self.batch(); self.write(self.output, records)
        with patch('compat.artifacts.sync_filesystem', side_effect=OSError(5, 'synthetic sync failure')) as sync:
            for _ in range(2):
                with self.assertRaises(artifacts.ArtifactIntegrityError):
                    artifacts.publish_integrity(self.output, records)
            self.assertEqual(sync.call_count, 1)
        self.assertFalse((self.output/artifacts.INTEGRITY_FILE).exists())
        with self.assertRaises(artifacts.ArtifactIntegrityError):
            artifacts.reuse_integrity([self.output/'baseline-manifest.json.gz'])

    def test_abrupt_host_process_exit_leaves_existing_reader_blocked(self):
        scripts=Path(__file__).resolve().parents[1]/'scripts'
        code = '''import os,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from compat.core import Tools,DEFAULTS,write_json
root=Path(sys.argv[2]); tools=Tools(root,DEFAULTS,compress_evidence=True,batch_evidence=True)
write_json(root/'baseline-manifest.json.gz',{'synthetic':1},artifacts=tools.artifact_integrity)
os._exit(17)
'''
        child=subprocess.run([sys.executable,'-B','-c',code,str(scripts),str(self.output)],
                             stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
        self.assertEqual(child.returncode,17,child.stderr.decode())
        self.assertTrue((self.output/'baseline-manifest.json.gz').is_file())
        self.assertFalse((self.output/artifacts.INTEGRITY_FILE).exists())
        with self.assertRaises(artifacts.ArtifactIntegrityError):
            artifacts.reuse_integrity([self.output/'baseline-manifest.json.gz'])
        root=self.base/'interrupted'; records=self.batch(root); self.write(root,records)
        with patch('compat.artifacts.sync_filesystem',side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):artifacts.publish_integrity(root,records)
        with self.assertRaises(artifacts.ArtifactIntegrityError):artifacts.publish_integrity(root,records)
        self.assertFalse((root/artifacts.INTEGRITY_FILE).exists())

    def test_syncfs_unavailability_is_distinct_from_io_failure(self):
        with patch.object(os,'syncfs',side_effect=OSError(errno.ENOSYS,'synthetic'),create=True):
            self.assertFalse(artifacts.sync_filesystem(1))
        with patch.object(os,'syncfs',side_effect=OSError(errno.EIO,'synthetic'),create=True):
            with self.assertRaises(OSError):artifacts.sync_filesystem(1)

    def test_flush_refuses_symlinked_artifact_directory(self):
        records=self.batch(); self.write(self.output,records)
        folder=self.output/'structure'; moved=self.base/'moved'; folder.rename(moved)
        folder.symlink_to(moved,target_is_directory=True)
        with self.assertRaises(artifacts.ArtifactIntegrityError):
            artifacts.publish_integrity(self.output,records)
        self.assertFalse((self.output/artifacts.INTEGRITY_FILE).exists())

    def test_syncfs_fast_path_is_constant_in_file_count(self):
        calls = []
        for count in (1, 30):
            root=self.base/('case-'+str(count)); records=self.batch(root)
            with patch('compat.artifacts.sync_filesystem', return_value=True) as syncfs, patch('compat.artifacts.os.fsync', wraps=os.fsync) as sync:
                self.write(root, records, count)
                artifacts.publish_integrity(root, records)
            calls.append((syncfs.call_count, sync.call_count))
        self.assertEqual(calls, [(1,2),(1,2)])

    def test_syncfs_uses_prewrite_descriptor_and_closes_it_after_sealing(self):
        records=self.batch(); fd=records.sync_fd; before=os.fstat(fd)
        self.write(self.output,records)
        def syncfs(actual):
            current=os.fstat(actual)
            self.assertEqual((current.st_dev,current.st_ino),(before.st_dev,before.st_ino))
            return True
        with patch('compat.artifacts.sync_filesystem',side_effect=syncfs):
            artifacts.publish_integrity(self.output,records)
        self.assertIsNone(records.sync_fd)
        with self.assertRaises(OSError):os.fstat(fd)

    def test_fallback_syncs_every_record_and_unique_ancestor_directory(self):
        records=self.batch(); self.write(self.output, records, 9)
        observed=[]; original=os.fsync
        def sync(fd):
            observed.append(('directory' if stat.S_ISDIR(os.fstat(fd).st_mode) else 'file', os.readlink('/proc/self/fd/'+str(fd))))
            original(fd)
        with patch('compat.artifacts.sync_filesystem', return_value=False), patch('compat.artifacts.os.fsync', side_effect=sync):
            artifacts.publish_integrity(self.output, records)
        names=[name for kind,name in observed if kind=='file']
        for name in records:self.assertIn(str(self.output/name), names)
        self.assertEqual(len(names), 10) # Nine artifacts and the ledger staging file.
        dirs=[name for kind,name in observed if kind=='directory']
        self.assertEqual(dirs.count(str(self.output/'structure')), 1)
        self.assertIn(str(self.output.parent), dirs)
        self.assertEqual(records.flush_metrics[-1]['method'], 'FSYNC_FALLBACK')

    def test_failed_fallback_refuses_ledger(self):
        records=self.batch(); self.write(self.output, records)
        with patch('compat.artifacts.sync_filesystem', return_value=False), patch('compat.artifacts.os.fsync', side_effect=OSError(5,'synthetic fsync failure')):
            with self.assertRaises(artifacts.ArtifactIntegrityError):artifacts.publish_integrity(self.output, records)
        self.assertFalse((self.output/artifacts.INTEGRITY_FILE).exists())

    def test_writer_crc_and_sha_checks_still_reject_and_retry(self):
        records=self.batch(); target=self.output/'coverage-details.json.gz'; replace=Path.replace; count=[]
        def altered(source, dest):
            result=replace(source,dest)
            if dest==target:
                count.append(1)
                with dest.open('r+b') as f:
                    f.seek(-8,2); b=f.read(1); f.seek(-1,1); f.write(bytes([b[0]^1]))
            return result
        with patch.object(Path,'replace',altered):
            with self.assertRaises(artifacts.ArtifactIntegrityError):write_json(target,{'synthetic':1},artifacts=records)
        self.assertEqual(len(count), 2)
        clean=self.output/'clean.json.gz'; write_json(clean,{'synthetic':1},artifacts=records)
        with self.assertRaises(artifacts.ArtifactIntegrityError):artifacts.verify_gzip(clean,payload_sha256='0'*64)

    def test_old_unbatched_manifests_reuse_successfully(self):
        for side in ('baseline','candidate'):write_json(self.output/(side+'-manifest.json.gz'),self.blank(),compact=True)
        target=self.base/'reused'
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            code=main(['--reuse',str(self.output),'--output',str(target)])
        self.assertIn(code,(0,1,3))
        summary=json.loads((target/'run-summary.json').read_text())
        self.assertEqual(summary['report_status'],'COMPLETE')
        artifacts.reuse_integrity([target/'baseline-manifest.json.gz'])

    def test_cli_barrier_failure_exit_three_and_incomplete_not_reusable(self):
        for side in ('baseline','candidate'):write_json(self.output/(side+'-manifest.json.gz'),self.blank(),compact=True)
        target=self.base/'failed'
        with patch('compat.artifacts.sync_filesystem',side_effect=OSError(5,'synthetic barrier failure')), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            code=main(['--reuse',str(self.output),'--output',str(target)])
        self.assertEqual(code,3); self.assertFalse((target/artifacts.INTEGRITY_FILE).exists())
        summary=json.loads((target/'run-summary.json').read_text())
        self.assertNotEqual(summary['report_status'],'COMPLETE'); self.assertFalse(summary['manifests_reusable'])
        self.assertEqual(summary['errors'][0]['reason_code'],'ARTIFACT_INTEGRITY_FAILED')
        with self.assertRaises(artifacts.ArtifactIntegrityError):artifacts.reuse_integrity([target/'baseline-manifest.json.gz'])

    def test_writer_rejected_after_seal_and_active_writer_blocks_publication(self):
        records=self.batch(); self.write(self.output,records)
        with records.writer():
            with self.assertRaises(artifacts.ArtifactIntegrityError):artifacts.publish_integrity(self.output,records)
        self.assertFalse((self.output/artifacts.INTEGRITY_FILE).exists())
        artifacts.publish_integrity(self.output,records)
        with self.assertRaises(artifacts.ArtifactIntegrityError):self.write(self.output,records)
