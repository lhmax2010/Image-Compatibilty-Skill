"""WP-5 coverage recovery and duplicate inventory regression."""
from contextlib import redirect_stderr, redirect_stdout
import gzip
import io
import json
from unittest.mock import patch

from test_framework import Environment
from test_static_fixes import elf, symbol
from compat.coverage import obligation, check
from compat.report import build_results
from tizen_compat import main


class ReplayFixture(Environment):
    def manifest(self, *objects):
        return self.blank() | {'schema_version':'1.2','elf_objects':list(objects)}

    def write_inputs(self, left, right):
        for side, source in (('baseline',left),('candidate',right)):
            with gzip.open(self.output/(side+'-manifest.json.gz'),'wt') as stream:
                json.dump(source,stream)

    def replay(self, tag, source=None):
        output = self.base/tag
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            rc = main(['--reuse',str(source or self.output),'--output',str(output)])
        return rc, output


class CoverageRecoveryTests(ReplayFixture):
    def test_duplicate_export_replay(self):
        item = elf('/usr/lib/libd.so.1', exports=[symbol('same'),symbol('same'),symbol('other')])
        self.write_inputs(self.manifest(item),self.manifest(item))
        rc, dest = self.replay('duplicate')
        self.assertIn(rc,(0,1))
        report = json.loads((dest/'results.json').read_text())
        unit = next(u for u in report['coverage']['abi']['units'] if u['interface'].endswith(':exports'))
        checks = {c['id']:c for c in unit['required_checks']}
        duplicate = checks['export:same']
        self.assertEqual((duplicate['status'],duplicate['verification'],duplicate['reason'],duplicate['occurrences']),
                         ('UNKNOWN','PARTIAL','DUPLICATE_DYNSYM_IDENTITY',2))
        self.assertEqual(checks['export:other']['status'],'COMPATIBLE')
        self.assertEqual(report['run_summary']['coverage_duplicate_check_ids'],1)

    def test_generic_duplicate_preserves_evidence(self):
        unit=obligation('fixture',[check('one','COMPATIBLE',['x']),check('one','COMPATIBLE',['y'])])
        self.assertIn('DUPLICATE_REQUIRED_CHECK_ID', unit['limitations'])
        (row,) = unit['required_checks']
        self.assertEqual((row['status'],row['verification'],row['occurrences'],row['evidence']),
                         ('UNKNOWN','PARTIAL',2,['x','y']))

    def test_one_unit_failure_and_strict_internal(self):
        a=self.manifest(elf('/bin/a'),elf('/bin/b'))
        self.config['analysis']['modes']=['abi']
        from compat.coverage import assess_object
        def broken(dim,path,*args,**kwargs):
            if path == '/bin/a':
                raise RuntimeError('private synthetic detail')
            return assess_object(dim,path,*args,**kwargs)
        with patch('compat.coverage.assess_object',side_effect=broken):
            with patch.dict('os.environ', {'TIZEN_COMPAT_STRICT_INTERNAL':'0'}):
                result = build_results(a,a,[],[],[],self.config)
            units = result['coverage']['abi']['units']
            self.assertEqual(units[0]['required_checks'][0]['reason'],'COVERAGE_UNIT_FAILED')
            self.assertEqual(units[0]['verification'],'NOT_EXECUTED')
            self.assertEqual(result['coverage_unit_failures'],{'RuntimeError':1})
            self.assertTrue(any(u['interface'].startswith('/bin/b:') for u in units))
            with patch.dict('os.environ', {'TIZEN_COMPAT_STRICT_INTERNAL':'1'}):
                with self.assertRaises(RuntimeError):
                    build_results(a,a,[],[],[],self.config)

    def test_collection_checkpoint_and_exit_codes(self):
        left, right = self.base/'a', self.base/'b'
        for root in (left,right):
            (root/'etc').mkdir(parents=True)
            (root/'etc/os-release').write_text('ID=tizen\n')
        dest = self.base/'failed'
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            with patch('tizen_compat.compare_static',side_effect=ValueError('internal test failure')):
                rc = main(['--baseline',str(left),'--candidate',str(right),'--output',str(dest)])
        self.assertEqual(rc,3)
        receipt=json.loads((dest/'run-summary.json').read_text())
        self.assertEqual(receipt['failed_stage'],'comparison')
        self.assertTrue(receipt['manifests_reusable'])
        self.assertIn('--reuse',receipt['next_step'])
        self.assertTrue(all((dest/(side+'-manifest.json.gz')).is_file() for side in ('baseline','candidate')))
        rc,_=self.replay('recovered',dest)
        self.assertIn(rc,(0,1))
        rc,_=self.replay('invalid',self.base/'missing')
        self.assertEqual(rc,2)


