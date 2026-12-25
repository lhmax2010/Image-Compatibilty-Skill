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

    def workflow_job(self,name,baseline=None,candidate=None):
        import compat_workflow,contextlib,io
        policy=self.base/(name+'-policy.json');policy.write_text(json.dumps({'snapshot':{'http_allowed_hosts':['127.0.0.1']}}))
        job=self.base/(name+'-job.json');output=self.base/(name+'-report')
        job.write_text(json.dumps({'baseline':baseline or self.url,'candidate':candidate or self.url,'output':str(output),'cache':str(self.base/(name+'-cache')),'engine_config':str(policy),'objective':'EXPORT_SYMBOLS'}))
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):code=compat_workflow.main(['run','--config',str(job)])
        summary=json.loads((output/'run-summary.json').read_text());receipt=json.loads((output/'run-receipt.json').read_text())
        self.assertEqual(summary['execution_status'],'FAILED');self.assertEqual(summary['end_state'],'FAILED')
        self.assertEqual(receipt['end_state'],'FAILED');self.assertEqual(summary['exit']['code'],code)
        values={}
        for command in ('status','summary'):
            stdout=io.StringIO()
            with contextlib.redirect_stdout(stdout):self.assertEqual(compat_workflow.main([command,'--output',str(output)]),0)
            values[command]=json.loads(stdout.getvalue())
        self.assertEqual(values['status']['execution_status'],'FAILED')
        self.assertEqual(values['summary']['execution_status'],'FAILED')
        return code,summary,values
    def test_dispatch_repository_url_failure_is_final_and_visible(self):
        code,summary,views=self.workflow_job('url-failure',candidate=self.url+':bad/')
        self.assertEqual(code,2);self.assertEqual(summary['errors'][0]['reason_code'],'REPOSITORY_URL_COMPONENT_REJECTED')
        self.assertIn('REPOSITORY_URL_COMPONENT_REJECTED',views['status']['reason_codes'])
        self.assertNotIn('Requested work is running',json.dumps(summary));self.assertEqual(self.fixture.calls,[])
    def test_dispatch_http_failure_is_final_and_visible(self):
        self.fixture.modes['/repo/repodata/repomd.xml']='error'
        code,summary,views=self.workflow_job('http-failure')
        self.assertEqual(code,2);self.assertEqual(summary['errors'][0]['reason_code'],'REPOSITORY_HTTP_ERROR')
        self.assertIn('REPOSITORY_HTTP_ERROR',views['status']['reason_codes'])
        self.assertFalse(any(row['path'].endswith('.rpm') for row in self.fixture.calls))
    def test_dispatch_snapshot_and_arbitrary_caught_errors_keep_specific_codes(self):
        import compat_workflow
        for i,exc in enumerate((SnapshotError('HTTP_ERROR','HTTP 500'),RuntimeError('SYNTHETIC_STAGE_FAILED: controlled'),ValueError('synthetic invalid metadata'))):
            with self.subTest(case=i),patch.object(compat_workflow,'run',side_effect=exc):
                code,summary,views=self.workflow_job('dispatch-'+str(i))
            expected=getattr(exc,'code',None) or ('ANALYSIS_VALUE_ERROR' if type(exc) is ValueError else 'SYNTHETIC_STAGE_FAILED')
            self.assertEqual(summary['errors'][0]['reason_code'],expected)
            self.assertIn(expected,views['status']['reason_codes'])
    def test_returned_failure_without_final_summary_cannot_stay_running(self):
        from compat.workflow_receipts import managed,status
        output=self.base/'missing-final'
        self.assertEqual(managed(output,'run',lambda attempt:2),2)
        value=json.loads((output/'run-summary.json').read_text())
        self.assertEqual(value['execution_status'],'FAILED');self.assertEqual(value['errors'][0]['reason_code'],'COMPLETION_RECEIPT_MISSING')
        self.assertIn('COMPLETION_RECEIPT_MISSING',status(output)['reason_codes'])

    def snapshot_repositories(self,rows):
        root='/snapshot/repos/';by_repo={}
        for repo,arch in rows:by_repo.setdefault(repo,set()).add(arch)
        self.fixture.files[root]=''.join('<a href="'+repo+'/">entry</a>' for repo in sorted(by_repo)).encode()
        for repo,arches in by_repo.items():
            self.fixture.files[root+repo+'/']=''.join('<a href="'+arch+'/">entry</a>' for arch in sorted(arches)).encode()
            for arch in arches:
                prefix=root+repo+'/'+arch+'/'
                self.fixture.files[prefix]=b'<a href="packages/">packages</a>'
                self.copy_repository(prefix+'packages/')
        return self.fixture.url+'/snapshot/'
    def test_snapshot_root_discovers_one_arch_and_colon_project(self):
        url=self.snapshot_repositories([('fixture:project','armv7l')])
        root,proof=acquire(url,self.base/'snapshot-found',self.config)
        self.assertTrue(proof['discovered']);self.assertEqual(proof['discovery_arch'],'armv7l')
        self.assertEqual(proof['selected_relative_path'],'repos/fixture:project/armv7l/packages/')
        self.assertEqual(proof['root_selection'],'SNAPSHOT_REPOSITORY');self.assertEqual(proof['packages'],1)
        self.assertTrue(next(root.rglob('*.rpm')).is_file())
    def test_listing_percent_colon_discovers_unique_repository(self):
        url=self.snapshot_repositories([('fixture:project','armv7l')])
        self.fixture.files['/snapshot/repos/']=b'<a href="fixture%3Aproject/">entry</a>'
        root,proof=acquire(url,self.base/'listing-percent',self.config)
        self.assertEqual(proof['selected_relative_path'],'repos/fixture:project/armv7l/packages/')
        self.assertEqual(proof['packages'],1);self.assertTrue(next(root.rglob('*.rpm')).is_file())
        self.assertTrue(any('/fixture:project/' in row['path'] for row in self.fixture.calls))
        self.assertFalse(any('%' in row['path'] for row in self.fixture.calls))
    def test_listing_dot_prefix_colon_discovers_unique_repository(self):
        url=self.snapshot_repositories([('fixture:project','armv7l')])
        self.fixture.files['/snapshot/repos/']=b'<a href="./fixture:project/">entry</a>'
        root,proof=acquire(url,self.base/'listing-dot',self.config)
        self.assertEqual(proof['selected_relative_path'],'repos/fixture:project/armv7l/packages/')
        self.assertEqual(proof['packages'],1);self.assertTrue(next(root.rglob('*.rpm')).is_file())
        self.assertFalse(any('/./' in row['path'] for row in self.fixture.calls))
    def test_listing_decoded_unsafe_links_are_not_children(self):
        from compat.repository_download import _children
        url=self.fixture.url+'/snapshot/repos/'
        values=('bad%2Fchild/','bad%252Fchild/','./../x/','bad%5Cchild/',
                '/absolute/','//localhost/authority/','https://localhost/remote/',
                '././nested/','%2Fabsolute/','%252e%252e/','bad%00name/',
                'bad%ZZ/','bad?query/','bad#fragment/')
        self.fixture.files['/snapshot/repos/']=''.join('<a href="'+v+'">entry</a>' for v in values).encode()
        client=Client(self.config,self.base/'listing-unsafe.jsonl',repository_paths=True)
        self.assertEqual(_children(client,url),[])
        self.assertEqual([row['path'] for row in self.fixture.calls],['/snapshot/repos/'])
    def test_listing_equivalent_encodings_count_as_one_candidate(self):
        url=self.snapshot_repositories([('fixture:project','armv7l')])
        self.fixture.files['/snapshot/repos/']=b'<a href="fixture:project/">one</a><a href="fixture%3Aproject/">two</a><a href="./fixture:project/">three</a><a href="./fixture%3aproject/">four</a>'
        root,proof=acquire(url,self.base/'listing-equivalent',self.config)
        self.assertEqual(proof['packages'],1);self.assertTrue(next(root.rglob('*.rpm')).is_file())
        self.assertEqual(proof['selected_relative_path'],'repos/fixture:project/armv7l/packages/')
        self.assertEqual(sum(row['path']=='/snapshot/repos/fixture:project/' for row in self.fixture.calls),1)

    def test_direct_parent_and_packages_fallback_are_preserved(self):
        for name,suffix,selection in (('direct','','DIRECT'),('packages','packages/','PARENT_REPODATA'),('parent','child/','PARENT_REPODATA')):
            with self.subTest(case=name):
                root,proof=acquire(self.url+suffix,self.base/('root-'+name),self.config)
                self.assertFalse(proof['discovered']);self.assertEqual(proof['root_selection'],selection)
                self.assertIsNone(proof['selected_relative_path']);self.assertEqual(proof['url'],self.url)
    def test_snapshot_missing_root_has_final_code_and_zero_rpm_requests(self):
        code,summary,views=self.workflow_job('root-not-found',baseline=self.fixture.url+'/empty/')
        self.assertEqual(summary['errors'][0]['reason_code'],'REPOSITORY_ROOT_NOT_FOUND')
        self.assertEqual(summary['errors'][0]['candidate_count'],0)
        self.assertIn('REPOSITORY_ROOT_NOT_FOUND',views['status']['reason_codes'])
        self.assertNotIn(self.fixture.url,summary['errors'][0]['reason'])
        self.assertFalse(any(row['path'].endswith('.rpm') for row in self.fixture.calls))
    def test_snapshot_ambiguous_roots_have_count_only_failure(self):
        url=self.snapshot_repositories([('first','armv7l'),('second','armv7l')])
        code,summary,views=self.workflow_job('root-ambiguous',candidate=url)
        error=summary['errors'][0];self.assertEqual(error['reason_code'],'REPOSITORY_ROOT_AMBIGUOUS')
        self.assertEqual(error['candidate_count'],2);self.assertIn('REPOSITORY_ROOT_AMBIGUOUS',views['status']['reason_codes'])
        self.assertNotIn(self.fixture.url,error['reason']);self.assertNotIn('/snapshot/',error['reason'])
        work=self.base/'root-ambiguous-cache'
        self.assertFalse(any(row['url'].endswith('.rpm') for row in self.journal_rows(work)))
        self.assertFalse(any(row['path'].endswith('.rpm') for row in self.fixture.calls))
    def test_arch_selection_is_explicit_when_multiple_roots_exist(self):
        url=self.snapshot_repositories([('release','armv7l'),('release','aarch64')])
        with self.assertRaises(SnapshotError) as caught:acquire(url,self.base/'multi-arch',self.config)
        self.assertEqual(caught.exception.code,'REPOSITORY_ROOT_AMBIGUOUS');self.assertEqual(caught.exception.candidate_count,2)
        self.config['rpm_repository']['discovery_arch']='armv7l';self.fixture.calls.clear()
        root,proof=acquire(url,self.base/'chosen-arch',self.config)
        self.assertEqual(proof['discovery_arch'],'armv7l');self.assertTrue(next(root.rglob('*.rpm')).is_file())
        self.assertFalse(any('/aarch64/' in row['path'] for row in self.fixture.calls))
    def test_debug_and_debuginfo_repositories_and_arches_are_excluded(self):
        url=self.snapshot_repositories([('release','armv7l'),('debug','armv7l'),('release-debuginfo','armv7l'),('release','armv7l-debug')])
        root,proof=acquire(url,self.base/'debug-filter',self.config)
        self.assertEqual(proof['selected_relative_path'],'repos/release/armv7l/packages/')
        self.assertFalse(any('debug' in row['path'] for row in self.fixture.calls))
    def test_discovery_follows_only_safe_relative_children_at_three_levels(self):
        url=self.snapshot_repositories([('release','armv7l')])
        self.fixture.files['/snapshot/repos/']+=b'<a href="../">parent</a><a href="http://127.0.0.2/other/">remote</a><a href="//127.0.0.2/other/">authority</a><a href="/absolute/">absolute</a><a href="bad%2Fname/">encoded</a><a href=":bad/">bad</a><a href="deep/child/">nested</a>'
        acquire(url,self.base/'bounded-links',self.config)
        self.assertFalse(any('other' in row['path'] or 'absolute' in row['path'] or 'encoded' in row['path'] or 'deep' in row['path'] for row in self.fixture.calls))
        self.fixture.calls.clear();self.fixture.files['/snapshot/repos/release/armv7l/']=b'<a href="deeper/">nested</a>'
        self.copy_repository('/snapshot/repos/release/armv7l/deeper/packages/')
        with self.assertRaises(SnapshotError) as caught:acquire(url,self.base/'depth-limit',self.config)
        self.assertEqual(caught.exception.code,'REPOSITORY_ROOT_NOT_FOUND')
        self.assertFalse(any('/deeper/' in row['path'] for row in self.fixture.calls))
    def test_discovery_entry_and_metadata_byte_limits_fail_closed(self):
        url=self.fixture.url+'/snapshot/'
        self.fixture.files['/snapshot/repos/']=''.join('<a href="repo'+str(i)+'/">entry</a>' for i in range(65)).encode()
        with self.assertRaises(SnapshotError) as caught:acquire(url,self.base/'entry-limit',self.config)
        self.assertEqual(caught.exception.code,'REPOSITORY_DISCOVERY_LIMIT')
        self.config['snapshot']['max_metadata_bytes']=256
        self.fixture.files['/snapshot/repos/']=b'x'*257
        with self.assertRaises(SnapshotError) as caught:acquire(url,self.base/'listing-bytes',self.config)
        self.assertEqual(caught.exception.code,'REPOSITORY_HTTP_ERROR')
        self.assertFalse(any(row['path'].endswith('.rpm') for row in self.fixture.calls))
    def test_discovery_does_not_follow_redirects(self):
        from types import SimpleNamespace
        client=Client(self.config,self.base/'discovery-redirect.jsonl',repository_paths=True)
        response=SimpleNamespace(code=302,headers={'Location':self.url},close=lambda:None)
        with patch.object(client.opener,'open',return_value=response) as opened:
            with self.assertRaisesRegex(SnapshotError,'redirects are not followed'):
                client.metadata(self.fixture.url+'/snapshot/repos/',allow_redirects=False)
            self.assertEqual(opened.call_count,1)
    def test_discovery_arch_configuration_is_a_single_component(self):
        from compat.core import validate_config
        validate_config(self.config)
        for value in ('../arm','a/b',':arm','arm%3Avalue',None,3):
            with self.subTest(value=value):
                config=copy.deepcopy(self.config);config['rpm_repository']['discovery_arch']=value
                with self.assertRaises(ValueError):validate_config(config)
    def test_repomd_location_colon_is_rejected_without_primary_request(self):
        self.fixture.files['/repo/repodata/repomd.xml']=self.fixture.files['/repo/repodata/repomd.xml'].replace(b'repodata/primary.xml.gz',b'repodata/part:name.xml.gz')
        with self.assertRaisesRegex(InputError,'REPOSITORY_PATH_UNSAFE'):acquire(self.url,self.base/'repomd-colon',self.config)
        self.assertEqual([row['path'] for row in self.fixture.calls],['/repo/repodata/repomd.xml'])

    def test_discovered_packages_parent_repodata_is_preserved(self):
        url=self.snapshot_repositories([('release','armv7l')])
        parent='/snapshot/repos/release/armv7l/'
        self.copy_repository(parent)
        for key in list(self.fixture.files):
            if key.startswith(parent+'packages/repodata/'):del self.fixture.files[key]
        root,proof=acquire(url,self.base/'discovered-parent',self.config)
        self.assertTrue(proof['discovered']);self.assertEqual(proof['selected_relative_path'],'repos/release/armv7l/')
        self.assertTrue(next(root.rglob('*.rpm')).is_file())
    def test_malformed_repository_metadata_has_explicit_failed_summary(self):
        repomd=self.fixture.files['/repo/repodata/repomd.xml']
        original=self.fixture.files['/repo/repodata/primary.xml.gz']
        for i,data in enumerate((b'<metadata><package>',b'<metadata><package><checksum type="sha256">'+b'0'*64+b'</checksum></package></metadata>')):
            content=gzip.compress(data,mtime=0)
            self.fixture.files['/repo/repodata/primary.xml.gz']=content
            self.fixture.files['/repo/repodata/repomd.xml']=repomd.replace(hashlib.sha256(original).hexdigest().encode(),hashlib.sha256(content).hexdigest().encode())
            code,summary,views=self.workflow_job('malformed-'+str(i))
            self.assertEqual(summary['errors'][0]['reason_code'],'REPOSITORY_METADATA_INVALID')
            self.assertIn('REPOSITORY_METADATA_INVALID',views['status']['reason_codes'])
        self.assertFalse(any(row['path'].endswith('.rpm') for row in self.fixture.calls))
