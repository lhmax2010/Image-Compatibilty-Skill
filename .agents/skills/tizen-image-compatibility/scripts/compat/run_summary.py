"""Small, deterministic handoff for operators and automation."""
from itertools import islice
from collections import Counter
import json

from .artifacts import ArtifactIntegrityError
from .core import atomic_output,REPORT_SCHEMA
from .structured_report import counts as analysis_counts,runtime_symbols,structure_counts
from .elf import dynamic_exports,classified_malformed


OBJECTIVES = ('EXPORT_SYMBOLS', 'PACKAGE_INVENTORY', 'STATIC_REPORT')
SCHEMA = 'tizen-compat-summary/1'


def save(output, summary):
    ledger = summary.get('artifact_integrity')
    if isinstance(ledger,dict) and 'file' not in ledger:
        from .artifacts import publish_integrity
        summary['artifact_integrity'] = publish_integrity(output,ledger)
    from .agent_view import bounded, NOTICE
    presented=bounded(summary)
    presented['image_data_notice']=NOTICE
    with atomic_output(output/'run-summary.json', 'w', encoding='utf-8') as stream:
        json.dump(presented, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def rootfs_counts(manifest):
    objects = [obj for obj in manifest['elf_objects']
               if obj.get('elf_runtime_role') != 'DEBUG_ONLY']
    applicable = [obj for obj in objects if obj.get('export_inventory_status') != 'NOT_APPLICABLE']
    completed = sum(obj.get('export_inventory_complete') is True for obj in applicable)
    inventory = manifest.get('package_inventory', {})
    return {'installed_rpm_count': inventory.get('installed_count'), 'rpm_inventory_status': inventory.get('status'),
            'malformed_elf_files':sum(classified_malformed(o) for o in objects),
            'elf_observed': len(objects), 'elf_collected': sum(obj.get('complete') is True for obj in objects),
            'export_objects_applicable': len(applicable), 'export_inventories_complete': completed,
            'exports': sum(sum(1 for _ in dynamic_exports(obj)) for obj in objects),
            'path_inventory_complete': manifest.get('filesystem_path_inventory_complete') is True,
            'export_coverage_percent': round(100*completed/len(applicable), 2) if applicable else None}


def package_inventory_requested(a,b,config,collectors,repository=False):
    """Shared scope decision, independent of collector success or failure."""
    return 'packages' in config['analysis']['modes'] and (repository or any(m.get('repository') for m in (a,b)) or
        any(m.get('package_inventory',{}).get('installed_count') is not None for m in (a,b)) or
        any(r.get('applicable') is not False and r.get('reason_code')!='RPM_DATABASE_NOT_FOUND'
            for side in collectors.values() for name,r in side.items() if name=='rpm'))


def completion_checks(a,b,result,config):
    """Completion of requested work, independent of compatibility and broad coverage."""
    checks={}
    def add(name,requested,ready,reason):
        checks[name]={'status':('COMPLETE' if ready else 'PARTIAL') if requested else 'NOT_REQUESTED',
                      'reason':reason}
    modes=set(config['analysis']['modes'])
    manifests=(a,b)
    add('path_inventory',not result.get('repository'),
        all(m.get('filesystem_path_inventory_complete') is True for m in manifests),
        'Complete observable input paths; virtual filesystem exclusions are recorded separately.')
    receipts=[r for side in result['execution']['collectors'].values() for name,r in side.items()
              if name!='rpm' and r.get('applicable') is not False]
    add('collectors',bool(receipts),all(r.get('status')=='COMPLETE' for r in receipts),
        'Every applicable requested non-package collector needs a successful execution receipt.')
    objects=[o for m in manifests for o in m['elf_objects'] if o.get('elf_runtime_role')!='DEBUG_ONLY'
             and o.get('export_inventory_status')!='NOT_APPLICABLE']
    add('export_inventory','abi' in modes and bool(objects),
        all(o.get('export_inventory_complete') is True for o in objects) and not any(m.get('elf_inventory_gaps') for m in manifests),
        'Applicable dynamic-export inventories must be complete.')
    extended=[o for m in manifests for o in m['elf_objects'] if o.get('elf_runtime_role')!='DEBUG_ONLY'
              and not classified_malformed(o)]
    for name,key in (('elf_structure','structure'),('relocation_inventory','relocations')):
        requested=bool(modes&{'elf','abi','linking'}) and any(key in o for o in extended)
        add(name,requested,bool(extended) and all(o.get(key,{}).get('status') in ('COMPLETE','NOT_APPLICABLE') for o in extended),
            'Independently collected detail; absent legacy fields do not grant verification credit.')
    header_targets = any(m.get('public_headers') or any(
        '/include/' in f.get('path','') and f.get('path','').lower().endswith(('.h','.hpp','.hh','.hxx'))
        and f.get('type') in (None,'file','symlink') for f in m.get('filesystem',[])) for m in manifests)
    header_requested='api' in modes and (result.get('scope')!='RUNTIME_ROOTFS' or
                         config['analysis'].get('header_checks',False) or config['cross_compilation']['semantic_headers'])
    add('lexical_headers',header_requested and header_targets,
        all(m.get('header_inventory_complete') is True for m in manifests),
        'Requested lexical declarations need a complete header inventory.')
    if header_requested and not header_targets:
        checks['lexical_headers']['status'] = ('NOT_APPLICABLE' if all(
            m.get('filesystem_path_inventory_complete') is True for m in manifests) else 'PARTIAL')
        checks['lexical_headers']['reason'] = 'No Header targets in the complete scoped path inventory; a global incompleteness flag alone does not establish applicability.'
    inventories=[m.get('package_inventory',{}) for m in manifests]
    package_requested=package_inventory_requested(a,b,config,result['execution']['collectors'],bool(result.get('repository')))
    add('installed_package_inventory',package_requested,
        all(m.get('status')=='COMPLETE' for m in inventories) if not result.get('repository') else
        all(result['repository'][side].get('metadata_complete')==result['repository'][side].get('rpm_total')
            for side in ('baseline','candidate')),
        'Installed inventory is requested when a package database is observed; absent databases remain UNKNOWN observations.')
    gates=(('loader_resolution','linking',bool(config['loader']['environments'] or any(m.get('loader_environment') for m in manifests))),
           ('dwarf_layout','abi',bool(config['debuginfo']['roots'])),
           ('sdk_headers','headers',bool(config['cross_compilation']['enabled'] and (config['cross_compilation']['semantic_headers'] or
              config['cross_compilation']['compilers'] or config['cross_compilation']['sysroots'] or
              config['cross_compilation']['probes']))),
           ('runtime','runtime',config['runtime']['enabled']),
           ('performance','performance',config['performance']['enabled']))
    for name,dimension,requested in gates:
        coverage=result.get('coverage',{}).get(dimension,{})
        ready=bool(coverage.get('applicable')) and not any(coverage.get(k,0) for k in ('unknown','unexecuted','partially_verified'))
        add(name,dimension in modes and requested,ready,
            'Requires an explicitly configured matching environment or provider; unrequested checks retain UNKNOWN compatibility observations.')
    return checks


def collector_reasons(receipt,result,side,name):
    if name=='readelf':
        gaps=result.get('export_incomplete_by_reason',{}).get(side,{})
        if gaps:return dict(gaps)
    counts=Counter(error.get('reason_code') or receipt.get('reason_code') or 'COLLECTOR_INCOMPLETE'
                   for error in receipt.get('errors',[]) or [receipt])
    return dict(counts)


def partial_reasons(checks,a,b,result):
    codes={'path_inventory':'PATH_INVENTORY_INCOMPLETE','collectors':'COLLECTOR_RECEIPT_INCOMPLETE',
           'export_inventory':'EXPORT_INVENTORY_INCOMPLETE','lexical_headers':'HEADER_INVENTORY_INCOMPLETE',
           'installed_package_inventory':'PACKAGE_INVENTORY_INCOMPLETE','loader_resolution':'LOADER_EVIDENCE_MISSING',
           'dwarf_layout':'DWARF_EVIDENCE_MISSING','sdk_headers':'SDK_EVIDENCE_MISSING',
           'runtime':'RUNTIME_EVIDENCE_MISSING','performance':'PERFORMANCE_EVIDENCE_MISSING'}
    output={}
    for name,check in checks.items():
        if check['status'] in ('COMPLETE','NOT_REQUESTED','NOT_APPLICABLE'):continue
        counts=Counter()
        if name=='collectors':
            for side,collectors in result['execution']['collectors'].items():
                for tool,receipt in collectors.items():
                    if receipt.get('applicable') is False or receipt.get('status')=='COMPLETE':continue
                    counts.update(collector_reasons(receipt,result,side,tool))
        elif name in ('elf_structure','relocation_inventory'):
            key={'elf_structure':'structure','relocation_inventory':'relocations'}[name]
            for m in (a,b):
                for obj in m['elf_objects']:
                    if obj.get('elf_runtime_role')=='DEBUG_ONLY' or classified_malformed(obj):continue
                    row=obj.get(key,{})
                    if row.get('status') not in ('COMPLETE','NOT_APPLICABLE'):
                        counts.update(row.get('reason_codes') or ['ANALYSIS_RECEIPT_MISSING'])
        elif name=='export_inventory':
            counts.update(o.get('export_inventory_reason_code') or codes[name] for m in (a,b)
                          for o in m['elf_objects'] if o.get('elf_runtime_role')!='DEBUG_ONLY'
                          and o.get('export_inventory_status')!='NOT_APPLICABLE' and o.get('export_inventory_complete') is not True)
        if not counts:counts[codes.get(name,'REQUESTED_EVIDENCE_MISSING')]=1
        output[name]={'status':check['status'],'by_reason':dict(counts)}
    gate=result['quality_gate']
    policy={code:1 for key,code in (('strict_status','STRICT_GATE_FAILED'),('coverage_status','MINIMUM_COVERAGE_NOT_MET')) if gate.get(key)=='FAIL'}
    if policy:output['policy']={'status':'PARTIAL','by_reason':policy}
    # Keep causes from every applicable receipt. Explicitly inapplicable,
    # unrequested database absence is informational rather than an error.
    execution=result['execution']
    if execution['status']!='COMPLETE':
        counts=Counter()
        for side,collectors in execution['collectors'].items():
            for tool,receipt in collectors.items():
                if receipt.get('applicable') is False or receipt.get('status')=='COMPLETE':continue
                counts.update(collector_reasons(receipt,result,side,tool))
        if not counts:counts['NO_APPLICABLE_COLLECTORS' if execution['status']=='NOT_EXECUTED' else 'COLLECTOR_RECEIPT_INCOMPLETE']=1
        output['collectors']={'status':execution['status'],'by_reason':dict(counts)}
    return output


def make_summary(a, b, result, config, objective=None, reused=False):
    repo = result.get('repository')
    scope = result['scope']
    objective = objective or ('PACKAGE_INVENTORY' if scope == 'RPM_REPOSITORY_METADATA' else 'STATIC_REPORT')
    execution = result['execution']['status']
    coverage = result['verification']
    stats = {side: repo[side] if repo else rootfs_counts(manifest)
             for side, manifest in (('baseline', a), ('candidate', b))}
    from .image_verdicts import export_coverage, boot_parts
    for side,m in zip(('baseline','candidate'),(a,b)):
        stats[side]['export_coverage'] = export_coverage(m['elf_objects'])
        parts = boot_parts(m)
        if parts is not None:
            stats[side]['partition_coverage'] = parts
            stats[side]['rpm_inventory_status'] = 'NOT_APPLICABLE'
    errors = []
    for side, collectors in result['execution']['collectors'].items():
        for name, receipt in collectors.items():
            if name=='rpm' and 'partition_coverage' in stats[side] and receipt.get('reason_code')=='RPM_DATABASE_NOT_FOUND':
                continue
            if receipt.get('applicable') is False or receipt['status'] == 'COMPLETE':
                continue
            reason_counts=collector_reasons(receipt,result,side,name)
            errors.append({'side': side, 'collector': name, 'status': receipt['status'],
                           'reason': str(receipt.get('reason') or receipt.get('reason_code') or
                                         'Collector evidence is incomplete; see reason_counts.')[:300],
                           'reason_counts':reason_counts,
                           'error_count': len(receipt.get('errors', [])),
                           **{key: receipt[key] for key in ('reason_code', 'tool') if key in receipt}})
            errors[-1]['reason_code']=receipt.get('reason_code') or (next(iter(reason_counts)) if len(reason_counts)==1 else 'COLLECTOR_MULTIPLE_REASONS')
            errors[-1]['reason_counts_unit']='export_inventory_paths' if name=='readelf' and result.get('export_incomplete_by_reason',{}).get(side) else 'collector_diagnostics'
    completion = 'COMPLETE'
    for side,m in (('baseline',a),('candidate',b)):
        if m.get('elf_inventory_gaps') and 'abi' in config['analysis']['modes']:
            completion='PARTIAL'
            errors.append({'side':side,'reason_code':'ELF_INPUT_UNREADABLE','count':len(m['elf_inventory_gaps']),
                'reason':'Some file headers could not be inspected; the ELF inventory is unverified.'})
        validation=m.get('image',{}).get('input_validation',{})
        if validation.get('status')=='PARTIAL':
            completion='PARTIAL'
            errors.append({'side':side,'reason_code':validation.get('reason_code','INPUT_VALIDATION_INCOMPLETE'),
                'reason':'Input container completeness is unverified.'})
    if objective == 'EXPORT_SYMBOLS':
        if a['image'].get('fallback_reason') or b['image'].get('fallback_reason'):
            errors.append({'reason': 'Used explicitly supplied RPM fallback for blocked EROFS preparation.'})
        verified = sum(s['export_inventories_complete'] for s in stats.values())
        ready = all((s.get('export_analysis_status') == 'COMPLETE' or
                     (verified > 0 and s.get('payload_inventory_complete'))) if repo else
                    s['path_inventory_complete'] and s['export_inventories_complete'] > 0
                    and s['export_inventories_complete'] == s['export_objects_applicable'] for s in stats.values())
        if 'abi' not in config['analysis']['modes']:
            completion = 'NOT_EXECUTED'
            errors.append({'reason': 'ABI analysis is disabled; no export comparison was requested from the engine.'})
        elif not ready:
            completion = 'PARTIAL' if verified else 'NOT_EXECUTED'
            errors.append({'reason': 'The objective requires complete applicable export inventories on both sides.'})
        if repo and repo.get('inventory_states'):
            unresolved = sum(n for state, n in repo['inventory_states'].items() if state.startswith('AMBIGUOUS'))
            if unresolved:
                if completion == 'COMPLETE':
                    completion = 'PARTIAL'
                errors.append({'reason': 'Some RPM identities could not be paired unambiguously.', 'count': unresolved})
        unavailable = sum(f['interface'] in ('ELF availability','Repository ELF path availability')
                          and f['status']=='UNKNOWN' for f in result['findings'] if f['dimension']=='abi')
        if unavailable:
            if completion == 'COMPLETE':
                completion = 'PARTIAL'
            errors.append({'reason':'Some baseline ELF contracts have no verified candidate object.','count':unavailable})
    elif objective == 'PACKAGE_INVENTORY':
        ready = all(s.get('metadata_complete') == s.get('rpm_total') and s.get('rpm_total', 0) > 0 if repo
                    else s['rpm_inventory_status'] == 'COMPLETE' for s in stats.values())
        observed = any(s.get('metadata_complete') if repo else s['installed_rpm_count'] is not None for s in stats.values())
        if not ready:
            completion = 'PARTIAL' if observed else 'NOT_EXECUTED'
            errors.append({'reason': 'The objective requires complete package inventories on both sides.'})
    else:
        requested = completion_checks(a,b,result,config)
        if any(check['status']=='PARTIAL' for check in requested.values()):
            completion = 'PARTIAL'
            errors.append({'reason':'Requested static work lacks complete evidence.'})
        if result['quality_gate'].get('coverage_status')=='FAIL' or result['quality_gate'].get('strict_status')=='FAIL':
            completion = 'PARTIAL'

    if repo and repo.get('symbol_differences') is not None:
        stats['symbol_differences'] = repo['symbol_differences']
        if repo.get('requirements') is not None:
            stats['requirements'] = repo['requirements']
        stats['instrumentation_downgrades'] = repo['instrumentation_downgrades']
    if 'image_requirements' in result:
        stats['requirements'] = result['image_requirements']
    if detail := result.get('rootfs_symbol_detail'):
        for side in ('baseline','candidate'):
            stats[side].update(detail[side])
        stats['symbol_differences'] = detail['symbol_differences']
    high = islice((f for f in result['findings'] if f['severity'] in ('CRITICAL','HIGH') and
                   f['status'] in ('INCOMPATIBLE','UNKNOWN')), config['report']['high_risk_findings'])
    paths = {name: name for option, name in (('json','results.json'),('markdown','summary.md'),('html','index.html'),
                                             ('csv','findings.csv'),('csv','packages.csv')) if config['report'][option]}
    if repo and config['report']['csv']:
        paths.update({name: name for name in ('package-symbol-summary.csv','elf-symbol-summary.csv',
                                               'symbol-differences.csv','extraction-errors.csv')})
        if repo.get('requirements') is not None:
            paths['requirement-findings.csv'] = 'requirement-findings.csv'
    if 'image_requirements' in result and config['report']['csv']:
        paths['requirement-findings.csv'] = 'requirement-findings.csv'
    if detail:
        paths.update({name:name for name in ('elf-symbol-summary.csv','symbol-differences.csv')})
    if config['report']['csv'] and 'review' in result:
        paths.update({name:name for name in ('weak-export-review.csv','weak-export-review-details.csv')})
    if config['report']['csv'] and result.get('test_scope_objects'):
        paths['test-scope-objects.csv'] = 'test-scope-objects.csv'
    if result.get('linking_detail_counts', {}).get('csv_written'):
        paths['linking-details.csv'] = 'linking-details.csv'
    paths.update({name:name for name in result.get('manifest_files', {}).values()})
    paths.update({name:name for name in result.get('resource_files', ())})
    if filename:=result.get('elf_pairing_file'):paths[filename]=filename
    if filename:=result.get('embedded_runtime_file'):paths[filename]=filename
    paths.update({name:name for name in result.get('structure_files',{})})
    if config['report']['csv'] and result.get('observations') is not None:paths['observations.csv']='observations.csv'
    if filename := result.get('compiler_runtime_file'):
        paths[filename] = filename
    if detail_file := result.get('coverage_details_file'):
        paths[detail_file] = detail_file
    if config['report']['csv']:paths.update({n:n for n in ('confirmed-risk.csv','findings-incompatible.csv','findings-unknown.csv','dt-needed-changes.csv','sanitizer-symbols.csv')})
    paths.update({'run-summary.json':'run-summary.json','evidence':'evidence/'})
    from .plan_selection import unknown_population
    from .report_triage import confirmed
    summary = {'confirmed_risk_count':sum(1 for _ in confirmed(result['findings'])),
            'unknown_requirement_population':unknown_population(stats.get('requirements')),
            'schema':SCHEMA, 'report_schema':REPORT_SCHEMA,'scope':scope, 'requested_objective':objective, 'objective_completion':completion,
            'measurements':result.get('measurements',{}),
            'analysis_phases':result.get('analysis_phases',{}),
            'observations_by_reason':result.get('observations_by_reason',{}),
            'risk_precision':result.get('risk_precision',{}),
            'observations':{k:v for k,v in result.get('observations',{}).items() if k!='detail_files'},
            'build_evidence':result.get('build_evidence',{}),
            'rootfs_content':result.get('rootfs_content',{}),
            'loader_profile':result.get('loader_profile',{}),
            'functions':result.get('functions',{}),
            'replacement_checks':result.get('replacement_checks',{}),
            'comparison_labels':result.get('comparison_labels',{}),
            'plan_exchange':{'items':len(result.get('plan_exchange',{}).get('items',[])),
                             'deferred_items':result.get('plan_exchange',{}).get('deferred_items',0),
                             'by_test_type':dict(Counter(i['test_type'] for i in result.get('plan_exchange',{}).get('items',[]))),
                             **result.get('plan_exchange',{}).get('selection',{})},
            'image_default_refinement':{'status':'NOT_EXECUTED','reason_counts':{'IMAGE_DEFAULT_CONTEXT_REFINEMENT_CANCELLED_FOR_RELEASE':1}},
            'verification_plans':{key:value for key,value in result.get('verification_plans',{}).items() if key!='detail_files'},
            'structure':{side:structure_counts(manifest)|{'objects':len(manifest['elf_objects']),
                'by_status':dict(Counter(o.get('structure',{}).get('status','NOT_EXECUTED') for o in manifest['elf_objects'])),
                'by_reason':dict(Counter(reason for o in manifest['elf_objects']
                    for reason in o.get('structure',{}).get('reason_codes',[])))}
                for side,manifest in (('baseline',a),('candidate',b))},
            'arm_attributes':{side:structure_counts(manifest)['arm_attributes'] for side,manifest in (('baseline',a),('candidate',b))},
            'symtab':{side:{'objects':len(manifest['elf_objects']),
                'by_status':dict(Counter(o.get('symtab',{}).get('status','NOT_EXECUTED') for o in manifest['elf_objects'])),
                'symbols':sum(o.get('symtab',{}).get('counts',{}).get('symbols',0) for o in manifest['elf_objects']),
                'by_reason':dict(Counter(reason for o in manifest['elf_objects']
                    for reason in o.get('symtab',{}).get('reason_codes',[])))}
                for side,manifest in (('baseline',a),('candidate',b))},
            'relocations':{side:{'objects':len(manifest['elf_objects']),
                'by_status':dict(Counter(o.get('relocations',{}).get('status','NOT_EXECUTED') for o in manifest['elf_objects'])),
                'total':sum(o.get('relocations',{}).get('counts',{}).get('total',0) for o in manifest['elf_objects']),
                'relr_encoded_entries':sum(o.get('relocations',{}).get('counts',{}).get('relr_encoded_entries',0) for o in manifest['elf_objects']),
                'relr_decoded_relocations':sum(o.get('relocations',{}).get('counts',{}).get('relr_decoded_relocations',0) for o in manifest['elf_objects']),
                'by_reason':dict(Counter(reason for o in manifest['elf_objects']
                    for reason in o.get('relocations',{}).get('reason_codes',[])))}
                for side,manifest in (('baseline',a),('candidate',b))},
            'relocation_totals':{side:analysis_counts(m,'relocations')
                for side,m in (('baseline',a),('candidate',b))},
            'runtime_symbol_observations':{side:runtime_symbols(m)
                for side,m in (('baseline',a),('candidate',b))},
            'object_formats':{side:{'containers':len(manifest.get('object_formats',[])),
                'by_format':dict(Counter(o['format'] for o in manifest.get('object_formats',[]))),
                'by_status':dict(Counter(o['status'] for o in manifest.get('object_formats',[]))),
                'gcc_lto_elf_objects':sum(o.get('type','').startswith('REL') and o.get('structure',{}).get('gcc_lto',False)
                    for o in manifest['elf_objects']),
                'by_reason':dict(Counter(reason for o in manifest.get('object_formats',[]) for reason in o['reason_codes']))}
                for side,manifest in (('baseline',a),('candidate',b))},
            'execution_status':execution, 'compatibility_status':result['status'], 'coverage_status':coverage,
            'ci_gate_status':result['quality_gate']['status'], 'source_evidence': 'MANIFEST_REUSE' if reused else 'COLLECTED',
            'resource_gate':result.get('resource',{}).get('gate','NOT_CONFIGURED'),
            'resource':result.get('resource',{}),
            'sanitizer':result.get('sanitizer',{}),
            'package_field_changes':result.get('package_field_changes',{}),
            'compiler_runtime_summary':result.get('compiler_runtime_summary',{}),
            'elf_pairing':result.get('elf_pairing',{}),
            'embedded_runtime_summary':result.get('embedded_runtime_summary',{}),
            'statistics':stats, 'finding_counts':result['summary']['by_status'], 'errors':errors,
            'linking_summary':result.get('linking_summary', {}),
            'linking_detail_counts':result.get('linking_detail_counts', {}),
            'export_incomplete_by_reason':result.get('export_incomplete_by_reason', {}),
            'guarded_findings':result.get('guarded_findings',{}),
            'objects_with_incomplete_inventory':result.get('objects_with_incomplete_inventory',{}),
            'removed_exports':result.get('removed_exports', {}),
            'identical_objects':result.get('identical_objects',0),
            'identical_objects_with_incomplete_inventory':result.get('identical_objects_with_incomplete_inventory',0),
            'informational_inventory_diagnostics':result.get('informational_inventory_diagnostics',{}),
            'local_anchor_rows':result.get('local_anchor_rows',{}),
            'local_placeholder_rows':result.get('local_placeholder_rows',{}),
            'local_placeholder_objects':result.get('local_placeholder_objects',{}),
            'test_scope':result.get('test_scope',{}),'test_binaries':result.get('test_binaries'),
            'test_paths':result.get('test_paths',[]),
            'coverage_duplicate_check_ids':result.get('coverage_duplicate_check_ids',0),
            'coverage_unit_failures':result.get('coverage_unit_failures',{}),
            'review_gate':result.get('review', {}).get('status', 'NONE'),
            'review':{k:v for k,v in result.get('review', {}).items() if k != 'review_unmatched'},
            'missing_reason_codes':result.get('finding_integrity', {}).get('missing_reason_codes', 0),
            'high_risk_findings':[{key: str(f.get(key,''))[:240] for key in ('id','dimension','component','interface','status','severity','reason_code')}
                                  for f in high], 'report_paths':paths,
            'next_step': ('Review symbol or Finding evidence for the requested objective.' if completion == 'COMPLETE' else
                          'Review the recorded collection gaps, then repeat with complete inputs and tools.')}
    summary.update({key: result[key] for key in ('comparison_validity', 'confounders', 'build_profile','kernel_modules','provenance')
                    if key in result})
    summary['package_inventory_hints']={side:code+': provide an RPM repository from the same build to supplement the packages dimension; available packages do not prove installation.'
        for side,m in (('baseline',a),('candidate',b)) if not repo
        and (code:=m.get('package_inventory',{}).get('reason_code') or
             m.get('collector_execution',{}).get('rpm',{}).get('reason_code')) in ('RPM_DATABASE_NOT_FOUND','RPM_DATABASE_EMPTY')}
    summary['transport_notices']={side:source.get('transport') for side,source in config['analysis']['source_snapshots'].items() if source.get('transport')=='HTTP_UNVERIFIED'}
    summary['checks'] = completion_checks(a,b,result,config) if objective=='STATIC_REPORT' else {}
    summary['header_inputs']={side:{'found_files':len({f['path'] for f in m.get('filesystem',[])
        if f.get('type') in (None,'file','symlink') and f.get('path','').lower().endswith(('.h','.hpp','.hh','.hxx'))}),
        'collected_headers':len(m.get('public_headers',[])),
        'request_status':summary['checks'].get('lexical_headers',{}).get('status','NOT_REQUESTED')}
        for side,m in (('baseline',a),('candidate',b))}
    summary['layout_provenance']={side:m.get('image',{}).get('layout_provenance',{'status':'NOT_RECORDED'})
        for side,m in (('baseline',a),('candidate',b))}
    summary['extraction_metadata']={side:{'listing':m.get('image',{}).get('extraction_listing_counts',{'status':'NOT_PROVIDED'}),
        'metadata_loss':m.get('image',{}).get('extraction_metadata_loss'),
        'input_evidence_scope':m.get('image',{}).get('input_evidence_scope',{}),
        'extraction_status_counts':m.get('image',{}).get('extraction_status_counts',{})} for side,m in (('baseline',a),('candidate',b))}
    summary['not_requested_checks'] = sorted(name for name,c in summary['checks'].items() if c['status']=='NOT_REQUESTED')
    summary['filesystem_exclusions'] = {side:m.get('filesystem_exclusions',{}) for side,m in zip(('baseline','candidate'),(a,b))}
    summary['required_checks_not_executed'] = sorted(name for name,counts in result.get('coverage',{}).items()
            if not counts.get('excluded') and counts.get('unexecuted',0))
    if objective=='STATIC_REPORT':
        summary['required_checks_not_executed'] = sorted(name for name,c in summary['checks'].items() if c['status']=='PARTIAL')
    from .image_verdicts import candidate_verdict, prebuilt_verdict
    summary['verdicts'] = {'prebuilt_binary_risk':prebuilt_verdict(result,stats,config),
                           'candidate_self_consistency':candidate_verdict(b,config,
                               result.get('linking_detail_counts',{}).get('candidate_by_status'))}
    incompatible=[f for f in result['findings'] if f['status']=='INCOMPATIBLE']
    needed=[f for f in result['findings'] if f.get('interface')=='DT_NEEDED']
    summary['needed_changes']={'objects_changed':len(needed),'added_entries':sum(len(f.get('needed_added',[])) for f in needed),'removed_entries':sum(len(f.get('needed_removed',[])) for f in needed)}
    summary['incompatible_by_reason']=dict(Counter(f.get('reason_code') or 'UNSPECIFIED' for f in incompatible))
    summary['incompatible_with_observed_importers']=sum(bool(f.get('removal_context',{}).get('observed_importers',{}).get('baseline')) for f in incompatible)
    summary['incompatible_importer_population']='ALL_INCOMPATIBLE_FINDINGS'
    from .image_verdicts import prebuilt_export_findings
    summary['removed_exports']=dict(summary['removed_exports'],
        importer_population='ALL_REMOVAL_OBSERVATIONS_EXCLUDING_DEFAULT_LOOKUP',
        confirmed_non_test_prebuilt_with_importers=sum(bool(f.get('removal_context',{}).get('observed_importers',{}).get('baseline'))
                                                    for f in prebuilt_export_findings(result)))
    summary['review_by_kind']=result.get('review',{}).get('by_kind',{})
    summary['waivers']=result.get('waivers',{'status':'NOT_REQUESTED','waived':0})
    summary['observation_reports']=result.get('observation_reports',{})
    requested=dict(summary['checks'])
    if objective!='STATIC_REPORT' and completion!='COMPLETE':
        name='export_inventory' if objective=='EXPORT_SYMBOLS' else 'installed_package_inventory'
        requested[name]={'status':'PARTIAL'}
    summary['execution']={'status':execution,'partial_reasons':partial_reasons(requested,a,b,result)}
    summary['execution']['informational_collectors']={side:{name:{'status':r['status'],'reason_code':r['reason_code']}
        for name,r in slots.items() if r.get('informational')} for side,slots in result['execution']['collectors'].items()}
    reasons={dim:{'status':'PARTIAL' if info['partially_verified'] else 'NOT_EXECUTED',
                  'by_reason':info['partial_reasons'],'count_unit':'unknown_observations_or_missing_required_checks'}
             for dim,info in result['coverage'].items() if info.get('partial_reasons')}
    if coverage!='COMPLETE' and not reasons:
        reasons['aggregate']={'status':coverage,'by_reason':{'COVERAGE_EVIDENCE_MISSING':1},'count_unit':'aggregate_status'}
    summary['coverage']={'status':coverage,'partial_reasons':reasons}
    if 'evidence_storage' in result:summary['evidence_storage']=result['evidence_storage']
    if 'triage' in result:summary['triage']={'file':'triage.csv','libraries':result['triage']['libraries']}
    from .replacement_assessment import make as assessment
    summary['replacement_assessment']=assessment(result,summary,(a,b))
    return summary


def gap_rows(summary):
    """Plain fixed codes/counts shared by Markdown and HTML."""
    return [(kind,check,code,count) for kind in ('execution','coverage')
        for check,row in summary.get(kind,{}).get('partial_reasons',{}).items()
        for code,count in row['by_reason'].items()]


def verdict_rows(verdicts):
    """Plain-text answers shared by the human reports. The caller handles markup."""
    rows = []
    for key, answer in verdicts.items():
        label = 'Prebuilt binary risk' if key == 'prebuilt_binary_risk' else 'Candidate self-consistency'
        if scope := answer.get('scope'):
            scopes = {'RPM_AVAILABLE_SET':'RPM available set', 'IMAGE_AVAILABLE_SET':'image available set',
                      'STATIC_LOADER_ENVIRONMENT':'static loader environment'}
            label += ' (' + scopes.get(scope, scope) + ')'
        status = answer['status']
        if status == 'NOT_EXECUTED':
            rows.append((label, status + ' — ' + answer['reason']))
            continue
        if key == 'prebuilt_binary_risk':
            exports = answer['incompatible_exports']
            groups = answer['pending_review_groups']
            text = (f"{exports:,} incompatible export{'s' if exports != 1 else ''} "
                    f"({answer['with_observed_baseline_importers']:,} with observed baseline importers), "
                    f"{groups:,} review group{'s' if groups != 1 else ''} pending.")
            if count := answer.get('confirmed_structured_contract_failures',0):
                text += f" {count:,} other confirmed static contract failure{'s' if count != 1 else ''}."
            if count := answer['test_scope_findings']:
                text += f" Test-scoped findings: {count:,}."
        elif answer['failed'] == 0 and answer['unknown'] > 0:
            rows.append((label, f"No failures found — {answer['unknown']:,} requirements could not be determined; "
                               f"coverage {answer['coverage'].lower()}. Satisfied: {answer['satisfied']:,}."))
            continue
        else:
            text = (f"{answer['failed']:,} failed, {answer['satisfied']:,} satisfied, "
                    f"{answer['unknown']:,} not determinable.")
        rows.append((label, f"{status.replace('_', ' ')} — {text} Coverage {answer['coverage'].lower()}."))
    return rows


def completion_text(summary):
    coverage = summary['coverage_status'].lower()
    notes = []
    for question, answer in summary['verdicts'].items():
        if answer['status']=='NOT_EXECUTED':
            notes.append(question.replace('_',' ')+': '+answer['reason'])
    for side in ('baseline','candidate'):
        measured = summary['statistics'][side]['export_coverage']
        paths,unique = measured['paths'],measured['unique_content']
        gap = paths['applicable']-paths['complete']
        if gap:
            notes.append(f"{side}: {gap} incomplete paths, {unique['applicable']-unique['complete']} known unique contents")
    return f'Report complete. Analysis coverage: {coverage}.'+(' '+'; '.join(notes) if notes else '')


def confirm_outputs(output, summary):
    for name in summary['report_paths'].values():
        if name != 'run-summary.json' and not (output/name).exists():
            raise OSError(f'Missing expected report output: {name}')
    summary['report_status'] = 'COMPLETE'


def blocked_summary(objective, phase, reason):
    message = str(reason)
    error = {'reason': message[:600]}
    if isinstance(reason,BaseException):
        from .exception_locations import frames
        error.update(exception_class=type(reason).__name__,frames=frames(reason),
                     reason='Analysis stopped; inspect reason_code and code locations.')
    from .observation import valid_reason_code
    code=getattr(reason,'code',None)
    if isinstance(code,str) and valid_reason_code(code):error['reason_code']=code
    count=getattr(reason,'candidate_count',None)
    if type(count) is int and count>=0:error['candidate_count']=count
    if message.startswith('TOOL_TIMEOUT: '):
        error.update(reason_code='TOOL_TIMEOUT', tool=message.partition(': ')[2])
    if isinstance(reason, ArtifactIntegrityError):
        error.update(reason_code=reason.reason_code, artifact_kind=reason.kind)
        if 'recorded integrity mismatch' in message:
            error['reason']='Artifact recorded integrity mismatch; source content is not trusted.'
    if type(reason).__name__=='InputError':
        from .images import unsupported_image_message
        if message==unsupported_image_message(None):error['reason']=message
    prefix=message.partition(':')[0]
    fallback='ANALYSIS_BLOCKED'
    if isinstance(reason,BaseException):
        fallback={'InputError':'ANALYSIS_INPUT_ERROR','ValueError':'ANALYSIS_VALUE_ERROR','KeyError':'ANALYSIS_METADATA_ERROR',
                  'RuntimeError':'ANALYSIS_RUNTIME_ERROR'}.get(type(reason).__name__,'ANALYSIS_IO_ERROR' if isinstance(reason,OSError) else 'ANALYSIS_EXCEPTION')
    error.setdefault('reason_code',prefix if valid_reason_code(prefix) else fallback)
    return {'confirmed_risk_count':None, 'schema':SCHEMA, 'report_status':'INCOMPLETE', 'scope':None, 'requested_objective':objective, 'objective_completion':'BLOCKED',
            'execution_status':phase, 'compatibility_status':'UNKNOWN', 'coverage_status':'NOT_EXECUTED',
            'execution':{'status':phase,'partial_reasons':{} if phase=='COMPLETE' else {
                'blocker':{'status':phase,'by_reason':{error['reason_code']:1}}}},
            'coverage':{'status':'NOT_EXECUTED','partial_reasons':{
                'blocker':{'status':'NOT_EXECUTED','by_reason':{error['reason_code']:1}}}},
            'review_gate':'NONE', 'statistics':{}, 'high_risk_findings':[], 'errors':[error], 'report_paths':{},
            'next_step':'Resolve the reported blocker and use a new output directory.'}
