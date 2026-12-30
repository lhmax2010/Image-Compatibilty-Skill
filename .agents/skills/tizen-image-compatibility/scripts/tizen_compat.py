#!/usr/bin/env python3
"""Offline-first Tizen image compatibility CLI. See --help and SKILL.md."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import shutil
import sys
import tarfile
import tempfile

from compat.artifacts import ArtifactIntegrityError, reuse_integrity
from compat.collect import collect
from compat.compare import advanced_abi, compare_static, finalize
from compat.core import (DIMENSIONS, SEVERITIES, InfrastructureError, InputError, Tools,
                         finding, load_config, read_manifest)
from compat.images import Image
from compat.flash import PreparationError
from compat.preparation import identity, prepared_input
from compat.report_io import open_payload
from compat.report import build_results, generate, save_manifests
from compat.run_summary import OBJECTIVES, blocked_summary, save
from compat.weak_review import Review, pending_headline
from compat.testing import run_matrix
from compat.test_scope import TestScope
from compat.matrix_manifest import reconcile


def erofs_preparation_failed(error, output):
    if error.code.startswith('EROFS_'):
        return True
    if error.code in ('ROOTFS_INCOMPLETE', 'TOOL_TIMEOUT'):
        for side in ('baseline','candidate'):
            marker = output/(side+'-extraction-manifest.json')
            if marker.is_file():
                record = json.loads(marker.read_text())
                if (record.get('failure', {}).get('code') == error.code
                        and any(layer['format']=='erofs' for layer in record['layers'])):
                    return True
    return False


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline', type=Path, help='Baseline rootfs, supported image, prepared bundle or RPM collection')
    p.add_argument('--candidate', type=Path, help='Candidate rootfs, supported image, prepared bundle or RPM collection')
    p.add_argument('--baseline-manifest', type=Path, help='Reuse collected baseline JSON')
    p.add_argument('--candidate-manifest', type=Path, help='Reuse collected candidate JSON')
    p.add_argument('--reuse', type=Path, help='Reuse both manifests from a previous report directory')
    p.add_argument('--mode', choices=('quick', 'static', 'runtime', 'full'), default='static')
    p.add_argument('--rpm-mode', choices=('payload','metadata'), help='RPM payload analysis (default) or archive metadata only')
    p.add_argument('--objective', choices=OBJECTIVES, help='Objective to track in the compact run summary')
    p.add_argument('--baseline-rpm-fallback', type=Path, help='Baseline RPM input if EROFS preparation fails')
    p.add_argument('--candidate-rpm-fallback', type=Path, help='Candidate RPM input if EROFS preparation fails')
    p.add_argument('--output', type=Path, default=Path('compat-report'))
    p.add_argument('--changes',default=None,help='Comma-separated replacement categories')
    p.add_argument('--workflow-id',help=argparse.SUPPRESS)
    p.add_argument('--config', type=Path)
    p.add_argument('--review-decisions', type=Path, action='append', help='Apply owner decisions to matched weak export review IDs')
    p.add_argument('--cache', type=Path, help='Optional incremental ELF cache outside source images')
    p.add_argument('--strict', action='store_true', help='Also fail on UNKNOWN checks, irrespective of severity')
    p.add_argument('--fail-on', choices=SEVERITIES)
    p.add_argument('--exclude', default='', help='Comma-separated dimensions')
    p.add_argument('--baseline-sysroot', type=Path)
    p.add_argument('--candidate-sysroot', type=Path)
    p.add_argument('--gcc', type=Path, help='Explicit GCC C compiler')
    p.add_argument('--gxx', type=Path, help='Explicit GCC C++ compiler')
    p.add_argument('--clang', type=Path, help='Explicit Clang C compiler')
    p.add_argument('--clangxx', type=Path, help='Explicit Clang C++ compiler')
    p.add_argument('--list-tools', action='store_true', help='Discover tools without requiring images')
    return p


def main(argv: list[str] | None = None) -> int:
    from compat.provenance import now, provenance
    from compat.core import hash_file
    started = now()
    args = parser().parse_args(argv)
    tools = None
    claimed = False
    finalized = False
    failure = None
    stage = 'input_validation'
    checkpoint_manifests = None
    try:
        if args.reuse:
            if any((args.baseline, args.candidate, args.baseline_manifest, args.candidate_manifest)):
                raise InputError('Choose --reuse or an explicit input pair')
            args.baseline_manifest = args.reuse / 'baseline-manifest.json'
            args.candidate_manifest = args.reuse / 'candidate-manifest.json'
        config = load_config(args.config)
        if args.changes is not None:
            from compat.replacement_focus import CHANGES
            values=args.changes.split(',') if args.changes else []
            if any(value not in CHANGES for value in values) or len(set(values))!=len(values):raise InputError('Invalid replacement categories')
            config['comparison']['changes']=values
        review = Review(args.review_decisions)
        if args.rpm_mode:
            config['rpm_payload']['mode'] = args.rpm_mode
        excluded = {x.strip() for x in args.exclude.split(',') if x.strip()}
        if excluded - set(DIMENSIONS):
            raise InputError('Unknown excluded dimensions: ' + ','.join(sorted(excluded - set(DIMENSIONS))))
        config['analysis']['modes'] = [x for x in config['analysis']['modes'] if x not in excluded]
        config['ci']['strict'] |= args.strict
        if args.fail_on:
            config['ci']['fail_on'] = args.fail_on
        for label in ('baseline', 'candidate'):
            root = getattr(args, label + '_sysroot')
            if root:
                config['cross_compilation']['sysroots'][label] = str(root.resolve())
        for flag, family, language in (('gcc', 'gcc', 'c'), ('gxx', 'gcc', 'cpp'), ('clang', 'clang', 'c'), ('clangxx', 'clang', 'cpp')):
            path = getattr(args, flag)
            if path:
                config['cross_compilation']['compilers'].setdefault(family, {})[language] = str(path.resolve())
        fallback = (args.baseline_rpm_fallback,args.candidate_rpm_fallback)
        if any(fallback) and (not all(fallback) or not args.baseline or not args.candidate):
            raise InputError('EROFS fallback requires both RPM inputs and both original images')
        paths = [p.resolve() for p in (args.baseline, args.candidate, args.baseline_sysroot, args.candidate_sysroot,
                                      *fallback) if p]
        paths += [Path(p).resolve() for p in config['cross_compilation']['sysroots'].values()]
        paths += [Path(p).resolve() for roots in config['debuginfo']['roots'].values() for p in roots]
        if args.output.is_symlink():
            raise InputError('Output directory must not be a symbolic link')
        output = args.output.resolve()
        if config['preparation']['trusted_extractor']['enabled']:
            bootstrap=Path(config['preparation']['trusted_extractor']['root']).resolve()
            if any(p.is_relative_to(bootstrap) or bootstrap.is_relative_to(p) for p in
                   [output]+([args.cache.resolve()] if args.cache else [])):
                raise InputError('Output/cache must be independent of the trusted bootstrap')
        for writable in [output] + ([args.cache.resolve()] if args.cache else []):
            for source in paths:
                if writable == source or (source.is_dir() and writable.is_relative_to(source)):
                    raise InputError('Output/cache must be outside all source images and SDK sysroots')
        # Report overwrites must not destroy a reused manifest or its evidence directory.
        for manifest in (args.baseline_manifest, args.candidate_manifest):
            if manifest and output == manifest.resolve().parent:
                raise InputError('Write reused comparisons to a new output directory')
        if not args.list_tools and not ((args.baseline and args.candidate) or (args.baseline_manifest and args.candidate_manifest)):
            raise InputError('Supply both --baseline/--candidate, or both --baseline-manifest/--candidate-manifest')
        if (args.baseline or args.candidate) and (args.baseline_manifest or args.candidate_manifest):
            raise InputError('Choose image inputs or manifest inputs, not both')
        if output.exists() and any(output.iterdir()):
            allowed=False
            if args.workflow_id:
                from compat.workflow_receipts import read
                import re
                allowed=bool(re.fullmatch('[a-f0-9]{32}',args.workflow_id))
                allowed &= read(output/'run-receipt.json').get('attempt_id')==args.workflow_id
                allowed &= all(p.name in ('run.log','.workflow-lock','run-summary.json','run-receipt.json','run-progress.json')
                               and p.is_file() and not p.is_symlink() and p.stat().st_uid==os.getuid()
                               and p.stat().st_nlink==1 for p in output.iterdir())
            if not allowed:raise InputError('Output directory must be empty; use a new report directory (cache can be reused).')
        output.mkdir(parents=True, exist_ok=True)
        try:
            with (output/'.compat-run').open('x', encoding='utf-8') as stream:
                import uuid
                json.dump({'schema':'tizen-report-reservation/1','attempt_id':args.workflow_id or uuid.uuid4().hex,
                           'purpose':'Output ownership reservation; completion is recorded separately.'},stream)
                stream.write('\n')
        except FileExistsError as exc:
            raise InputError('Output directory was claimed by another run; choose a new directory') from exc
        claimed = True
        stage = 'collection'
        save(output, blocked_summary(args.objective, 'RUNNING', 'Analysis is in progress; no completion receipt yet.'))
        tools = Tools(output, config, compress_evidence=True, batch_evidence=True)
        from compat.progress import Progress
        tools.progress=Progress(output,args.workflow_id)
        tools.progress.stage('TOOL_DISCOVERY',budget=config['analysis']['timeout_seconds'])
        tools.discover()
        tools.progress.stage('INPUT_PREPARATION',budget=config['analysis']['extract_timeout_seconds'])
        if args.list_tools:
            print(json.dumps(tools.versions, indent=2))
            receipt = blocked_summary(None, 'NOT_EXECUTED', 'Tool discovery only.')
            receipt['artifact_integrity'] = tools.artifact_integrity
            save(output, receipt)
            finalized = True
            return 0
        sdk_sources = {}
        for side, path in config['cross_compilation']['sysroots'].items():
            sdk = prepared_input(Path(path).resolve(), config, sdk=True)
            if sdk:
                config['cross_compilation']['sysroots'][side] = str(sdk[0])
                sdk_sources[side] = json.loads(sdk[3].read_text())['source']['sha256']
        with tempfile.TemporaryDirectory(prefix='tizen-compat-', dir=output) as temporary, ExitStack() as resources:
            workspace = Path(temporary)
            tools.aliases[str(workspace)] = '<workspace>'
            roots = None
            if args.baseline_manifest:
                stage = 'reuse_integrity'
                tools.progress.stage('REUSE_INTEGRITY')
                reuse_integrity((args.baseline_manifest, args.candidate_manifest))
                a, b = read_manifest(args.baseline_manifest), read_manifest(args.candidate_manifest)
                for label, manifest_path, manifest in zip(('baseline', 'candidate'),
                                                           (args.baseline_manifest, args.candidate_manifest), (a, b)):
                    from compat.elf import static_exports_from_evidence
                    static_exports_from_evidence(manifest, manifest_path.parent)
                    from compat.analysis_detail import restore_details
                    restore_details(manifest,manifest_path.parent,tools)
                    original = manifest_path.parent / 'evidence'
                    if original.is_dir() and not original.is_symlink():
                        from compat.evidence_shards import evidence_files,stored
                        for item in evidence_files(manifest_path.parent):
                            name = item.name.removesuffix('.gz')
                            if (len(name) == 68 and name.endswith('.txt')
                                    and all(c in '0123456789abcdef' for c in name[:-4])
                                    and (item.is_file() or stored(manifest_path.parent,'evidence/'+item.name)) and not item.is_symlink()):
                                with open_payload(item) as stream:
                                    tools.store_evidence(stream, name[:-4])
                    receipt = manifest['image'].get('extraction_manifest')
                    if receipt in ('baseline-extraction-manifest.json', 'candidate-extraction-manifest.json'):
                        original_receipt = manifest_path.parent / receipt
                        if original_receipt.is_file() and not original_receipt.is_symlink():
                            name = label + '-extraction-manifest.json'
                            shutil.copyfile(original_receipt, output / name)
                            manifest['image']['extraction_manifest'] = name
            else:
                fallback_reason = None
                try:
                    roots = (Image(args.baseline, workspace, tools, 'baseline'), Image(args.candidate, workspace, tools, 'candidate'))
                except PreparationError as error:
                    if not all(fallback) or not erofs_preparation_failed(error,output):
                        raise
                    fallback_reason = str(error)
                    roots = tuple(Image(path,workspace,tools,label+'-rpm-fallback') for path,label in
                                  zip(fallback,('baseline','candidate')))
                    if any(image.format!='rpm-collection' for image in roots):
                        raise InputError('EROFS fallback inputs must both be RPM collections or archives')
                for image, label in zip(roots, ('baseline', 'candidate')):
                    if image.extraction_manifest and image.extraction_manifest.parent != output:
                        shutil.copyfile(image.extraction_manifest, output / (label + '-extraction-manifest.json'))
                    if label in sdk_sources and args.mode in ('full', 'runtime'):
                        if image.extraction_manifest:
                            runtime_source = json.loads(image.extraction_manifest.read_text())['source']['sha256']
                        else:
                            runtime_source = identity(image.source, config)['sha256']
                        if runtime_source != sdk_sources[label]:
                            raise InputError(f'ROOTSTRAP_SOURCE_MISMATCH: {label} Rootstrap belongs to a different source image')
                from compat.analysis_budget import phase
                tools.defer_codegen=True
                with phase(tools,'PHASE1_CHEAP'):
                    from compat.analysis_pipeline import precollect_structural_pair
                    precollect_structural_pair(roots,tools,args.mode)
                    a, b = (collect(image, config['comparison'][label + '_name'], label, args.mode, tools, workspace, args.cache)
                            for image, label in zip(roots, ('baseline', 'candidate')))
                if hasattr(tools,'structural_precollection'):del tools.structural_precollection
                tools.defer_codegen=False
                if fallback_reason:
                    for manifest in (a,b):
                        manifest['image']['fallback_reason'] = fallback_reason
            repo = linking_details = pairing = None
            repo_inputs = [manifest.get('repository') for manifest in (a,b)]
            if any(manifest['image'].get('format') == 'rpm-collection' and not manifest.get('repository') for manifest in (a,b)):
                raise InputError('Legacy RPM manifests lack repository scope; compare the original archives again')
            if any(repo_inputs) and not all(repo_inputs):
                raise InputError('Compare two RPM repositories or two runtime Rootfs inputs; their scopes differ')
            stage = 'manifest_checkpoint'
            tools.progress.stage('MANIFEST_CHECKPOINT')
            if all(repo_inputs):
                a['cross_matrix'] = b['cross_matrix'] = []
            checkpoint_manifests = save_manifests(output, a, b, artifacts=tools.artifact_integrity)
            stage = 'comparison'
            tools.progress.stage('COMPARISON')
            test_scope = TestScope(config)
            image_reqs = None
            if all(repo_inputs):
                from compat.repository import compare_repository
                repo,findings = compare_repository(a,b,config,output,review=review,test_scope=test_scope)
            else:
                from compat.elf_pairing import image_pairs
                pairing=image_pairs(a,b)
                if 'linking' in config['analysis']['modes']:
                    from compat.linking_details import LinkingDetails
                    linking_details = resources.enter_context(LinkingDetails(workspace / 'linking-details.sqlite'))
                findings = compare_static(a, b, config, linking_details=linking_details, review=review, test_scope=test_scope, pairing=pairing)
                from compat.requirements import image_requirements
                image_reqs, examples = image_requirements(a,b,config,output,test_scope)
                findings.extend(examples)
                if linking_details is not None:
                    csv_path = output / 'linking-details.csv' if config['report']['csv'] else None
                    findings.extend(linking_details.finish(csv_path))
            if repo is None and roots and args.mode != 'quick' and 'abi' in config['analysis']['modes']:
                findings += advanced_abi(a, b, roots, tools)
            if repo is not None:
                tests,matrix = [],[]
            elif not roots:
                # Preserve earlier executable results; do not claim to rerun target tests.
                tests = a['test_results'] + b['test_results']
                matrix = a.get('cross_matrix') or [{'compiler': compiler, 'image': image, 'header_status': 'UNKNOWN', 'runtime_status': 'UNKNOWN',
                           'status': 'UNKNOWN', 'reason': 'Manifest-only comparison; no new executions.'}
                          for compiler in ('gcc', 'clang') for image in ('baseline', 'candidate')]
                expected = a.get('expected_tests', []) + b.get('expected_tests', [])
                # An absent v1.2 plan cannot inherit previous completeness credit.
                if a['schema_version'] != '1.2' or b['schema_version'] != '1.2':
                    expected = []
                audit = reconcile(expected, tests, matrix)
                a['test_manifest_audit'] = b['test_manifest_audit'] = audit
                for test in tests:
                    if test['status'] == 'INCOMPATIBLE':
                        findings.append(finding(test.get('dimension', 'runtime' if test['kind'] == 'runtime' else 'headers'),
                            test.get('name', test['id']), 'recorded test:' + test['image'], None, test,
                            'INCOMPATIBLE', 'HIGH', 'reused test evidence; not rerun', test.get('evidence')))
                findings.append(finding('runtime', '*', 'manifest reuse', None, 'No tests rerun; original test results retained.', 'UNKNOWN', 'INFO'))
            elif set(config['analysis']['modes']) & {'headers', 'runtime'}:
                tests, matrix, test_findings = run_matrix((a, b), roots, tools, args.mode)
                findings += test_findings
            else:
                tests, matrix = [], []
            for cell in matrix:
                if cell['status'] == 'UNKNOWN':
                    findings.append(finding('runtime', cell['image'], cell['compiler'] + ':cross-compatibility coverage', None,
                        cell.get('runtime_reason', cell.get('reason', 'Incomplete matrix')), 'UNKNOWN', 'INFO'))
            modules = None
            if repo is None and 'kernel' in config['analysis']['modes']:
                from compat.kernel_modules import compare_modules
                modules, observations = compare_modules(a,b)
                findings.extend(observations)
            from compat.compiler_runtime import runtime_summary
            runtime, runtime_rows, runtime_findings = runtime_summary(a,b,config,repo,test_scope,pairing=pairing)
            from compat.embedded_runtime import compare as embedded_runtime
            embedded, embedded_rows, embedded_findings=embedded_runtime(a,b,config,output,repo,pairing,test_scope)
            runtime_findings.extend(embedded_findings)
            from compat.structured_compare import compare_structured,reconcile_repository
            new_observations=compare_structured(a,b,config,output,repository=repo,test_scope=test_scope)
            from compat.build_evidence import compare_build
            build_observations,build_findings=compare_build(a,b)
            new_observations.extend(build_findings)
            from compat.rootfs_content import compare_manifests as compare_content_manifests
            content_observations,content_findings=compare_content_manifests(a,b,output)
            new_observations.extend(content_findings)
            from compat.observations import partition,persist as persist_observations
            if roots and not args.baseline_manifest:
                from compat.analysis_pipeline import run_codegen_phase,priority_paths
                run_codegen_phase((a,b),roots,tools,args.mode,priorities=priority_paths(findings+partition(new_observations,a,b)[0]),repository=repo)
                checkpoint_manifests=save_manifests(output,a,b,artifacts=tools.artifact_integrity)
            from compat.codegen import compare_codegen
            function_observations,function_findings=compare_codegen(a,b,config,output,repo)
            new_observations.extend(function_findings)
            from compat.verification_plan import dynamic_loading_observations,generate as generate_verification_plans
            new_observations.extend(dynamic_loading_observations(a,b,repo))
            new_risks,observation_rows=partition(new_observations,a,b)
            observation_summary=persist_observations(observation_rows,tools,csv=config['report']['csv'])
            findings = finalize(findings + runtime_findings + new_risks, config, test_scope)
            if repo is not None:reconcile_repository(repo,findings)
            from compat.replacement_checks import run as replacement_checks
            replacement,replacement_findings=replacement_checks(a,b,config,output,repo)
            findings.extend(replacement_findings)
            a['cross_matrix'] = b['cross_matrix'] = matrix
            stage = 'coverage'
            tools.progress.stage('COVERAGE')
            result = build_results(a, b, findings, tests, matrix, config, repository=repo, linking_details=linking_details, test_scope=test_scope,pairing=pairing)
            if modules is not None:
                result['kernel_modules'] = modules
            if image_reqs is not None:
                result['image_requirements'] = image_reqs
            result['replacement_checks']=replacement
            result['observations']=observation_summary
            result['observations_by_reason']=observation_summary['by_reason']
            from compat.risk_precision import summarize as precision_summary
            result['risk_precision']=precision_summary(new_risks+observation_rows)
            result['_observation_rows']=observation_rows
            result['build_evidence']=build_observations
            content_observations['observations_by_reason']=dict(__import__('collections').Counter(
                r['reason_code'] for r in observation_rows if r.get('analysis_origin')=='rootfs_content_v1_4'))
            content_observations['findings_by_reason']=dict(__import__('collections').Counter(
                r['reason_code'] for r in new_risks if r.get('analysis_origin')=='rootfs_content_v1_4'))
            result['rootfs_content']=content_observations
            result['functions']=function_observations
            result['verification_plans']=generate_verification_plans(a,b,findings,tools,repository=repo)
            from compat.core import write_json
            write_json(output/'verification-plans.json',result['verification_plans'],compact=True)
            result['loader_profile']={side:m.get('loader_profile',{'status':'NOT_EXECUTED'})
                                      for side,m in (('baseline',a),('candidate',b))}
            from compat.plan_exchange import create_exchange,save_block
            result['plan_exchange']=create_exchange(a,b,findings,candidate_features=function_observations.get('candidate',{}).get('observed_features',{}))
            save_block(output/'plan-exchange.json',result['plan_exchange'])
            result['review'] = review.summary(findings)
            result['compiler_runtime_summary'] = runtime
            result['embedded_runtime_summary']=embedded
            result['_embedded_runtime_rows']=embedded_rows
            result['_runtime_rows'] = runtime_rows
            result['scope'] = repo['scope'] if repo else 'RUNTIME_ROOTFS'
            from compat.image_verdicts import boot_parts
            if not repo and all(boot_parts(m) is not None for m in (a,b)):
                result['scope'] = 'BOOT_PACKAGE'
            if repo:
                result['repository'] = repo
            from compat.report_io import manifest_path
            sources = {}
            for side in ('baseline','candidate'):
                source = getattr(args,side)
                original = getattr(args,side+'_manifest')
                if original:
                    path,kind = manifest_path(original),'manifest'
                elif source.is_file():
                    path,kind = source,'archive_or_image'
                else:
                    path,kind = output/checkpoint_manifests[side],'collection_manifest'
                sources[side] = {'kind':kind,'sha256':hash_file(path)}
            result['provenance'] = provenance(started,sources,config,tools)
            result['measurements']=getattr(tools,'image_measurements',{})
            result['analysis_phases']=getattr(tools,'phase_measurements',{})
            from compat.analysis_detail import stage_measurements
            if metric:=stage_measurements(tools).get('verification_plans'):
                result['measurements']['postprocessing']={'verification_plans':metric}
            stage = 'report'
            tools.progress.stage('REPORT')
            generate(output, a, b, result, config, objective=args.objective, reused=bool(args.baseline_manifest),
                     tools=tools, checkpoint_manifests=checkpoint_manifests if repo is not None and config['report']['compress_manifests'] else None)
            result['run_summary']['artifact_integrity'] = tools.artifact_integrity
            from compat.run_summary import confirm_outputs
            confirm_outputs(output,result['run_summary'])
            save(output, result['run_summary'])
            finalized = True
            review_notice = pending_headline(result['review'])
            review_suffix = ' ' + review_notice if review_notice else ''
            print(f"{result['status']}: {len(findings)} findings; execution {result['execution']['status']}; quality gate {result['quality_gate']['status']} (compatibility={result['quality_gate']['compatibility_status']}, coverage={result['quality_gate']['coverage_status']}, execution={result['quality_gate']['execution_status']}); report {output / 'index.html'}{review_suffix}")
            if result['quality_gate']['execution_status'] == 'FAIL':
                return 3
            threshold = SEVERITIES.index(config['ci']['fail_on'])
            fail = any(f['status'] == 'INCOMPATIBLE' and SEVERITIES.index(f['severity']) <= threshold for f in findings)
            fail |= config['ci']['strict'] and (any(f['status'] == 'UNKNOWN' and f.get('scope') != 'TEST' for f in findings)
                                               or any(c['unknown'] for dim,c in result['coverage'].items() if dim != 'performance'))
            fail |= result['quality_gate']['status'] == 'FAIL'
            return 1 if fail else 0
    except (InputError, tarfile.TarError) as exc:
        failure = ('FAILED', exc)
        from compat.exception_locations import console
        print('Input error: '+console(exc), file=sys.stderr)
        return 2
    except ValueError as exc:
        failure = ('FAILED', exc)
        internal = stage != 'input_validation'
        from compat.exception_locations import console
        print(f'{"Internal" if internal else "Input"} error: '+console(exc), file=sys.stderr)
        return 3 if internal else 2
    except (OSError, InfrastructureError, ArtifactIntegrityError) as exc:
        failure = ('FAILED', exc)
        from compat.exception_locations import console
        print('Infrastructure error: '+console(exc), file=sys.stderr)
        return 3
    except Exception as exc:
        failure=('FAILED',exc)
        print('Analysis exception: '+type(exc).__name__,file=sys.stderr)
        return 3
    except KeyboardInterrupt:
        failure = ('INTERRUPTED', 'Analysis interrupted by operator.')
        print('Analysis interrupted.', file=sys.stderr)
        return 130
    finally:
        if tools:
            if hasattr(tools,'progress'):tools.progress.stage('COMPLETE' if finalized else 'FAILED')
            tools.flush()
        if claimed and not finalized:
            phase, reason = failure or ('FAILED', 'Analysis ended without a completion receipt.')
            try:
                receipt = blocked_summary(args.objective, phase, reason)
                if isinstance(reason,BaseException):
                    from compat.exception_locations import log as log_exception
                    log_exception(output,receipt['errors'][0],stage)
                reusable = bool(checkpoint_manifests) and not isinstance(reason, ArtifactIntegrityError)
                receipt.update(failed_stage=stage, manifests_reusable=reusable,
                               artifact_integrity=tools.artifact_integrity if tools else {})
                if reusable:
                    receipt['report_paths'].update(checkpoint_manifests)
                    receipt['next_step'] = 'The collected manifests are reusable with --reuse and a new output directory.'
                try:
                    save(output, receipt)
                except ArtifactIntegrityError as ledger_error:
                    # A corrupt ledger cannot prevent the independent failure receipt.
                    from compat.artifacts import pending_integrity
                    receipt['artifact_integrity']=pending_integrity()
                    receipt['errors']=[{'reason':str(ledger_error),'reason_code':ledger_error.reason_code,
                                        'artifact_kind':ledger_error.kind}]
                    receipt['manifests_reusable']=False
                    receipt['next_step']='Resolve artifact integrity before reusing this report.'
                    save(output,receipt)
            except OSError as exc:
                print(f'Could not persist the failure summary: {exc}', file=sys.stderr)


if __name__ == '__main__':
    raise SystemExit(main())
