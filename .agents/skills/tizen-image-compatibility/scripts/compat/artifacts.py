"""Durable gzip publication and streamed compressed artifact verification."""
from contextlib import contextmanager, nullcontext
import ctypes
import errno
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tempfile
import stat
import threading
import time
import zlib


CHUNK = 1024 * 1024
GZIP_ERRORS = (gzip.BadGzipFile, EOFError, zlib.error)
EVIDENCE_NAME = re.compile(r'[a-f0-9]{64}\.txt(?:\.gz)?\Z')
STRUCTURE_CSV = ('structure-sections.csv.gz','structure-segments.csv.gz','structure-dynamic.csv.gz',
                 'structure-relocations.csv.gz','structure-internal-symbols.csv.gz',
                 'structure-package-summary.csv.gz','structure-diff.csv.gz','structure-static-members.csv.gz','structure-build-evidence.csv.gz',
                 'structure-rootfs-files.csv.gz','structure-loader-cache.csv.gz','structure-loader-config.csv.gz')
STRUCTURE_CSV+=('structure-functions.csv.gz','structure-function-ranges.csv.gz','structure-isa-observations.csv.gz')
ANALYSIS_EXPORTS=('functions/baseline.csv.gz','functions/candidate.csv.gz','codegen-diff.csv.gz','verification-plans.csv.gz')
FIXED_ARTIFACTS = ('baseline-manifest.json.gz', 'candidate-manifest.json.gz', 'coverage-details.json.gz','object-evidence.json.gz')
PLAIN_REPORT_ARTIFACTS = frozenset(('resource-summary.csv','resource-objects.csv','resource-packages.csv',
                                   'resource-partitions.csv','compiler-runtime.csv','observations.csv'))
OBSERVATION_ARTIFACTS = frozenset(('external-referrals.csv','waiver-observations.csv',
    'export-compatibility-observations.csv','import-requirements.csv','internal-symbol-differences.csv',
    'symbol-type-statistics.csv','symbol-view-gaps.csv','resource-level-deltas.csv',
    'filesystem-metadata-observations.csv','hardlink-groups.csv','dependency-edges.csv',
    'dependency-edge-changes.csv','dependency-missing.csv','dependency-impact.csv',
    'rpm-contract-declarations.csv','rpm-contract-differences.csv','nonelf-change-observations.csv',
    'static-toolchain-edges.csv','static-toolchain-matrix.csv'))
PLAIN_REPORT_ARTIFACTS |= OBSERVATION_ARTIFACTS | {'triage.csv','section-presence.csv','section-presence-summary.csv','elf-kind-changes.csv','hardening-changes.csv','arm-unwind-coverage.csv','cxx-runtime-boundaries.csv','unwinder-providers.csv','time64-lfs-modes.csv','glibc-dynamic-components.csv','build-flags-diff.csv','kernel-compiler-changes.csv'}
INTEGRITY_FILE = 'artifact-integrity.json.gz'
DETAIL_NAME = re.compile(r'(structure|relocations|functions|symbols)/[a-f0-9]{64}\.json\.gz\Z')


def publish_integrity(root, records):
    """Keep the agent handoff small; the full ledger remains independently verifiable."""
    with records.publication() if isinstance(records, ArtifactBatch) else nullcontext():
        return _publish_integrity(root, records)


