from test_wp21_support import ReplacementFixture
from test_static_fixes import elf,symbol
from compat.replacement_glibc import components
class GlibcComponentTests(ReplacementFixture):
    def manifest(self):
        return {'elf_objects':[elf('/lib/runtime',type='DYN',soname='libc.so.fixture')], 'filesystem_path_inventory_complete':True,'filesystem':[],
            'configurations':[{'path':'/etc/nsswitch.conf','normalized':'hosts: demo [NOTFOUND=return]\n'},
            {'path':'/usr/lib/gconv/gconv-modules','normalized':'module DEMO// OTHER// demo_codec 1\n'}]}
    def test_missing_nss_gconv_and_locale_are_unknown_medium(self):
        m=self.manifest();rows,findings=components(m,m,self.config,self.output,None)
        self.assertEqual({f['reason_code'] for f in findings},{'NSS_MODULE_MISSING','GCONV_MODULE_MISSING','LOCALE_DATA_MISSING'})
        self.assertTrue(all(f['status']=='UNKNOWN' and f['severity']=='MEDIUM' for f in findings))
    def test_existing_files_and_incomplete_inventory_do_not_prove_missing(self):
        m=self.manifest();m['filesystem']=[{'path':p,'type':'file'} for p in ('/lib/libnss_demo.so.2','/usr/lib/gconv/demo_codec.so','/usr/lib/locale/locale-archive')]
        self.assertEqual(components(m,m,self.config,self.output,None)[1],[])
        m['filesystem']=[];m['filesystem_path_inventory_complete']=False
        self.assertEqual(components(m,m,self.config,self.output,None)[1],[])
    def test_private_import_outside_glibc_and_untrusted_module_paths(self):
        m=self.manifest();m['elf_objects'].append(elf('/lib/demo.so',imports=[symbol('internal_demo@GLIBC_PRIVATE')]))
        m['configurations'][1]['normalized']='module DEMO// OTHER// ../../escape 1'
        rows,findings=components(m,m,self.config,self.output,None)
        self.assertTrue(any(f['reason_code']=='GLIBC_PRIVATE_IMPORTED' for f in findings));self.assertTrue(any(r.get('reason')=='GCONV_MODULE_PATH_UNSUPPORTED' for r in rows))
    def test_fresh_gconv_collection_is_separate_from_legacy_configurations(self):
        from compat.collect import collect
        from compat.images import Image
        root=self.base/'image';path=root/'usr/lib/gconv';path.mkdir(parents=True);(path/'gconv-modules').write_text('module DEMO// OTHER// demo_codec 1')
        image=Image(root,self.output,self.tools,'candidate');m=collect(image,'synthetic','candidate','static',self.tools,self.output)
        self.assertTrue(m.get('replacement_inputs'));self.assertFalse(any('/gconv/' in r['path'] for r in m['configurations']))
    def test_same_observed_runtime_source_is_not_misclassified_as_external(self):
        m=self.manifest();obj=elf('/lib/companion.so',type='DYN',imports=[symbol('internal_demo@GLIBC_PRIVATE')]);m['elf_objects'].append(obj)
        m['packages']=[{'name':'synthetic-core','arch':'armv7l','files':['/lib/runtime'],'sourcerpm':'synthetic-source.src.rpm'},
                       {'name':'synthetic-companion','arch':'armv7l','files':['/lib/companion.so'],'sourcerpm':'synthetic-source.src.rpm'}]
        rows,findings=components(m,m,self.config,self.output,None);self.assertFalse(any(f['reason_code']=='GLIBC_PRIVATE_IMPORTED' for f in findings))
    def test_unknown_runtime_source_does_not_invent_verified_ownership(self):
        m=self.manifest();m['elf_objects'].append(elf('/lib/demo.so',imports=[symbol('internal_demo@GLIBC_PRIVATE')]))
        rows,findings=components(m,m,self.config,self.output,None);row=next(f for f in findings if f['reason_code']=='GLIBC_PRIVATE_IMPORTED')
        self.assertIn('UNVERIFIED',row['candidate']['owner_class'])
    def test_optional_text_read_failure_does_not_poison_legacy_collection(self):
        from pathlib import Path
        from unittest.mock import patch
        from compat.images import Image
        from compat.collect import collect
        root=self.base/'image';directory=root/'usr/lib/gconv';directory.mkdir(parents=True);target=directory/'gconv-modules';target.write_text('module DEMO// OTHER// demo_codec 1')
        original=Path.read_bytes
        def read(path):
            if path==target:raise PermissionError('Synthetic optional text read denied')
            return original(path)
        image=Image(root,self.output,self.tools,'candidate')
        with patch.object(Path,'read_bytes',read):m=collect(image,'synthetic','candidate','static',self.tools,self.output)
        self.assertEqual(m['replacement_inputs'][0]['reason'],'TEXT_READ_UNAVAILABLE')
        self.assertFalse(any(row.get('component')=='/usr/lib/gconv/gconv-modules' for row in m['limitations']))
