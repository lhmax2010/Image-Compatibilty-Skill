"""Durable gzip publication and streamed compressed artifact verification."""
from contextlib import contextmanager
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tempfile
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
FIXED_ARTIFACTS = ('baseline-manifest.json.gz', 'candidate-manifest.json.gz', 'coverage-details.json.gz')
PLAIN_REPORT_ARTIFACTS = frozenset(('resource-summary.csv','resource-objects.csv','resource-packages.csv',
                                   'resource-partitions.csv','compiler-runtime.csv','observations.csv'))
INTEGRITY_FILE = 'artifact-integrity.json.gz'
DETAIL_NAME = re.compile(r'(structure|relocations|functions|symbols)/[a-f0-9]{64}\.json\.gz\Z')


def publish_integrity(root, records):
    """Keep the agent handoff small; the full ledger remains independently verifiable."""
    payload = json.dumps({'schema':'tizen-artifact-integrity/1','records':records},
                         sort_keys=True,separators=(',',':')).encode()
    record = write_gzip(root/INTEGRITY_FILE, lambda stream: stream.write(payload))
    verified = sum(r.get('crc_ok') is True or ('bytes' in r and bool(r.get('sha256')))
                   for r in records.values())
    failed = len(records)-verified
    return dict(file=INTEGRITY_FILE,sha256=record['sha256'],files=len(records),verified=verified,
                failed=failed,total_bytes=sum(r.get('compressed_bytes',r.get('bytes',0)) or 0
                                             for r in records.values()),status='FAILED' if failed else 'VERIFIED')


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
        if data.get('schema')!='tizen-artifact-integrity/1' or not isinstance(data.get('records'),dict):
            raise ValueError('invalid ledger')
        return data['records']
    except (OSError,ValueError) as exc:
        raise ArtifactIntegrityError('artifact_integrity',type(exc).__name__) from exc


def artifact_kind(path):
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
        with path.open('rb') as stream:
            record['compressed_bytes'] = os.fstat(stream.fileno()).st_size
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
            if raw.size != record['compressed_bytes'] or os.fstat(stream.fileno()).st_size != raw.size:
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
    """Publish, sync and read back a gzip artifact. Replay the original input once."""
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
                os.fsync(staging.fileno())
            expected_hash = writer.sha.hexdigest()
            if expected_payload is not None and expected_hash != expected_payload:
                raise ArtifactIntegrityError(artifact_kind(path), 'source evidence SHA-256 mismatch')
            pending.replace(path)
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
            return DETAIL_NAME.fullmatch(name) or name in ANALYSIS_EXPORTS or name in FIXED_ARTIFACTS or name in STRUCTURE_CSV or name in PLAIN_REPORT_ARTIFACTS or (name.startswith('evidence/') and name.endswith('.gz')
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
                    path.parent.name in ('evidence','structure','relocations','functions','symbols')
                    and (path.is_symlink() or path.parent.is_symlink())):
                raise ArtifactIntegrityError(artifact_kind(path), 'invalid artifact record or path')
            payload_sha = (path.name.removesuffix('.txt.gz') if relative.startswith('evidence/') else
                           path.name.removesuffix('.json.gz') if DETAIL_NAME.fullmatch(relative) else None)
            if relative in PLAIN_REPORT_ARTIFACTS:
                record_report_artifact(path,expected=expected)
            else:
                verify_gzip(path, expected=expected, payload_sha256=payload_sha)
