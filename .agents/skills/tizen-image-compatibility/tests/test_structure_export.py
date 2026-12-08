"""Structure detail remains accessible without an enhanced SQLite build."""
import copy
import gzip
import json
from unittest.mock import patch
from test_framework import Environment
import test_structured_compare as helpers
from compat.report_io import csv_reader
from compat.analysis_detail import publish


class StructureExportTests(Environment):
    def manifests(self):
        helper=helpers.StructuredComparisonTests();helper.output=self.output;helper.tools=self.tools
        obj=helper.obj()
        obj['relocations']={'status':'COMPLETE','counts':{'total':1},'detail_file':publish(self.tools,'relocations',{
            'status':'COMPLETE','records':[{'offset':4,'type':'R_ARM_RELATIVE','format':'REL','section':'.rel.dyn'}]})}
        return [self.blank()|{'elf_objects':[copy.deepcopy(obj)]} for _ in range(2)]

    def test_streamed_structure_csv_retains_each_section_program_and_relocation(self):
        from compat.structured_report import write_csvs
        a,b=self.manifests();files=write_csvs(self.output,a,b,self.tools.artifact_integrity)
        self.assertEqual(files['structure-segments.csv.gz'],2)
        self.assertEqual(files['structure-relocations.csv.gz'],2)
        with gzip.open(self.output/'structure-relocations.csv.gz','rt',newline='') as stream:
            rows=list(csv_reader(stream))
        self.assertEqual({r['side'] for r in rows},{'baseline','candidate'})
        self.assertTrue(all(json.loads(r['record'])['offset']==4 for r in rows))
        self.assertTrue(self.tools.artifact_integrity['structure-segments.csv.gz']['crc_ok'])
        from compat.artifacts import artifact_kind
        self.assertEqual(artifact_kind(self.output/'structure-segments.csv.gz'),'structure_segments')

    def test_enhanced_store_keeps_original_detail_rows_and_foreign_keys(self):
        from compat.report_store import Store,unpack
        from compat.structured_report import index_object
        from compat.analysis_detail import read_detail
        a,_=self.manifests();destination=self.base/'enhanced';destination.mkdir()
        store=Store(destination,self.output,lambda:None);self.addCleanup(store.db.close)
        obj=a['elf_objects'][0]
        index_object(store,'baseline','runtime',obj)
        records=store.db.execute('SELECT kind,payload,payload_hash FROM analysis_records ORDER BY kind,n').fetchall()
        self.assertEqual(len(records),2)
        self.assertEqual({r['kind'] for r in records},{'segments','relocations'})
        self.assertEqual(unpack(records[-1]['payload']),read_detail(self.output,obj['structure']['detail_file'])['program_headers'][0])
        self.assertFalse(store.db.execute('PRAGMA foreign_key_check').fetchall())
        self.assertEqual(store.db.execute('PRAGMA integrity_check').fetchone()[0],'ok')

    def test_sections_constructors_and_relr_are_classified_without_rel_confusion(self):
        from compat.elf_struct import section_category
        for name,expected in (('.ctors','init_array'),('.ctors.001','init_array'),('.dtors','fini_array'),
                              ('.relr.dyn','relr'),('.relr.extra','relr'),('.init_array.100','init_array')):
            self.assertEqual(section_category(name,'PROGBITS',0),expected)

    def test_package_and_image_relocations_reconcile_and_diff_preserves_ids(self):
        from compat.structured_report import write_csvs,counts
        a,b=self.manifests()
        for m in (a,b):
            m['repository']={'archives':[{'id':'RP-synthetic','objects':[m['elf_objects'][0]['path']]}]}
        f={'id':'TC-synthetic','analysis_origin':'structured_analysis_v1_4','component':a['elf_objects'][0]['path'],
           'interface':'TEXTREL','status':'UNKNOWN','severity':'HIGH','reason_code':'TEXTREL_ADDED','baseline':False,'candidate':True}
        exported=write_csvs(self.output,a,b,self.tools.artifact_integrity,findings=[f])
        self.assertEqual(exported['structure-diff.csv.gz'],1)
        with gzip.open(self.output/'structure-package-summary.csv.gz','rt',newline='') as stream:
            rows=list(csv_reader(stream))
        self.assertEqual(len(rows),2)
        self.assertTrue(all(int(r['relocations'])==1 and int(r['objects'])==1 for r in rows))
        with gzip.open(self.output/'structure-diff.csv.gz','rt',newline='') as stream:
            self.assertEqual(next(csv_reader(stream))['id'],f['id'])
        self.assertEqual(counts(a,'relocations')['total'],1)

    def test_internal_symbols_are_projected_from_the_symbol_table_not_a_dynsym_alias(self):
        from compat.structured_report import write_csvs
        a,b=self.manifests()
        a['elf_objects'][0]['symtab']={'status':'COMPLETE','detail_file':publish(self.tools,'symbols',{
            'status':'COMPLETE','symbols':[{'name':'fixture_local','binding':'LOCAL','type':'FUNC'}]})}
        counts=write_csvs(self.output,a,b,self.tools.artifact_integrity)
        self.assertEqual(counts['structure-internal-symbols.csv.gz'],1)

    def test_runtime_helpers_and_dual_abi_are_observations_not_compatibility_credit(self):
        from compat.structured_report import runtime_symbols
        a,_=self.manifests();a['elf_objects'][0]['exports']=[{'name':'__aeabi_memcpy'},{'name':'_Z7fixtureB5cxx11v'}]
        a['elf_objects'][0]['imports']=[{'name':'__aeabi_fadd'},{'name':'_ZNSt7__cxx11fixtureE'}]
        result=runtime_symbols(a)
        self.assertEqual(result['observed']['aeabi_exports_memory'],1)
        self.assertEqual(result['observed']['aeabi_imports_floating_point'],1)
        self.assertEqual(result['observed']['cxx11_abi_exports'],1)
        self.assertEqual(result['observed']['cxx11_abi_imports'],1)
        self.assertEqual(result['static_runtime_components'],'UNKNOWN')

    def test_full_enhancement_reconciles_details_and_accounts_for_their_disk_budget(self):
        import hashlib,sqlite3
        import test_report_enhancement as enhancement
        from compat.report import build_results,generate
        from compat.report_enhance import build,indexed_input_bytes
        a,b,fs,config=enhancement.fixture()
        detail=self.manifests()[0]['elf_objects'][0]
        for manifest in (a,b):
            manifest['elf_objects'][0].update({k:detail[k] for k in ('structure','relocations')})
        result=build_results(a,b,fs,[],[],config)
        generate(self.output,a,b,result,config,tools=self.tools)
        inputs=[self.output/name for name in result['manifest_files'].values()]+[self.output/'results.json',
            self.output/'findings.csv',self.output/'packages.csv']
        # Required legacy files plus every new detail actually used by the index.
        minimum=sum(len(gzip.decompress(p.read_bytes())) if p.suffix=='.gz' else p.stat().st_size for p in inputs)
        self.assertGreater(indexed_input_bytes(self.output,inputs),minimum)
        before={str(p.relative_to(self.output)):hashlib.sha256(p.read_bytes()).hexdigest()
                for p in self.output.rglob('*') if p.is_file()}
        enhanced=self.base/'full-enhanced';metrics=build(self.output,enhanced,enhancement.FixtureGuard)
        self.assertEqual(metrics['status'],'PASS')
        with sqlite3.connect(enhanced/'report-index.sqlite') as db:
            self.assertEqual(db.execute('SELECT count(*) FROM analysis_records').fetchone()[0],4)
            self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])
        self.assertEqual(before,{str(p.relative_to(self.output)):hashlib.sha256(p.read_bytes()).hexdigest()
                for p in self.output.rglob('*') if p.is_file()})

    def test_static_members_are_separate_sqlite_inventory_not_installed_elfs(self):
        from compat.report_store import Store,unpack
        from compat.structured_report import index_container
        record={'path':'/usr/lib/fixture.a','status':'COMPLETE','detail_file':publish(self.tools,'structure',{
            'status':'COMPLETE','format':'AR','members':[{'name':'fixture.bc','format':'LLVM_BITCODE','ordinary_elf':False}]})}
        dest=self.base/'archive-index';dest.mkdir();store=Store(dest,self.output,lambda:None)
        self.addCleanup(store.db.close)
        index_container(store,'baseline','runtime',record)
        rows=store.db.execute('SELECT kind,payload FROM analysis_records').fetchall()
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['kind'],'static-members')
        self.assertEqual(unpack(rows[0]['payload'])['format'],'LLVM_BITCODE')
        self.assertEqual(store.db.execute('SELECT count(*) FROM raw_elf').fetchone()[0],0)