def _publish_integrity(root, records):
    if isinstance(records, ArtifactBatch) and Path(root).resolve() != records.root.resolve():
        raise ArtifactIntegrityError('artifact_integrity','batch output mismatch')
    if isinstance(records, ArtifactBatch) and records.published is not None:
        return dict(records.published)
    removal=[]
    if isinstance(records, ArtifactBatch):
        if getattr(records,'packing','files')=='packed':
            from .evidence_shards import prepare
            removal=prepare(root,records)
        measurement = flush_artifacts(root, records)
        records.flush_metrics.append(measurement)
        if removal:
            from .evidence_shards import finish
            finish(root,removal)
    schema='tizen-artifact-integrity/2' if any(row.get('storage') for row in records.values()) else 'tizen-artifact-integrity/1'
    payload = json.dumps({'schema':schema,'records':records},
                         sort_keys=True,separators=(',',':')).encode()
    record = write_gzip(root/INTEGRITY_FILE, lambda stream: stream.write(payload))
    verified = sum(r.get('crc_ok') is True or ('bytes' in r and bool(r.get('sha256')))
                   for r in records.values())
    failed = len(records)-verified
    result = dict(file=INTEGRITY_FILE,sha256=record['sha256'],files=len(records),verified=verified,
                failed=failed,total_bytes=sum(r.get('compressed_bytes',r.get('bytes',0)) or 0
                                             for r in records.values() if not r.get('storage')),status='FAILED' if failed else 'VERIFIED')
    if any(r.get('storage') for r in records.values()):
        result.update(packed_members=sum(bool(r.get('storage')) for r in records.values()),physical_files=sum(not r.get('storage') for r in records.values()),storage='BLOCKED_GZIP')
    if isinstance(records, ArtifactBatch):
        records.published = dict(result)
    return result


def pending_integrity():
    """Use the existing pointer contract so legacy readers reject an unsealed run."""
    return dict(file=INTEGRITY_FILE,sha256=None,files=0,verified=0,failed=0,
                total_bytes=0,status='INCOMPLETE')


class ArtifactBatch(dict):
    """One report's producers, followed by one durable ledger publication.

    Only the writer lifetime changes; serialized records and reader rules do not.
    A durable pending pointer precedes all deferred evidence. Active producers
    prevent publication; publication/sealing prevents subsequent producers.
    """
    def __init__(self, root):
        super().__init__()
        self.root = Path(root)
        self.lock = threading.RLock()
        self.active = 0
        self.publishing = False
        self.failure = None
        self.published = None
        self.flush_metrics = []
        # Keep the syncfs error cursor from before any deferred writes, rather
        # than opening a fresh descriptor after a possible writeback failure.
        self.sync_fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            from .run_summary import blocked_summary, save
            receipt = self.root/'run-summary.json'
            summary = json.loads(receipt.read_bytes()) if receipt.exists() else blocked_summary(
                None, 'RUNNING', 'Evidence publication is pending; no completion receipt yet.')
            summary['artifact_integrity'] = pending_integrity()
            save(self.root, summary)
            with receipt.open('rb') as stream:
                os.fsync(stream.fileno())
            sync_directory(self.root)
            sync_directory(self.root.parent)
        except BaseException:
            self.close()
            raise

    def close(self):
        fd = getattr(self, 'sync_fd', None)
        if fd is not None:
            self.sync_fd = None
            os.close(fd)

    def __del__(self):
        self.close()

    def __deepcopy__(self, memo):
        import copy
        return copy.deepcopy(dict(self), memo)

    def __setitem__(self, key, value):
        with self.lock:
            if self.publishing or self.published is not None or self.failure:
                raise ArtifactIntegrityError('artifact_integrity','batch is not writable')
            super().__setitem__(key, value)

    @contextmanager
    def writer(self):
        with self.lock:
            if self.publishing or self.published is not None or self.failure:
                raise ArtifactIntegrityError('artifact_integrity','batch is not writable')
            self.active += 1
        try:
            yield
        finally:
            with self.lock:
                self.active -= 1

    @contextmanager
    def publication(self):
        with self.lock:
            if self.failure:
                raise self.failure
            if self.active or self.publishing:
                raise ArtifactIntegrityError('artifact_integrity','evidence producers are active')
            self.publishing = True
        try:
            yield
        except (ArtifactIntegrityError, OSError) as exc:
            failure = exc if isinstance(exc, ArtifactIntegrityError) else ArtifactIntegrityError(
                'artifact_integrity', 'durability barrier '+type(exc).__name__)
            with self.lock:
                self.failure = failure
            raise failure from (None if failure is exc else exc)
        except BaseException as exc:
            # Preserve operator interruption, but prevent a finally handler
            # from retrying publication after an uncompleted barrier.
            with self.lock:
                self.failure = ArtifactIntegrityError('artifact_integrity',
                    'publication interrupted '+type(exc).__name__)
            raise
        finally:
            with self.lock:
                self.publishing = False
                if self.published is not None or self.failure:
                    self.close()


