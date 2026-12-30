"""Machine-readable and escaped, self-contained human reports."""
from __future__ import annotations

from .release_limits import declarations as release_declarations
from collections import Counter
from itertools import islice
import csv
import tempfile
from pathlib import Path
from typing import Any
from .coverage import coverage_report,gap_reasons,coverage_reason
from .elf_pairing import summarize as summarize_pairing
from .elf import INFORMATIONAL_INVENTORY,export_inventory_incomplete
from .resources import resource_report, write_resource_csvs
from .artifacts import record_report_artifact
from .package_fields import field_summary
from .compiler_runtime import FILE as COMPILER_RUNTIME_FILE, write_runtime_csv
from .package_analysis import analyze_packages
from .profile import comparison_profile
from .observation import incomplete_exports, removed_exports, valid_reason_code
from .linker import summarize_unknowns
from . import report_compact, weak_review
from .test_scope import TestScope
from .symbol_references import compact_findings
from .report_text import html_text, markdown_text, runtime_observations
from .report_io import FINDING_DETAIL_COLUMNS, FINDING_SCOPE_COLUMNS, cell as csv_cell, csv_rows, finding_cells
from .core import DIMENSIONS, SCHEMA, REPORT_SCHEMA, STATUSES, canonical, expected_collectors, write_json


def collector_execution(a, b, config, *, repository=None):
    collectors = {}
    for side, manifest in (('baseline', a), ('candidate', b)):
        recorded = manifest.get('collector_execution', {})
        records = collectors[side] = {}
        expected = expected_collectors(config)
        if manifest.get('repository'):
            expected = sorted(set(expected) | {'rpm','rpm2cpio'})
        for tool in expected:
            entry = recorded.get(tool)
            if entry is None:
                entry = {'status': 'UNKNOWN', 'recorded': False, 'reason_code': 'MISSING_RECEIPT',
                         'reason': 'No execution receipt for this collector and image'}
            elif entry.get('status') in ('PARTIAL','FAILED','UNKNOWN'):
                from .run_summary import collector_reasons
                counts=collector_reasons(entry,{'export_incomplete_by_reason':{
                    side:incomplete_exports(manifest['elf_objects'])}},side,tool)
                entry=entry|{'reason_counts':counts,'reason_counts_unit':
                    'export_inventory_paths' if tool=='readelf' and incomplete_exports(manifest['elf_objects']) else 'collector_diagnostics',
                    'reason':entry.get('reason') or 'Collector evidence is incomplete; see reason_counts.',
                    'reason_code':entry.get('reason_code') or (next(iter(counts)) if len(counts)==1 else 'COLLECTOR_MULTIPLE_REASONS')}
            records[tool] = entry
            if tool=='rpm' and entry.get('reason_code')=='RPM_DATABASE_NOT_FOUND':
                from .image_verdicts import boot_parts
                if boot_parts(manifest) is not None:
                    records[tool] = entry | {'applicable':False}
                    continue
    from .run_summary import package_inventory_requested
    requested=package_inventory_requested(a,b,config,collectors,bool(repository))
    if not requested:
        for side,manifest in (('baseline',a),('candidate',b)):
            entry=collectors[side].get('rpm',{});inventory=manifest.get('package_inventory',{})
            if (not manifest.get('repository') and not repository and manifest.get('image',{}).get('format')!='rpm-collection'
                    and manifest.get('filesystem_path_inventory_complete') is True
                    and entry.get('reason_code')=='RPM_DATABASE_NOT_FOUND' and entry.get('status') in ('NOT_EXECUTED','UNKNOWN')
                    and not entry.get('errors') and inventory.get('execution') not in ('FAILED','PARTIAL')
                    and not inventory.get('archive_count') and inventory.get('archive_status')!='PARTIAL'):
                collectors[side]['rpm']=entry|{'status':'NOT_APPLICABLE','applicable':False,'informational':True,
                    'recorded_status':entry['status'],'reason':'RPM_DATABASE_NOT_FOUND: no scoped database; installed-package inventory is not requested.'}
    states={entry['status'] for slots in collectors.values() for entry in slots.values() if entry.get('applicable') is not False}
    if 'FAILED' in states:
        status = 'FAILED'
    elif 'PARTIAL' in states or ('COMPLETE' in states and len(states) > 1):
        status = 'PARTIAL'
    elif 'UNKNOWN' in states:
        status = 'UNKNOWN'
    elif 'COMPLETE' in states:
        status = 'COMPLETE'
    else:
        status = 'NOT_EXECUTED'
    return {'status': status, 'collectors': collectors,
            'fail_on_collector_failure': config['ci'].get('fail_on_collector_failure', True)}


