"""New observations are additive; only the explicit design rules confirm breaks."""
import copy
from test_framework import Environment
from test_static_fixes import elf,symbol
from compat.analysis_detail import publish
from compat.structured_compare import compare_structured
from compat.core import load_config,validate_config,InputError


class StructuredComparisonTests(Environment):
    def obj(self,**changes):
        detail={'status':'COMPLETE','reason_codes':[],
            'header':{'class':'ELF32','type':'DYN','machine':40,'entry':0},
            'sections':[],
            'program_headers':[{'index':0,'type':'LOAD','type_id':1,'offset':0,'vaddr':4096,
                'filesz':16,'memsz':16,'flags':5,'align':4096}],
            'dynamic':{'status':'COMPLETE','tags':{}},'load':{'reason_codes':[]},
            'relr':{'encoded_entries':0,'decoded_relocations':0,'tables':[]}}
        detail.update(changes)
        obj=elf('/lib/fixture.so',type='DYN',exports=[symbol('fixture')],machine='ARM')
        obj['structure']={'status':detail['status'],'detail_file':publish(self.tools,'structure',detail)}
        return obj

    def compare(self,a,b):
        return compare_structured(self.blank()|{'elf_objects':[a]},self.blank()|{'elf_objects':[b]},
                                  self.config,self.output)

    def test_target_configuration_accepts_known_values_and_rejects_invalid_pages(self):
        file=self.base/'config.json';file.write_text('{"target":{"page_size":4096,"glibc":"2.35"}}')
        config=load_config(file);self.assertEqual(config['target']['page_size'],4096)
        for invalid in (True,-1,3,'4096'):
            config['target']['page_size']=invalid
            with self.assertRaises(InputError):validate_config(config)

    def test_small_alignment_with_target_page_congruence_is_not_incompatible(self):
        a=self.obj();detail=copy.deepcopy(__import__('compat.analysis_detail',fromlist=['read_detail']).read_detail(
            self.output,a['structure']['detail_file']))
        detail['program_headers'][0]['align']=512;b=self.obj(**detail)
        self.config['target']['page_size']=4096
        rows=self.compare(a,b)
        self.assertTrue(any(f['reason_code']=='PT_LOAD_SMALL_ALIGNMENT_OBSERVED' and f['status']=='UNKNOWN' for f in rows))
        self.assertFalse(any(f['status']=='INCOMPATIBLE' for f in rows))
        self.config['target']['page_size']=None
        self.assertFalse(any(f['status']=='INCOMPATIBLE' for f in self.compare(a,b)))

    def test_actual_target_page_incongruence_needs_complete_geometry_and_known_page(self):
        from test_elf_structure import image32
        from compat.elf_struct import read_structure
        import struct
        raw=bytearray(image32(load_align=512));struct.pack_into('<I',raw,52+8,4608)
        struct.pack_into('<I',raw,296+12,4832)
        path=self.base/'page-fixture';path.write_bytes(raw);detail=read_structure(path)
        self.assertEqual(detail['status'],'COMPLETE')
        a,b=self.obj(),self.obj(**detail);self.config['target']['page_size']=4096
        rows=self.compare(a,b)
        self.assertTrue(any(r['reason_code']=='PT_LOAD_PAGE_SIZE_UNSUPPORTED' and r['status']=='INCOMPATIBLE' for r in rows))
        self.config['target']['page_size']=None
        self.assertFalse(any(r['status']=='INCOMPATIBLE' for r in self.compare(a,b)))
        self.config['target']['page_size']=4096;b=self.obj(**(detail|{'status':'PARTIAL'}))
        self.assertFalse(any(r['status']=='INCOMPATIBLE' for r in self.compare(a,b)))

    def test_invalid_or_incomplete_geometry_never_grants_a_confirmed_page_break(self):
        a=self.obj();b=self.obj(status='PARTIAL',reason_codes=['STRUCTURE_BUDGET_EXCEEDED'])
        self.config['target']['page_size']=65536
        self.assertFalse(any(f['status']=='INCOMPATIBLE' for f in self.compare(a,b)))

    def test_dynamic_flags_and_initializers_change_as_unknown_only(self):
        a=self.obj();b=self.obj(dynamic={'status':'COMPLETE','tags':{'FLAGS':[8],'INIT_ARRAYSZ':[16],'INIT_ARRAY':[1234]}})
        rows=self.compare(a,b);reasons={f['reason_code'] for f in rows}
        self.assertIn('DYNAMIC_FLAGS_CHANGED',reasons);self.assertIn('INITIALIZATION_CHANGED',reasons)
        self.assertTrue(all(f['status']=='UNKNOWN' for f in rows))

    def test_textrel_and_irelative_are_risks_not_confirmed_failures(self):
        a=self.obj();b=self.obj(dynamic={'status':'COMPLETE','tags':{'TEXTREL':[0]}})
        for obj,n in ((a,0),(b,1)):
            obj['relocations']={'status':'COMPLETE','counts':{'total':n,'by_type':{},'by_class':{'IRELATIVE':n}}}
        rows=self.compare(a,b)
        self.assertTrue({'TEXTREL_ADDED','IRELATIVE_ADDED'}<={f['reason_code'] for f in rows})
        self.assertFalse(any(f['status']=='INCOMPATIBLE' for f in rows))

    def test_relr_loader_gate_needs_observed_format_and_known_loader_version(self):
        a=self.obj();b=self.obj(relr={'encoded_entries':2,'decoded_relocations':3,'tables':[]})
        self.config['target']['glibc']='2.35'
        self.assertTrue(any(f['reason_code']=='LOADER_RELOCATION_UNSUPPORTED' and f['status']=='INCOMPATIBLE' for f in self.compare(a,b)))
        self.config['target']['glibc']=None
        self.assertFalse(any(f['status']=='INCOMPATIBLE' for f in self.compare(a,b)))
        self.config['target']['glibc']='2.36'
        self.assertFalse(any(f['status']=='INCOMPATIBLE' for f in self.compare(a,b)))

    def test_existing_finding_ids_status_and_reasons_remain_untouched(self):
        from compat.compare import compare_elf
        a,b=self.obj(),self.obj(dynamic={'status':'COMPLETE','tags':{'FLAGS':[8]}})
        b['exports']=[];left=self.blank()|{'elf_objects':[a]};right=self.blank()|{'elf_objects':[b]}
        old=compare_elf(left,right);snapshot=copy.deepcopy((old,left,right))
        new=self.compare(a,b)
        self.assertTrue(new);self.assertEqual((old,left,right),snapshot)
        self.assertEqual(compare_elf(left,right),old)

    def test_extended_arm_contracts_distinguish_exact_abi_from_isa(self):
        a,b=self.obj(),self.obj()
        a['arm_attributes']={'Tag_ABI_enum_size':'int','Tag_ABI_PCS_wchar_t':'4','Tag_CPU_arch':'v7'}
        b['arm_attributes']={'Tag_ABI_enum_size':'small','Tag_ABI_PCS_wchar_t':'2','Tag_CPU_arch':'v8'}
        rows=self.compare(a,b)
        breaks=[r for r in rows if r['status']=='INCOMPATIBLE']
        self.assertEqual({r['interface'] for r in breaks},{'ARM Tag_ABI_enum_size','ARM Tag_ABI_PCS_wchar_t'})
        b['arm_attributes'].pop('Tag_ABI_PCS_wchar_t')
        rows=self.compare(a,b)
        self.assertTrue(any(r['reason_code']=='ARM_ATTRIBUTE_EVIDENCE_INCOMPLETE' for r in rows))

    def test_library_namespace_maximum_does_not_prove_an_old_loader(self):
        from compat.structured_compare import target_glibc
        b=self.obj();b['soname']='libc.so.6';b['export_inventory_complete']=True
        b['version_definitions']=[{'name':'GLIBC_2.35'}]
        version,source=target_glibc(self.blank()|{'elf_objects':[b]},self.config)
        self.assertEqual(version,'2.35');self.assertEqual(source,'VERSION_DEFINITION_LOWER_BOUND')
        b=self.obj(relr={'encoded_entries':1,'decoded_relocations':1,'tables':[]})|{
            'soname':'libc.so.6','export_inventory_complete':True,'version_definitions':[{'name':'GLIBC_2.35'}]}
        self.assertFalse(any(r['status']=='INCOMPATIBLE' for r in self.compare(self.obj(),b)))

    def test_malformed_structured_metadata_is_not_used_for_confirmation(self):
        a=self.obj();b=self.obj(dynamic={'status':'COMPLETE','tags':{'FLAGS':'malformed'}})
        self.config['target']['page_size']=8192
        rows=self.compare(a,b)
        self.assertFalse(any(r['status']=='INCOMPATIBLE' for r in rows))
        self.assertTrue(any(r['reason_code']=='STRUCTURE_EVIDENCE_INCOMPLETE' for r in rows))

    def test_repository_additions_have_package_associations_without_replacing_old(self):
        from compat.structured_compare import reconcile_repository
        from compat.compare import finalize
        from compat.core import finding
        a=self.obj();b=self.obj(dynamic={'status':'COMPLETE','tags':{'FLAGS':[8]}})
        repo={'elf_pairs':[{'component':'/@repository/RP-demo/lib/fixture.so','package_id':'RP-demo',
            'baseline_package_id':'RP-demo','candidate_package_id':'RP-demo','safe_pair':True,
            'baseline_object':a['path'],'candidate_object':b['path'],'status':'OBSERVED'}],
            'packages':[{'id':'RP-demo','finding_ids':['old-observation'],'status':'UNKNOWN'}]}
        rows=finalize(compare_structured(self.blank()|{'elf_objects':[a]},self.blank()|{'elf_objects':[b]},
            self.config,self.output,repository=repo),self.config)
        reconcile_repository(repo,rows)
        self.assertEqual(repo['packages'][0]['finding_ids'],['old-observation']+[r['id'] for r in rows])
        self.assertTrue(all(r['package_ids']==['RP-demo'] for r in rows))

    def test_arm_attribute_conflict_without_complete_collection_stays_unknown(self):
        a,b=self.obj(),self.obj()
        a['arm_attributes']={'Tag_ABI_enum_size':'int'}
        b['arm_attributes']={'Tag_ABI_enum_size':'small'}
        b['complete']=False
        rows=self.compare(a,b)
        self.assertFalse(any(r['status']=='INCOMPATIBLE' for r in rows))
        self.assertTrue(any(r['reason_code']=='ARM_ATTRIBUTE_EVIDENCE_INCOMPLETE' for r in rows))
