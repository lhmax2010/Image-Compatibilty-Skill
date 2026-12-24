"""Loopback-only repository acquisition and transport-policy regressions."""
import copy
import gzip
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch,MagicMock
import test_framework
import test_snapshot
from compat.core import DEFAULTS,InputError
from compat.snapshot import Client,SnapshotError
from compat.repository_download import acquire,verify_signature

class RepositoryHTTPTests(unittest.TestCase):
    def setUp(self):
        fixture=test_snapshot.SnapshotTests('test_profile_failure_statuses');fixture.setUp();self.addCleanup(fixture.doCleanups);self.fixture=fixture
        self.config=copy.deepcopy(DEFAULTS);self.config['snapshot'].update(http_allowed_hosts=['127.0.0.1'],allowed_hosts=['localhost'],backoff_seconds=0)
        self.base=fixture.base;self.url=fixture.url+'/repo/'
        self.payload=b'\xed\xab\xee\xdb'+b'x'*4096;self.sha=hashlib.sha256(self.payload).hexdigest()
        primary=('<metadata><package><checksum type="sha256">'+self.sha+'</checksum><size package="'+str(len(self.payload))+'"/><location href="packages/noarch/demo.rpm"/></package></metadata>').encode()
        packed=gzip.compress(primary,mtime=0)
        fixture.files.update({'/repo/repodata/repomd.xml':('<repomd><data type="primary"><location href="repodata/primary.xml.gz"/><checksum type="sha256">'+hashlib.sha256(packed).hexdigest()+'</checksum></data></repomd>').encode(),'/repo/repodata/primary.xml.gz':packed,'/repo/packages/noarch/demo.rpm':self.payload})
    def test_http_requires_opt_in_and_provenance_checksums_and_resume(self):
        config=copy.deepcopy(DEFAULTS)
        with self.assertRaises(SnapshotError):Client(config,self.base/'reject.jsonl').url(self.url)
        work=self.base/'fetch';directory=work/'cache'/self.sha;directory.mkdir(parents=True)
        (directory/'archive.tar.gz.part').write_bytes(self.payload[:64]);(directory/'partial.json').write_text(json.dumps({'sha256':self.sha,'url':self.url+'packages/noarch/demo.rpm','etag':'"old"'}))
        root,proof=acquire(self.url+'packages/',work,self.config)
        self.assertEqual(proof['transport'],'HTTP_UNVERIFIED');self.assertEqual(proof['packages'],1)
        self.assertEqual(next(root.rglob('*.rpm')).read_bytes(),self.payload)
        self.assertTrue(any(c['range']=='bytes=64-' for c in self.fixture.calls))
        before=len([c for c in self.fixture.calls if c['path'].endswith('.rpm')]);acquire(self.url,work,self.config)
        self.assertEqual(before,len([c for c in self.fixture.calls if c['path'].endswith('.rpm')]))
    def test_metadata_corruption_and_limits_refuse_before_payload(self):
        self.fixture.files['/repo/repodata/primary.xml.gz']+=b'bad'
        with self.assertRaisesRegex(InputError,'CHECKSUM_MISMATCH'):acquire(self.url,self.base/'bad',self.config)
        self.assertFalse(any(c['path'].endswith('.rpm') for c in self.fixture.calls))
    def test_no_cross_host_redirect_or_https_downgrade(self):
        client=Client(self.config,self.base/'requests.jsonl')
        with self.assertRaises(SnapshotError):
            with client.request(self.fixture.url+'/redirect'):pass
        response=SimpleNamespace(code=302,headers={'Location':self.url},close=lambda:None)
        with patch.object(client.opener,'open',return_value=response) as opened:
            with self.assertRaisesRegex(SnapshotError,'HTTPS cannot redirect'):
                with client.request('https://localhost/initial'):pass
            self.assertEqual(opened.call_count,1)
    def test_rpm_signature_failure_is_bounded_and_private(self):
        key=self.base/'public.key';key.write_bytes(b'synthetic public key');rpm=self.base/'demo.rpm';rpm.write_bytes(self.payload)
        directory=self.base/'proof';directory.mkdir()
        with patch('compat.repository_download.shutil.which',return_value='/usr/bin/rpm'),patch('compat.repository_download.Tools.capture_bounded',return_value=(1,'','VERIFIED')) as capture:
            with self.assertRaisesRegex(InputError,'RPM_SIGNATURE_VERIFICATION_FAILED'):verify_signature(rpm,[str(key)],directory,self.config)
            self.assertIn(str(directory/'signature-db'),capture.call_args.args[0]);self.assertIn('--import',capture.call_args.args[0])
    def test_workflow_url_plan_remains_read_only(self):
        import sys
        sys.path.insert(0,str(test_framework.SKILL/'scripts'))
        import compat_workflow as workflow
        job=self.base/'job.json';job.write_text(json.dumps({'baseline':self.url,'candidate':self.url,'output':'output'}))
        options=workflow.options(job);plan=workflow.plan(options,{name:True for name in workflow.TOOLS})
        self.assertFalse(plan['offline']);self.assertFalse(self.fixture.calls)

    def test_repodata_inside_packages_and_arch_subdirectories(self):
        prefix='/inside/packages/'
        for path,data in list(self.fixture.files.items()):
            if path.startswith('/repo/'):
                self.fixture.files[prefix+path[len('/repo/'):].replace('packages/noarch/','armv7l/')]=data.replace(b'packages/noarch/',b'armv7l/') if not path.endswith('.gz') else data
        primary=b'<metadata><package><checksum type="sha256">'+self.sha.encode()+b'</checksum><size package="4100"/><location href="armv7l/demo.rpm"/></package></metadata>'
        packed=gzip.compress(primary,mtime=0)
        self.fixture.files[prefix+'repodata/primary.xml.gz']=packed
        self.fixture.files[prefix+'repodata/repomd.xml']=b'<repomd><data type="primary"><location href="repodata/primary.xml.gz"/><checksum type="sha256">'+hashlib.sha256(packed).hexdigest().encode()+b'</checksum></data></repomd>'
        root,proof=acquire(self.fixture.url+prefix,self.base/'inside',self.config)
        self.assertEqual(proof['packages'],1);self.assertEqual(next(root.rglob('*.rpm')).read_bytes(),self.payload)
    def test_repository_count_and_byte_limits_before_package_download(self):
        self.config['analysis']['max_extract_bytes']=len(self.payload)-1
        with self.assertRaisesRegex(InputError,'REPOSITORY_BYTE_LIMIT'):acquire(self.url,self.base/'over',self.config)
        self.assertFalse(any(c['path'].endswith('.rpm') for c in self.fixture.calls))

    def test_streaming_metadata_enforces_existing_package_and_rss_limits(self):
        from compat.repository_download import package_rows
        self.config['rpm_payload']['max_packages']=1
        packed=gzip.decompress(self.fixture.files['/repo/repodata/primary.xml.gz'])
        doubled=packed.replace(b'</metadata>',packed[packed.index(b'<package>'):packed.index(b'</metadata>')]+b'</metadata>')
        content=gzip.compress(doubled,mtime=0);self.fixture.files['/repo/repodata/primary.xml.gz']=content
        old=self.fixture.files['/repo/repodata/repomd.xml'];self.fixture.files['/repo/repodata/repomd.xml']=old.replace(hashlib.sha256(gzip.compress(packed,mtime=0)).hexdigest().encode(),hashlib.sha256(content).hexdigest().encode())
        with self.assertRaisesRegex(InputError,'REPOSITORY_PACKAGE_LIMIT'):acquire(self.url,self.base/'counted',self.config)
        self.assertFalse(any(c['path'].endswith('.rpm') for c in self.fixture.calls))
        with patch('compat.analysis_budget.current_rss',return_value=self.config['analysis']['max_rss_bytes']+1):
            with self.assertRaisesRegex(InputError,'REPOSITORY_RSS_LIMIT'):list(package_rows(packed,self.config))

    def test_literal_plus_rpm_names_without_weakening_snapshot_paths(self):
        name='synthetic++.rpm';original=self.fixture.files['/repo/repodata/primary.xml.gz']
        packed=gzip.compress(gzip.decompress(original).replace(b'demo.rpm',name.encode()),mtime=0)
        self.fixture.files['/repo/repodata/primary.xml.gz']=packed
        self.fixture.files['/repo/repodata/repomd.xml']=self.fixture.files['/repo/repodata/repomd.xml'].replace(hashlib.sha256(original).hexdigest().encode(),hashlib.sha256(packed).hexdigest().encode())
        self.fixture.files['/repo/packages/noarch/'+name]=self.payload
        with self.assertRaises(SnapshotError):Client(self.config,self.base/'strict.jsonl').url(self.url+'packages/noarch/'+name)
        root,proof=acquire(self.url,self.base/'plus',self.config);self.assertTrue(next(root.rglob(name)).is_file())
        client=Client(self.config,self.base/'canonical.jsonl',repository_paths=True)
        for suffix in ('../escape','%2e%2e/escape','x%2fy','x%5cy','x%0ay','name?query'):
            with self.assertRaises(SnapshotError):client.url(self.url+suffix)

    def test_real_rpm_http_workflow_extracts_elf_without_installing(self):
        import shutil,contextlib,io
        if not all(shutil.which(n) for n in ('g++','readelf','rpm','rpmbuild','rpm2cpio')):
            self.skipTest('WP18_HTTP_REAL_RPM_TOOLS_UNAVAILABLE')
        from test_rpm_payload import RealRpmPayloadTests
        import compat_workflow
        factory=type('LocalPackages',(RealRpmPayloadTests,),{'root':self.base,'spec':self.base/'package.spec'})
        for label,changed,version in (('old',False,'1'),('new',True,'2')):
            binary=factory.build_library('http-'+label,changed);directory=self.base/label;directory.mkdir()
            rpm=factory.build_rpm(directory,'synthetic-http',version,binary);payload=rpm.read_bytes();sha=hashlib.sha256(payload).hexdigest()
            location='packages/x86_64/'+rpm.name
            primary=('<metadata><package><checksum type="sha256">'+sha+'</checksum><size package="'+str(len(payload))+'"/><location href="'+location+'"/></package></metadata>').encode()
            packed=gzip.compress(primary,mtime=0);prefix='/'+label+'/'
            self.fixture.files.update({prefix+location:payload,prefix+'repodata/primary.xml.gz':packed,
                prefix+'repodata/repomd.xml':('<repomd><data type="primary"><location href="repodata/primary.xml.gz"/><checksum type="sha256">'+hashlib.sha256(packed).hexdigest()+'</checksum></data></repomd>').encode()})
        policy=self.base/'policy.json';policy.write_text(json.dumps({'snapshot':{'http_allowed_hosts':['127.0.0.1']}}))
        job=self.base/'http-job.json';job.write_text(json.dumps({'baseline':self.fixture.url+'/old/','candidate':self.fixture.url+'/new/',
            'output':'http-report','cache':'http-cache','engine_config':'policy.json','objective':'EXPORT_SYMBOLS'}))
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            code=compat_workflow.main(['run','--config',str(job)])
        self.assertEqual(code,1)
        report=self.base/'http-report';summary=json.loads((report/'run-summary.json').read_text())
        self.assertEqual(summary['report_status'],'COMPLETE');self.assertEqual(summary['scope'],'RPM_REPOSITORY_PAYLOAD')
        self.assertEqual(summary['transport_notices'],{'baseline':'HTTP_UNVERIFIED','candidate':'HTTP_UNVERIFIED'})
        self.assertGreater(summary['finding_counts']['INCOMPATIBLE'],0)
        self.assertTrue((report/'elf-symbol-summary.csv').is_file());self.assertTrue((report/'symbol-differences.csv').is_file())
        self.assertFalse((self.base/'SCRIPTLET-RAN').exists())
        log=(report/'run.log').read_text();self.assertIn('STAGE REPOSITORY_BASELINE_PACKAGES',log);self.assertIn('STAGE REPOSITORY_CANDIDATE_PACKAGES',log)

    def test_signature_proof_uses_verified_records_not_filename_text(self):
        key=self.base/'public.key';key.write_bytes(b'synthetic public key')
        rpm=self.base/'signature-fixture.rpm';rpm.write_bytes(self.payload);directory=self.base/'signature-proof';directory.mkdir()
        prefix=str(rpm).encode()+b':'
        def check(body):
            def capture(argv,env,out,err,*args,**kwargs):
                if '--checksig' in argv:out.write(prefix+body)
                return 0,None,'VERIFIED'
            with patch('compat.repository_download.shutil.which',return_value='/usr/bin/rpm'),patch('compat.repository_download.Tools.capture_bounded',side_effect=capture):
                return verify_signature(rpm,[str(key)],directory,self.config)
        self.assertEqual(check(b'\n Header SHA256 digest: OK\n')['status'],'NOT_PRESENT')
        self.assertEqual(check(b'\n Header V4 RSA/SHA256 Signature, key ID deadbeef: OK\n Header SHA256 digest: OK\n')['status'],'VERIFIED')
        for body in (b'\n Header V4 RSA/SHA256 Signature, key ID deadbeef: NOKEY\n',b'\n unknown signature result\n',b''):
            with self.assertRaisesRegex(InputError,'RPM_SIGNATURE_RESULT_UNPARSED'):check(body)
