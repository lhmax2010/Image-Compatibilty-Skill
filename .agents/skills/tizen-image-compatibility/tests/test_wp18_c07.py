"""C07 raw inventories and candidate-only observations; fabricated symbols."""
import copy
import gzip
import io
import json
from test_framework import Environment
from compat.symtab import parse_symtab,parse_dynamic_inventory,symbol_table,inventory_from_observations,collect_symbol_inventory,for_object
from compat.elf import parse_readelf,dynamic_exports
from compat.core import digest
from compat.report_io import csv_reader
from compat.analysis_detail import publish


TEXT="""Symbol table '.dynsym' contains 8 entries:
   Num: Value Size Type Bind Vis Ndx Name
     0: 00000000 0 NOTYPE LOCAL DEFAULT UND
     1: 00001000 8 FUNC GLOBAL DEFAULT 2 fixture
     2: 00001000 8 IFUNC GLOBAL DEFAULT 2 resolver
     3: 00000008 4 TLS GLOBAL DEFAULT 3 thread_item
     4: 00000001 0 NOTYPE GLOBAL DEFAULT ABS constant
     5: 00000000 0 FUNC GLOBAL DEFAULT UND strong_import
     6: 00000000 0 NOTYPE WEAK DEFAULT UND weak_import
     7: 00000004 4 OBJECT GLOBAL DEFAULT COM common_item

Symbol table '.symtab' contains 8 entries:
   Num: Value Size Type Bind Vis Ndx Name
     0: 00000000 0 NOTYPE LOCAL DEFAULT UND
     1: 00001000 8 FUNC GLOBAL DEFAULT 2 fixture
     2: 00001000 8 FUNC LOCAL DEFAULT 2 fixture_alias
     3: 00001010 4 FUNC LOCAL HIDDEN 2 fixture.llvm.synthetic
     4: 00000008 4 TLS LOCAL HIDDEN 3 local_thread
     5: 00000001 0 NOTYPE LOCAL DEFAULT ABS local_absolute
     6: 00000000 4 OBJECT LOCAL DEFAULT COMMON local_common
     7: 00000000 0 FUNC WEAK DEFAULT UND weak_import
"""


