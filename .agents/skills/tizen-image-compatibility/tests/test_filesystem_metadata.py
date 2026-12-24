"""Synthetic image metadata; no host-target lookup or permission verdict."""
import copy,io,tarfile
from test_framework import Environment
from compat.filesystem_metadata import prepare,compare,resolve_link
from compat.file_facts import Collector
from compat.analysis_detail import publish
from compat.images import Image

class MetadataTests(Environment):
    def manifest(self,mode=0o644,uid=1,gid=2):
        return self.blank()|{'collection_complete':True,'filesystem':[{'path':'/fixture','type':'file','mode':mode,'uid':uid,'gid':gid}],
            'image':{'input_evidence_scope':{'uid_gid_mode':'OBSERVABLE','hardlinks':'OBSERVABLE'}}}

    def test_c03_03_modes_owners_and_all_special_bits_are_separate_observations(self):
        a,b=self.manifest(),self.manifest(0o7755,3,4);old=copy.deepcopy((a,b))
        row=next(compare(prepare(self.output,a),prepare(self.output,b)))
        fields={x['field']:x for x in row['fields']}
        for name in ('mode','uid','gid','suid','sgid','sticky'):self.assertEqual(fields[name]['status'],'CHANGED')
        self.assertEqual((a,b),old)

    def test_ext_and_suppressed_ownership_loss_never_becomes_unchanged(self):
        for loss in ({'ownership':'NOT_RESTORED'},{'xattr_restore':'SUPPRESSED_BY_SANDBOX'}):
            a=self.manifest();a['image']['extraction_metadata_loss']=loss
            row=next(compare(prepare(self.output,a),prepare(self.output,a)))
            fields={x['field']:x for x in row['fields']}
            self.assertEqual(fields['uid']['status'],'UNKNOWN');self.assertEqual(fields['gid']['status'],'UNKNOWN')
            self.assertEqual(fields['mode']['status'],'UNCHANGED')

    def test_virtual_links_absolute_relative_cycles_and_excluded_or_incomplete_paths(self):
        rows={'/l':{'type':'symlink','target':'/bin/sh'},'/virtual':{'type':'file'},'/r':{'type':'symlink','target':'../../virtual'}}
        self.assertEqual(resolve_link('/l',rows,True)['status'],'BROKEN')
        self.assertEqual(resolve_link('/r',rows,True)['target'],'/virtual')
        rows['/l']['target']='/l';self.assertEqual(resolve_link('/l',rows,True)['reason_code'],'SYMLINK_CYCLE')
        rows['/l']['target']='/proc/fixture';self.assertEqual(resolve_link('/l',rows,True)['status'],'UNKNOWN')
        self.assertEqual(resolve_link('/missing',rows,False)['status'],'UNKNOWN')

    def with_links(self,identity,paths):
        a=self.manifest();records=[{'record_type':'METADATA','path':p,'type':'file','file_identity':identity,
            'original_link_status':'OBSERVED','identity_source':'OBSERVED_REPRESENTATION'} for p in paths]
        a['filesystem']=[dict(a['filesystem'][0],path=p) for p in paths]
        a['file_facts']={'detail_files':[publish(self.tools,'structure',{'status':'COMPLETE','records':records})]};return a

    def test_link_topology_compares_members_not_representation_inode_numbers(self):
        a,b=self.with_links('left',['/a','/b']),self.with_links('right',['/a','/b'])
        row=next(compare(prepare(self.output,a),prepare(self.output,b)))
        self.assertEqual(next(x for x in row['fields'] if x['field']=='hardlink_group')['status'],'UNCHANGED')
        b=self.with_links('right',['/a','/c']);row=next(compare(prepare(self.output,a),prepare(self.output,b)))
        self.assertEqual(next(x for x in row['fields'] if x['field']=='hardlink_group')['status'],'CHANGED')

    def test_tar_link_through_symlink_does_not_invent_original_file_group(self):
        archive=self.base/'input.tar'
        with tarfile.open(archive,'w') as t:
            f=tarfile.TarInfo('a');f.size=1;t.addfile(f,io.BytesIO(b'x'))
            f=tarfile.TarInfo('s');f.type=tarfile.SYMTYPE;f.linkname='a';t.addfile(f)
            f=tarfile.TarInfo('h');f.type=tarfile.LNKTYPE;f.linkname='s';t.addfile(f)
        image=Image(archive,self.workspace,self.tools,'baseline');collector=Collector(self.tools,image,{})
        original=[]
        for path,_,meta in image.walk():original.append(copy.deepcopy(meta));collector.add(path,meta)
        self.assertEqual(original,[m for _,_,m in image.walk()])
        m=self.blank()|{'filesystem':original,'file_facts':collector.finish(True)}
        side=prepare(self.output,m);self.assertNotIn('/h',side['links'])

    def test_unavailable_repository_tree_is_explicit_not_an_empty_verified_inventory(self):
        m=self.blank()|{'repository':{'archives':[]},'collection_complete':True}
        values=list(compare(prepare(self.output,m),prepare(self.output,m)))
        self.assertEqual(len(values),2);self.assertTrue(all(v['status']=='UNKNOWN' for v in values))
        m.pop('repository');values=list(compare(prepare(self.output,m),prepare(self.output,m)))
        self.assertTrue(all(v['reason_code']=='EMPTY_FILESYSTEM_INVENTORY' and v['status']=='NOT_APPLICABLE' for v in values))
