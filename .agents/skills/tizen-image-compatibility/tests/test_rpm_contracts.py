"""Fabricated RPM header contracts, including script and file requirements."""
import copy
from test_framework import Environment
from compat.rpm_contracts import declarations,differences,stage,FIELDS
from compat.packages import parse_rpm_xml

class ContractTests(Environment):
    def package(self):
        p=parse_rpm_xml('<rpmHeader><rpmTag name="NAME"><string>fixture</string></rpmTag><rpmTag name="ARCH"><string>noarch</string></rpmTag>'
          '<rpmTag name="REQUIRENAME"><string>/bin/fixture</string><string>(fixture-a if fixture-b)</string></rpmTag>'
          '<rpmTag name="REQUIREFLAGS"><integer>520</integer><integer>0</integer></rpmTag>'
          '<rpmTag name="REQUIREVERSION"><string>2</string><string></string></rpmTag>'
          '<rpmTag name="RECOMMENDNAME"><string>fixture-weak</string></rpmTag><rpmTag name="RECOMMENDFLAGS"><integer>0</integer></rpmTag></rpmHeader>')[0]
        p.update(collection_status='COMPLETE',provenance={'kind':'installed_rpmdb'});return p

    def test_c02_03_header_contracts_include_versions_files_rich_weak_and_script_phase(self):
        a=self.blank()|{'packages':[self.package()]};old=copy.deepcopy(a);rows=list(declarations('baseline',a))
        file=next(r for r in rows if r.get('kind')=='FILE');self.assertEqual((file['version'],file['phases']),('2',['PRE']))
        self.assertTrue(any(r.get('kind')=='RICH_EXPRESSION' and r['phases']==['RUNTIME'] for r in rows))
        self.assertTrue(any(r.get('strength')=='WEAK' for r in rows))
        self.assertEqual({r['field'] for r in rows},set(FIELDS));self.assertEqual(a,old)
        b=copy.deepcopy(a);b['packages'][0]['requires'][0]['version']='3'
        self.assertEqual({r['change'] for r in differences(a,b)},{'ADDED','REMOVED'})

    def test_missing_headers_fields_and_unknown_flags_are_not_empty_success(self):
        self.assertEqual(next(declarations('baseline',self.blank()))['reason_code'],'RPM_HEADERS_UNAVAILABLE')
        p=self.package();p.pop('requires');rows=list(declarations('baseline',self.blank()|{'packages':[p]}))
        self.assertEqual(next(r for r in rows if r['field']=='requires')['status'],'UNKNOWN')
        for value in ('',None,1<<31):self.assertEqual(stage(value)[0],['UNKNOWN'])

    def test_multiversion_ambiguity_and_available_headers_stay_separate(self):
        p=self.package();a=self.blank()|{'packages':[p,p],'available_packages':[dict(p,provenance={'kind':'rpm_archive'})]}
        self.assertEqual({r['scope'] for r in declarations('baseline',a)},{'AVAILABLE','INSTALLED'})
        self.assertIn('RPM_PAIR_UNAVAILABLE_OR_MULTIVERSION',{r['reason_code'] for r in differences(a,a)})

    def test_legacy_archive_provenance_is_not_installed_scope(self):
        p=self.package();p['provenance']={'kind':'rpm_archive'}
        self.assertEqual({r['scope'] for r in declarations('baseline',self.blank()|{'packages':[p]})},{'AVAILABLE'})