def sync_filesystem(fd):
    """Return False only when syncfs is unavailable; I/O errors fail closed."""
    native = getattr(os, 'syncfs', None)
    if native is not None:
        try:
            native(fd)
        except OSError as exc:
            if exc.errno == errno.ENOSYS:
                return False
            raise
        return True
    try:
        call = ctypes.CDLL(None, use_errno=True).syncfs
    except AttributeError:
        return False
    call.argtypes = [ctypes.c_int]
    call.restype = ctypes.c_int
    if call(fd) != 0:
        code = ctypes.get_errno()
        if code == errno.ENOSYS:
            return False
        raise OSError(code, 'syncfs failed')
    return True


def flush_artifacts(root, records):
    """Sync the output filesystem, or each recorded file and unique directory.

    Refuse links, special files and cross-filesystem artifacts. Directory handles
    are opened component by component, with no symlink traversal. No ledger can
    be emitted until this returns successfully.
    """
    start = time.monotonic()
    descriptors = {}
    files = []
    result = dict(method=None,syncfs_calls=0,file_fsync_calls=0,directory_fsync_calls=0)
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    try:
        descriptors[()] = os.dup(records.sync_fd) if isinstance(records, ArtifactBatch) else os.open(root, flags)
        current = os.stat(root, follow_symlinks=False)
        opened = os.fstat(descriptors[()])
        if (current.st_dev,current.st_ino) != (opened.st_dev,opened.st_ino):
            raise ArtifactIntegrityError('artifact_integrity','batch output changed')
        device = os.fstat(descriptors[()]).st_dev
        seen=set()
        for relative,record in records.items():
            if record.get('storage'):
                from .evidence_shards import SHARD_NAME,eligible,STORAGE_KEYS
                storage=record['storage']
                if not eligible(relative) or not isinstance(storage,dict) or set(storage)!=STORAGE_KEYS or not SHARD_NAME.fullmatch(storage['file']):
                    raise ArtifactIntegrityError('evidence_shards','invalid physical storage')
                relative=storage['file']
            if relative in seen:continue
            seen.add(relative)
            parts = relative.split('/')
            if any(p in ('', '.', '..') for p in parts):
                raise ArtifactIntegrityError('artifact_integrity','invalid artifact path')
            for i in range(1, len(parts)):
                key = tuple(parts[:i])
                if key not in descriptors:
                    fd = os.open(parts[i-1], flags, dir_fd=descriptors[key[:-1]])
                    descriptors[key] = fd
                    if os.fstat(fd).st_dev != device:
                        raise ArtifactIntegrityError('artifact_integrity','cross-filesystem artifact')
            parent = descriptors[tuple(parts[:-1])]
            info = os.stat(parts[-1], dir_fd=parent, follow_symlinks=False)
            if not stat.S_ISREG(info.st_mode) or info.st_dev != device:
                raise ArtifactIntegrityError('artifact_integrity','invalid artifact file')
            files.append((parent, parts[-1], info.st_dev, info.st_ino))
        sync_start = time.monotonic()
        synced = sync_filesystem(descriptors[()])
        result['syncfs_seconds'] = time.monotonic()-sync_start
        if synced:
            result.update(method='SYNCFS',syncfs_calls=1)
        else:
            result['method'] = 'FSYNC_FALLBACK'
            for parent, name, device, inode in files:
                fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
                try:
                    info = os.fstat(fd)
                    if (info.st_dev,info.st_ino) != (device,inode) or not stat.S_ISREG(info.st_mode):
                        raise ArtifactIntegrityError('artifact_integrity','artifact changed during flush')
                    os.fsync(fd)
                    result['file_fsync_calls'] += 1
                finally:
                    os.close(fd)
            for key, fd in sorted(descriptors.items(), key=lambda row:len(row[0]), reverse=True):
                os.fsync(fd)
                result['directory_fsync_calls'] += 1
            sync_directory(root.parent)
            result['directory_fsync_calls'] += 1
    except OSError as exc:
        raise ArtifactIntegrityError('artifact_integrity','durability barrier '+type(exc).__name__) from exc
    finally:
        for fd in descriptors.values():
            os.close(fd)
    result['wall_seconds'] = time.monotonic()-start
    return result


