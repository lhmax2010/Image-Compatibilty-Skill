"""Synthetic non-ELF classifications and header reuse."""
import copy
from test_framework import Environment
from compat.nonelf_views import rows,classification
from compat.analysis_detail import publish,read_detail
from compat.file_facts import Collector
from compat.images import Image

class NonelfTests(Environment):
    def manifest(self,sha):
        paths=['/etc/fixture.conf','/usr/lib/systemd/system/fixture.service','/usr/share/dbus-1/fixture.xml','/lib/firmware/fixture.bin','/usr/bin/fixture.sh','/lib/fixture.so']
        records=[{'path':p,'type':'file','sha256':sha,'mode':'0644'} for p in paths]
        ref=publish(self.tools,'structure',{'status':'COMPLETE','records':records})
        fact=publish(self.tools,'structure',{'status':'COMPLETE','records':[{'path':p,'record_type':'METADATA','header_kind':'ELF' if p.endswith('.so') else 'SCRIPT' if p.endswith('.sh') else 'OTHER'} for p in paths]})
        return self.blank()|{'collection_complete':True,'filesystem':records,'rootfs_content':{'detail_files':[ref]},'file_facts':{'detail_files':[fact]},
            'configurations':[{'path':paths[1],'normalized':'ExecStart=/bin/fixture\nUser=fixture'}]}

    def test_c03_05_nonelf_classes_and_potential_startup_permission_loader_plugin_changes(self):
        a,b=self.manifest('a'*64),self.manifest('b'*64);old=copy.deepcopy((a,b));values=list(rows(self.output,a,b))
        self.assertEqual(len(values),5);self.assertTrue(all(v['change']=='CONTENT_CHANGED' for v in values))
        self.assertEqual({v['classification']['baseline']['class'] for v in values},{'CONFIGURATION','SYSTEMD_UNIT','DBUS_IPC','FIRMWARE','SCRIPT'})
        unit=next(v for v in values if v['component'].endswith('.service'))
        self.assertEqual(unit['observed_directive_keys']['baseline'],['ExecStart','User'])
        self.assertIn('PERMISSIONS',unit['potential_change_domains']);self.assertEqual((a,b),old)
        self.assertIn('LIBRARY_SEARCH',classification('/etc/ld.so.conf',{},'OTHER')[1])
        self.assertIn('PLUGIN_LOAD',classification('/etc/fixture-plugin.ini',{},'OTHER')[1])

    def test_missing_magic_and_hash_are_unknown_not_assumed_nonelf_or_unchanged(self):
        a=self.blank()|{'filesystem':[{'path':'/etc/fixture.conf','type':'file'}]}
        value=next(rows(self.output,a,a));self.assertEqual(value['status'],'UNKNOWN');self.assertEqual(value['change'],'UNKNOWN')

    def test_four_byte_header_uses_existing_read_and_survives_page_boundary(self):
        root=self.base/'input';root.mkdir();(root/'fixture').write_bytes(b'#!fixture')
        image=Image(root,self.workspace,self.tools,'baseline');c=Collector(self.tools,image,{})
        path,_,meta=next(image.walk());c.add(path,meta);c.header(path,b'#!fi')
        for i in range(1000):c.add('/synthetic'+str(i),{'type':'directory'})
        result=c.finish(True);first=read_detail(self.output,result['detail_files'][0])['records'][0]
        self.assertEqual(first['header_kind'],'SCRIPT');self.assertEqual(result['counts']['stored'],1001)

    def test_unpaired_archive_members_do_not_claim_installed_file_addition_or_removal(self):
        def m(identity):
            return self.blank()|{'collection_complete':True,'repository':{'archives':[{'id':identity,'package':{'name':'fixture','arch':'noarch'},
                'payload_files':[{'path':'/etc/fixture.conf','type':'file','sha256':'a'*64,'mode':'0644'}]}]}}
        values=list(rows(self.output,m('fixture-left'),m('fixture-right')))
        self.assertEqual(len(values),2)
        self.assertTrue(all(v['change']=='UNPAIRED_ARCHIVE_MEMBER' and v['status']=='UNKNOWN' for v in values))
