"""Owner export policy, test-path gates and conservative dynsym exception."""
from collections import Counter
from contextlib import redirect_stdout, redirect_stderr
import csv
import gzip
import io
import json
import re
import struct
import subprocess
from unittest.mock import patch

from test_wp5 import ReplayFixture
from test_static_fixes import elf, symbol
from compat.compare import compare_static, finalize
from compat.elf import collect_elf, duplicate_dynsym_names, elf_object_kind
from compat.report import build_results, generate
from compat.requirements import check_available_set
from compat.run_summary import make_summary
from compat.test_scope import TestScope
from compat.weak_review import Review, pending_headline
from tizen_compat import main


class PolicyTests(ReplayFixture):
    def setUp(self):
        super().setUp()
        self.config['analysis']['modes'] = ['abi']

    def compare(self, objects_a, objects_b, review=None):
        a,b = self.manifest(*objects_a),self.manifest(*objects_b)
        scope = TestScope(self.config)
        findings = compare_static(a,b,self.config,review=review,test_scope=scope)
        return findings,build_results(a,b,findings,[],[],self.config,test_scope=scope)

    def test_test_scope_gate_exclude_custom_and_cli(self):
        path = '/usr-ut/fixture'
        a = elf(path,type='EXEC',exports=[symbol('api')])
        b = elf(path,type='EXEC')
        self.config['ci']['strict'] = True
        self.config['ci']['minimum_coverage'] = {'abi':100}
        self.config['policy']['executable_export_removal'] = 'incompatible'
        for mode, expected, count in [('report','UNKNOWN',1),('gate','INCOMPATIBLE',0),('exclude',None,1)]:
            with self.subTest(mode=mode):
                self.config['scope']['test_binaries'] = mode
                findings,receipt = self.compare([a],[b])
                self.assertEqual(receipt['test_scope']['objects'],count)
                if expected is None:
                    self.assertEqual(findings,[])
                    self.assertEqual(receipt['test_scope']['findings'],0)
                    self.assertEqual(receipt['test_scope_objects'],[])
                    self.assertEqual(receipt['quality_gate']['status'],'PASS')
                    continue
                row = next(f for f in findings if f['interface']=='api')
                self.assertEqual(row['status'],expected)
                if mode=='report':
                    self.assertEqual((row['scope'],row['severity'],row['reason_code'],row['scope_original_reason']),
                                     ('TEST','LOW','TEST_BINARY_SCOPE','EXPORT_REMOVED'))
                    self.assertEqual(receipt['quality_gate']['status'],'PASS')
                    self.assertNotEqual(receipt['status'],'INCOMPATIBLE')
                    self.assertTrue(all(f.get('scope')=='TEST' for f in findings))
                else:
                    self.assertEqual(receipt['status'],'INCOMPATIBLE')
        self.config['scope'] = {'test_binaries':'report','test_paths':['^/custom/']}
        other = '/custom/fixture'
        self.config['policy']['executable_export_removal'] = 'review'
        findings,_ = self.compare([a | {'path':other}],[b | {'path':other}])
        self.assertTrue(any(f.get('reason_code')=='TEST_BINARY_SCOPE' for f in findings))
        self.assertFalse(any('review' in f for f in findings))

        self.write_inputs(self.manifest(a),self.manifest(b))
        options = self.base/'scope.json'
        options.write_text(json.dumps(self.config | {'scope':{'test_binaries':'report','test_paths':['^/usr-ut/']}}))
        out = self.base/'scope-report'
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(main(['--reuse',str(self.output),'--output',str(out),'--config',str(options)]),0)
        summary = json.loads((out/'run-summary.json').read_text())
        self.assertEqual(summary['test_scope']['objects'],1)
        self.assertIn('^/usr-ut/',summary['test_paths'])
        self.assertIn('Test binaries (not gating)',(out/'index.html').read_text())
        self.assertIn('Test binaries (not gating)',(out/'summary.md').read_text())
        with (out/'findings.csv').open() as stream:
            self.assertTrue(any(r.get('scope_original_reason')=='EXPORT_REMOVED' for r in csv.DictReader(stream)))

    def test_test_consumer_requirement_status_and_csv(self):
        self.config['analysis']['modes'] = ['linking']
        provider = elf('/lib/provider',type='DYN',soname='fixture.so',elf_runtime_role='RUNTIME')
        consumer = elf('/tests/client',needed=['fixture.so'],elf_runtime_role='RUNTIME',
                       resolution_metadata_complete=True)
        objects = [{obj['path']:obj for obj in (provider,consumer)},{}]
        owners = {obj['path']:('fixture','fixture-1') for obj in (provider,consumer)}
        for mode, expected in [('report','UNKNOWN'),('gate','INCOMPATIBLE'),('exclude',None)]:
            with self.subTest(mode=mode):
                self.config['scope']['test_binaries'] = mode
                scope = TestScope(self.config)
                stats,rows = check_available_set(objects,owners,{p:p for p in owners},[True,True],
                                                 self.output,test_scope=scope)
                matches = [r for r in rows if r['kind']=='DT_NEEDED']
                if expected is None:
                    self.assertEqual(matches,[])
                    continue
                row, = matches
                self.assertEqual(row['status'],expected)
                self.assertEqual(stats['by_kind']['DT_NEEDED']['failed'],int(mode=='gate'))
                if mode=='report':
                    self.assertEqual((row['reason_code'],row['scope_original_reason'],row['scope']),
                                     ('TEST_BINARY_SCOPE','NEEDED_SONAME_UNAVAILABLE','TEST'))
                    self.assertEqual(row['scope_original'],'AVAILABLE_SET')
                    with (self.output/'requirement-findings.csv').open() as stream:
                        raw = next(r for r in csv.DictReader(stream) if r['kind']=='DT_NEEDED')
                    self.assertEqual((raw['status'],raw['scope_original_reason']),('UNKNOWN','NEEDED_SONAME_UNAVAILABLE'))

    def test_rootfs_linking_detail_downgrade_keeps_anchors(self):
        from test_wp3 import LOADER
        from compat.linker import dependency_checks
        from compat.linking_details import LinkingDetails
        self.config['analysis']['modes'] = ['linking']
        app = elf('/bin/testcase/fixture',needed=['fixture.so'])
        inventory = self.manifest(app) | {'loader_environment':LOADER,
                    'filesystem_path_inventory_complete':True,
                    'filesystem':[dict(path=app['path'],type='file',**app['execution_metadata'])]}
        scope = TestScope(self.config)
        with LinkingDetails(self.base/'stage') as details:
            rows = dependency_checks(inventory,'candidate',details=details,test_scope=scope)
            rows += details.finish(self.output/'linking-details.csv')
        with (self.output/'linking-details.csv').open() as stream:
            record = next(r for r in csv.DictReader(stream) if r['check_id']=='DT_NEEDED:fixture.so')
        row = next(r for r in rows if r['id']==record['anchor_finding_id'])
        self.assertEqual((row['status'],row['scope'],row['scope_original_reason']),('UNKNOWN','TEST','MISSING_PROVIDER'))
        self.assertEqual((record['status'],record['scope_original_reason']),('UNKNOWN','MISSING_PROVIDER'))

    def test_unique_review_imported_c_and_strict_controls(self):
        names = ('_Z3onev','_Z3twov','fixture_c')
        a = elf('/lib/fixture.so',type='DYN',soname='fixture.so',
                exports=[symbol(n,binding='UNIQUE') | {'type':'OBJECT'} for n in names])
        b = elf(a['path'],type='DYN',soname='fixture.so')
        client = elf('/bin/client',type='EXEC',imports=[symbol(names[1]) | {'section':'UND'}])
        for setting in ('review','incompatible'):
            self.config['policy']['unique_cxx_export_removal'] = setting
            rows,_ = self.compare([a,client],[b,client])
            removed = {r['interface']:r for r in rows if r['interface'] in names}
            result = removed[names[0]]
            if setting=='review':
                self.assertEqual((result['status'],result['severity'],result['reason_code'],result['review']['review_kind']),
                                 ('UNKNOWN','LOW','UNIQUE_CXX_EXPORT_REMOVED_UNREFERENCED','UNIQUE_CXX'))
            else:
                self.assertEqual(result['status'],'INCOMPATIBLE')
            self.assertTrue(all(removed[n]['status']=='INCOMPATIBLE' for n in names[1:]))

    def test_executable_pie_version_lookup_soname_and_strict_controls(self):
        exe = elf('/bin/fixture',type='DYN',interpreter='/fixture-loader',
                  exports=[symbol('free'),symbol('used'),symbol('default@@V1')])
        empty = exe | {'exports':[symbol('default@V1')]}
        client = elf('/bin/client',type='EXEC',imports=[symbol('used') | {'section':'UND'}])
        lib = exe | {'path':'/lib/fixture.so','soname':'fixture.so'}
        lib_empty = empty | {'path':lib['path'],'soname':lib['soname']}
        self.assertEqual(elf_object_kind(lib),'shared_library')
        self.assertEqual(elf_object_kind(elf('/fixture',type='DYN',dynamic_flags=['FLAGS_1:NOW PIE'])),'executable')
        for setting in ('review','incompatible'):
            self.config['policy']['executable_export_removal'] = setting
            rows,_ = self.compare([exe,client,lib],[empty,client,lib_empty])
            picked = {(r['component'],r['interface']):r for r in rows}
            for interface in ('free','default:default lookup'):
                row = picked[exe['path'],interface]
                if setting=='review':
                    self.assertEqual((row['status'],row['reason_code'],row['review']['review_kind']),
                                     ('UNKNOWN','EXECUTABLE_EXPORT_REMOVED_UNREFERENCED','EXECUTABLE_EXPORT'))
                else:
                    self.assertEqual(row['status'],'INCOMPATIBLE')
            self.assertEqual(picked[exe['path'],'used']['status'],'INCOMPATIBLE')
            self.assertEqual(picked[lib['path'],'free']['status'],'INCOMPATIBLE')

    def test_review_rows_counts_legacy_symbol_and_group_override(self):
        path = '/bin/fixture'
        a = elf(path,type='EXEC',exports=[symbol('_Z4weakv',binding='WEAK'),
                symbol('_Z6uniquev',binding='GNU_UNIQUE'),symbol('ordinary')])
        b = elf(path,type='EXEC')
        review = Review()
        from compat.compare import compare_elf

        def model(decisions):
            return compare_elf(self.manifest(a),self.manifest(b),review=decisions,policy=self.config['policy'])

        rows = model(review)
        summary = review.summary(rows)
        self.assertEqual(tuple(summary['by_kind'][kind]['pending'] for kind in ('WEAK_CXX','UNIQUE_CXX','EXECUTABLE_EXPORT')),(1,1,1))
        self.assertIn('weak C++ 1, unique C++ 1, program exports 1',pending_headline(summary))
        result = build_results(self.manifest(a),self.manifest(b),finalize(rows,self.config),[],[],self.config)
        result['review'] = summary
        generate(self.output,self.manifest(a),self.manifest(b),result,self.config)
        with (self.output/'weak-export-review.csv').open() as stream:
            group, = csv.DictReader(stream)
        self.assertEqual([group[k] for k in ('WEAK_CXX','UNIQUE_CXX','EXECUTABLE_EXPORT')],['1','1','1'])
        with (self.output/'weak-export-review-details.csv').open() as stream:
            details = list(csv.DictReader(stream))
        self.assertEqual({row['review_kind'] for row in details},{'WEAK_CXX','UNIQUE_CXX','EXECUTABLE_EXPORT'})
        fields = 'review_id,review_decision,reviewer,review_note\n'
        group_path = self.base/'group.csv'
        group_path.write_text(fields+group['review_id']+',ACCEPT,,\n')
        self.assertEqual(Review(group_path).summary(model(Review(group_path)))['accepted'],3)
        legacy = self.base/'wp4.csv'
        weak = next(row for row in details if row['review_kind']=='WEAK_CXX')
        legacy_rows = compare_elf(self.manifest(a),self.manifest(b),review=Review(),
                                  policy=self.config['policy'] | {'executable_export_removal':'incompatible'})
        old_weak = next(row['review'] for row in legacy_rows if row.get('review',{}).get('review_kind')=='WEAK_CXX')
        self.assertEqual(old_weak['review_id'],weak['review_id'])
        legacy.write_text(fields+old_weak['review_id']+',REJECT,,\n')
        both = Review([group_path,legacy])
        self.assertEqual(Counter(r['status'] for r in model(both) if 'review' in r),{'COMPATIBLE':2,'INCOMPATIBLE':1})