def load_integrity(root, recorded):
    if not isinstance(recorded,dict):
        raise ArtifactIntegrityError('run_summary','invalid artifact ledger')
    if 'file' not in recorded:
        return recorded  # Legacy inline ledger.
    if recorded['file'] != INTEGRITY_FILE or (root/INTEGRITY_FILE).is_symlink():
        raise ArtifactIntegrityError('artifact_integrity','invalid ledger path')
    info = verify_gzip(root/INTEGRITY_FILE)
    if info['sha256'] != recorded.get('sha256'):
        raise ArtifactIntegrityError('artifact_integrity','ledger SHA-256 mismatch')
    try:
        with gzip.open(root/INTEGRITY_FILE,'rt',encoding='utf-8') as stream:
            data=json.load(stream)
        if data.get('schema') not in ('tizen-artifact-integrity/1','tizen-artifact-integrity/2') or not isinstance(data.get('records'),dict):
            raise ValueError('invalid ledger')
        return data['records']
    except (OSError,ValueError) as exc:
        raise ArtifactIntegrityError('artifact_integrity',type(exc).__name__) from exc


def artifact_kind(path):
    if path.parent.name=='evidence-shards':return 'evidence_shards'
    if DETAIL_NAME.fullmatch(path.parent.name+'/'+path.name):return path.parent.name
    if path.name in STRUCTURE_CSV:return path.name.removesuffix('.csv.gz').replace('-','_')
    if path.parent.name+'/'+path.name in ANALYSIS_EXPORTS:return 'functions_'+path.name.removesuffix('.csv.gz')
    if path.name=='codegen-diff.csv.gz':return 'codegen_diff'
    if path.name=='verification-plans.csv.gz':return 'verification_plans'
    if path.name==INTEGRITY_FILE:return 'artifact_integrity'
    if path.name in PLAIN_REPORT_ARTIFACTS:
        return path.stem.replace('-','_')
    if path.name in FIXED_ARTIFACTS[:2]:
        return path.name.split('-', 1)[0] + '_manifest'
    if path.name == FIXED_ARTIFACTS[2]:
        return 'coverage_details'
    if path.parent.name == 'evidence' or EVIDENCE_NAME.fullmatch(path.name):
        return 'evidence'
    return 'manifest'


class ArtifactIntegrityError(RuntimeError):
    reason_code = 'ARTIFACT_INTEGRITY_FAILED'

    def __init__(self, kind, cause, record=None):
        self.kind = kind
        self.record = record
        super().__init__(f'{self.reason_code}: {kind} ({cause})')


@contextmanager
def gzip_errors(path):
    try:
        yield
    except GZIP_ERRORS as exc:
        raise ArtifactIntegrityError(artifact_kind(path), type(exc).__name__) from exc


class HashingReader:
    def __init__(self, stream):
        self.stream = stream
        self.sha = hashlib.sha256()
        self.size = 0

    def read(self, count):
        block = self.stream.read(count)
        self.sha.update(block)
        self.size += len(block)
        return block


class PayloadWriter(io.RawIOBase):
    def __init__(self, stream):
        super().__init__()
        self.stream = stream
        self.sha = hashlib.sha256()
        self.size = 0

    def writable(self):
        return True

    def write(self, block):
        count = self.stream.write(block)
        self.sha.update(block)
        self.size += count
        return count


