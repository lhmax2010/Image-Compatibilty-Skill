"""Bounded loopback repository admission; no target program executes."""
import copy,gzip,hashlib,json,unittest
from unittest.mock import patch
import test_wp18_http as fixtures
from compat.core import InputError
from compat.repository_download import acquire,acquire_many,href
from compat.snapshot import Client,SnapshotError

class RepositoryAdmissionTests(unittest.TestCase):
    def setUp(self):
        case=fixtures.RepositoryHTTPTests('test_workflow_url_plan_remains_read_only');case.setUp();self.addCleanup(case.doCleanups)
        self.base,self.config,self.fixture,self.url=case.base,case.config,case.fixture,case.url
    def copy_repository(self,prefix):
        for path,data in list(self.fixture.files.items()):
            if path.startswith('/repo/'):self.fixture.files[prefix+path[len('/repo/'):]]=data
        return self.fixture.url+prefix
    def test_literal_colon_repository_components_pass_without_cache_changes(self):
        url=self.copy_repository('/snapshot/repos/fixture:project/armv7l/packages/')
        root,proof=acquire(url,self.base/'colon',self.config)
        self.assertEqual(proof['packages'],1)
        data=next(root.rglob('*.rpm'));self.assertEqual(data.parent.name,hashlib.sha256(data.read_bytes()).hexdigest())
        self.assertTrue(any('fixture:project/' in row['path'] for row in self.fixture.calls))
    def test_noncanonical_or_leading_colon_url_is_rejected_before_requests(self):
        values=(':bad/','bad%3Aproject/','bad%2Fpath/','../escape/','bad\\path/','bad\0path/','path?query','path#fragment','%2e%2e/','bad%ZZ/','bad%61/')
        for i,value in enumerate(values):
            with self.subTest(case=i),self.assertRaises(SnapshotError) as caught:
                acquire(self.url+value,self.base/('bad-'+str(i)),self.config)
            self.assertEqual(caught.exception.code,'REPOSITORY_URL_COMPONENT_REJECTED')
        with self.assertRaises(SnapshotError):Client(self.config,self.base/'userinfo.jsonl',repository_paths=True).url(self.url.replace('://','://@'))
        self.assertEqual(self.fixture.calls,[])
    def test_metadata_locations_still_reject_literal_colon(self):
        for value in ('part:project/file.rpm','nested/part:name.rpm','https://localhost/file.rpm'):
            with self.subTest(value=value),self.assertRaisesRegex(InputError,'REPOSITORY_PATH_UNSAFE'):href(value)
        packed=self.fixture.files['/repo/repodata/primary.xml.gz']
        altered=gzip.compress(gzip.decompress(packed).replace(b'demo.rpm',b'part:name.rpm'),mtime=0)
        self.fixture.files['/repo/repodata/primary.xml.gz']=altered
        self.fixture.files['/repo/repodata/repomd.xml']=self.fixture.files['/repo/repodata/repomd.xml'].replace(hashlib.sha256(packed).hexdigest().encode(),hashlib.sha256(altered).hexdigest().encode())
        with self.assertRaisesRegex(InputError,'REPOSITORY_PATH_UNSAFE'):acquire(self.url,self.base/'metadata-colon',self.config)
        self.assertFalse(any(row['path'].endswith('.rpm') for row in self.fixture.calls))
    def test_snapshot_filename_rules_are_not_relaxed(self):
        client=Client(self.config,self.base/'snapshot.jsonl')
        with self.assertRaises(SnapshotError):client.url(self.url+'fixture:project/')
        self.assertTrue(Client(self.config,self.base/'repo.jsonl',repository_paths=True).url(self.url+'fixture:project/').endswith('fixture:project/'))

    def journal_rows(self,work):
        return [json.loads(line) for p in work.rglob('requests.jsonl') for line in p.read_text().splitlines()]
    def test_both_urls_are_validated_before_metadata_or_package_requests(self):
        with self.assertRaises(SnapshotError):
            acquire_many({'baseline':self.url,'candidate':self.url+':bad/'},self.base/'pair-url',self.config)
        self.assertEqual(self.fixture.calls,[])
        self.assertEqual(self.journal_rows(self.base/'pair-url'),[])
    def test_both_primary_documents_precede_first_package_request(self):
        candidate=self.copy_repository('/candidate/')
        work=self.base/'pair-order'
        result=acquire_many({'baseline':self.url,'candidate':candidate},work,self.config)
        self.assertEqual(set(result),{'baseline','candidate'})
        journal=self.journal_rows(work)
        self.assertEqual(sum(row['url'].endswith('.rpm') for row in journal),2)
        paths=[row['path'] for row in self.fixture.calls];first=next(i for i,path in enumerate(paths) if path.endswith('.rpm'))
        self.assertLess(paths.index('/repo/repodata/primary.xml.gz'),first)
        self.assertLess(paths.index('/candidate/repodata/primary.xml.gz'),first)
    def test_either_side_metadata_failure_sends_zero_rpm_requests(self):
        for side in ('baseline','candidate'):
            with self.subTest(side=side):
                candidate=self.copy_repository('/candidate/')
                prefix='/repo/' if side=='baseline' else '/candidate/'
                original=self.fixture.files[prefix+'repodata/primary.xml.gz']
                self.fixture.files[prefix+'repodata/primary.xml.gz']=original+b'corrupt'
                self.fixture.calls.clear();work=self.base/('pair-bad-'+side)
                with self.assertRaisesRegex(InputError,'CHECKSUM_MISMATCH'):
                    acquire_many({'baseline':self.url,'candidate':candidate},work,self.config)
                self.assertFalse(any(row['url'].endswith('.rpm') for row in self.journal_rows(work)))
                self.assertFalse(any(row['path'].endswith('.rpm') for row in self.fixture.calls))
                self.fixture.files[prefix+'repodata/primary.xml.gz']=original
    def test_candidate_package_count_and_bytes_are_checked_before_any_rpm(self):
        candidate=self.copy_repository('/candidate/')
        original=self.fixture.files['/candidate/repodata/primary.xml.gz']
        raw=gzip.decompress(original);package=raw[raw.index(b'<package>'):raw.index(b'</metadata>')]
        for case in ('count','bytes'):
            with self.subTest(case=case):
                config=copy.deepcopy(self.config)
                if case=='count':
                    config['rpm_payload']['max_packages']=1
                    data=raw.replace(b'</metadata>',package.replace(b'demo.rpm',b'another.rpm')+b'</metadata>')
                else:data=raw.replace(b'package="4100"',b'package="999999999999"')
                content=gzip.compress(data,mtime=0)
                self.fixture.files['/candidate/repodata/primary.xml.gz']=content
                repomd=self.fixture.files['/repo/repodata/repomd.xml']
                self.fixture.files['/candidate/repodata/repomd.xml']=repomd.replace(hashlib.sha256(original).hexdigest().encode(),hashlib.sha256(content).hexdigest().encode())
                self.fixture.calls.clear();work=self.base/('pair-limit-'+case)
                with self.assertRaisesRegex(InputError,'REPOSITORY_(PACKAGE|BYTE)_LIMIT'):
                    acquire_many({'baseline':self.url,'candidate':candidate},work,config)
                self.assertFalse(any(row['url'].endswith('.rpm') for row in self.journal_rows(work)))
                self.assertFalse(any(row['path'].endswith('.rpm') for row in self.fixture.calls))