class DuplicateImportsTests(ReplayFixture):
    def test_local_anchor_requires_a_well_formed_defined_local_row(self):
        path = self.base/'fixture'
        path.touch()
        warning = "readelf: Warning: local symbol 3 found at index >= .dynsym's sh_info value of 1\n"
        header = ('  Class: ELF32\n  Data: little endian\n  Type: DYN\n  Machine: ARM\n'
                  '  Number of section headers: 10\n\n'
                  "Symbol table '.dynsym' contains 4 entries:\n"
                  ' 0: 0000 0 NOTYPE LOCAL DEFAULT UND\n')
        duplicate_imports = (' 1: 0000 0 FUNC GLOBAL DEFAULT UND fixture_import\n'
                             ' 2: 0000 0 FUNC GLOBAL DEFAULT UND fixture_import\n')
        duplicate_exports = duplicate_imports.replace('UND fixture_import','7 fixture_export')
        for typ, binding, vis, ndx, index, rows, expected_count, expected_complete in (
                ('SECTION','LOCAL','DEFAULT','7',3,duplicate_imports,1,True),
                ('NOTYPE','LOCAL','DEFAULT','7',3,duplicate_imports,1,True),
                ('SECTION','GLOBAL','DEFAULT','7',3,duplicate_imports,0,False),
                ('OBJECT','LOCAL','DEFAULT','7',3,duplicate_imports,0,False),
                ('SECTION','LOCAL','DEFAULT','ABS',3,duplicate_imports,0,False),
                ('SECTION','LOCAL','DEFAULT','0',3,duplicate_imports,0,False),
                ('SECTION','LOCAL','DEFAULT','10',3,duplicate_imports,0,False),
                ('SECTION','LOCAL','CORRUPT','7',3,duplicate_imports,0,False),
                ('SECTION','LOCAL','DEFAULT','7',4,duplicate_imports,1,False),
                ('SECTION','LOCAL','DEFAULT','7',3,duplicate_exports,1,False)):
            with self.subTest(typ=typ,binding=binding,vis=vis,ndx=ndx,index=index,exports=rows==duplicate_exports):
                primary = header + rows + f' {index}: 0000 0 {typ} {binding} {vis} {ndx} \n\n'
                def run(argv, **kwargs):
                    relocs = '-r' in argv
                    return dict(stdout='There are no relocations in this file.\n' if relocs else primary,
                                stderr='' if relocs else warning, returncode=0, error='',
                                stdout_truncated=False, stderr_truncated=False,
                                stdout_evidence='stdout',stderr_evidence='stderr')
                with patch.object(self.tools,'run',side_effect=run), patch.object(self.tools,'path',return_value='readelf'):
                    obj = collect_elf(path,'/fixture',self.tools,'static')
                self.assertEqual(obj['local_anchor_rows'],expected_count)
                self.assertEqual(obj['export_inventory_status'],'COMPLETE' if expected_complete else 'UNKNOWN')
                diagnostics = set(obj['export_inventory_diagnostics'])
                self.assertEqual('DYNSYM_LOCAL_ANCHOR_ROWS' in diagnostics,bool(expected_count))
                if expected_complete:
                    self.assertEqual(diagnostics,{'DYNSYM_LOCAL_ANCHOR_ROWS','DYNSYM_SH_INFO_LOCAL','IMPORT_DUPLICATE_ENTRIES'})
                    self.assertEqual([row['name'] for row in obj['imports']],['fixture_import'] * 2)
                    self.assertEqual(obj['exports'],[])
                    self.assertEqual(duplicate_dynsym_names(obj),set())
                    self.assertEqual(duplicate_dynsym_names(obj,include_informational=True),{'fixture_import'})
                    manifest = self.manifest(obj)
                    report = build_results(manifest,manifest,[],[],[],self.config) | {'scope':'RUNTIME_ROOTFS'}
                    summary = make_summary(manifest,manifest,report,self.config)
                    self.assertEqual(summary['local_anchor_rows'],{'baseline':1,'candidate':1})
                    self.assertEqual(summary['informational_inventory_diagnostics']['baseline'],
                                     dict.fromkeys(diagnostics,1))
                elif rows == duplicate_exports:
                    self.assertNotIn('IMPORT_DUPLICATE_ENTRIES',diagnostics)
                    self.assertEqual(duplicate_dynsym_names(obj),{'fixture_export'})
                else:
                    self.assertIn('DYNSYM_ROWS_INCONSISTENT',diagnostics)

    def test_t_local_und(self):
        path = self.base/'placeholder-fixture'
        path.touch()
        warning = "readelf: Warning: local symbol 3 found at index >= .dynsym's sh_info value of 1\n"
        header = ('  Class: ELF32\n  Data: little endian\n  Type: DYN\n  Machine: ARM\n\n'
                  "Symbol table '.dynsym' contains 4 entries:\n"
                  ' 0: 0000 0 NOTYPE LOCAL DEFAULT UND\n')
        for label, binding, ndx, typ, visibility, extra, defined, count, expected in (
                ('placeholder','LOCAL','UND','NOTYPE','DEFAULT','',False,1,True),
                ('global','GLOBAL','UND','NOTYPE','DEFAULT','',False,0,False),
                ('weak','WEAK','UND','NOTYPE','DEFAULT','',False,0,False),
                ('unique','UNIQUE','UND','NOTYPE','DEFAULT','',False,0,False),
                ('absolute','LOCAL','ABS','NOTYPE','DEFAULT','',False,0,False),
                ('common','LOCAL','COM','NOTYPE','DEFAULT','',False,0,False),
                ('bad-type','LOCAL','UND','INVALID','DEFAULT','',False,0,False),
                ('bad-visibility','LOCAL','UND','NOTYPE','INVALID','',False,0,False),
                ('other-warning','LOCAL','UND','NOTYPE','DEFAULT','readelf: Warning: section header diagnostic\n',
                 False,1,False),
                ('duplicate-exports','LOCAL','UND','NOTYPE','DEFAULT','',True,1,False)):
            with self.subTest(label=label):
                section = '7' if defined else 'UND'
                primary = (header + f' 1: 0000 0 FUNC GLOBAL DEFAULT {section} fixture_symbol\n'
                           f' 2: 0000 0 FUNC GLOBAL DEFAULT {section} fixture_symbol\n'
                           f' 3: 0000 0 {typ} {binding} {visibility} {ndx} \t\n\n')
                def run(argv, **kwargs):
                    relocs = '-r' in argv
                    return dict(stdout='There are no relocations in this file.\n' if relocs else primary,
                                stderr='' if relocs else warning + extra, returncode=0, error='',
                                stdout_truncated=False, stderr_truncated=False,
                                stdout_evidence='stdout',stderr_evidence='stderr')
                with patch.object(self.tools,'run',side_effect=run), patch.object(self.tools,'path',return_value='readelf'):
                    obj = collect_elf(path,'/fixture',self.tools,'static')
                self.assertEqual(obj['local_placeholder_rows'],count)
                self.assertEqual(obj['local_anchor_rows'],0)
                self.assertEqual(obj['export_inventory_status'],'COMPLETE' if expected else 'UNKNOWN')
                self.assertEqual(obj['complete'],expected)
                self.assertEqual([s['name'] for s in obj['imports']],[] if defined else ['fixture_symbol'] * 2)
                self.assertEqual([s['name'] for s in obj['exports']],['fixture_symbol'] * 2 if defined else [])
                diagnostics = set(obj['export_inventory_diagnostics'])
                self.assertEqual('DYNSYM_LOCAL_PLACEHOLDER_ROWS' in diagnostics,bool(count))
                if expected:
                    self.assertEqual(diagnostics,{'IMPORT_DUPLICATE_ENTRIES','DYNSYM_SH_INFO_LOCAL',
                                                  'DYNSYM_LOCAL_PLACEHOLDER_ROWS'})
                    self.assertEqual(duplicate_dynsym_names(obj),set())
                    self.assertEqual(duplicate_dynsym_names(obj,include_informational=True),{'fixture_symbol'})
                elif not count:
                    self.assertIn('DYNSYM_ROWS_INCONSISTENT',diagnostics)
                else:
                    self.assertNotIn('IMPORT_DUPLICATE_ENTRIES',diagnostics)

    def test_t_local_und_e2e(self):
        left, right = self.base/'left', self.base/'right'
        source = self.base/'local-placeholder.c'
        for root, export in ((left,'void fixture_removed(void){}'),(right,'')):
            path = root/'usr/lib/libplaceholder.so'
            path.parent.mkdir(parents=True)
            source.write_text('extern void fixture_dep1(void), fixture_dep2(void);\n'
                              'void fixture_keep(void){fixture_dep1(); fixture_dep2();}\n'
                              'void fixture_slot(void){}\n' + export + '\n')
            subprocess.run(['gcc','-shared','-nostdlib','-fPIC',str(source),'-o',str(path)],check=True)
            sections = subprocess.check_output(['readelf','-SW',str(path)],text=True)
            offset = int(re.search(r'\.dynsym\s+DYNSYM\s+\S+\s+([a-fA-F0-9]+)',sections)[1],16)
            symbols = subprocess.check_output(['readelf','--dyn-syms','-W',str(path)],text=True)
            index = {name:int(i) for i,name in re.findall(r'^\s*(\d+):.*?\s(fixture_dep[12]|fixture_slot)$',symbols,re.M)}
            self.assertEqual(len(index),3)
            data = bytearray(path.read_bytes())
            name = struct.unpack_from('<I',data,offset+24*index['fixture_dep1'])[0]
            struct.pack_into('<I',data,offset+24*index['fixture_dep2'],name)
            slot = offset+24*index['fixture_slot']
            data[slot:slot+24] = b'\0' * 24
            path.write_bytes(data)

        config = self.base/'placeholder-config.json'
        self.config['analysis']['modes'] = ['elf','abi']
        config.write_text(json.dumps(self.config))
        out = self.base/'placeholder-report'
        console = io.StringIO()
        with redirect_stdout(console), redirect_stderr(console):
            status = main(['--baseline',str(left),'--candidate',str(right),'--config',str(config),'--output',str(out)])
        self.assertEqual(status,1,console.getvalue())
        summary = json.loads((out/'run-summary.json').read_text())
        result = json.loads((out/'results.json').read_text())
        findings = [(row['status'],row.get('reason_code')) for row in result['findings']
                    if row.get('interface')=='fixture_removed']
        self.assertEqual(findings,[('INCOMPATIBLE','EXPORT_REMOVED')])
        self.assertFalse(any(row.get('reason_code')=='EXPORT_INVENTORY_INCOMPLETE' for row in result['findings']))
        for key in ('local_placeholder_rows','local_placeholder_objects'):
            self.assertEqual(summary[key],{'baseline':1,'candidate':1})
        for side in ('baseline','candidate'):
            with gzip.open(out/(side+'-manifest.json.gz'),'rt') as stream:
                (obj,) = json.load(stream)['elf_objects']
            self.assertTrue(obj['export_inventory_complete'])
            self.assertIn('DYNSYM_LOCAL_PLACEHOLDER_ROWS',obj['export_inventory_diagnostics'])
            self.assertNotIn('fixture_slot',{s['name'] for s in obj['imports'] + obj['exports']})

    def test_exact_warning_and_import_only_exception(self):
        source = self.base/'objects.c'
        source.write_text('extern void one(void), two(void);\n'
                          'void first(void){one();} void second(void){two();} void inert(void){}\n')
        fixture = self.base/'fixture.so'
        subprocess.run(['gcc','-shared','-nostdlib','-fPIC',str(source),'-o',str(fixture)],check=True)
        raw = fixture.read_bytes()
        section = subprocess.check_output(['readelf','-SW',str(fixture)],text=True)
        offset = int(re.search(r'\.dynsym\s+DYNSYM\s+\S+\s+([a-fA-F0-9]+)',section)[1],16)
        dynsym = subprocess.check_output(['readelf','--dyn-syms','-W',str(fixture)],text=True)
        index = {name:int(i) for i,name in re.findall(r'^\s*(\d+):.*?\s(one|two|first|second|inert)$',dynsym,re.M)}
        self.assertEqual(len(index),5)
        for label, left, right, extra, expected in (
                ('imports','one','two',False,True),('exports','first','second',False,False),
                ('mixed','first','one',False,False),('additional','one','two',True,False),
                ('anchor','one','two',False,True)):
            with self.subTest(label=label):
                data = bytearray(raw)
                src,dst = (offset+24*index[n] for n in (left,right))
                struct.pack_into('<I',data,dst,struct.unpack_from('<I',raw,src)[0])
                inert = offset+24*index['inert']
                if label == 'anchor':
                    # Preserve the real definition index and make a nameless STB_LOCAL/STT_NOTYPE row.
                    struct.pack_into('<IB',data,inert,0,0)
                else:
                    data[inert+4] &= 0x0F
                path = self.base/f'{label}.so'
                path.write_bytes(data)
                native_run = self.tools.run
                def run(argv,**kwargs):
                    result = native_run(argv,**kwargs)
                    if extra and '--dyn-syms' in argv:
                        result['stderr'] += '\nreadelf: Warning: another diagnostic\n'
                    return result
                with patch.object(self.tools,'run',side_effect=run):
                    obj = collect_elf(path,'/fixture',self.tools,'static')
                self.assertIn('DYNSYM_SH_INFO_LOCAL',obj['readelf_diagnostic_classes'])
                self.assertEqual(obj['local_anchor_rows'],int(label == 'anchor'))
                self.assertEqual(obj['export_inventory_complete'],expected)
                if expected:
                    self.assertTrue(obj['complete'])
                    self.assertEqual(obj['export_inventory_status'],'COMPLETE')
                    codes = {'DYNSYM_SH_INFO_LOCAL','IMPORT_DUPLICATE_ENTRIES'}
                    if label == 'anchor':
                        codes.add('DYNSYM_LOCAL_ANCHOR_ROWS')
                    self.assertEqual(set(obj['export_inventory_diagnostics']),codes)
                    self.assertEqual(duplicate_dynsym_names(obj),set())
                    self.assertEqual(sum(s['name']==left for s in obj['imports']),2)
                    report = build_results(self.manifest(obj),self.manifest(obj),[],[],[],self.config)
                    self.assertEqual(report['informational_inventory_diagnostics']['baseline'],dict.fromkeys(codes,1))
                else:
                    self.assertEqual(obj['export_inventory_status'],'UNKNOWN')