def verify_gzip(path, *, expected=None, payload_sha256=None, payload_bytes=None):
    """Read through every trailer and hash exactly the on-disk compressed bytes."""
    kind = artifact_kind(path)
    record = dict(kind=kind, sha256=None, compressed_bytes=None, uncompressed_bytes=None, crc_ok=False)
    try:
        from .evidence_shards import raw_stream
        with raw_stream(path) as stream:
            record['compressed_bytes'] = os.fstat(stream.fileno()).st_size if not isinstance(stream,io.BytesIO) else stream.getbuffer().nbytes
            raw = HashingReader(stream)
            payload = hashlib.sha256() if payload_sha256 is not None else None
            decoded = 0
            with gzip.GzipFile(fileobj=raw) as source:
                while block := source.read(CHUNK):
                    decoded += len(block)
                    if payload is not None:
                        payload.update(block)
            record.update(sha256=raw.sha.hexdigest(), uncompressed_bytes=decoded, crc_ok=True)
            if raw.size == 0:
                record['crc_ok'] = False
                raise ArtifactIntegrityError(kind, 'missing gzip member', record)
            if raw.size != record['compressed_bytes'] or (os.fstat(stream.fileno()).st_size if not isinstance(stream,io.BytesIO) else stream.getbuffer().nbytes) != raw.size:
                raise ArtifactIntegrityError(kind, 'compressed length mismatch', record)
    except (OSError, EOFError, zlib.error) as exc:
        raise ArtifactIntegrityError(kind, type(exc).__name__, record) from exc
    if payload_bytes is not None and decoded != payload_bytes:
        raise ArtifactIntegrityError(kind, 'uncompressed length mismatch', record)
    if payload is not None and payload.hexdigest() != payload_sha256:
        raise ArtifactIntegrityError(kind, 'uncompressed SHA-256 mismatch', record)
    if expected is not None and any(expected.get(key) != record[key] for key in
                                    ('sha256', 'compressed_bytes', 'uncompressed_bytes', 'crc_ok')):
        raise ArtifactIntegrityError(kind, 'recorded integrity mismatch', record)
    return record


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def write_gzip(path, emit, *, records=None, relative=None, expected_payload=None):
    """Stage/replace/read back; a report batch defers durability to its ledger."""
    with records.writer() if isinstance(records, ArtifactBatch) else nullcontext():
        return _write_gzip(path, emit, records=records, relative=relative, expected_payload=expected_payload)


def _write_gzip(path, emit, *, records=None, relative=None, expected_payload=None):
    for attempt in (1, 2):
        pending = None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as staging:
                pending = Path(staging.name)
                packed = PayloadWriter(staging)
                with gzip.GzipFile(fileobj=packed, mode='wb', filename='', mtime=0, compresslevel=3) as compressed:
                    writer = PayloadWriter(compressed)
                    emit(writer)
                staging.flush()
                if not isinstance(records, ArtifactBatch):
                    os.fsync(staging.fileno())
            expected_hash = writer.sha.hexdigest()
            if expected_payload is not None and expected_hash != expected_payload:
                raise ArtifactIntegrityError(artifact_kind(path), 'source evidence SHA-256 mismatch')
            pending.replace(path)
            if not isinstance(records, ArtifactBatch):
                sync_directory(path.parent)
            expected = dict(sha256=packed.sha.hexdigest(), compressed_bytes=packed.size,
                            uncompressed_bytes=writer.size, crc_ok=True)
            record = verify_gzip(path, expected=expected, payload_sha256=expected_hash)
        except (ArtifactIntegrityError, OSError) as exc:
            if attempt == 2:
                failure = exc if isinstance(exc, ArtifactIntegrityError) else ArtifactIntegrityError(
                    artifact_kind(path), type(exc).__name__)
                if records is not None:
                    records[relative] = (failure.record or dict(kind=failure.kind, sha256=None,
                                         compressed_bytes=None, uncompressed_bytes=None, crc_ok=False))
                if failure is exc:
                    raise
                raise failure from exc
        else:
            if records is not None:
                records[relative] = record
            return record
        finally:
            if pending is not None:
                pending.unlink(missing_ok=True)


