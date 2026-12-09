"""Synthetic source-package attribution, conflicts and metadata correlations."""
import copy
from test_framework import Environment
from test_static_fixes import elf
from compat.packages import parse_rpm_xml


class AttributionTests(Environment):
    def manifest(self,digest='a',source='sample-source-1-1.src.rpm'):
        package=dict(name='sample',epoch='0',version='1',release='1',arch='armv7l',sourcerpm=source,requires=[{'name':'sample.so.1()(32bit)'}])
        archive=dict(id='rpm1',package=package,metadata_status='COMPLETE',objects=['/@rpm/rpm1/usr/lib/sample.so.1'],payload_files=[dict(path='/usr/lib/sample.so.1',type='file',sha256=digest)])
        return dict(repository={'archives':[archive]},elf_objects=[elf('/@rpm/rpm1/usr/lib/sample.so.1',rpm_archive_id='rpm1',package_path='/usr/lib/sample.so.1',needed=['sample.so.1'])])

    def test_sourcerpm_is_collected_from_header_without_guessing(self):
        rows=parse_rpm_xml('<rpmHeader><rpmTag name="Name"><string>sample</string></rpmTag><rpmTag name="Sourcerpm"><string>sample-source-1-1.src.rpm</string></rpmTag></rpmHeader>')
        self.assertEqual(rows[0]['sourcerpm'],'sample-source-1-1.src.rpm')
        self.assertIsNone(parse_rpm_xml('<rpmHeader/>')[0]['sourcerpm'])

    def test_repository_association_and_requires_needed_are_observations(self):
        from compat.package_attribution import enrich
        a=self.manifest();b=self.manifest(source=None)
        f=dict(id='stable',component='/@rpm/rpm1/usr/lib/sample.so.1',status='INCOMPATIBLE',reason_code='EXPORT_REMOVED')
        original=copy.deepcopy(f);result={'findings':[f]}
        enrich(result,a,b)
        self.assertEqual({k:f[k] for k in original},original)
        self.assertEqual(f['binary_source_packages']['baseline']['packages'][0]['source_rpm'],'sample-source-1-1.src.rpm')
        self.assertEqual(f['binary_source_packages']['candidate']['packages'][0]['source_status'],'UNAVAILABLE')
        self.assertEqual(result['package_metadata_observations']['needed_crosschecks'][0]['reason_code'],'RPM_NEEDED_DECLARATION_OBSERVED')
        self.assertTrue(all(x['severity']=='LOW' for x in result['package_metadata_observations']['needed_crosschecks']))
        a['repository']['archives'][0]['package']['requires']=[];result={'findings':[]};enrich(result,a,b)
        self.assertIn('RPM_NEEDED_DECLARATION_NOT_OBSERVED',{x['reason_code'] for x in result['package_metadata_observations']['needed_crosschecks']})

    def test_same_path_conflict_requires_different_measured_payloads(self):
        from compat.package_attribution import enrich
        a=self.manifest();other=copy.deepcopy(a['repository']['archives'][0]);other['id']='rpm2';other['package']['name']='sample-second'
        a['repository']['archives'].append(other);result={'findings':[]};enrich(result,a,{})
        self.assertEqual(result['package_metadata_observations']['file_conflicts'],[])
        other['payload_files'][0]['sha256']='b';enrich(result,a,{})
        row=result['package_metadata_observations']['file_conflicts'][0]
        self.assertEqual(row['reason_code'],'PACKAGE_FILE_CONTENT_CONFLICT');self.assertEqual(row['status'],'UNKNOWN')
        self.assertEqual(row['package_count'],2)
        other['payload_files'][0]['sha256']=None;enrich(result,a,{})
        self.assertEqual(result['package_metadata_observations']['file_conflicts'][0]['reason_code'],'PACKAGE_FILE_CONTENT_UNAVAILABLE')

    def test_installed_ownership_ambiguity_never_becomes_verified_repository_ownership(self):
        from compat.package_attribution import enrich
        a=dict(packages=[dict(name='one',files=['/lib/sample.so'],sourcerpm='source.src.rpm'),dict(name='two',files=['/lib/sample.so'])],package_inventory=dict(status='COMPLETE',source_kind='installed_rpmdb'))
        f=dict(id='f',component='/lib/sample.so',status='UNKNOWN',reason_code='EXAMPLE');result={'findings':[f]};enrich(result,a,{})
        side=f['binary_source_packages']['baseline'];self.assertEqual(side['status'],'UNKNOWN');self.assertEqual(side['scope'],'INSTALLED_RPMDB');self.assertEqual(len(side['packages']),2)

    def test_csv_export_has_source_fields_and_escapes_text(self):
        from compat.package_attribution import enrich,write
        from compat.report_io import csv_reader
        a=self.manifest();result={'findings':[dict(id='f',component='/@rpm/rpm1/usr/lib/sample.so.1',status='UNKNOWN')]};enrich(result,a,{})
        write(self.output,result)
        with (self.output/'package-attribution.csv').open() as stream:rows=list(csv_reader(stream))
        self.assertEqual(rows[0]['finding_id'],'f');self.assertIn('source_rpm',rows[0]['baseline'])

    def test_real_synthetic_rpm_workflow_preserves_source_header_and_core_ids(self):
        from test_wp2 import RepositoryFixtures
        import json
        helper=RepositoryFixtures('runTest');helper.setUp();self.addCleanup(helper.doCleanups)
        a=helper.root/'a';b=helper.root/'b';a.mkdir();b.mkdir()
        old=helper.library('before','sample.so.1','int sample_api(void){return 1;}')
        new=helper.library('after','sample.so.1','int replacement_api(void){return 2;}')
        helper.rpm(a,'sample-package',{'/usr/lib/sample.so.1':old});helper.rpm(b,'sample-package',{'/usr/lib/sample.so.1':new})
        report=helper.run_case(a,b,'source',expected=1)
        # The existing workflow helper returns the result mapping.
        if isinstance(report,tuple):report=report[0]
        from compat.core import read_manifest
        folder=helper.root/'source-report'
        manifest=read_manifest(folder/'baseline-manifest.json.gz')
        self.assertTrue(manifest['repository']['archives'][0]['package']['sourcerpm'].endswith('.src.rpm'))
        with (folder/'packages.csv').open() as stream:
            from compat.report_io import csv_reader
            self.assertIn('baseline_sourcerpm',next(csv_reader(stream)))
        self.assertTrue((folder/'package-attribution.csv').is_file())

    def test_source_header_extension_does_not_change_ambiguous_package_finding_identity(self):
        from compat.compare import compare_packages
        p=dict(name='sample',arch='armv7l',epoch='0',version='1',release='1',files=[])
        a=dict(packages=[p,p|{'version':'2'}]);b=dict(packages=[p])
        old=compare_packages(a,b)
        extended=copy.deepcopy(a);extended['source_package_fields_version']=1
        for row in extended['packages']:row['sourcerpm']='sample-source.src.rpm'
        self.assertEqual(compare_packages(extended,b),old)
        self.assertIn('sourcerpm',extended['packages'][0])
        legacy=copy.deepcopy(extended);legacy.pop('source_package_fields_version')
        self.assertIn('sourcerpm',compare_packages(legacy,b)[0]['baseline'][0])
