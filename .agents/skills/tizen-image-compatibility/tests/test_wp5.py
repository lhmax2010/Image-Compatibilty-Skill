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


class CoverageRecoveryTests(Environment):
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