def build_results(a: dict[str, Any], b: dict[str, Any], findings: list[dict[str, Any]],
                  tests: list[dict[str, Any]], matrix: list[dict[str, Any]], config: dict[str, Any], *,
                  repository=None, linking_details=None, test_scope=None, pairing=None) -> dict[str, Any]:
    test_scope = test_scope or TestScope(config)
    if len({f['id'] for f in findings}) != len(findings):
        raise ValueError('Duplicate finding IDs: finalize findings before report aggregation')
    counts = Counter(f['status'] for f in findings)
    test_counts = Counter(t['status'] for t in tests)
    expected = a.get('expected_tests', []) + b.get('expected_tests', [])
    status = 'INCOMPATIBLE' if counts['INCOMPATIBLE'] else 'UNKNOWN' if counts['UNKNOWN'] else 'COMPATIBLE' if findings else 'UNKNOWN'
    views = [a,b]
    if repository:
        # Use the reconciled package-scoped pairs for coverage only. Source
        # manifests retain their original archive identities and paths.
        views = []
        for side, manifest in zip(('baseline','candidate'),(a,b)):
            names = {p[side+'_object']:p['component'] for p in repository['elf_pairs'] if p[side+'_object']}
            views.append(manifest | {'elf_objects':[obj | {'path':names.get(obj['path'],obj['path'])}
                                                     for obj in manifest['elf_objects']]})
    if not repository and pairing is None:
        from .elf_pairing import image_pairs
        pairing=image_pairs(a,b)
    scope_counts, scope_objects = test_scope.summary(findings)
    coverage, gate = coverage_report(*views, findings, tests, matrix, config, linking_details=linking_details,
                                     test_scope=test_scope, pairing=pairing)
    unknown_reasons={f['id']:coverage_reason(f) for f in findings if f['status']=='UNKNOWN' and f.get('scope')!='TEST'}
    for dimension,info in coverage.items():info['partial_reasons']=gap_reasons(dimension,info,unknown_reasons)
    del unknown_reasons
    units = [unit for dimension in coverage.values() for unit in dimension['units']]
    duplicate_checks = sum(check.get('occurrences', 1) > 1 for unit in units for check in unit['required_checks'])
    unit_failures = Counter(unit['failure_class'] for unit in units if 'failure_class' in unit)
    execution = collector_execution(a, b, config,repository=repository)
    execution_gate = 'FAIL' if execution['status'] == 'FAILED' and execution['fail_on_collector_failure'] else 'PASS'
    gate['execution_status'] = execution_gate
    coverage['filesystem']['inventory_exclusions'] = {side:m.get('filesystem_exclusions',{})
        for side,m in zip(('baseline','candidate'),(a,b))}
    resources, resource_detail = resource_report(a,b,config,repository,test_scope,pairing=pairing)
    gate['resource_status'] = resources['gate']
    if execution_gate == 'FAIL' or (config['resource']['ci_gate'] and resources['gate'] == 'FAIL'):
        gate['status'] = 'FAIL'
    if status == 'COMPATIBLE' and any(x['unknown'] for dim,x in coverage.items() if dim != 'performance'):
        status = 'UNKNOWN'
    package_inventory, package_results = analyze_packages(a, b, findings, coverage)
    for item in findings:
        item.pop('_root_paths', None)
    if (any(c['confirmed_incompatible'] for c in coverage.values()) or any(t['status'] == 'INCOMPATIBLE' for t in tests)
            or any(p['overall'] == 'INCOMPATIBLE' for p in package_results)):
        status = 'INCOMPATIBLE'
    profile = repository if repository is not None else comparison_profile(a['elf_objects'], b['elf_objects'])
    identical = [f for f in findings if f.get('reason_code') == 'BYTE_IDENTICAL_OBJECT']
    return {'package_inventory': package_inventory, 'package_results': package_results,
        **({'_elf_pairing':pairing,'elf_pairing':summarize_pairing(pairing)} if not repository else {}),
        **{key: profile[key] for key in ('comparison_validity', 'confounders', 'build_profile')},
        'resource':resources,'_resource_detail':resource_detail,
        'package_field_changes':field_summary(a,b,repository,findings),
        'identical_objects':len(identical),
        'identical_objects_with_incomplete_inventory':sum(f['incomplete_inventory'] for f in identical),
        'test_scope':scope_counts,'test_scope_objects':scope_objects if test_scope.mode!='exclude' else [],
        'test_paths':list(test_scope.patterns),'test_binaries':test_scope.mode,
        'informational_inventory_diagnostics': {
            side:dict(Counter(code for obj in manifest['elf_objects']
                              for code in set(obj.get('export_inventory_diagnostics', ())) & INFORMATIONAL_INVENTORY))
            for side,manifest in (('baseline',a),('candidate',b))},
        'local_anchor_rows': {side:sum(obj.get('local_anchor_rows',0) for obj in manifest['elf_objects'])
                              for side,manifest in (('baseline',a),('candidate',b))},
        'local_placeholder_rows': {side:sum(obj.get('local_placeholder_rows',0) for obj in manifest['elf_objects'])
                                   for side,manifest in (('baseline',a),('candidate',b))},
        'local_placeholder_objects': {side:sum(obj.get('local_placeholder_rows',0) > 0 for obj in manifest['elf_objects'])
                                      for side,manifest in (('baseline',a),('candidate',b))},
        'coverage_duplicate_check_ids': duplicate_checks, 'coverage_unit_failures': dict(unit_failures),
        'execution': execution, 'linking_summary': summarize_unknowns(findings),
        **({'linking_detail_counts': linking_details.counts} if linking_details is not None else {}),
        'export_incomplete_by_reason': {side: incomplete_exports(manifest['elf_objects'])
                                        for side, manifest in (('baseline', a), ('candidate', b))},
        'guarded_findings':dict(Counter(f['scope_original_reason'] for f in findings if f.get('export_inventory_guarded'))),
        'objects_with_incomplete_inventory':{side:sum(export_inventory_incomplete(o) for o in m['elf_objects'])
            for side,m in (('baseline',a),('candidate',b))},
        'removed_exports': removed_exports(findings),
        'finding_integrity': {'missing_reason_codes': sum(
            f['status'] in ('UNKNOWN','INCOMPATIBLE') and
            not valid_reason_code(f.get('reason_code')) for f in findings),
            'unique_findings': len(findings), 'source_occurrences': sum(f.get('occurrences', 1) for f in findings),
                              'deduplicated': [{'id': f['id'], 'occurrences': f['occurrences']} for f in findings if f.get('occurrences', 1) > 1]},
        'expected_tests': a.get('expected_tests', []) + b.get('expected_tests', []),
        'coverage': coverage, 'quality_gate': gate,
        'coverage_policy': {'unit': 'baseline component contract; ABI has separate export and type-layout obligations',
                            'coverage_denominator': 'applicable', 'compatibility_denominator': 'applicable',
                            'verified': 'COMPLETE obligations only; outcomes are independent of completeness'}, 'schema_version': SCHEMA, 'direction': 'baseline consumers on candidate',
        'report_schema':REPORT_SCHEMA,
        'baseline': a['image'], 'candidate': b['image'], 'status': status,
        'verification': 'PARTIAL' if any(c['partially_verified'] for c in coverage.values()) or (any(c['verified'] for c in coverage.values()) and any(c['unexecuted'] for c in coverage.values())) else 'NOT_EXECUTED' if any(c['unexecuted'] for c in coverage.values()) else 'COMPLETE',
        'summary': {'findings': len(findings), 'by_status': {s: counts[s] for s in STATUSES},
            'total_expected_tests': len(expected), 'complete_expected_tests': sum(e.get('verification') == 'COMPLETE' for e in expected), 'total_tests': len(tests), 'passed_tests': test_counts['COMPATIBLE'] + test_counts['IDENTICAL'],
            'failed_tests': test_counts['INCOMPATIBLE'], 'unknown_tests': test_counts['UNKNOWN']},
        'dimensions': {d: dict(Counter(f['status'] for f in findings if f['dimension'] == d)) for d in DIMENSIONS},
        'findings': findings, 'tests': tests, 'matrix': matrix,
        'limitations': a['limitations'] + b['limitations'] + release_declarations(),
        'excluded_dimensions': sorted(set(DIMENSIONS) - set(config['analysis']['modes'])),
        'normalized_differences': [f['id'] for f in findings if f['status'] == 'COMPATIBLE'],
        'missing_interfaces': [f['id'] for f in findings if f['candidate'] is None and f['baseline'] is not None],
        'normalization_policy': ['ELF build IDs, debug paths, .comment and binary hashes are evidence, not interface comparisons.',
            'Filesystem timestamps are omitted; permissions, UID/GID, link targets are retained.',
            'RPM release-only changes are informational; version and capability changes need semantic verification.',
            'Header comments and token-separating whitespace are normalized; macro values and conditionals are retained.']}


