"""Offline integration tests for the standalone ClineSR kit."""
import gzip
import json
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest


KIT = Path(__file__).resolve().parents[1] / 'vd1_measure.sh'
WORKSPACE = KIT.parents[3]
PRIVATE_LABEL = 'PRIVATE_PACKAGE_CANARY'


class MeasurementKitTests(unittest.TestCase):
    def setUp(self):
        local = WORKSPACE / '.local-work'
        self.assertFalse(local.is_symlink())
        local.mkdir(exist_ok=True)
        temporary = tempfile.TemporaryDirectory(dir=local)
        self.addCleanup(temporary.cleanup)
        repo = Path(temporary.name)
        subprocess.run(['git', 'init', '-q', str(repo)], check=True)
        subprocess.run(['git', '-C', str(repo), 'remote', 'add', 'origin',
                        'https://github.com/lhmax2010/Image-Compatibilty-Skill.git'], check=True)
        self.repo = repo
        self.work = repo / '.local-work' / 'fixture'
        for side in ('base', 'cand'):
            (self.work / side).mkdir(parents=True)
        for side in ('BASE', 'CAND'):
            (self.work / f'{side}.map').write_text(f'{PRIVATE_LABEL}\t1\t{PRIVATE_LABEL}.rpm\n')

    def run_kit(self, command, tag, expected=0):
        run = subprocess.run(['bash', str(KIT), command, str(self.work), tag],
                             cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(run.returncode, expected, run.stderr)
        self.assertNotIn(PRIVATE_LABEL, run.stdout + run.stderr)
        return run

    def report(self, tag):
        path = self.work / f'report-{tag}'
        path.mkdir()
        (self.work / f'run-{tag}.metrics').write_text(f'{tag} exit=1 wall_seconds=1.00 peak_rss_mb=2.00\n')
        return path

    def manifests(self, path, *, compact):
        for side in ('baseline', 'candidate'):
            p = path / f'{side}-manifest.json'
            data = {'elf_objects': [{'path': f'/lib/{PRIVATE_LABEL}',
                                     'imports': [{'name': PRIVATE_LABEL}]}]}
            if compact:
                data['repository'] = {'counts': {'rpm_total': 3}}
                with gzip.open(str(p) + '.gz', 'wt', encoding='utf-8') as stream:
                    json.dump(data, stream)
            else:
                p.write_text(json.dumps(data))

    def test_compact_reason_counts_and_private_labels(self):
        path = self.report('555aaaa')
        self.manifests(path, compact=True)
        findings, pairs = [], []

        def finding(code, component, dimension='abi'):
            return {'dimension': dimension, 'status': 'INCOMPATIBLE', 'reason_code': code,
                    'component': component, 'interface': PRIVATE_LABEL,
                    'baseline': {'$symbol': [{'$value': 0}, PRIVATE_LABEL]}, 'candidate': None, 'text_ref': 0}

        for index in range(12):
            component = f'/{PRIVATE_LABEL}/{index}'
            pairs.append({'component': component, 'baseline_package_id': f'{PRIVATE_LABEL}-{index // 4}'})
            findings.extend(finding('EXPORT_REMOVED', component) for _ in range(index + 1))
        for component in ('/other-a', '/other-b', '/other-b'):
            findings.append(finding('DEFAULT_VERSION_LOOKUP_LOST', component))
        pairs.extend({'component': component, 'baseline_package_id': PRIVATE_LABEL}
                     for component in ('/other-a', '/other-b'))
        findings += [finding('UNVERSIONED_SYMBOL_NOT_IN_CLOSURE', '/link', 'linking'),
                     finding(PRIVATE_LABEL, '/link', 'linking'), finding('BYTE_IDENTICAL_OBJECT', '/same')]
        report = {
            'unused': {'large': ('é\"\\{}[]' * 45000)},
            'texts': [{'potential_impact': PRIVATE_LABEL}], 'report_values': [PRIVATE_LABEL],
            'scope': 'RPM_REPOSITORY_PAYLOAD', 'coverage_details_file': 'coverage-details.json.gz',
            'status': 'INCOMPATIBLE', 'summary': {'by_status': {'INCOMPATIBLE': len(findings)}},
            'quality_gate': {'status': 'FAIL'}, 'findings': findings,
            'repository': {'elf_pairs': pairs, 'requirements': {'by_kind':
                {'UNVERSIONED_IMPORT': {'failed': 2, 'satisfied': 3, 'unknown': 4}}}},
        }
        (path / 'results.json').write_text(json.dumps(report, ensure_ascii=False))
        with gzip.open(path / 'coverage-details.json.gz', 'wt', encoding='utf-8') as stream:
            json.dump({'abi': [{'required_checks': [PRIVATE_LABEL], 'limitations': []}]}, stream)
        (path / 'weak-export-review.csv').write_text(f'review_id,symbols,examples\na,2,{PRIVATE_LABEL}\nb,2,{PRIVATE_LABEL}\nc,3,{PRIVATE_LABEL}\n')
        (path / 'weak-export-review-details.csv').write_text(f'cxx_class,demangled\n{PRIVATE_LABEL},{PRIVATE_LABEL}\n')
        (path / 'extraction-errors.csv').write_text(f'side,stage,reason_code,tool\nbaseline,elf,{PRIVATE_LABEL},/{PRIVATE_LABEL}\n')
        for command, marker in (('summary', 'RESULT'), ('detail', 'DETAIL')):
            with self.subTest(command=command):
                out = self.run_kit(command, '555aaaa').stdout
                self.assertTrue(out.endswith(f'END OF VD-1 {marker}\n'))
                self.assertIn('review_groups 3 symbols_in_groups 7 symbols_per_group_distribution [(2, 2), (3, 1)]', out)
                self.assertIn('EXPORT_REMOVED findings 78 distinct_objects 12 missing_object_rows 0 distinct_packages 3', out)
                self.assertIn('[(12, 1), (11, 1), (10, 1), (9, 1), (8, 1), (7, 1), (6, 1), (5, 1), (4, 1), (3, 1)]', out)
                self.assertIn('DEFAULT_VERSION_LOOKUP_LOST findings 3 distinct_objects 2 missing_object_rows 0 distinct_packages 1', out)
                self.assertIn("linking_incompatible_by_reason {'UNVERSIONED_SYMBOL_NOT_IN_CLOSURE': 1, 'OTHER': 1}", out)
                self.assertIn("'UNVERSIONED_IMPORT': {'failed': 2, 'satisfied': 3, 'unknown': 4}", out)
                self.assertIn('BYTE_IDENTICAL_OBJECT', out)
                self.assertIn('compact_tables texts 1 values 1 findings_with_text_ref 84', out)
                if command == 'detail':
                    self.assertIn("coverage_sidecar_units {'abi': 1}", out)
                    self.assertIn('baseline/elf/OTHER/OTHER', out)

    def test_legacy_rootfs_without_repository_or_reference_tables(self):
        path = self.report('1234567')
        self.manifests(path, compact=False)
        (path / 'results.json').write_text(json.dumps({'status': 'UNKNOWN',
            'quality_gate': {'status': 'PASS'}, 'summary': {'by_status': {'UNKNOWN': 1}},
            'findings': [{'status': 'UNKNOWN', 'dimension': 'abi', 'component': f'/{PRIVATE_LABEL}',
                          'interface': PRIVATE_LABEL, 'baseline': {'name': PRIVATE_LABEL}}]}))
        summary = self.run_kit('summary', '1234567').stdout
        self.assertIn('## baseline rpm_total None', summary)
        self.assertIn('END OF VD-1 RESULT', summary)
        detail = self.run_kit('detail', '1234567').stdout
        self.assertIn('imported_by_some_baseline_object 1', detail)
        self.assertIn('END OF VD-1 DETAIL', detail)

    def test_invalid_reference_stops_and_keeps_private_log(self):
        path = self.report('0000000')
        (path / 'results.json').write_text(json.dumps({'texts': [],
            'findings': [{'text_ref': 0, 'component': PRIVATE_LABEL}]}))
        result = self.run_kit('detail', '0000000', expected=1)
        self.assertIn('STOP: detail failed', result.stderr)
        (log,) = self.work.glob('detail.private.*.log')
        self.assertEqual(stat.S_IMODE(log.stat().st_mode), 0o600)
        self.assertIn('report text reference out of range', log.read_text())


if __name__ == '__main__':
    unittest.main()