class C07Tests(Environment):
    def inventory(self):
        obj=parse_readelf(TEXT);internal=parse_symtab(TEXT)
        return obj,inventory_from_observations(obj,internal,TEXT,capture_complete=True)

    def test_c07_01_both_tables_keep_all_fields_and_symbol_types(self):
        obj,result=self.inventory();self.assertEqual(set(result['tables']),{'.dynsym','.symtab'})
        for name,t in result['tables'].items():
            self.assertEqual(t['status'],'COMPLETE');self.assertEqual(len(t['symbols']),8)
            for row in t['symbols']:
                self.assertTrue({'type','type_class','value','size','section','binding','visibility','defined','definition_state','raw_name'}<=row.keys())
        dynamic=result['tables']['.dynsym']['symbols']
        self.assertEqual(dynamic[2]['type'],'IFUNC');self.assertEqual(dynamic[3]['type'],'TLS')
        self.assertEqual(dynamic[4]['type'],'NOTYPE');self.assertEqual(dynamic[4]['definition_state'],'ABSOLUTE')
        self.assertEqual(result['tables']['.symtab']['symbols'][3]['visibility'],'HIDDEN')

    def test_c07_03_public_local_strong_weak_abs_and_common_counts(self):
        _,result=self.inventory();dyn=result['tables']['.dynsym']['counts'];sym=result['tables']['.symtab']['counts']
        self.assertEqual(dyn['public_exports'],len(list(dynamic_exports(parse_readelf(TEXT)))))
        self.assertEqual(dyn['undefined_strong'],1);self.assertEqual(dyn['undefined_weak'],1)
        self.assertEqual(dyn['absolute'],1);self.assertEqual(dyn['common'],1)
        self.assertEqual(sym['local'],5);self.assertEqual(sym['null_rows'],1)
        self.assertEqual(sym['by_type']['TLS'],1);self.assertEqual(sym['common'],1)
        self.assertEqual(sym['undefined_weak'],1)

    def test_c07_05_alias_icf_and_lto_are_candidates_with_union_bytes(self):
        _,result=self.inventory();table=result['tables']['.symtab']
        self.assertEqual(table['counts']['function_bytes_unique'],12)
        kinds={r['kind'] for r in table['candidates']};self.assertTrue({'ALIAS_SAME_RANGE','ICF','LTO_CLONE_HINT','SAME_ADDRESS'}<=kinds)
        self.assertTrue(all(c['status']=='CANDIDATE' and not c['identity_equivalence'] for c in table['candidates']))
        for c in table['candidates']:
            if c['kind']!='LTO_CLONE_HINT':self.assertNotIn('fixture.llvm.synthetic',c.get('names',[]))
        self.assertTrue(result['byte_summary']['tables_are_not_additive'])
        self.assertEqual(result['byte_summary']['function_bytes_unique'],12)

    def test_partial_unknown_and_stripped_are_explicit(self):
        self.assertEqual(parse_dynamic_inventory(TEXT.replace('8 entries','9 entries'))['status'],'PARTIAL')
        t=parse_dynamic_inventory(TEXT.replace('2 fixture','SPECIAL fixture'));self.assertIn('SYMBOL_DEFINITION_STATE_UNKNOWN',t['reason_codes'])
        self.assertEqual(parse_dynamic_inventory('',complete=False)['status'],'PARTIAL')
        t=inventory_from_observations({},parse_symtab(''),'',capture_complete=False)
        self.assertEqual(t['tables']['.symtab']['status'],'ABSENT_STRIPPED')
        self.assertEqual(t['tables']['.dynsym']['status'],'PARTIAL')

    def test_new_inventory_does_not_mutate_existing_exports_or_internal_records(self):
        obj=parse_readelf(TEXT);legacy=copy.deepcopy(obj);internal=parse_symtab(TEXT);original=copy.deepcopy(internal)
        obj['symtab']={k:internal[k] for k in ('status','reason_codes','counts')}|{'detail_file':publish(self.tools,'symbols',internal)}
        result=collect_symbol_inventory(obj,TEXT,self.tools,capture_complete=True)
        self.assertEqual({k:v for k,v in obj.items() if k!='symtab'},legacy);self.assertEqual(internal,original)
        self.assertEqual(obj['symtab']['counts'],original['counts'])
        self.assertEqual(result['counts']['.dynsym']['rows'],8)
        from compat.analysis_detail import restore_details,read_detail
        from compat.core import Tools
        other=Tools(self.base/'restored',self.config);restore_details({'elf_objects':[{'symbol_inventory':result}]},self.output,other)
        self.assertEqual(read_detail(other.output,result['detail_file']),read_detail(self.output,result['detail_file']))

    def test_report_projects_both_tables_counts_candidates_and_legacy_raw_evidence(self):
        from compat.structured_report import write_csvs
        obj=parse_readelf(TEXT);obj.update(path='/lib/fixture.so',complete=True)
        obj['symtab']={'status':'COMPLETE','detail_file':publish(self.tools,'symbols',parse_symtab(TEXT))}
        ref=self.tools.store_evidence(io.BytesIO(TEXT.encode()),digest(TEXT.encode()));obj['evidence']=[ref]
        a=self.blank()|{'elf_objects':[obj]};before=copy.deepcopy(a)
        files=write_csvs(self.output,a,a,self.tools.artifact_integrity)
        self.assertEqual(files['structure-symbol-inventory.csv.gz'],32)
        self.assertEqual(a,before)
        with gzip.open(self.output/'structure-symbol-counts.csv.gz','rt') as f:
            rows=[json.loads(r['record']) for r in csv_reader(f)]
        self.assertEqual({r['table'] for r in rows},{'.dynsym','.symtab'})
        self.assertTrue(all(r['byte_summary']['tables_are_not_additive'] for r in rows))
        from compat.report import build_results,generate
        generated=build_results(a,a,[],[],[],self.config);generate(self.output,a,a,generated,self.config,tools=self.tools)
        self.assertIn('structure-symbol-inventory.csv.gz',(self.output/'summary.md').read_text())
        self.assertIn('structure-symbol-candidates.csv.gz',(self.output/'index.html').read_text())

    def test_incomplete_legacy_rows_are_visible_unknowns_not_fabricated_values(self):
        t=symbol_table([{'name':'fixture_local','binding':'LOCAL','type':'FUNC'}],status='COMPLETE')
        self.assertEqual(t['status'],'PARTIAL');self.assertIn('SYMBOL_ROW_FIELDS_INCOMPLETE',t['reason_codes'])
        self.assertIsNone(t['symbols'][0]['value']);self.assertIsNone(t['symbols'][0]['defined'])
        self.assertEqual(t['counts']['undefined_strong'],0);self.assertEqual(t['counts']['function_bytes_unique'],0)

    def test_raw_evidence_limit_cannot_gain_complete_inventory_credit(self):
        obj=parse_readelf(TEXT);obj['complete']=True
        ref=self.tools.store_evidence(io.BytesIO(TEXT.encode()),digest(TEXT.encode()));obj['evidence']=[ref]
        observed=for_object(self.output,obj,limit=16)
        self.assertEqual(observed['tables']['.dynsym']['status'],'PARTIAL')
        self.assertEqual(observed['tables']['.dynsym']['counts_scope'],'OBSERVED_ROWS_ONLY')

    def test_version_metadata_is_not_parsed_as_dynamic_symbol_rows(self):
        text=TEXT.split("Symbol table '.symtab'")[0]+"Version symbols section '.gnu.version' contains 8 entries:\n 000: 0 (*local*) 1 (*global*)\nVersion needs section '.gnu.version_r' contains 1 entry:\n 000000: Version: 1 Cnt: 1\n"
        table=parse_dynamic_inventory(text,complete=True)
        self.assertEqual(table['status'],'COMPLETE');self.assertEqual(table['counts']['rows'],8)
        absent=inventory_from_observations({},parse_symtab(''),'Dynamic section at offset 0x40 contains 1 entry:\n',capture_complete=True)
        self.assertEqual(absent['tables']['.dynsym']['status'],'PARTIAL')
        self.assertIn('DYNSYM_TABLE_NOT_OBSERVED',absent['tables']['.dynsym']['reason_codes'])
