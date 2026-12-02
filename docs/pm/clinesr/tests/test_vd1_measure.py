"""Offline integration tests for the standalone ClineSR kit."""
import csv
import gzip
import hashlib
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
        side_paths = (f'/test/{PRIVATE_LABEL}_ut', f'/bin/{PRIVATE_LABEL}')
        decorated = f'{PRIVATE_LABEL}@@V'
        for component in (side_paths[0], side_paths[1], side_paths[1]):
            row = finding('DEFAULT_VERSION_LOOKUP_LOST',component)
            row['baseline'] = decorated
            findings.append(row)
        pairs.extend({'component':component,'baseline_package_id':PRIVATE_LABEL,
                      'baseline_object':component,'candidate_object':component} for component in side_paths)
        for side in ('baseline','candidate'):
            files = path / f'{side}-manifest.json.gz'
            details = [{'path':side_paths[0],'type':'DYN (Shared object file)','interpreter':'/ignored',
                        'exports':[{'name':decorated,'binding':'WEAK'},{'name':PRIVATE_LABEL,'binding':'GLOBAL'}],
                        'imports':[{'name':PRIVATE_LABEL}],
                        'export_inventory_reason_code':'DUPLICATE_DYNSYM_IDENTITY',
                        'export_inventory_status':'UNKNOWN','sha256':'a'*64,
                        'duplicate_dynsym_identities':[PRIVATE_LABEL], 'elf_runtime_role':'RUNTIME'},
                       {'path':side_paths[1],'type':'EXEC','exports':[{'name':decorated,'binding':'GNU_UNIQUE'}],
                        'imports':[{'name':decorated}]}]
            with gzip.open(files,'wt',encoding='utf-8') as stream:
                json.dump({'elf_objects':details},stream)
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
        for index,row in enumerate(findings):
            row['id'] = f'F{index}'
        (path / 'results.json').write_text(json.dumps(report, ensure_ascii=False))
        (path / 'run-summary.json').write_text(json.dumps({
            'statistics':{'baseline':{'rpm_total':3},'candidate':{'rpm_total':3},
                          'requirements':report['repository']['requirements']},
            'finding_counts':{'INCOMPATIBLE':84},'removed_exports':{'by_reason':{'EXPORT_REMOVED':78}},
            'errors':[{'collector':'rpm','side':'baseline','error_count':2,'reason':PRIVATE_LABEL}],
            'linking_summary':{PRIVATE_LABEL:{'count':1,'check_count':2,'next_action':PRIVATE_LABEL}},
            'review':{'groups_required':3,'required':7,'status':'PENDING'}}))
        columns = ('id','dimension','component','interface','baseline','candidate','status','reason_code','text_ref')
        with (path/'findings.csv').open('w',newline='') as stream:
            writer = csv.DictWriter(stream,fieldnames=columns)
            writer.writeheader()
            for row in findings:
                writer.writerow({k:json.dumps(row[k]) if isinstance(row[k],dict) else row[k] for k in columns})
        with gzip.open(path / 'coverage-details.json.gz', 'wt', encoding='utf-8') as stream:
            json.dump({'abi': [{'required_checks': [PRIVATE_LABEL], 'limitations': []}]}, stream)
        (path / 'weak-export-review.csv').write_text(f'review_id,symbols,examples\na,2,{PRIVATE_LABEL}\nb,2,{PRIVATE_LABEL}\nc,3,{PRIVATE_LABEL}\n')
        (path / 'weak-export-review-details.csv').write_text(f'cxx_class,demangled\n{PRIVATE_LABEL},{PRIVATE_LABEL}\n')
        (path / 'extraction-errors.csv').write_text(f'side,stage,reason_code,tool\nbaseline,elf,{PRIVATE_LABEL},/{PRIVATE_LABEL}\n')
        summary = self.run_kit('summary','555aaaa').stdout
        self.assertTrue(summary.endswith('END OF VD-1 RESULT\n'))
        self.assertIn("finding_counts {'INCOMPATIBLE': 84}",summary)
        self.assertIn("removed_by_reason {'EXPORT_REMOVED': 78}",summary)
        self.assertIn("errors_by_collector {'baseline/rpm': 2}",summary)
        self.assertIn("linking_summary {'OTHER': {'count': 1, 'check_count': 2}}",summary)

        out = self.run_kit('detail','555aaaa').stdout
        self.assertTrue(out.endswith('END OF VD-1 DETAIL\n'))
        self.assertIn('review_groups 3 symbols_in_groups 7 symbols_per_group_distribution [(2, 2), (3, 1)]',out)
        self.assertIn('EXPORT_REMOVED findings 78 distinct_objects 12 distinct_packages 3',out)
        self.assertIn("{'1': 1, '2-9': 8, '10-99': 3, '100-999': 0, '1000+': 0}",out)
        self.assertIn("top_10 {'findings': 75, 'percent': 96.1538} top_50 {'findings': 78, 'percent': 100.0}",out)
        self.assertIn('DEFAULT_VERSION_LOOKUP_LOST findings 3 distinct_objects 2 distinct_packages 1',out)
        self.assertIn("executable/WEAK/c/yes/more/test",out)
        self.assertIn("executable/UNIQUE/c/yes/more/non_test",out)
        self.assertIn("test_path_counts DEFAULT_VERSION_LOOKUP_LOST {'test': 1, 'non_test': 2, 'unknown': 0}",out)
        self.assertIn("duplicate_source {'export+import': 1} byte_identical_on_other_side 1",out)
        self.assertIn("linking_incompatible_by_reason {'OTHER': 1, 'UNVERSIONED_SYMBOL_NOT_IN_CLOSURE': 1}",out)
        self.assertIn("'UNVERSIONED_IMPORT': {'failed': 2, 'satisfied': 3, 'unknown': 4}",out)
        self.assertIn('findings_with_text_ref 84',out)
        self.assertIn("coverage_sidecar_units {'abi': 1}",out)
        self.assertIn('baseline/elf/OTHER/OTHER',out)

    def test_legacy_rootfs_without_repository_or_reference_tables(self):
        path = self.report('1234567')
        self.manifests(path, compact=False)
        (path / 'results.json').write_text(json.dumps({'status': 'UNKNOWN',
            'quality_gate': {'status': 'PASS'}, 'summary': {'by_status': {'UNKNOWN': 1}},
            'findings': [{'status': 'UNKNOWN', 'dimension': 'abi', 'component': f'/{PRIVATE_LABEL}',
                          'interface': PRIVATE_LABEL, 'baseline': {'name': PRIVATE_LABEL}}]}))
        summary = self.run_kit('summary', '1234567').stdout
        self.assertIn('## baseline {}', summary)
        self.assertIn('END OF VD-1 RESULT', summary)
        detail = self.run_kit('detail', '1234567').stdout
        self.assertIn('findings 1', detail)
        self.assertIn('END OF VD-1 DETAIL', detail)

    def test_duplicate_finding_isolated_and_logged_privately(self):
        path = self.report('0000000')
        row = {'id':PRIVATE_LABEL,'component':PRIVATE_LABEL,'dimension':'abi',
               'status':'INCOMPATIBLE','reason_code':'EXPORT_REMOVED','baseline':PRIVATE_LABEL}
        (path / 'results.json').write_text(json.dumps({'findings':[row,row]}))
        result = self.run_kit('detail','0000000')
        self.assertIn('unreadable results ValueError',result.stdout)
        self.assertIn('END OF VD-1 DETAIL',result.stdout)
        (log,) = self.work.glob('detail.private.*.log')
        self.assertEqual(stat.S_IMODE(log.stat().st_mode),0o600)
        self.assertIn('duplicate triage Finding ID',log.read_text())

    def test_bad_manifest_does_not_hide_other_artifacts(self):
        path = self.report('0000010')
        self.manifests(path,compact=True)
        baseline = path/'baseline-manifest.json.gz'
        damaged = bytearray(baseline.read_bytes())
        damaged[-8] ^= 1
        baseline.write_bytes(damaged)
        (path/'coverage-details.json.gz').write_bytes(gzip.compress(b'{"abi":[]}'))
        (path/'run-summary.json').write_text(json.dumps({'finding_counts':{'UNKNOWN':1}}))
        (path/'findings.csv').write_text('id,status,dimension\n1,UNKNOWN,abi\n')

        for cmd,marker in (('summary','RESULT'),('detail','DETAIL')):
            with self.subTest(cmd=cmd):
                out = self.run_kit(cmd,'0000010').stdout
                self.assertIn('unreadable baseline_manifest BadGzipFile',out)
                self.assertIn("'baseline_manifest': {'passed': 0, 'failed': 1}",out)
                self.assertIn("'candidate_manifest': {'passed': 1, 'failed': 0}",out)
                self.assertIn("'coverage_details': {'passed': 1, 'failed': 0}",out)
                self.assertIn(f'END OF VD-1 {marker}',out)
                if cmd=='detail':
                    self.assertIn('objects_candidate 1',out)
                    self.assertIn("coverage_sidecar_units {'abi': 0}",out)
        self.assertEqual(baseline.read_bytes(),damaged)

    def test_policy_counters_and_triage_are_name_free(self):
        path = self.report('0000011')
        self.manifests(path,compact=True)
        reasons = ('TEST_BINARY_SCOPE','UNIQUE_CXX_EXPORT_REMOVED_UNREFERENCED',
                   'EXECUTABLE_EXPORT_REMOVED_UNREFERENCED')
        data = {
            'test_scope':{'objects':1,'findings':1,'by_original_reason':{'EXPORT_REMOVED':1}},
            'review':{'by_kind':{kind:{'required':1,'pending':1} for kind in ('WEAK_CXX','UNIQUE_CXX','EXECUTABLE_EXPORT')}},
            'informational_inventory_diagnostics':{'baseline':{'IMPORT_DUPLICATE_ENTRIES':1,
                'DYNSYM_SH_INFO_LOCAL':1,'DYNSYM_LOCAL_ANCHOR_ROWS':1,'DYNSYM_LOCAL_PLACEHOLDER_ROWS':2}},
            'local_anchor_rows':{'baseline':3,'candidate':0,PRIVATE_LABEL:99},
            'local_placeholder_rows':{'baseline':5,'candidate':0,PRIVATE_LABEL:99},
            'local_placeholder_objects':{'baseline':2,'candidate':0,PRIVATE_LABEL:99},
        }
        data['review']['by_kind'][PRIVATE_LABEL] = {'required':1}
        data['test_scope']['by_original_reason'][PRIVATE_LABEL] = 0
        (path/'run-summary.json').write_text(json.dumps(data))
        with (path/'findings.csv').open('w',newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(('id','dimension','status','reason_code','scope_original_reason','component','interface','baseline'))
            for i,reason in enumerate(reasons):
                writer.writerow((i,'abi','UNKNOWN',reason,'EXPORT_REMOVED',f'/usr-ut/{PRIVATE_LABEL}',PRIVATE_LABEL,PRIVATE_LABEL))
        for cmd in ('summary','detail'):
            output = self.run_kit(cmd,'0000011').stdout
            self.assertIn("test_scope {'objects': 1, 'findings': 1",output)
            self.assertIn('review_by_kind',output)
            self.assertIn('informational_inventory_diagnostics',output)
            self.assertIn("'DYNSYM_LOCAL_ANCHOR_ROWS': 1",output)
            self.assertIn("local_anchor_rows {'baseline': 3, 'candidate': 0}",output)
            self.assertIn("'DYNSYM_LOCAL_PLACEHOLDER_ROWS': 2",output)
            self.assertIn("local_placeholder_rows {'baseline': 5, 'candidate': 0}",output)
            self.assertIn("local_placeholder_objects {'baseline': 2, 'candidate': 0}",output)
            if cmd=='detail':
                self.assertTrue(all(f'{reason}/UNKNOWN' in output for reason in reasons))
                self.assertIn('policy_triage TEST_BINARY_SCOPE',output)

    def test_test_path_flag_boundaries(self):
        helper = KIT.read_text().split("report_safety() {\ncat <<'PYTHON'\n",1)[1].split('\nPYTHON\n',1)[0]
        namespace = {}
        exec(compile(helper,str(KIT),'exec'),namespace)
        test_path = namespace['test_path']
        for segment in ('testcase','test','tests','unittest','unittests','gtest','usr-ut'):
            with self.subTest(segment=segment):
                self.assertTrue(test_path(f'/root/{segment}/leaf'))
        for suffix in ('-ut','_ut','-test','_test','unittests','-tests'):
            with self.subTest(suffix=suffix):
                self.assertTrue(test_path(f'/root/leaf{suffix}'))
        for path in ('/root/testing/leaf','/root/testcase2/leaf','/root/leaf-ut.extra','/root/leaf_tests'):
            with self.subTest(path=path):
                self.assertFalse(test_path(path))

    def test_duplicate_import_replay_reports_blockers_and_applied_anchors(self):
        path = self.report('0000012')
        (path/'evidence').mkdir()
        receipts = []

        def evidence(payload):
            payload = payload.encode()
            name = 'evidence/' + hashlib.sha256(payload).hexdigest() + '.txt'
            (path/(name+'.gz')).write_bytes(gzip.compress(payload))
            return name

        def receipt(out, err, args=('--dyn-syms',), **fields):
            pair = [evidence(out), evidence(err)]
            receipts.append({'argv':['readelf',*args,PRIVATE_LABEL],'returncode':0,'error':'',
                             'stdout_evidence':pair[0],'stderr_evidence':pair[1],
                             'stdout_truncated':False,'stderr_truncated':False,**fields})
            return pair

        warning = "readelf: Warning: local symbol 3 found at index >= .dynsym's sh_info value of 1\n"
        row_table = (
            "Symbol table '.dynsym' contains 4 entries:\n"
            ' 0: 0000 0 NOTYPE LOCAL DEFAULT UND\n'
            f' 1: 0000 0 FUNC GLOBAL DEFAULT UND {PRIVATE_LABEL}\n'
            f' 2: 0000 0 FUNC GLOBAL DEFAULT UND {PRIVATE_LABEL}\n'
            ' 3: 0000 0 NOTYPE LOCAL DEFAULT UND\n\n'
        )
        duplicate = {'name':PRIVATE_LABEL, 'section':'UND'}

        def obj(refs, markers=None, **fields):
            return {'machine':'ARM','class':'ELF32','endianness':'little','type':'DYN',
                    'duplicate_dynsym_identities':[PRIVATE_LABEL],
                    'imports':[duplicate,duplicate],'exports':[],
                    'export_inventory_diagnostics':markers or ['DUPLICATE_DYNSYM_IDENTITY'],
                    'export_inventory_evidence':refs,**fields}

        good = obj(receipt('primary ok',warning) + receipt('relocs','',('-r',)),
                   ['IMPORT_DUPLICATE_ENTRIES','DYNSYM_SH_INFO_LOCAL','DYNSYM_LOCAL_ANCHOR_ROWS',
                    'DYNSYM_LOCAL_PLACEHOLDER_ROWS'],
                   export_inventory_complete=True, export_inventory_status='COMPLETE',
                   local_anchor_rows=2,local_placeholder_rows=3)
        old_good = {key:value for key,value in good.items() if key!='local_placeholder_rows'}
        old_good['export_inventory_diagnostics'] = good['export_inventory_diagnostics'][:-1]
        near = obj(receipt('near',warning.replace('>=', '>') + f'{PRIVATE_LABEL}: Warning: {PRIVATE_LABEL}\n'))
        other = obj(receipt('other', warning) +
                    receipt('relocs clipped',f'readelf: Error: invalid section {PRIVATE_LABEL}\n',
                            ('-r',),stderr_truncated=True))
        blank = obj(receipt(row_table,warning), ['DUPLICATE_DYNSYM_IDENTITY','DYNSYM_ROWS_INCONSISTENT'])
        old_stdout = 'Number of section headers: 10\n' + row_table.replace('3: 0000 0 NOTYPE LOCAL DEFAULT UND',
                                                                          '3: 0000 0 SECTION LOCAL DEFAULT 7')
        old_anchor = obj(receipt(old_stdout,warning), ['DUPLICATE_DYNSYM_IDENTITY','DYNSYM_ROWS_INCONSISTENT'])
        versioned = dict(duplicate, name=PRIVATE_LABEL+'@V (2)', version='V', version_index=2)
        version = obj(receipt('version',warning), ['VERSION_RECORDS_INCONSISTENT'],
                      duplicate_dynsym_identities=[PRIVATE_LABEL+'@V'],imports=[versioned,versioned])
        defined = obj(receipt('defined',warning), imports=[duplicate],exports=[dict(duplicate,section='1')])
        broken = receipt('broken','damaged evidence')
        damaged = path/(broken[1]+'.gz')
        damaged.write_bytes(gzip.compress(b'wrong digest'))
        unverified = obj(broken)
        stale = obj([evidence('unlogged stdout'),evidence(warning)])
        redirected = receipt('redirected','')
        alias = path/(redirected[1]+'.gz')
        # The empty stderr is shared with the success case. Use another name to
        # exercise an evidence symlink while leaving the success case intact.
        redirect_target = path/(evidence('symlink payload')+'.gz')
        redirected[1] = redirect_target.relative_to(path).as_posix()
        redirect_target.unlink()
        redirect_target.symlink_to(alias)
        for side, objects in (('baseline',[good,near,other,blank,version,defined,unverified,stale]),
                              ('candidate',[old_good,obj(redirected),old_anchor])):
            (path/(side+'-manifest.json.gz')).write_bytes(gzip.compress(json.dumps({'elf_objects':objects}).encode()))
        (path/'collection.log').write_text(''.join(json.dumps(item)+'\n' for item in receipts))

        output = self.run_kit('detail','0000012').stdout
        baseline = next(line for line in output.splitlines() if line.startswith('d_dup_import baseline'))
        self.assertIn("objects 8 outcomes {'applied': 1, 'blocked': 5, 'unverified': 2} "
                      'local_anchor_rows 2 local_placeholder_rows 3',baseline)
        for reason in ('READELF_TEXT_UNMATCHED','RELOCATION_OUTPUT_TRUNCATED',
                       'ROWS_INCONSISTENT','DUPLICATE_DEFINED_ENTRY','VERSION_RECORDS_INCONSISTENT',
                       'DUPLICATE_VERSION_MISMATCH','READELF_EVIDENCE_UNAVAILABLE',
                       'COLLECTOR_RECEIPT_UNAVAILABLE','UNNAMED_NONZERO_LOCAL_ROW','UNNAMED_NONZERO_LOCAL_UND_ROW'):
            self.assertIn(f"'{reason}': 1",baseline)
        self.assertIn("'OTHER_DIAGNOSTIC': 2",baseline)
        self.assertIn("warning: local symbol <n> found at index > .dynsym's sh_info value of <n>",baseline)
        self.assertIn('error: invalid section <text>',baseline)
        self.assertIn("d_dup_import candidate objects 3 outcomes {'applied': 1, 'blocked': 1, 'unverified': 1}",output)
        self.assertIn('local_placeholder_rows not recorded',output)
        self.assertIn('local_placeholder_objects not recorded',output)
        self.assertIn("'UNNAMED_NONZERO_LOCAL_ANCHOR_SHAPE': 1",output)
        self.assertIn('END OF VD-1 DETAIL',output)

    def test_summary_uses_receipt_without_opening_results(self):
        path = self.report('0000001')
        (path/'results.json').write_text('invalid')
        (path/'run-summary.json').write_text(json.dumps({'finding_counts':{'UNKNOWN':4}}))
        out = self.run_kit('summary','0000001').stdout
        self.assertIn("finding_counts {'UNKNOWN': 4}",out)
        self.assertIn('resource_runtime_totals not recorded',out)
        self.assertIn('compiler_runtime_summary not recorded',out)

    def test_wp9_counts_use_only_fixed_fields(self):
        path = self.report('0000015')
        metrics = {'baseline':10,'candidate':20,'delta':10,PRIVATE_LABEL:99}
        data = {'resource_gate':'FAIL','resource':{'totals':{'runtime':{'file_bytes':metrics,PRIVATE_LABEL:metrics}},
                    'violation_counts':{'object_growth_percent':2}},
                'package_field_changes':{'by_reason':{'SCRIPTLET_CHANGED':1}},
                'compiler_runtime_summary':{'families':{'libgcc_s':{'baseline_objects':1},PRIVATE_LABEL:{}},
                    'transitions':{'libstdcxx→libcxx':1,PRIVATE_LABEL:99},
                    'mixed':{'MIXED_UNWINDER':{'baseline':1,'candidate':1,'already_on_baseline':1}}}}
        (path/'run-summary.json').write_text(json.dumps(data))
        for command in ('summary','detail'):
            out = self.run_kit(command,'0000015').stdout
            self.assertIn("resource_runtime_totals {'file_bytes': {'baseline': 10, 'candidate': 20, 'delta': 10}}",out)
            self.assertIn('resource_gate FAIL',out)
            self.assertIn("resource_budget_violations {'object_growth_percent': 2}",out)
            self.assertIn("package_field_changes {'SCRIPTLET_CHANGED': 1}",out)
            self.assertIn("'libstdcxx→libcxx': 1",out)
            self.assertIn("'MIXED_UNWINDER': {'baseline': 1, 'candidate': 1, 'already_on_baseline': 1}",out)


if __name__ == '__main__':
    unittest.main()