def record_report_artifact(path, *, expected=None):
    kind = artifact_kind(path)
    try:
        if path.is_symlink():
            raise ValueError('symbolic link')
        with path.open('rb') as stream:
            size = os.fstat(stream.fileno()).st_size
            reader = HashingReader(stream)
            while reader.read(CHUNK):
                pass
            if size != reader.size or size != os.fstat(stream.fileno()).st_size:
                raise ValueError('length mismatch')
    except (OSError,ValueError) as exc:
        raise ArtifactIntegrityError(kind,type(exc).__name__) from exc
    result = {'kind':kind,'sha256':reader.sha.hexdigest(),'bytes':size}
    if expected is not None and result != expected:
        raise ArtifactIntegrityError(kind,'SHA-256 or length mismatch',result)
    return result


def reuse_integrity(manifests):
    """Verify every gzip in the reused artifact families, including legacy sources."""
    roots = {path.parent for path in manifests}
    for root in sorted(roots):
        receipt = root / 'run-summary.json'
        try:
            recorded = json.loads(receipt.read_bytes()).get('artifact_integrity', {}) if receipt.is_file() else {}
        except (OSError, ValueError, AttributeError) as exc:
            raise ArtifactIntegrityError('run_summary', type(exc).__name__) from exc
        recorded = load_integrity(root, recorded)

        def recognized(name):
            from .evidence_shards import SHARD_NAME
            return SHARD_NAME.fullmatch(name) or DETAIL_NAME.fullmatch(name) or name in ANALYSIS_EXPORTS or name in FIXED_ARTIFACTS or name in STRUCTURE_CSV or name in PLAIN_REPORT_ARTIFACTS or (name.startswith('evidence/') and name.endswith('.gz')
                                               and EVIDENCE_NAME.fullmatch(name.removeprefix('evidence/')))

        paths = {root / name for name in recorded if recognized(name)}
        paths.update(root / name for name in (*FIXED_ARTIFACTS,*STRUCTURE_CSV,*ANALYSIS_EXPORTS) if (root / name).is_file())
        evidence = root / 'evidence'
        if evidence.is_dir() and not evidence.is_symlink():
            paths.update(path for path in evidence.iterdir() if path.is_file()
                         and path.suffix == '.gz' and EVIDENCE_NAME.fullmatch(path.name))
        for family in ('structure','relocations','functions','symbols'):
            folder=root/family
            if folder.is_symlink():raise ArtifactIntegrityError(family,'invalid detail directory')
            if folder.is_dir():
                paths.update(p for p in folder.iterdir() if DETAIL_NAME.fullmatch(family+'/'+p.name))
        paths.update(path for path in manifests if path.parent == root and path.suffix == '.gz' and path.is_file())
        for path in sorted(paths):
            relative = path.relative_to(root).as_posix()
            expected = recorded.get(relative)
            if (expected is not None and not isinstance(expected, dict)) or (
                    path.parent.name in ('evidence','structure','relocations','functions','symbols','evidence-shards')
                    and (path.is_symlink() or path.parent.is_symlink())):
                raise ArtifactIntegrityError(artifact_kind(path), 'invalid artifact record or path')
            payload_sha = (path.name.removesuffix('.txt.gz') if relative.startswith('evidence/') else
                           path.name.removesuffix('.json.gz') if DETAIL_NAME.fullmatch(relative) else None)
            if relative in PLAIN_REPORT_ARTIFACTS:
                record_report_artifact(path,expected=expected)
            else:
                verify_gzip(path, expected=expected, payload_sha256=payload_sha)
