"""Lossless evidence packing, durability failure and legacy read compatibility."""
import copy,gzip,hashlib,json,io,contextlib
from pathlib import Path
from unittest.mock import patch
from test_wp5 import ReplayFixture
from compat.artifacts import ArtifactBatch,write_gzip,publish_integrity,reuse_integrity,verify_gzip,ArtifactIntegrityError
from compat.analysis_detail import read_detail
from compat.evidence_shards import packed_bytes,prepare,eligible,storage_ledger,CATALOG,catalog
from compat.core import digest,validate_config

class ShardTests(ReplayFixture):
    def sample(self,mode='packed'):
        self.output.mkdir(exist_ok=True);batch=ArtifactBatch(self.output);self.addCleanup(batch.close);batch.packing=mode
        originals={}
        for i in range(130):
            payload=json.dumps({'n':i,'value':'synthetic observation'},sort_keys=True,separators=(',',':')).encode()
            key=hashlib.sha256(payload).hexdigest();ref='structure/'+key+'.json.gz';(self.output/'structure').mkdir(exist_ok=True)
            write_gzip(self.output/ref,lambda f,payload=payload:f.write(payload),records=batch,relative=ref)
            originals[ref]=(self.output/ref).read_bytes()
        return batch,originals
    def seal(self,batch):
        pointer=publish_integrity(self.output,batch)
        (self.output/'run-summary.json').write_text(json.dumps({'artifact_integrity':pointer}))
        return pointer
    def test_packed_members_retain_exact_bytes_and_payloads_and_crc(self):
        batch,originals=self.sample();pointer=self.seal(batch)
        self.assertEqual(pointer['status'],'VERIFIED');self.assertEqual(len(list((self.output/'structure').iterdir())),0)
        for ref,raw in originals.items():
            self.assertEqual(packed_bytes(self.output,ref),raw);self.assertEqual(read_detail(self.output,ref),json.loads(gzip.decompress(raw)))
            self.assertEqual(verify_gzip(self.output/ref)['sha256'],hashlib.sha256(raw).hexdigest())
        reuse_integrity([self.output/'baseline-manifest.json'])
        self.assertLess(len(list(self.output.rglob('*'))),len(originals)/4)
    def test_legacy_mode_preserves_original_files_and_ledger_schema(self):
        batch,originals=self.sample('files');self.seal(batch)
        self.assertFalse((self.output/'evidence-shards').exists())
        for ref,raw in originals.items():self.assertEqual((self.output/ref).read_bytes(),raw)
        with gzip.open(self.output/'artifact-integrity.json.gz','rt') as f:self.assertEqual(json.load(f)['schema'],'tizen-artifact-integrity/1')
        reuse_integrity([self.output/'baseline-manifest.json'])
    def test_flush_failure_never_publishes_ledger_or_deletes_originals(self):
        batch,originals=self.sample()
        with patch('compat.artifacts.flush_artifacts',side_effect=OSError('synthetic sync failure')):
            with self.assertRaises(ArtifactIntegrityError):publish_integrity(self.output,batch)
        self.assertFalse((self.output/'artifact-integrity.json.gz').exists())
        self.assertTrue(all((self.output/ref).is_file() for ref in originals))
        with self.assertRaises(ArtifactIntegrityError):packed_bytes(self.output,next(iter(originals)))
    def test_shard_corruption_and_unattested_offsets_are_rejected(self):
        batch,originals=self.sample();self.seal(batch);ref=next(iter(originals));packed_bytes(self.output,ref)
        path=next((self.output/'evidence-shards').glob('*.gz'));data=bytearray(path.read_bytes());data[len(data)//2]^=1;path.write_bytes(data)
        with self.assertRaises(ArtifactIntegrityError):packed_bytes(self.output,ref)
        with self.assertRaises(ArtifactIntegrityError):packed_bytes(self.output,'../outside')
    def test_catalog_and_object_reader_work_without_target_execution(self):
        batch,originals=self.sample();ref=next(iter(originals));obj={'path':'/lib/fixture.so','sha256':'a'*64,'structure':{'detail_file':ref}}
        a={'elf_objects':[obj]};b={'elf_objects':[]};catalog(self.output,a,b,batch);self.seal(batch)
        import report_evidence
        stdout=io.StringIO()
        with contextlib.redirect_stdout(stdout):self.assertEqual(report_evidence.main(['--report',str(self.output),'--list-objects']),0)
        ident=json.loads(stdout.getvalue())['id'];out=io.StringIO()
        with contextlib.redirect_stdout(out):self.assertEqual(report_evidence.main(['--report',str(self.output),'--object-id',ident]),0)
        self.assertEqual(json.loads(out.getvalue()),json.loads(gzip.decompress(originals[ref])))
    def test_configuration_and_storage_selector_are_closed(self):
        config=copy.deepcopy(self.config);config['report']['evidence_storage']='files';validate_config(config)
        config['report']['evidence_storage']='untrusted';self.assertRaises(ValueError,validate_config,config)
        for ref in ('structure/../x.json.gz','evidence/../x.txt.gz','/absolute.gz'):self.assertFalse(eligible(ref))

    def test_real_host_collection_packed_reuse_and_legacy_replay_preserve_csvs(self):
        import test_framework as fixtures
        import tizen_compat
        case=fixtures.EndToEndTests('test_full_offline_cli_and_reuse');case.setUp();self.addCleanup(case.doCleanups)
        first=self.base/'packed-first';second=self.base/'packed-reuse';third=self.base/'files-reuse'
        with patch('compat.evidence_shards.MIN_FILES',1),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(tizen_compat.main(['--baseline',str(case.images/'baseline'),'--candidate',str(case.images/'candidate'),'--mode','static','--output',str(first)]),1)
            self.assertTrue((first/'evidence-shards').is_dir())
            self.assertEqual(tizen_compat.main(['--reuse',str(first),'--mode','static','--output',str(second)]),1)
        policy=self.base/'legacy-policy.json';policy.write_text(json.dumps({'report':{'evidence_storage':'files'}}))
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(tizen_compat.main(['--reuse',str(second),'--config',str(policy),'--mode','static','--output',str(third)]),1)
        self.assertFalse((third/'evidence-shards').exists())
        csvs={p.relative_to(second) for p in second.rglob('*.csv*')}
        self.assertEqual(csvs,{p.relative_to(third) for p in third.rglob('*.csv*')})
        for name in csvs:self.assertEqual((second/name).read_bytes(),(third/name).read_bytes(),str(name))

    def test_attested_invalid_member_offsets_and_symlinked_shard_fail_closed(self):
        batch,originals=self.sample();pointer=self.seal(batch);ref=next(iter(originals))
        with gzip.open(self.output/'artifact-integrity.json.gz','rt') as stream:data=json.load(stream)
        data['records'][ref]['storage']['offset']+=1
        record=write_gzip(self.output/'artifact-integrity.json.gz',lambda stream:stream.write(json.dumps(data).encode()))
        pointer['sha256']=record['sha256'];(self.output/'run-summary.json').write_text(json.dumps({'artifact_integrity':pointer}))
        with self.assertRaises(ArtifactIntegrityError):packed_bytes(self.output,ref)
        filename=data['records'][ref]['storage']['file'];path=self.output/filename;target=self.base/'private-canary';target.write_bytes(path.read_bytes());path.unlink();path.symlink_to(target)
        with self.assertRaises(ArtifactIntegrityError):packed_bytes(self.output,ref)

    def test_packed_detail_budget_hash_and_presence_are_original_logical_bytes(self):
        from compat.analysis_detail import detail_files
        from compat.report_io import artifact_size,hash_file,artifact_exists
        from compat.report_enhance import indexed_input_bytes,source_artifacts
        batch,originals=self.sample();self.seal(batch)
        self.assertEqual({p.relative_to(self.output).as_posix() for p in detail_files(self.output)},set(originals))
        expected=sum(len(gzip.decompress(raw)) for raw in originals.values())
        self.assertEqual(indexed_input_bytes(self.output,[]),expected)
        for ref,raw in originals.items():
            self.assertTrue(artifact_exists(self.output/ref));self.assertEqual(artifact_size(self.output/ref),len(raw));self.assertEqual(hash_file(self.output/ref),hashlib.sha256(raw).hexdigest())
        self.assertTrue(any(p.parent.name=='evidence-shards' for p in source_artifacts(self.output)))