def save_manifests(output, a, b, compressed=True, artifacts=None):
    suffix = '.json.gz' if compressed else '.json'
    names = {side: side+'-manifest'+suffix for side in ('baseline', 'candidate')}
    if compressed:
        for side, manifest in (('baseline', a), ('candidate', b)):
            write_json(output / names[side], manifest, compact=True, artifacts=artifacts)
    else:
        with tempfile.TemporaryDirectory(prefix='.manifest-', dir=output) as scratch:
            for side, manifest in (('baseline', a), ('candidate', b)):
                write_json(Path(scratch) / names[side], manifest, compact=True)
            for name in names.values():
                (Path(scratch) / name).replace(output / name)
    return names


def generate(output: Path, a: dict[str, Any], b: dict[str, Any], results: dict[str, Any], config: dict[str, Any],
             *, objective=None, reused=False, tools=None, checkpoint_manifests=None) -> None:
    from itertools import chain
    report = config['report']
    from .comparison_labels import labels
    display=labels(config);results['comparison_labels']=display
    display_title='Tizen image compatibility — '+display['baseline']+' → '+display['candidate']
    from . import sanitizer_report
    results['sanitizer']=sanitizer_report.summarize(a,b)
    sanitizer_banner=sanitizer_report.banner(results['sanitizer'])
    if sanitizer_banner:results['resource']['size_comparability']='NOT_DIRECTLY_COMPARABLE'
    from . import report_paging
    paged=bool(report['html'] and report_paging.required(results))
    from .build_evidence import render_summary
    build_rows=render_summary(results['build_evidence']) if results.get('build_evidence') else []
    from .structured_report import image_fact_rows
    image_rows=image_fact_rows(results)
    if 'observations_by_reason' in results:
        image_rows.append(('Non-risk observations',', '.join(k+'='+str(v) for k,v in sorted(results['observations_by_reason'].items()))+'; excluded from findings and compatibility gates.'))
    artifacts = tools.artifact_integrity if tools is not None else None
    for name in results.get('replacement_checks',{}).get('files',[]):
        if artifacts is not None:artifacts[name]=record_report_artifact(output/name)
    if artifacts is not None:
        if hasattr(artifacts,'root'):artifacts.packing=report.get('evidence_storage','packed')
        from .evidence_shards import catalog
        catalog(output,a,b,artifacts)
        results['evidence_storage']={'mode':report.get('evidence_storage','packed'),'catalog':'object-evidence.json.gz','reader':'report_evidence.py'}
    resource_detail = results.pop('_resource_detail',{})
    runtime_rows = results.pop('_runtime_rows',())
    embedded_rows=results.pop('_embedded_runtime_rows',())
    if report['csv'] and embedded_rows:
        from .embedded_runtime import write as write_embedded, FILE as EMBEDDED_FILE
        write_embedded(output,embedded_rows)
        results['embedded_runtime_file']=EMBEDDED_FILE
        if artifacts is not None:artifacts[EMBEDDED_FILE]=record_report_artifact(output/EMBEDDED_FILE)
    observation_rows=results.pop('_observation_rows',())
    pairing=results.pop('_elf_pairing',None)
    if report['csv'] and pairing is not None:
        from .elf_pairing import write as write_pairing, FILE as PAIRING_FILE
        write_pairing(output,a,b,pairing)
        results['elf_pairing_file']=PAIRING_FILE
        if artifacts is not None:artifacts[PAIRING_FILE]=record_report_artifact(output/PAIRING_FILE)
    if report['csv'] and runtime_rows:
        write_runtime_csv(output,runtime_rows)
        results['compiler_runtime_file'] = COMPILER_RUNTIME_FILE
        if artifacts is not None:
            artifacts[COMPILER_RUNTIME_FILE] = record_report_artifact(output/COMPILER_RUNTIME_FILE)
    if report['csv'] and resource_detail:
        results['resource_files'] = write_resource_csvs(output,results['resource'],resource_detail)
        if artifacts is not None:
            for name in results['resource_files']:
                artifacts[name] = record_report_artifact(output/name)
    if report['csv']:
        from .structured_report import write_csvs
        results['structure_files']=write_csvs(output,a,b,artifacts,findings=chain(results['findings'],observation_rows),repository=results.get('repository'),config=config)
        if results.get('verification_plans'):
            from .verification_plan import write_csv
            results['structure_files']['verification-plans.csv.gz']=write_csv(output,results['verification_plans'],artifacts)
    results['manifest_files'] = checkpoint_manifests or save_manifests(output, a, b, report['compress_manifests'], artifacts)
    results['symbol_differences_mode'] = report.get('symbol_differences', 'changes')
    from .review_priority import prioritize
    priority = prioritize(results['findings'],a,b,results.get('repository',{}).get('elf_pairs',[]),tools,output)
    results.setdefault('review',{}).update(priority)
    if 'provenance' in results:
        results['provenance']['demangler'] = priority['demangler']
    review_groups = weak_review.export(output, results['findings'], tools, write_csv=report['csv'], predecoded=True)
    from .report_triage import library_rows,triage_markdown,triage_html,TRIAGE_COLUMNS
    triage_rows=library_rows(results['findings'],a,b,results.get('package_results',[]))
    results['triage']={'file':'triage.csv','libraries':len(triage_rows),'top':triage_rows[:20]}
    if report['csv']:
        csv_rows(output/'triage.csv',TRIAGE_COLUMNS,triage_rows)
        if artifacts is not None:artifacts['triage.csv']=record_report_artifact(output/'triage.csv')
    review_classes = Counter(row['cxx_class'] for rows in review_groups.values() for row in rows)
    review_libraries = sorted(review_groups, key=lambda key: (review_groups[key][0].get('priority_tier',3),-len(review_groups[key]),key))
    if report['csv'] and results.get('functions',{}).get('function_observations'):
        csv_rows(output/'function-risk-observations.csv',('component','function','feature','instructions','reason_code','status','severity','limitation'),results['functions']['function_observations']['risk_candidates'])
    from . import waivers
    waivers.apply(results,config['waivers']['entries'])
    # The first-screen examples and confirmed-risk CSV share the existing
    # symbol/importer projection; no provider or compatibility check is added.
    from .report_triage import confirmed_rows,confirmed_symbol_groups
    confirmed_risks=list(confirmed_rows(results['findings'],a,b))
    results['triage']['confirmed_examples']=[{k:row[k] for k in
        ('finding_id','reason_code','library','symbol','baseline_importer_count')}
        for row in sorted(confirmed_risks,key=lambda row:(-row['baseline_importer_count'],row['library'],row['symbol'],row['finding_id']))[:5]]
    results['triage']['confirmed_symbol_groups']=confirmed_symbol_groups(results['findings'],a,b)
    if report['csv']:
        csv_rows(output/'sanitizer-symbols.csv',('side','component','direction','kind','symbol'),sanitizer_report.rows((a,b)))
        csv_rows(output/'dt-needed-changes.csv',('id','component','status','reason_code','needed_added','needed_removed'),
                 (f for f in results['findings'] if f.get('interface')=='DT_NEEDED'))
        csv_rows(output/'confirmed-risk.csv',('finding_id','reason_code','symbol','library','baseline_importer_count','example_importers'),confirmed_risks)
        waivers.write(output,results)
    from . import package_attribution
    package_attribution.enrich(results,a,b)
    if report['csv']:
        package_attribution.write(output,results)
    from . import root_cause
    results['root_cause_groups'] = root_cause.group(results['findings'],a,b)
    if report['csv']:
        root_cause.write(output,results['root_cause_groups'])
    compact = report['json'] and not report['inline_finding_text']
    serialized = compact_findings(a, b, results) if report['json'] else []
    tables = report_compact.ReportTables()
    if compact:
        serialized = [tables.encode(item) for item in serialized]
    scope_objects = results.get('test_scope_objects',[])
    scope_counts = results.get('test_scope',{})
    if report['csv']:
        if scope_objects and results.get('test_binaries')!='exclude':
            csv_rows(output/'test-scope-objects.csv',('component','path','findings','by_original_reason'),scope_objects)
        from contextlib import ExitStack
        with ExitStack() as streams:
            columns = FINDING_DETAIL_COLUMNS + (('text_ref',) if compact else ())
            if any(f.get('scope')=='TEST' for f in results['findings']):
                columns += FINDING_SCOPE_COLUMNS
            writers={}
            for key,name in (('all','findings.csv'),('INCOMPATIBLE','findings-incompatible.csv'),('UNKNOWN','findings-unknown.csv')):
                stream=streams.enter_context((output/name).open('w',newline=''))
                writers[key]=csv.DictWriter(stream,fieldnames=columns);writers[key].writeheader()
            for index, item in enumerate(results['findings']):
                cells=report_compact.compact_csv_cells(item,serialized[index],columns) if compact else finding_cells(item,columns)
                writers['all'].writerow(cells)
                if item['status'] in writers:writers[item['status']].writerow(cells)
        test_columns = ('id', 'logical_id', 'name', 'compiler', 'image', 'kind', 'status', 'compile_status',
                        'link_status', 'deployment_status', 'execution_status', 'behavior_status', 'reference_image',
                        'returncode', 'runtime_reason', 'evidence')
        with (output / 'test-results.csv').open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(test_columns)
            for test in results['tests']:
                values = [test.get(key, '') for key in test_columns]
                writer.writerow(["'" + v if isinstance(v, str) and v.startswith(('=', '+', '-', '@', '\t', '\r'))
                                 else canonical(v) if isinstance(v, (dict, list)) else v for v in values])
        package_columns = ['id', 'name', 'scope', 'arch', 'baseline_version', 'candidate_version', 'abi', 'api', 'linking', 'overall', 'verification', 'coverage_percent', 'finding_ids', 'limitations', 'baseline_sourcerpm', 'candidate_sourcerpm']
        with (output / 'packages.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=package_columns); writer.writeheader()
            for package in results['package_results']:
                row = {k: package.get(k) for k in package_columns}
                for k in ('abi', 'api', 'linking'): row[k] = package[k]['status']
                row['coverage_percent'] = package['coverage']['coverage_percent']
                writer.writerow({k: csv_cell(canonical(v) if isinstance(v, (list, dict)) else 'None' if v is None else v)
                                 for k, v in row.items()})
        if results.get('repository'):
            from .repository import export_repository
            export_repository(output, a, b, results)
        elif objective == 'EXPORT_SYMBOLS':
            from .rootfs_symbols import export_rootfs_symbols
            export_rootfs_symbols(output, a, b, results, config)
    elif results.get('repository'):
        from .repository import count_symbol_differences
        count_symbol_differences(a, b, results)
    coverage_view = results['coverage']
    if compact and results.get('repository'):
        coverage_view = report_compact.save_coverage(output, coverage_view, artifacts)
        results['coverage_details_file'] = report_compact.COVERAGE_FILE
    if 'provenance' in results:
        from .core import hash_file
        from .provenance import now
        for side,identity in results['provenance']['inputs'].items():
            if identity['kind']=='collection_manifest':
                identity['sha256'] = hash_file(output/results['manifest_files'][side])
        results['provenance']['ended_at'] = now()
    from . import observation_reports
    results['observation_reports']=observation_reports.write(output,a,b,results,config,artifacts)
    if results.get('scope'):
        from .run_summary import make_summary
        results['run_summary'] = make_summary(a, b, results, config, objective, reused)
    if report['json']:
        source = ({'texts': tables.texts,'report_values': tables.report_values} | results
                  if compact else results)
        write_json(output / 'results.json', source | {'findings':serialized,'coverage':coverage_view},
                   compact=True, sort_keys=not compact)
    def table(rows: list[list[Any]], headers: list[str]) -> str:
        from .report_front import table_visible
        if not table_visible(rows):return ''
        return '<table><thead><tr>' + ''.join('<th>' + html_text(x) + '</th>' for x in headers) + '</tr></thead><tbody>' + ''.join(
            '<tr>' + ''.join('<td><pre>' + html_text(x) + '</pre></td>' for x in row) + '</tr>' for row in rows) + '</tbody></table>'
    summary = results['summary']
    review_notice = weak_review.pending_headline(results.get('review', {}))
    from .run_summary import verdict_rows
    handoff = results.get('run_summary', {})
    answers = verdict_rows(handoff.get('verdicts', {}))
    from .run_summary import gap_rows
    gaps=gap_rows(handoff)
    from .plan_selection import population_text
    population_note=population_text(handoff['unknown_requirement_population']) if 'unknown_requirement_population' in handoff else ''
    b3_note='B3 cancelled for this release; image-default context refinement was not executed.' if handoff else ''
    removed=handoff.get('removed_exports',{})
    importer_note=(f"Importer populations: all removal observations excluding default lookup "
                   f"{removed.get('exports_with_observed_importers',{}).get('baseline',0):,}; "
                   f"confirmed non-test prebuilt export risks {removed.get('confirmed_non_test_prebuilt_with_importers',0):,}."
                   if removed else '')
    banner = ''
    if results.get('comparison_validity') == 'CONFOUNDED':
        shares = ', '.join(f"{c['kind']} (baseline {c['baseline_share']:.1%}, candidate {c['candidate_share']:.1%})"
                           for c in results['confounders'])
        banner = f'Comparison confounded by instrumentation difference: {shares}.'
    headline = [('Input scope','scope'), ('Requested objective','requested_objective'),
                ('Objective completion','objective_completion'), ('Execution status','execution_status'),
                ('Compatibility status','compatibility_status'), ('Overall analysis coverage','coverage_status')]
    resource_tables = []
    package_note = results['package_field_changes']['coverage_note'] if 'package_field_changes' in results else None
    runtime = results.get('compiler_runtime_summary',{})
    runtime_notes = runtime_observations(runtime) if runtime else []
    runtime_columns = ['Family','Baseline objects','Candidate objects','Baseline packages','Candidate packages','Gained','Dropped']
    runtime_table = [[key,*values.values()] for key,values in runtime.get('families',{}).items()]
    if resource_detail:
        totals = results['resource']['totals'] | {'package inventory':results['resource']['package_totals']}
        resource_tables.append(('Totals',
            ('Scope','Metric','Baseline bytes','Candidate bytes','Paired delta bytes','Added bytes','Removed bytes',
             'Baseline measured','Baseline unmeasured','Candidate measured','Candidate unmeasured'),
            [(scope,measure,*(values[key] if values[key] is not None else 'not recorded'
                              for key in ('baseline','candidate','delta','added_bytes','removed_bytes')),
              *(values[count][side] for side in ('baseline','candidate')
                for count in ('measured_objects','unmeasured_objects')))
             for scope,metrics in totals.items() for measure,values in metrics.items()]))
        for group,rankings in resource_detail['top_growth'].items():
            for metric,rows in rankings.items():
                resource_tables.append((f'Top {group} growth {metric.replace("_"," ")}',
                    ('Component','Delta bytes','Growth percent'),
                    [(row['name'],row['delta_bytes'],round(row['growth_percent'],2)
                      if row['growth_percent'] is not None else 'not recorded') for row in rows]))
    if report['markdown']:
        lines = ['# '+markdown_text(display_title), '', f"**Result: {results['status']}** — baseline consumers on candidate.", '',
            f"Baseline: {markdown_text(a['image']['name'])}; candidate: {markdown_text(b['image']['name'])}.", '',
            f"Build/test records: {summary['total_tests']}; records passed: {summary['passed_tests']}; failed: {summary['failed_tests']}; unknown: {summary['unknown_tests']}.",
            f"Findings: {summary['findings']}; incompatible: {summary['by_status']['INCOMPATIBLE']}; unknown: {summary['by_status']['UNKNOWN']}.", '',
            'Static findings are not executable test counts. No runtime execution means no runtime pass.', '']
        from .agent_view import NOTICE
        lines += [NOTICE,'']
        for note in (importer_note,population_note,b3_note):
            if note:lines += [note,'']
        if review_notice:
            lines[4:4] = ['**'+review_notice+'**', '']
        if banner:
            lines[:0] = [banner, '']
        if handoff and handoff.get('transport_notices'):
            lines[:0]=['**HTTP_UNVERIFIED: repository transport is unencrypted; checksums do not authenticate the source.**','']
        if handoff:
            lines[2:2] = [line for label, answer in answers for line in (f"**{label}:** {answer}", '')]
            lines += [f'- **{label}** {markdown_text(handoff[key])}' for label, key in headline] + ['']
            lines += ['See `run-summary.json` for the compact machine-readable handoff.', '']
        lines += observation_reports.markdown(results['observation_reports'])
        lines += root_cause.markdown(results['root_cause_groups'])
        lines += [waivers.note(results['waivers']),'']
        linking = results.get('linking_summary', {})
        if package_note:
            lines += [package_note,'']
        if runtime:
            lines += ['## Compiler runtime dependencies','','| '+' | '.join(runtime_columns)+' |',
                      '| '+' | '.join('---' for _ in runtime_columns)+' |']
            lines += ['| '+' | '.join(markdown_text(v) for v in row)+' |' for row in runtime_table]+['']
            lines += [f'- {label}: {markdown_text(observation)}' for label, observation in runtime_notes]+['']
        if resource_tables:
            lines += ['## Size and resources','',f"Resource gate: {results['resource']['gate']}.", '']
            for heading,columns,rows in resource_tables:
                lines += ['### '+heading,'','| '+' | '.join(columns)+' |','| '+' | '.join('---' for _ in columns)+' |']
                lines += ['| '+' | '.join(markdown_text(value).replace('|','&#124;').replace('\n',' ') for value in row)+' |'
                          for row in rows]+['']
        if build_rows:
            lines += ['## Build evidence and comparability','',*('- '+label+': '+markdown_text(value) for label,value in build_rows),'']
        if image_rows:
            lines += ['## Image byte inventory and loader facts','',*('- '+label+': '+markdown_text(value) for label,value in image_rows),'']
        if results.get('structure_files'):
            lines += ['## Structured ELF detail','',*('- ['+name+']('+name+') — '+str(count)+' records'
                for name,count in sorted(results['structure_files'].items())),'']
        if linking:
            lines += ['## Linking UNKNOWN by reason', '',
                      '| Reason | Findings | Next action |', '| --- | ---: | --- |']
            lines += [f"| {markdown_text(code)} | {entry['count']} | {markdown_text(entry['next_action'])} |"
                      for code, entry in sorted(linking.items())] + ['']
        lines += ['## Collector execution', '', '**' + results['execution']['status'] + '**', '']
        for side, collectors in results['execution']['collectors'].items():
            for tool, entry in collectors.items():
                reasons = [e.get('path',e.get('archive','*')) + ' (' + e['reason'] + ')' for e in entry.get('errors', [])]
                lines.append('- ' + markdown_text(side + ' ' + tool + ' ' + entry['status'] + ' ' +
                                        (entry.get('reason') or ', '.join(reasons[:10]))))
        lines += ['', '## Analysis coverage by dimension', '', '| Dimension | Applicable | Complete | Partial | Unexecuted | Compatible | Incompatible | Unknown | Complete coverage % | Compatible / applicable % |', '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for dim, cov in results['coverage'].items():
            lines.append('| ' + ' | '.join(str(x) for x in [dim, *[cov[k] for k in ('applicable', 'verified', 'partially_verified', 'unexecuted', 'compatible', 'incompatible', 'unknown', 'coverage_percent', 'compatibility_percent')]]) + ' |')
        lines += ['', 'Quality gate: ' + results['quality_gate']['status'] + '; compatibility=' + results['quality_gate']['compatibility_status'] + '; coverage=' + results['quality_gate']['coverage_status'] + '; strict=' + results['quality_gate']['strict_status'] + '; execution=' + results['quality_gate']['execution_status'], '', '## Incompatible interfaces (first 200; full list in JSON/CSV)', '']
        for item in [f for f in results['findings'] if f['status'] == 'INCOMPATIBLE'][:200]:
            if item['status'] == 'INCOMPATIBLE':
                lines.append(f"- {item['severity']} `{markdown_text(item['component'])}` / `{markdown_text(item['interface'])}`: {markdown_text(item['potential_impact'])} ({item['id']})")
        lines += ['', '## Package compatibility', '', 'Installed package counts: baseline=' + str(results['package_inventory']['baseline_package_count']) + '; candidate=' + str(results['package_inventory']['candidate_package_count']) + '. An unrecorded count is UNKNOWN, not zero.', '',
                  '| Package | '+markdown_text(display['baseline']).replace('|','&#124;')+' baseline version | '+markdown_text(display['candidate']).replace('|','&#124;')+' candidate version | ABI | API | Linking | Complete coverage % | Overall |', '|---|---|---|---|---|---|---:|---|']
        for package in results['package_results'][:200]:
            lines.append('| ' + ' | '.join(markdown_text(v) for v in [package['scope'] + ':' + package['name'], package['baseline_version'], package['candidate_version'], package['abi']['status'], package['api']['status'], package['linking']['status'], package['coverage']['coverage_percent'], package['overall']]) + ' |')
        lines += ['', 'First 200 packages shown; full records, ownership, findings and gaps are in results.json and packages.csv.']
        if repo := results.get('repository'):
            lines += ['', '## '+repo['scope'], '',
                      'Available RPMs and their payloads are separate from installed product inventories.',
                      'Baseline: '+markdown_text(repo['baseline']), 'Candidate: '+markdown_text(repo['candidate']),
                      'Package changes: '+markdown_text(repo['inventory_states']),
                      'See packages.csv, package-symbol-summary.csv, elf-symbol-summary.csv, symbol-differences.csv and extraction-errors.csv.']
            if repo.get('requirements'):
                lines += ['Available-set requirements: '+markdown_text(repo['requirements']),
                          'See requirement-findings.csv for published detail rows when CSV is enabled. Set report.requirement_rows to all to include pre-existing baseline failures.']
        if scope_counts.get('objects'):
            lines += ['', '## Test binaries (not gating)', '', f"Objects: {scope_counts['objects']}; findings: {scope_counts['findings']}.",
                      markdown_text(scope_counts['by_original_reason'])]
            if results.get('test_binaries')!='exclude':
                lines += [''] + [f"- `{markdown_text(row['path'])}` · {row['findings']}" for row in scope_objects]
        if results.get('review', {}).get('priority_note'):
            lines += ['', 'Review priority: '+markdown_text(results['review']['priority_note']), '']
        if results.get('review', {}).get('pending'):
            lines += ['', '## '+weak_review.TITLE, '', *weak_review.RATIONALES, '',
                      'Counts by C++ class', '', '| C++ class | Count |', '| --- | ---: |',
                      *(f'| {markdown_text(name)} | {count} |' for name, count in sorted(review_classes.items())), '',
                      ('Top 20 libraries by pending count. See weak-export-review.csv for library decisions and weak-export-review-details.csv for individual decisions.'
                       if report['csv'] else 'Top 20 libraries by pending count. CSV output is disabled.')]
            lines += ['- '+markdown_text((pkg+' ' if pkg else '')+lib.replace('\n',' '))+' — '+str(len(review_groups[pkg,lib]))
                      for pkg,lib in review_libraries[:20]]
        lines += ['', '## Cross-compatibility matrix', '', '| Compiler | Image | Compile | Link | Deploy | Execute | Behavior | Overall |', '|---|---|---|---|---|---|---|---|']
        for cell in results['matrix']:
            lines.append('| ' + ' | '.join(markdown_text(cell.get(k, 'UNKNOWN')) for k in ('compiler', 'image', 'compile_status', 'link_status',
                         'deployment_status', 'execution_status', 'behavior_status', 'status')) + ' |')
        lines += ['', '## Limitations', '']
        for reason in sorted({x['reason'] for x in results['limitations']}):
            lines.append('- ' + markdown_text(reason))
        lines += ['', 'Excluded dimensions: ' + ', '.join(results['excluded_dimensions']), '', 'See index.html, results.json and evidence/ for details.']
        if handoff:
            from .run_summary import completion_text
            lines[:0] = [completion_text(handoff),'']
        if handoff.get('checks'):
            lines += ['', '## Requested work']
            lines += ['- '+name.replace('_',' ')+': '+row['status']+' — '+row['reason']
                      for name,row in handoff['checks'].items()]
        if handoff.get('filesystem_exclusions'):
            lines += ['', 'Virtual filesystem exclusions: '+', '.join(
                side+' '+str(row.get('count',0))+' (VIRTUAL_FILESYSTEM_EXCLUDED)'
                for side,row in handoff['filesystem_exclusions'].items())]
        if gaps:
            lines += ['', '## Incomplete evidence reasons', '']
            lines += ['- '+kind+' / '+check+': '+code+' = '+str(count) for kind,check,code,count in gaps]
        lines += ['Package inventory '+side+': '+markdown_text(hint) for side,hint in handoff.get('package_inventory_hints',{}).items()]
        from .report_triage import confirmed
        lines[:0]=['**Confirmed risks with observed baseline importers: '+str(sum(1 for _ in confirmed(results['findings'])))+'** — see confirmed-risk.csv. Observed imports do not prove runtime binding.','']
        if sanitizer_banner:lines[2:2]=['**'+sanitizer_banner+'**','']
        if results.get('evidence_storage'):lines[:0]=['Object evidence: `python report_evidence.py --report REPORT --list-objects`; then `--object-id ID --kind structure` (or `--ref` from a CSV). Legacy storage: `report.evidence_storage: files`. Logical CSV references are unchanged.','']
        if results.get('replacement_checks'):
            from .replacement_checks import markdown as replacement_markdown
            lines+=replacement_markdown(results['replacement_checks'])
        from .replacement_focus import markdown as focus_markdown
        lines[:0]=focus_markdown(results.get('replacement_checks',{}))
        from .report_front import markdown as front_markdown,clean_markdown
        (output / 'summary.md').write_text(clean_markdown(front_markdown(results,output)+lines))
    if report['html'] and paged:
        report_paging.index(output,results,report_paging.write(output,results))
    if report['html'] and not paged:
        finding_preview = 100 if compact and results.get('repository') else 1000
        exports_for_html = {(scope, obj['path']): obj.get('exports', ())
                            for scope, manifest in (('runtime', a), ('sdk', a.get('sdk_package_manifest', {})))
                            for obj in manifest.get('elf_objects', [])}
        content = ('<p class="status">'+html_text(banner)+'</p>' if banner else '')
        from .report_triage import confirmed
        content += '<h1>Tizen image compatibility</h1><p><strong>Confirmed risks with observed baseline importers: '+str(sum(1 for _ in confirmed(results['findings'])))+'</strong> — <a href="confirmed-risk.csv">CSV</a>; actual runtime binding remains unverified.</p><h2>Executive summary</h2>'
        if sanitizer_banner:content+='<p><strong>'+html_text(sanitizer_banner)+'</strong></p>'
        content += '<p>'+html_text(waivers.note(results['waivers']))+'</p>'
        if build_rows:content+='<h2>Build evidence and comparability</h2>'+table(build_rows,['Observation','Value'])
        if image_rows:content+='<h2>Image byte inventory and loader facts</h2>'+table(image_rows,['Observation','Value'])
        if results.get('structure_files'):
            content+='<h2>Structured ELF detail</h2><ul>'+''.join(
                '<li><a href="'+html_text(name)+'">'+html_text(name)+'</a>: '+str(count)+' records</li>'
                for name,count in sorted(results['structure_files'].items()))+'</ul>'
        for note in (importer_note,population_note,b3_note):
            if note:content += '<p>'+html_text(note)+'</p>'
        content += '<p class="status">' + html_text(results['status']) + '</p>'
        if review_notice:
            content += '<p class="status">'+html_text(review_notice)+'</p>'
        if handoff:
            content += table(answers,['Question','Assessment'])
            content += table([[label,handoff[key]] for label,key in headline], ['Status field','Value'])
            content += '<p><a href="run-summary.json">Download the compact run summary</a></p>'
        for side,hint in handoff.get('package_inventory_hints',{}).items():content += '<p>'+html_text('Package inventory '+side+': '+hint)+'</p>'
        if gaps:content += '<h2>Incomplete evidence reasons</h2>'+table(gaps,['Status','Check','Reason code','Count'])
        if handoff.get('provenance'):
            content += '<h2>Run details</h2>'+table(list(handoff['provenance'].items()),['Field','Value'])
        if results.get('rootfs_symbol_detail'):
            content += '<p>Exact-path ELF detail: <a href="elf-symbol-summary.csv">libraries</a> · <a href="symbol-differences.csv">symbols</a>.</p>'
        if resource_tables:
            content += '<h2>Size and resources</h2><p>Resource gate: '+html_text(results['resource']['gate'])+'</p>'
            for heading,columns,rows in resource_tables:
                content += '<h3>'+html_text(heading)+'</h3>'+table(rows,columns)
        if package_note:
            content += '<p>'+html_text(package_note)+'</p>'
        if runtime:
            content += '<h2>Compiler runtime dependencies</h2>'+table(runtime_table,runtime_columns)
            content += table(runtime_notes,['Measurement','Counts'])
        content += table([[a['image'], b['image'], summary]], ['Baseline image', 'Candidate image', 'Tests and findings'])
        content += '<p>Direction: baseline consumers on candidate. UNKNOWN is not a pass. Static findings and executable tests are counted separately.</p>'
        content += '<h2>Collector execution</h2><p>' + html_text(results['execution']['status']) + '</p>' + table(
            [[side, tool, {**entry, 'errors': entry.get('errors', [])[:10]}]
             for side, collectors in results['execution']['collectors'].items() for tool, entry in collectors.items()],
            ['Image', 'Collector', 'Recorded execution (first 10 errors)'])
        content += '<h2>Analysis coverage and CI gate</h2>' + table([[d, {k: v for k, v in c.items() if k != 'units'}] for d, c in results['coverage'].items()], ['Dimension', 'Coverage'])
        content += '<h3>Quality gate</h3>' + table(results['quality_gate'].items(), ['Field','Result'])
        content += '<h2>Compatibility overview</h2>' + table([[k, v] for k, v in results['dimensions'].items()], ['Dimension', 'Statuses'])
        content += '<h2>Cross-compatibility matrix</h2>' + table([[c.get(k, 'UNKNOWN') for k in ('compiler', 'image', 'header_status', 'compile_status', 'link_status', 'deployment_status', 'execution_status', 'behavior_status', 'status')] for c in results['matrix']],
            ['Compiler', 'Image', 'Headers', 'Compile', 'Link', 'Deploy', 'Execute', 'Behavior', 'Overall'])
        if handoff and handoff.get('transport_notices'):
            content += '<p><strong>HTTP_UNVERIFIED: checksums verify bytes, not source authentication.</strong></p>'
        content += '<h2>Compile and runtime observations</h2><p>First 100 tests. Full results in JSON and test-results.csv.</p>'
        content += table([[t.get(k, '') for k in ('id', 'name', 'compiler', 'image', 'status', 'compile_status', 'link_status', 'deployment_status', 'execution_status', 'behavior_status', 'runtime_reason', 'evidence')]
                          for t in results['tests'][:100]], ['ID', 'Test', 'Compiler', 'Image', 'Overall', 'Compile', 'Link', 'Deploy', 'Execute', 'Behavior', 'Reason', 'Evidence'])
        inventory = results['package_inventory']
        if repo := results.get('repository'):
            content += '<h2>'+html_text(repo['scope'])+'</h2><p>Available RPM packages. Loaded product state and provider selection are unverified.</p>'
            content += table([[side,repo[side]] for side in ('baseline','candidate')],['Image','RPM, ELF, symbol and coverage counts'])
            content += '<h3>Package relationships</h3>'+table(repo['inventory_states'].items(),['State','Packages'])
            if repo.get('requirements'):
                content += '<h3>Available-set requirements</h3>'+table(repo['requirements'].items(),['Measure','Result'])
                if report['csv']:
                    content += '<p><a href="requirement-findings.csv">Available-set requirement detail rows</a></p>'
            content += '<p>Full tables: '+ ' · '.join('<a href="'+name+'">'+name+'</a>' for name in (
                'packages.csv','package-symbol-summary.csv','elf-symbol-summary.csv','symbol-differences.csv','extraction-errors.csv'))+'</p>'
            content += table([[p[k] for k in ('name','arch','inventory_status','baseline_nevra','candidate_nevra','status')]
                               for p in repo['packages'][:200]],['Package','Arch','Inventory','Baseline','Candidate','ABI result'])
            content += '<p>Package rows: '+str(len(repo['packages']))+'; preview: '+str(min(200,len(repo['packages'])))+'.</p>'
        if scope_counts.get('objects'):
            content += '<h2>Test binaries (not gating)</h2>'+table(scope_counts.items(),['Measure','Result'])
            if results.get('test_binaries')!='exclude':
                content += table([[row[k] for k in ('path','findings','by_original_reason')] for row in scope_objects[:200]],
                                 ['Path','Findings','Original reasons'])
                if len(scope_objects)>200:
                    content += '<p>First 200 objects shown. Full records are in the machine-readable report.</p>'
        if results.get('review', {}).get('priority_note'):
            content += '<p>Review priority: '+html_text(results['review']['priority_note'])+'</p>'
        if results.get('review', {}).get('pending'):
            content += '<h2>'+html_text(weak_review.TITLE)+'</h2>'+''.join('<p>'+html_text(text)+'</p>' for text in weak_review.RATIONALES)
            content += '<p>Counts by C++ class</p>' + table(sorted(review_classes.items()), ['C++ class', 'Count'])
            if report['csv']:
                content += '<p><a href="weak-export-review.csv">Library decisions</a> · <a href="weak-export-review-details.csv">Symbol details</a></p>'
            for pkg, lib in review_libraries:
                rows = review_groups[pkg,lib]
                content += '<details><summary>'+html_text(f'{pkg} {lib} ({len(rows)})')+'</summary>'
                content += table([[r[k] for k in ('review_id','symbol','demangled','cxx_class','review_kind')] for r in rows[:5]],
                                 ['Review ID','Symbol','Demangled','C++ class','Review kind'])
                if len(rows) > 5:
                    content += '<p>First 5 shown. Remaining symbols are in the machine-readable report.</p>'
                content += '</details>'
        content += '<h2>Package compatibility</h2><p>Installed package counts: baseline=' + html_text(inventory['baseline_package_count']) + '; candidate=' + html_text(inventory['candidate_package_count']) + '. null means UNKNOWN. First 1000 packages shown; full records in JSON/CSV.</p>'
        content += '<input id="package-filter" aria-label="Filter packages" placeholder="Filter packages…">'
        for package in results['package_results'][:1000]:
            content += '<details class="package" data-package-id="' + html_text(package['id']) + '" data-status="' + html_text(package['overall']) + '" data-verification="' + html_text(package['verification']) + '"><summary>' + html_text(package['scope'] + ':' + package['name'] + ' · ' + package['overall'] + ' · ' + package['verification']) + '</summary>'
            content += table([[package['baseline_version'], package['candidate_version'], package['abi']['status'], package['api']['status'], package['linking']['status'], package['coverage']['coverage_percent'], package['overall']]], [display['baseline']+' baseline version', display['candidate']+' candidate version', 'ABI', 'API', 'Linking', 'Complete coverage %', 'Overall'])
            # Full symbol sets remain in JSON; a bounded per-package preview avoids huge DOMs.
            preview = {k: package[k] for k in ('id', 'match_status', 'replacement_hint', 'finding_ids', 'missing_interfaces', 'limitations', 'evidence')}
            preview['owned ELF'] = [{k: e.get(k) for k in ('path', 'soname', 'type')} for e in package['owned_interfaces']['elf'][:100]]
            preview['headers'] = package['owned_interfaces']['headers'][:100]
            preview['public symbols (first 100)'] = list(islice((
                s['name'] for e in package['owned_interfaces']['elf']
                for s in exports_for_html.get((package['scope'], e['path']), ())), 100))
            preview = {k: v[:100] if isinstance(v, list) else v for k, v in preview.items()}
            content += table([[k, v] for k, v in preview.items()], ['Detail (bounded preview)', 'Value']) + '</details>'
        content += '<h3>Candidate-only inventory (first 1000)</h3>' + table([[p['package']['name'], p['package']['version'], p['reason']] for p in inventory['candidate_additions'][:1000]], ['Package', 'Version', 'Assessment boundary'])
        integrity = results['finding_integrity']
        content += '<p>Finding integrity: ' + html_text({k:v for k,v in integrity.items() if k!='deduplicated'} |
                                                {'deduplicated_ids':len(integrity['deduplicated'])}) + '</p>'
        content += '<h2>Detailed differences</h2><input id="filter" aria-label="Filter findings" placeholder="Filter findings…">'
        content += f'<p>First {finding_preview} findings shown. Complete details are in results.json and findings.csv.</p>'
        for item in results['findings'][:finding_preview]:
            content += '<details class="finding" data-finding-id="' + html_text(item['id']) + '" data-status="' + html_text(item['status']) + '"><summary>' + html_text(f"{item['severity']} · {item['status']} · {item['component']} · {item['interface']}") + '</summary>'
            content += table([[k, v] for k, v in item.items()], ['Field', 'Value'])
            content += '</details>'
        for title, key in [('Missing interfaces', 'missing_interfaces'), ('Normalized differences', 'normalized_differences')]:
            selected = set(results[key])
            preview = list(islice((f for f in results['findings'] if f['id'] in selected), 1000))
            content += '<h2>' + title + '</h2><p>Total: ' + str(len(selected)) + '; shown: ' + str(len(preview)) + '; hidden: ' + str(len(selected) - len(preview)) + '.</p>' + table([[f['id'], f['component'], f['interface'], f['potential_impact']] for f in preview], ['ID', 'Component', 'Interface', 'Reason / impact'])
        content += '<h2>Normalization policy</h2><ul>' + ''.join('<li>' + html_text(v) + '</li>' for v in results['normalization_policy']) + '</ul>'
        content += '<h2>Limitations</h2>' + table([[x['dimension'], x['component'], x['reason']] for x in results['limitations']], ['Dimension', 'Component', 'Reason'])
        content += '<p>Excluded dimensions: ' + html_text(results['excluded_dimensions']) + '</p>'
        if handoff:
            from .run_summary import completion_text
            content = '<p>'+html_text(completion_text(handoff))+'</p>'+content
        template = (Path(__file__).resolve().parents[2] / 'assets' / 'report_template.html').read_text()
        if handoff.get('checks'):
            content += '<h2>Requested work</h2><ul>'+''.join('<li>'+html_text(name.replace('_',' ')+': '+row['status']+' — '+row['reason'])+'</li>'
                for name,row in handoff['checks'].items())+'</ul>'
        if results.get('replacement_checks'):
            from .replacement_checks import html as replacement_html
            content+=replacement_html(results['replacement_checks'])
        if results.get('evidence_storage'):content='<p>Object evidence: <code>python report_evidence.py --report REPORT --list-objects</code>; use <code>--object-id ID --kind structure</code> or a CSV logical <code>--ref</code>. <a href="object-evidence.json.gz">Object ID catalog</a>. Legacy per-file mode: <code>report.evidence_storage: files</code>.</p>'+content
        from .replacement_focus import html as focus_html
        content=focus_html(results.get('replacement_checks',{}))+content
        from .report_front import html_front
        content=html_front(results,output)+content
        page=template.replace('{{CONTENT}}', content).replace('<title>Tizen compatibility report</title>','<title>'+html_text(display_title)+'</title>')
        if len(page.encode())>report_paging.INDEX_LIMIT:
            report_paging.index(output,results,report_paging.write(output,results))
        else:
            (output / 'index.html').write_text(page)