class ReleaseTests(ReplayFixture):
    # Start from a genuine reusable collection as CoverageRecoveryTests does.
    def test_byte_identity_bypasses_duplicate_export_comparison(self):
        from compat.compare import compare_elf
        from compat.core import digest
        bad = elf('/lib/a.so', exports=[symbol('dup'),symbol('dup')], sha256=digest(b'ELF1'),
                  export_inventory_complete=False, export_inventory_reason_code='DUPLICATE_DYNSYM_IDENTITY')
        (same,) = compare_elf(self.manifest(bad),self.manifest(dict(bad)))
        self.assertEqual((same['status'],same['reason_code'],same['incomplete_inventory']),
                         ('IDENTICAL','BYTE_IDENTICAL_OBJECT',True))
        outcome = compare_elf(self.manifest(bad),self.manifest(bad | {'sha256':digest(b'ELF2')}))
        self.assertTrue(any(r.get('reason_code')=='DUPLICATE_DYNSYM_IDENTITY' for r in outcome))
        self.assertEqual(bad['export_inventory_reason_code'],'DUPLICATE_DYNSYM_IDENTITY')

    def test_real_rootfs_byte_digest(self):
        import subprocess
        from compat.core import hash_file
        from compat.collect import collect
        from compat.images import Image
        root = self.base/'rootfs'
        root.mkdir()
        (root/'lib').mkdir()
        source = self.base/'fixture.c'
        source.write_text('int fixture(void) { return 1; }\n')
        binary = root/'lib/fixture.so'
        subprocess.run(['gcc','-shared','-nostdlib',str(source),'-o',str(binary)],check=True)
        output = collect(Image(root,self.workspace,self.tools,'baseline'),'fixture','baseline','static',
                         self.tools,self.workspace)
        self.assertEqual(output['elf_objects'][0]['sha256'],hash_file(binary))

    def test_identical_provider_keeps_available_set_satisfaction(self):
        import csv
        from compat.core import digest
        from compat.requirements import check_available_set
        provider = elf('/lib/provider',type='DYN',soname='lib.so',sha256=digest(b'provider'),
                       exports=[symbol('api')],elf_runtime_role='RUNTIME')
        consumer = elf('/bin/client',needed=['lib.so'],imports=[symbol('api')],elf_runtime_role='RUNTIME')
        peer = provider | {'export_inventory_complete':False,'exports':[]}
        collections = [{x['path']:x for x in (provider,consumer)},{peer['path']:peer}]
        owners = {x['path']:('pkg','pkg-0:1-1.x86_64') for x in (provider,consumer)}
        summary,_ = check_available_set(collections,owners,{key:key for key in owners},[True,True],
                                        self.output,include_satisfied=True)
        self.assertEqual(summary['satisfied_by_identical_provider'],2)
        with (self.output/'requirement-findings.csv').open() as stream:
            self.assertEqual([row['reason_code'] for row in csv.DictReader(stream)],['PROVIDER_BYTE_IDENTICAL']*2)
        decoy = peer | {'path':'/alternate','sha256':digest(b'different')}
        collections[1][decoy['path']]=decoy
        summary,_ = check_available_set(collections,owners,{key:key for key in owners},[True,True],self.output)
        self.assertEqual(summary['satisfied_by_identical_provider'],0)

    def test_group_accept_symbol_reject_and_legacy_details(self):
        import csv
        from compat.compare import compare_static
        from compat.weak_review import Review
        a=self.manifest(elf('/lib/a.so',exports=[symbol('_Z3onev',binding='WEAK'),symbol('_Z3twov',binding='WEAK')]))
        b=self.manifest(elf('/lib/a.so'))
        initial = Review()
        pending = compare_static(a,b,self.config,review=initial)
        records = [f['review'] for f in pending if 'review' in f]
        from compat.core import canonical, digest
        for item in (f for f in pending if 'review' in f):
            legacy_payload = {k:v for k,v in item.items() if k != 'id'}
            legacy_payload['review'] = {k:v for k,v in item['review'].items() if k not in ('group_review_id','review_kind')}
            self.assertEqual(item['id'], 'TC-' + digest(canonical(legacy_payload).encode())[:16])
        self.assertEqual(len({r['group_review_id'] for r in records}),1)
        self.assertEqual(len(records),2)
        self.write_inputs(a,b)
        rc, output = self.replay('review-pending')
        self.assertIn(rc,(0,1))
        with (output/'weak-export-review.csv').open() as stream:
            (group,) = list(csv.DictReader(stream))
        self.assertEqual(group['symbols'],'2')
        pending = json.loads((output/'run-summary.json').read_text())['review']
        self.assertEqual((pending['groups_required'],pending['groups_pending'],pending['pending']),(1,1,2))
        header='review_id,review_decision,reviewer,review_note\n'
        group_file = self.base/'group.csv'
        symbol_file = self.base/'symbol.csv'
        group_file.write_text(header+group['review_id']+',ACCEPT,Owner,Group\n')
        symbol_file.write_text(header+records[0]['review_id']+',REJECT,Owner,Exception\n')
        decision=Review([group_file,symbol_file])
        results=compare_static(a,b,self.config,review=decision)
        review_rows=[row for row in results if 'review' in row]
        self.assertEqual(sorted(r['status'] for r in review_rows),['COMPATIBLE','INCOMPATIBLE'])
        self.assertEqual(decision.summary(results)['groups_pending'],0)
        self.assertEqual(decision.summary(results)['decision_files_sha256'],
                         [digest(path.read_bytes()) for path in (group_file, symbol_file)])
        reviewed = self.base/'review-decisions'
        before = [path.read_bytes() for path in (group_file, symbol_file)]
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            rc = main(['--reuse', str(self.output), '--output', str(reviewed),
                       '--review-decisions', str(group_file), '--review-decisions', str(symbol_file)])
        self.assertIn(rc, (0, 1))
        details = json.loads((reviewed/'run-summary.json').read_text())['review']
        self.assertEqual((details['accepted'], details['rejected'], details['groups_pending']), (1, 1, 0))
        self.assertEqual([path.read_bytes() for path in (group_file, symbol_file)], before)
        legacy = Review(symbol_file)
        results=compare_static(a,b,self.config,review=legacy)
        self.assertEqual(sorted(r['status'] for r in results if 'review' in r),['INCOMPATIBLE','UNKNOWN'])

    def test_duplicate_origin_fixtures_keep_current_grading(self):
        import re
        import struct
        import subprocess
        from compat.elf import collect_elf, duplicate_dynsym_names
        source=self.base/'symbols.c'
        source.write_text('extern void import_a(void), import_b(void);\n'
                          'void export_a(void){import_a();} void export_b(void){import_b();}\n')
        compiled=self.base/'original.so'
        subprocess.run(['gcc','-shared','-nostdlib','-fPIC',str(source),'-o',str(compiled)],check=True)
        sections=subprocess.check_output(['readelf','-SW',str(compiled)],text=True)
        offset=int(re.search(r'\.dynsym\s+DYNSYM\s+\S+\s+([a-fA-F0-9]+)',sections)[1],16)
        dump=subprocess.check_output(['readelf','--dyn-syms','-W',str(compiled)],text=True)
        index={name:int(number) for number,name in re.findall(r'^\s*(\d+):.*?\s((?:import|export)_[ab])$',dump,re.M)}
        self.assertEqual(len(index),4)
        raw=compiled.read_bytes()
        # Synthetic ELF64 fixtures share dynstr names. Hash tables are left untouched
        # and these deliberately malformed ELFs are never loaded or executed.
        entry_size=24
        for first,second in (('export_a','export_b'),('import_a','import_b'),('export_a','import_a')):
            with self.subTest(source=(first,second)):
                data=bytearray(raw)
                field=struct.unpack_from('<I',raw,offset+index[first]*entry_size)[0]
                struct.pack_into('<I',data,offset+index[second]*entry_size,field)
                file=self.base/f'{first}-{second}.so'
                file.write_bytes(data)
                obj=collect_elf(file,'/fixture',self.tools,'static')
                self.assertEqual(duplicate_dynsym_names(obj),{first})
                self.assertFalse(obj['export_inventory_complete'])
                self.assertEqual(obj['export_inventory_reason_code'],'DUPLICATE_DYNSYM_IDENTITY')
