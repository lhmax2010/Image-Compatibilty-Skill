"""Runtime implementation definitions are observations, never link proof."""
import copy
from test_framework import Environment
from test_static_fixes import elf,symbol
from compat.embedded_runtime import observe,compare,write,marker
from compat.analysis_detail import publish
from compat.symtab import inventory_from_observations


class EmbeddedRuntimeTests(Environment):
    def manifest(self,*objects):return self.blank()|{'elf_objects':list(objects)}

    def test_public_defined_runtime_markers_include_cxx_and_unwind(self):
        names=['__cxa_throw','__gxx_personality_v0','_Unwind_RaiseException']
        value=observe(elf(exports=[symbol(n) for n in names]))
        self.assertEqual(value['definitions'],sorted(names))
        self.assertEqual(value['families'],['CXX_ABI_UNSPECIFIED','UNWINDER_UNSPECIFIED'])
        self.assertIn('NOT_PROVEN',value['basis'])

    def test_namespace_definitions_not_user_signature_or_package_guess(self):
        self.assertEqual(marker('_ZNSt3__16vectorIiE4sizeEv'),'LIBCXX_NAMESPACE')
        self.assertEqual(marker('_ZNSt6vectorIiE4sizeEv'),'LIBSTDCXX_NAMESPACE')
        self.assertEqual(marker('_ZNSs4sizeEv'),'LIBSTDCXX_NAMESPACE')
        self.assertEqual(marker('_ZTINSt3__16vectorIiEE'),'LIBCXX_NAMESPACE')
        self.assertIsNone(marker('_ZN4demo3useENSt3__16vectorIiEE'))
        self.assertEqual(observe(elf(package_name='synthetic-runtime'))['families'],[])

    def test_undefined_hidden_local_and_unknown_section_never_count(self):
        entries=[symbol('__cxa_throw',binding='LOCAL'),symbol('__cxa_begin_catch',visibility='HIDDEN'),
                 symbol('_Unwind_RaiseException')|{'section':'UND'},symbol('__cxa_bad')|{'section':None}]
        self.assertEqual(observe(elf(exports=entries,imports=[symbol('__cxa_throw')]))['families'],[])

    def test_static_executable_internal_symtab_is_observed_without_dynamic_exports(self):
        obj=elf(exports=[],needed=[],interpreter=None)
        internal={'status':'COMPLETE','reason_codes':[],'symbols':[symbol('__cxa_throw')]}
        detail=inventory_from_observations(obj,internal,'',capture_complete=True)
        ref=publish(self.tools,'symbols',detail);obj['symbol_inventory']={'detail_file':ref}
        value=observe(obj,self.output)
        self.assertEqual(value['definitions'],['__cxa_throw'])
        self.assertEqual(value['inventory_status']['.symtab'],'COMPLETE')

    def test_runtime_itself_excluded_by_observed_soname_not_package(self):
        value=observe(elf(type='DYN',soname='libstdc++.so.6',exports=[symbol('__cxa_throw')]))
        self.assertEqual(value['status'],'NOT_APPLICABLE');self.assertEqual(value['definitions'],[])
        value=observe(elf(type='DYN',soname='synthetic.so',exports=[symbol('__cxa_throw')]))
        self.assertEqual(value['status'],'OBSERVED')

    def test_presence_and_family_transitions_are_unknown_only(self):
        for before,after,reason in (([],[symbol('__cxa_throw')],'EMBEDDED_CXX_RUNTIME_CHANGED'),
                ([symbol('_ZNSt6vectorIiE4sizeEv')],[symbol('_ZNSt3__16vectorIiE4sizeEv')],'EMBEDDED_CXX_RUNTIME_CHANGED'),
                ([symbol('_Unwind_RaiseException')],[],'EMBEDDED_UNWINDER_CHANGED')):
            a,b=self.manifest(elf(exports=before)),self.manifest(elf(exports=after));original=copy.deepcopy((a,b))
            summary,rows,findings=compare(a,b,self.config)
            self.assertEqual(len(findings),1);self.assertEqual(findings[0]['status'],'UNKNOWN')
            self.assertEqual(findings[0]['reason_code'],reason);self.assertEqual(summary['changed_objects'],1)
            self.assertEqual((a,b),original);self.assertEqual(len(rows),2)

    def test_equal_markers_stripped_input_and_single_side_never_prove_compatibility(self):
        a=self.manifest(elf(exports=[symbol('__cxa_throw')]))
        self.assertEqual(compare(a,a,self.config)[2],[])
        b=self.manifest(elf());value=observe(b['elf_objects'][0])
        self.assertEqual(value['status'],'NOT_OBSERVED');self.assertEqual(value['inventory_status']['.symtab'],'NOT_EXECUTED')
        self.assertEqual(compare(a,self.manifest(),self.config)[2],[])

    def test_csv_report_and_summary_register_observations(self):
        from compat.report import build_results,generate
        a,b=self.manifest(elf()),self.manifest(elf(exports=[symbol('__cxa_throw')]))
        summary,rows,findings=compare(a,b,self.config)
        result=build_results(a,b,findings,[],[],self.config)
        result.update(scope='RUNTIME_ROOTFS',embedded_runtime_summary=summary,_embedded_runtime_rows=rows)
        generate(self.output,a,b,result,self.config,tools=self.tools)
        self.assertEqual(result['embedded_runtime_file'],'embedded-runtime.csv')
        self.assertIn('embedded-runtime.csv',result['run_summary']['report_paths'])
        self.assertEqual(result['run_summary']['embedded_runtime_summary']['changed_objects'],1)
