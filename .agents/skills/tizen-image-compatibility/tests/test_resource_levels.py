"""Three-level byte observations; fabricated identities, geometry and packages."""
import copy,io,os,tarfile
from test_framework import Environment
from compat.file_facts import Collector,rows as facts
from compat.resource_levels import rows,union
from compat.analysis_detail import publish,restore_details
from compat.images import Image
from compat.report_io import csv_reader


class LevelTests(Environment):
    def manifest(self,size,identical_identity=True):
        paths=['/lib/fixture.so','/lib/fixture-alias.so'];objects=[];entries=[]
        for i,path in enumerate(paths):
            detail={'status':'COMPLETE','reason_codes':[],
                'sections':[{'offset':0,'size':20,'type_id':1},{'offset':10,'size':20,'type_id':1},{'offset':0,'size':500,'type_id':8}],
                'program_headers':[{'type':'LOAD','offset':0,'filesz':32,'vaddr':4096,'memsz':64},
                                   {'type':'LOAD','offset':16,'filesz':32,'vaddr':4112,'memsz':64}]}
            objects.append({'path':path,'sha256':'a'*64,'size':size,'structure':{'detail_file':publish(self.tools,'structure',detail)}})
            entries.append({'record_type':'METADATA','path':path,'type':'file','size':size,
                            'file_identity':'fixture-id' if identical_identity else 'fixture-'+str(i)})
        ref=publish(self.tools,'structure',{'status':'COMPLETE','reason_codes':[],'records':entries})
        return self.blank()|{'elf_objects':objects,'collection_complete':True,
            'packages':[{'name':'fixture','arch':'noarch','files':paths,'size':size}],
            'file_facts':{'status':'COMPLETE','detail_files':[ref]}}

    def test_c05_04_three_levels_exact_unions_hardlinks_and_ratios(self):
        a,b=self.manifest(100),self.manifest(200);old=copy.deepcopy((a,b));values=list(rows(self.output,a,b,{}))
        self.assertEqual((a,b),old);self.assertEqual({r['level'] for r in values},{'ELF','PACKAGE','IMAGE'})
        image={r['metric']:r for r in values if r['level']=='IMAGE'}
        self.assertEqual((image['file_bytes']['baseline'],image['file_bytes']['candidate'],image['file_bytes']['absolute_delta'],image['file_bytes']['percent_delta']),(100,200,100,100.))
        self.assertEqual(image['section_file_union']['baseline'],30)
        self.assertEqual(image['load_file_union']['baseline'],48);self.assertEqual(image['load_mem_union']['baseline'],80)
        package=next(r for r in values if r['level']=='PACKAGE' and r['metric']=='file_bytes')
        self.assertEqual(package['baseline'],100)

    def test_zero_baseline_na_unknown_identity_and_equal_content_not_deduplicated(self):
        a=self.blank()|{'collection_complete':True,'file_facts':{'status':'COMPLETE','detail_files':[]}}
        b=self.manifest(100,False);values=list(rows(self.output,a,b,{}))
        image=next(r for r in values if r['level']=='IMAGE' and r['metric']=='file_bytes')
        self.assertEqual(image['candidate'],200);self.assertEqual(image['absolute_delta'],200)
        self.assertIsNone(image['percent_delta']);self.assertEqual(image['ratio_status'],'N_A_ZERO_BASELINE')
        missing=self.manifest(100);missing.pop('file_facts')
        image=next(r for r in rows(self.output,missing,missing,{}) if r['level']=='IMAGE' and r['metric']=='file_bytes')
        self.assertIsNone(image['baseline']);self.assertEqual(image['status'],'UNKNOWN')

    def test_numeric_negative_csv_delta_and_unknown_legacy_geometry(self):
        from compat.resource_levels import write,metrics
        a,b=self.manifest(200),self.manifest(100);write(self.output,a,b,{},self.config,None)
        with (self.output/'resource-level-deltas.csv').open() as stream:
            image=next(r for r in csv_reader(stream) if r['level']=='IMAGE' and r['metric']=='file_bytes')
        self.assertEqual(image['absolute_delta'],'-100');self.assertEqual(float(image['percent_delta']),-50.)
        detail={'status':'COMPLETE','sections':[{'name':'.fixture','size':5}],'program_headers':[]}
        ref=publish(self.tools,'structure',detail)
        self.assertIsNone(metrics(self.output,{'size':10,'structure':{'detail_file':ref}})['section_file_union'])

    def test_collected_inode_companion_preserves_legacy_rows_and_restores_verified_pages(self):
        root=self.base/'input';root.mkdir();(root/'a').write_bytes(b'fixture');os.link(root/'a',root/'b')
        image=Image(root,self.workspace,self.tools,'baseline');original=[copy.deepcopy(m) for _,_,m in image.walk()]
        collector=Collector(self.tools,image,{'uid_gid_mode':'OBSERVABLE'})
        for path,_,meta in image.walk():collector.add(path,meta)
        summary=collector.finish(True);manifest={'file_facts':summary}
        entries=list(facts(self.output,manifest));self.assertEqual(entries[0]['file_identity'],entries[1]['file_identity'])
        self.assertEqual([m for _,_,m in image.walk()],original)
        from compat.core import Tools
        other=Tools(self.base/'restored',self.config);restore_details(manifest,self.output,other)
        self.assertEqual(list(facts(other.output,manifest)),entries)

    def test_tar_materialized_links_retain_original_header_group_and_limits_do_not_expand(self):
        archive=self.base/'input.tar'
        with tarfile.open(archive,'w') as t:
            f=tarfile.TarInfo('a');f.size=7;t.addfile(f,io.BytesIO(b'fixture'))
            f=tarfile.TarInfo('b');f.type=tarfile.LNKTYPE;f.linkname='a';t.addfile(f)
        image=Image(archive,self.workspace,self.tools,'baseline');collector=Collector(self.tools,image,{'uid_gid_mode':'ARCHIVE_METADATA'})
        for path,_,meta in image.walk():collector.add(path,meta)
        entries=list(facts(self.output,{'file_facts':collector.finish(True)}))
        self.assertEqual(entries[0]['file_identity'],entries[1]['file_identity']);self.assertTrue(all(r['identity_source']=='TAR_HEADERS' for r in entries))
        self.config['analysis']['max_extract_files']=1;collector=Collector(self.tools,image,{})
        for path,_,meta in image.walk():collector.add(path,meta)
        self.assertIn('FILE_FACT_LIMIT',collector.finish(True)['reason_codes'])
