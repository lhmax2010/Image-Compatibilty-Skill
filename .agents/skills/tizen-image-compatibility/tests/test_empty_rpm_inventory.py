"""Synthetic RPM query outcomes distinguish absent data from installed counts."""
import copy,json
from unittest.mock import patch
from test_framework import Environment
from compat.images import Image
from compat.packages import collect_package_inventory
from compat.collect import collect
from compat.report import build_results,generate
from compat.core import validate_package_context,read_manifest

XML='<rpmHeader><rpmTag name="NAME"><string>fixture</string></rpmTag><rpmTag name="ARCH"><string>noarch</string></rpmTag></rpmHeader>'

class EmptyInventoryTests(Environment):
    def source(self,database=True):
        root=self.base/'input';(root/'var/lib/rpm').mkdir(parents=True)
        if database:(root/'var/lib/rpm/rpmdb.sqlite').write_bytes(b'fixture database')
        return Image(root,self.workspace,self.tools,'baseline')
    def query(self,text):
        return {'returncode':0,'stdout':text,'stderr':'','stdout_truncated':False,'stdout_evidence':'evidence/'+'a'*64+'.txt',
            'stderr_evidence':'evidence/'+'b'*64+'.txt','argv':['fixture-rpm','-qa']}
    def run_query(self,database,text):
        image=self.source(database)
        with patch.object(self.tools,'path',return_value='/fixture-rpm'),patch.object(self.tools,'run',return_value=self.query(text)) as command:
            values=collect_package_inventory(image,self.tools,self.workspace)
        return values,command
    def test_successful_empty_database_has_no_installed_zero_conclusion(self):
        (packages,archives,meta,limits),command=self.run_query(True,'')
        self.assertEqual(packages,[]);self.assertEqual(meta['status'],'EMPTY');self.assertIsNone(meta['installed_count'])
        self.assertEqual((meta['returned_records'],meta['query_status'],meta['execution'],meta['reason_code']),(0,'COMPLETE','PARTIAL','RPM_DATABASE_EMPTY'))
        self.assertTrue(limits);self.assertEqual(command.call_count,1)
        m=self.blank()|{'package_inventory':meta};validate_package_context(m)
        path=self.base/'empty.json';path.write_text(json.dumps(m));self.assertEqual(read_manifest(path)['package_inventory']['status'],'EMPTY')
        for count in (0,1):
            invalid=copy.deepcopy(m);invalid['package_inventory']['installed_count']=count
            with self.assertRaises(ValueError):validate_package_context(invalid)
    def test_successful_nonempty_database_retains_complete_behavior(self):
        (packages,archives,meta,limits),_=self.run_query(True,XML)
        self.assertEqual((meta['status'],meta['installed_count'],meta['execution']),('COMPLETE',1,'COMPLETE'))
        self.assertEqual(packages[0]['provenance']['kind'],'installed_rpmdb');self.assertFalse(limits)
    def test_missing_database_is_unavailable_not_empty_query(self):
        (packages,archives,meta,limits),command=self.run_query(False,'')
        self.assertEqual(meta['status'],'UNKNOWN');self.assertIsNone(meta['installed_count']);self.assertTrue(limits)
        self.assertEqual(command.call_count,0);self.assertNotIn('returned_records',meta)
    def test_empty_receipt_and_report_keep_unknown_inventory_and_repository_hint(self):
        image=self.source(True);self.config['analysis']['modes']=['packages']
        with patch.object(self.tools,'path',return_value='/fixture-rpm'),patch.object(self.tools,'run',return_value=self.query('')):
            a=collect(image,'synthetic','baseline','static',self.tools,self.workspace)
        self.assertEqual(a['collector_execution']['rpm']['status'],'PARTIAL')
        self.assertEqual(a['collector_execution']['rpm']['reason_code'],'RPM_DATABASE_EMPTY')
        b=copy.deepcopy(a);result=build_results(a,b,[],[],[],self.config);result['scope']='RUNTIME_ROOTFS'
        generate(self.output,a,b,result,self.config,tools=self.tools)
        summary=result['run_summary']
        self.assertIsNone(summary['statistics']['baseline']['installed_rpm_count'])
        self.assertEqual(summary['statistics']['baseline']['rpm_inventory_status'],'EMPTY')
        self.assertNotEqual(summary['checks']['installed_package_inventory']['status'],'COMPLETE')
        self.assertIn('RPM_DATABASE_EMPTY',summary['package_inventory_hints']['baseline'])
        self.assertIn('same build',(self.output/'summary.md').read_text())
        self.assertIn('same build',(self.output/'index.html').read_text())
