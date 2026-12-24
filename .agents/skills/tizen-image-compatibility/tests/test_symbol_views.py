"""Separated symbol views with synthetic complete and stripped inventories."""
import copy,gzip,json
from test_framework import Environment
from test_wp18_c07 import TEXT
from compat.symtab import parse_symtab,symbol_table
from compat.symbol_views import write,internal_changes,type_rows,import_rows,export_rows
from compat.elf import parse_readelf
from compat.analysis_detail import publish
from compat.structured_report import write_csvs
from compat.report_io import csv_reader


class SymbolViewTests(Environment):
    def fixture(self):
        obj=parse_readelf(TEXT);obj.update(path='/lib/fixture.so',complete=True,export_inventory_complete=True)
        obj['symtab']={'status':'COMPLETE','detail_file':publish(self.tools,'symbols',parse_symtab(TEXT))}
        return self.blank()|{'elf_objects':[obj]}

    def test_c07_07_separate_views_reuse_a_tables_and_preserve_original_findings(self):
        a=self.fixture();b=copy.deepcopy(a);f={'id':'TC-0123456789abcdef','dimension':'abi','component':'/lib/fixture.so','interface':'fixture','status':'INCOMPATIBLE','reason_code':'EXPORT_REMOVED'}
        result={'findings':[f]};before=copy.deepcopy((a,b,result));write_csvs(self.output,a,b,None)
        old=(self.output/'structure-symbol-counts.csv.gz').read_bytes()
        summary=write(self.output,a,b,result,self.config,None)
        self.assertEqual(len(summary['files']),5);self.assertEqual((a,b,result),before)
        self.assertEqual(old,(self.output/'structure-symbol-counts.csv.gz').read_bytes())
        with (self.output/'export-compatibility-observations.csv').open() as stream:rows=list(csv_reader(stream))
        self.assertEqual(json.loads(rows[0]['record'])['original_status'],'INCOMPATIBLE')
        types=list(type_rows(self.output,a,b,self.config))
        self.assertTrue({'FUNC','OBJECT','TLS'}<={r['type'] for r in types})
        self.assertTrue(all(r['resolution']=='NOT_REEVALUATED' for r in import_rows(a,b)))

    def test_internal_size_value_and_visibility_changes_are_observations_not_abi_verdicts(self):
        t=symbol_table(parse_symtab(TEXT)['symbols'],status='COMPLETE');u=copy.deepcopy(t)
        u['symbols'][1].update(size=99,value=8192,visibility='HIDDEN')
        rows=list(internal_changes('/lib/fixture.so',t,u));changed=next(r for r in rows if r.get('symbol')=='fixture')
        self.assertEqual(changed['change'],'CHANGED');self.assertEqual(set(changed['changed_fields']),{'size','value','visibility'})
        self.assertEqual(changed['status'],'OBSERVATION')

    def test_stripped_partial_and_duplicate_names_never_create_false_internal_removals(self):
        t=symbol_table(parse_symtab(TEXT)['symbols'],status='COMPLETE')
        for status in ('ABSENT_STRIPPED','PARTIAL','NOT_EXECUTED'):
            u=symbol_table([],status=status);self.assertEqual(list(internal_changes('/x',t,u))[0]['reason_code'],'INTERNAL_INVENTORY_NOT_COMPARABLE')
        u=copy.deepcopy(t);u['symbols'].append(copy.deepcopy(u['symbols'][1]))
        self.assertIn('INTERNAL_NAME_AMBIGUOUS',{r['reason_code'] for r in internal_changes('/x',t,u)})

    def test_missing_type_inventory_stays_unknown_instead_of_zero(self):
        a=self.blank()|{'elf_objects':[{'path':'/x','symtab':{'status':'NOT_EXECUTED'}}]}
        rows=list(type_rows(self.output,a,self.blank(),self.config))
        self.assertTrue(all(r['count'] is None and r['status']=='UNKNOWN' for r in rows))

    def test_export_projection_references_large_original_payload_without_copying_it(self):
        source={'findings':[{'id':'TC-0123456789abcdef','dimension':'abi','component':'/x','status':'UNKNOWN',
                            'baseline':{'fixture':'x'*262144},'candidate':None}]}
        row=next(export_rows(source));self.assertNotIn('baseline',row)
        self.assertEqual(row['original_detail_reference']['finding_id'],source['findings'][0]['id'])
        self.assertLess(len(json.dumps(row)),1024);self.assertEqual(len(source['findings'][0]['baseline']['fixture']),262144)

    def test_copy_version_requirement_and_weak_import_are_retained_without_resolution(self):
        a={'elf_objects':[{'path':'/x','needed':['fixture-provider.so'],'imports':[{'name':'fixture@FIXTURE_1',
            'binding':'WEAK','version_file':'fixture-provider.so','defined_in_object':True}]}]}
        row=next(import_rows(a,{}));self.assertEqual(row['version_file'],'fixture-provider.so')
        self.assertEqual(row['strength'],'WEAK');self.assertTrue(row['copy_satisfied_in_object'])
        self.assertEqual(row['needed_count'],1);self.assertEqual(row['status'],'NOT_VERIFIED')
