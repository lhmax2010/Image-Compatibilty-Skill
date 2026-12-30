"""Independent compatibility outcome and explicit required-check completeness (1.2)."""
from collections import Counter,defaultdict
import os
from .core import DIMENSIONS, SEVERITIES
from .elf import copy_relocation_check, dynamic_exports, symbol_identity,classified_malformed
from .observation import valid_reason_code

SECTIONS = {'elf': 'elf_objects', 'abi': 'elf_objects', 'linking': 'elf_objects', 'api': 'public_headers',
            'headers': 'public_headers', 'compiler_runtime': 'runtime_libraries', 'kernel': 'kernel',
            'ipc': 'ipc', 'commands': 'commands', 'filesystem': 'filesystem', 'packages': 'packages',
            'services': 'services', 'security': 'security_interfaces', 'hardware': 'hardware',
            'network': 'network', 'performance': 'elf_objects'}


def combined(statuses):
    statuses = list(statuses)
    if 'INCOMPATIBLE' in statuses: return 'INCOMPATIBLE'
    active = [s for s in statuses if s != 'NOT_APPLICABLE']
    if statuses and not active: return 'NOT_APPLICABLE'
    if not active or 'UNKNOWN' in active: return 'UNKNOWN'
    if all(s == 'IDENTICAL' for s in active): return 'IDENTICAL'
    return 'COMPATIBLE' if all(s in ('COMPATIBLE', 'IDENTICAL') for s in active) else 'UNKNOWN'


def check(name, status='UNKNOWN', evidence=(), reason='', executed=False):
    return {'id': name, 'status': status, 'verification': 'NOT_APPLICABLE' if status == 'NOT_APPLICABLE' else
            'COMPLETE' if status in ('IDENTICAL', 'COMPATIBLE', 'INCOMPATIBLE') else 'PARTIAL' if executed or evidence else 'NOT_EXECUTED',
            'evidence': sorted(set(evidence)), 'reason': reason}


def merge_check(left, right, reason):
    merged = check(left['id'], evidence=left['evidence'] + right['evidence'], reason=reason, executed=True)
    merged['occurrences'] = left.get('occurrences', 1) + right.get('occurrences', 1)
    ids = sorted(set(left.get('finding_ids', [])) | set(right.get('finding_ids', [])))
    if ids:
        merged['finding_ids'] = ids
    reasons=Counter(left.get('reason_counts',{}));reasons.update(right.get('reason_counts',{}))
    if reasons:merged['reason_counts']=dict(reasons)
    return merged


def obligation(name, checks, findings=()):
    """Only unique mandatory checks determine completeness; failures never erase gaps."""
    unique = {}
    repeated = False
    for row in checks:
        ident = row['id']
        if ident in unique:
            unique[ident] = merge_check(unique[ident], row, 'DUPLICATE_REQUIRED_CHECK_ID')
            repeated = True
        else:
            unique[ident] = row
    checks = list(unique.values())
    active = [c for c in checks if c['verification'] != 'NOT_APPLICABLE']
    outcome = combined([c['status'] for c in checks] + [f['status'] for f in findings])
    verification = ('NOT_APPLICABLE' if checks and not active else 'COMPLETE' if active and all(c['verification'] == 'COMPLETE' for c in active)
                    else 'PARTIAL' if any(c['verification'] in ('COMPLETE', 'PARTIAL') for c in active) else 'NOT_EXECUTED')
    if verification == 'COMPLETE' and any(f['status'] == 'UNKNOWN' for f in findings): verification = 'PARTIAL'
    if verification == 'NOT_APPLICABLE' and outcome != 'NOT_APPLICABLE': verification = 'PARTIAL'
    if outcome in ('COMPATIBLE', 'IDENTICAL') and verification not in ('COMPLETE', 'NOT_APPLICABLE'): outcome = 'UNKNOWN'
    limitations = [c['reason'] or c['id'] for c in active if c['verification'] != 'COMPLETE']
    if repeated and 'DUPLICATE_REQUIRED_CHECK_ID' not in limitations:
        limitations.append('DUPLICATE_REQUIRED_CHECK_ID')
    return {'interface': name, 'status': outcome, 'compatibility': outcome, 'verification': verification,
            'required_checks': checks, 'finding_ids': sorted({f['id'] for f in findings}),
            'evidence': sorted({e for c in checks for e in c['evidence']} | {e for f in findings for e in f.get('evidence', [])}),
            'confidence': 'high' if verification == 'COMPLETE' else 'low',
            'limitations': limitations}


def summarize(units, excluded=False):
    units = list(units)
    applicable = [u for u in units if u['verification'] != 'NOT_APPLICABLE']
    n = len(applicable)
    complete = sum(u['verification'] == 'COMPLETE' for u in applicable)
    compatible = sum(u['status'] in ('IDENTICAL', 'COMPATIBLE') for u in applicable)
    incompatible = sum(u['status'] == 'INCOMPATIBLE' for u in applicable)
    analyzed=sum(u['verification']!='NOT_EXECUTED' or u['status'] in ('IDENTICAL','COMPATIBLE','INCOMPATIBLE')
                 for u in applicable)
    coverage = round(100 * complete / n, 2) if n and not excluded else None
    rate = round(100 * compatible / n, 2) if n and not excluded else None
    return {'excluded': excluded, 'applicable': n, 'verified': complete, 'completely_verified': complete,
            'analysis_counts':{'D':n,'A':analyzed,'P':compatible,'F':incompatible},
            'analysis_rates':{'A_over_D':analyzed/n if n and not excluded else None,
                              'P_over_P_plus_F':compatible/(compatible+incompatible) if compatible+incompatible and not excluded else None,
                              'P_over_D':compatible/n if n and not excluded else None},
            'partially_verified': sum(u['verification'] == 'PARTIAL' for u in applicable),
            'unexecuted': sum(u['verification'] == 'NOT_EXECUTED' for u in applicable),
            'not_applicable': len(units) - n, 'compatible': compatible, 'confirmed_compatible': compatible,
            'incompatible': incompatible, 'confirmed_incompatible': incompatible, 'unknown': n - compatible - incompatible,
            'coverage_percent': coverage, 'complete_verification_coverage_percent': coverage,
            'compatibility_percent': rate, 'units': units}


def finding_check(name, findings):
    fs = list({f['id']: f for f in findings}.values())
    result = check(name, combined(f['status'] for f in fs), [e for f in fs for e in f.get('evidence', [])],
                   'Missing/unsupported check' if not fs else '', bool(fs))
    # A confirmed failure alongside unknown evidence is still partially verified.
    if any(f['status'] == 'UNKNOWN' for f in fs):
        result['verification'] = 'PARTIAL'
        result['reason_counts']=dict(Counter(coverage_reason(f) for f in fs if f['status']=='UNKNOWN'))
    return result


def coverage_reason(item):
    reason=item.get('reason_code')
    if reason=='EXPORT_INVENTORY_INCOMPLETE' and not item.get('export_inventory_guarded'):
        return 'EXPORT_COLLECTION_INCOMPLETE'
    return reason if valid_reason_code(reason) else 'OBSERVATION_REASON_UNAVAILABLE'


def missing_check_reason(dimension,name):
    if name=='inventory':return dimension.upper()+'_INVENTORY_UNAVAILABLE'
    if name=='behavior/semantic verification':return 'BEHAVIOR_NOT_VERIFIED'
    if dimension=='abi':
        if name=='DWARF type/layout ABI':return 'DWARF_EVIDENCE_MISSING'
        if name in ('collection','export inventory'):return 'EXPORT_COLLECTION_INCOMPLETE'
        return 'ABI_CONTRACT_NOT_VERIFIED'
    if dimension=='api':
        return 'PUBLIC_HEADER_NOT_OBSERVED' if name=='header availability' else 'HEADER_SEMANTICS_NOT_VERIFIED'
    if dimension=='elf':return 'ELF_METADATA_UNVERIFIED'
    return 'LOADER_EVIDENCE_MISSING' if dimension=='linking' else dimension.upper()+'_EVIDENCE_MISSING'


def gap_reasons(dimension, info, unknown_reasons=None):
    """Count incomplete required evidence, never image-controlled check names."""
    counts=Counter()
    if info['excluded']:return {}
    for unit in info['units']:
        if unit['verification'] in ('COMPLETE','NOT_APPLICABLE'):continue
        observed_checks=Counter();missing=Counter()
        for item in unit['required_checks']:
            if item['verification'] in ('COMPLETE','NOT_APPLICABLE'):continue
            reason=item.get('reason','');name=item['id']
            observed=item.get('reason_counts',{})
            if observed:observed_checks.update(observed)
            if valid_reason_code(reason):
                missing['EXPORT_COLLECTION_INCOMPLETE' if reason=='EXPORT_INVENTORY_INCOMPLETE' else reason]+=1
            elif not observed:missing[missing_check_reason(dimension,name)]+=1
        # Some observations (for example version-node loss) belong to the unit
        # but have no symbol check. Retain them even beside an unexecuted check.
        observed_unit=Counter(unknown_reasons[ident] for ident in unit.get('finding_ids',[]) if ident in (unknown_reasons or {}))
        observed=observed_checks|observed_unit
        counts.update(observed+missing or {'OBSERVATION_REASON_UNAVAILABLE':1})
    if not counts and (info.get('partially_verified') or info.get('unexecuted')):
        counts['COVERAGE_DETAIL_UNAVAILABLE']=info.get('partially_verified',0)+info.get('unexecuted',0)
    return dict(counts)


def assess_object(dim, path, obj, peer, fs, root_findings, linking_details):
    units = []
    if dim=='elf' and classified_malformed(obj):
        return [obligation(path,[check('malformed ELF','NOT_APPLICABLE')])]
    if dim == 'abi':
        layout = [f for f in fs if f['interface'] == 'DWARF type/layout ABI']
        if (obj.get('elf_runtime_role') == 'DEBUG_ONLY' or classified_malformed(obj)
                or obj.get('export_inventory_role') == 'STATIC_EXECUTABLE'):
            units.append(obligation(path + ':exports', [check('export inventory', 'NOT_APPLICABLE')]))
            units.append(obligation(path + ':type-layout', [check('malformed ELF','NOT_APPLICABLE')] if
                classified_malformed(obj) else [finding_check('DWARF type/layout ABI', layout)], layout))
            return units
        surface = [f for f in fs if f not in layout]
        identical = [f for f in surface if f.get('reason_code') == 'BYTE_IDENTICAL_OBJECT']
        if identical:
            units.append(obligation(path+':exports', [finding_check('byte-identical ELF object', identical)], surface))
            units.append(obligation(path+':type-layout', [finding_check('DWARF type/layout ABI', layout)], layout))
            return units
        complete = bool(peer and obj.get('complete') and peer.get('complete')
                        and obj.get('export_inventory_complete') is True and peer.get('export_inventory_complete') is True)
        cause=('' if complete else 'OBJECT_UNPAIRED' if peer is None else 'ELF_COLLECTION_INCOMPLETE'
               if not obj.get('complete') or not peer.get('complete') else 'EXPORT_COLLECTION_INCOMPLETE')
        checks = [check('collection', 'COMPATIBLE' if complete else 'UNKNOWN',reason=cause)]
        by_symbol = defaultdict(list)
        for f in surface: by_symbol[f['interface'].split(':', 1)[0]].append(f)
        versions = defaultdict(list)
        for s in dynamic_exports(peer or {}):
            identity = symbol_identity(s['name']); versions[(identity['base_name'], identity['version'])].append(s)
        baseline_exports = list(dynamic_exports(obj))
        by_check = {}
        for s in baseline_exports:
            identity = symbol_identity(s['name']); matches = versions[(identity['base_name'], identity['version'])]
            relevant = by_symbol[s['name']] + (by_symbol[identity['base_name']] if identity['base_name'] != s['name'] else [])
            if relevant:
                c = finding_check('export:' + s['name'], relevant)
            else:
                keys = ('type', 'binding', 'visibility') + (('size',) if s['type'] in ('OBJECT', 'TLS') else ())
                same = complete and any(all(s.get(k) == x.get(k) for k in keys) for x in matches)
                c = check('export:' + s['name'], 'COMPATIBLE' if same else 'UNKNOWN')
            if relevant:
                c['finding_ids'] = sorted({finding['id'] for finding in relevant})
            prior = by_check.get(c['id'])
            by_check[c['id']] = merge_check(prior,c,'DUPLICATE_DYNSYM_IDENTITY') if prior else c
        for c in by_check.values():
            # Per-check links are needed for merged evidence. Unit links cover singleton checks.
            if 'occurrences' not in c:
                c.pop('finding_ids', None)
            checks.append(c)
        if not baseline_exports:
            checks.append(check('export inventory', 'COMPATIBLE' if complete else 'UNKNOWN'))
        units.append(obligation(path + ':exports', checks, surface))
        units.append(obligation(path + ':type-layout', [finding_check('DWARF type/layout ABI', layout)], layout))
    elif dim == 'linking':
        if obj.get('elf_runtime_role') == 'DEBUG_ONLY' or classified_malformed(obj):
            units.append(obligation(path, [check('runtime ELF role', 'NOT_APPLICABLE',
                obj.get('evidence', []), 'Proved malformed ELF geometry' if classified_malformed(obj)
                else 'File-backed runtime contents are absent in this split debug ELF')]))
            return units
        applicable = [f for f in root_findings[path] if f.get('consumer_path', f['component']) == path]
        slots = defaultdict(list)
        for f in applicable:
            name = f.get('check_id', f['interface'])
            if linking_details is None or not (f.get('aggregated_checks') or name.startswith(('import:', 'version:', 'DT_NEEDED:', 'copy relocation:'))):
                slots[name].append(f)
        required = {'DT_NEEDED:' + n for n in obj.get('needed', [])}
        symbolic = {'import:' + s['name'] for s in obj.get('imports', [])}
        symbolic |= {'version:' + r['file'] + ':' + r['name'] for r in obj.get('version_requirements', [])}
        symbolic |= {copy_relocation_check(r) for r in obj.get('copy_relocations', [])}
        if linking_details is None:
            required |= symbolic
        else:
            symbolic |= required
            required = set()
        if obj.get('interpreter'): required.add('dynamic loader')
        required |= set(slots)
        checks = [finding_check(k, slots[k]) for k in sorted(required)]
        if linking_details is not None and symbolic:
            counts = linking_details.direct.get(path, {})
            observed = sum(counts.values())
            expected = len(symbolic)
            complete = counts.get('COMPATIBLE', 0) + counts.get('INCOMPATIBLE', 0)
            status = ('INCOMPATIBLE' if counts.get('INCOMPATIBLE') else
                      'COMPATIBLE' if complete == expected else 'UNKNOWN')
            slot = check('direct dependency and symbol requirements', status, executed=bool(observed))
            if complete != expected:
                slot['verification'] = 'PARTIAL' if observed else 'NOT_EXECUTED'
            slot.update(required_count=expected, observed_count=observed, complete_count=complete)
            checks.append(slot)
        # Closure/context completeness is independent of a single failed dependency.
        closure_findings = root_findings[path]
        checks.append(finding_check('scope/closure', closure_findings))
        units.append(obligation(path, checks, closure_findings))
    elif dim == 'performance':
        measured = bool(peer and type(obj.get('size')) is int and type(peer.get('size')) is int)
        units.append(obligation(path, [check('file size measurement', 'COMPATIBLE' if measured else 'UNKNOWN',
                                            reason='' if measured else 'File size not recorded on both sides')]))
    elif dim == 'api':
        units.append(obligation(path, [check('header availability', 'COMPATIBLE' if peer else 'UNKNOWN'),
            finding_check('semantic contract', fs)], fs))
    elif dim != 'headers':
        checks = [finding_check('observed contract', fs)]
        if dim in ('commands', 'compiler_runtime', 'kernel', 'filesystem', 'packages', 'services', 'security', 'hardware', 'network', 'ipc'):
            checks.append(check('behavior/semantic verification', reason='Inventory or metadata comparison does not prove behavior'))
        units.append(obligation(path, checks, fs))
    return units


def guarded_units(path, findings, compute, *args):
    try:
        return compute(*args)
    except Exception as exc:
        if os.environ.get('TIZEN_COMPAT_STRICT_INTERNAL') == '1':
            raise
        failed = obligation(path, [check('coverage unit', reason='COVERAGE_UNIT_FAILED')])
        failed['failure_class'] = type(exc).__name__
        failed['finding_ids'] = sorted({item['id'] for item in findings})
        failed['evidence'] = sorted({ref for item in findings for ref in item.get('evidence', [])})
        return [failed]


def assess_obligation(name, checks, findings=()):
    return [obligation(name, checks, findings)]


def coverage_report(a, b, findings, tests, matrix, config, *, linking_details=None, test_scope=None, pairing=None):
    grouped = defaultdict(list); root_findings = defaultdict(list)
    for f in findings:
        if f.get('scope') == 'TEST':
            continue
        grouped[(f['dimension'], f['component'])].append(f)
        if f['dimension'] == 'linking' and (f.get('root_consumer_image') == 'baseline' or 'baseline consumers on candidate' in f['interface']):
            for root in f.get('_root_paths', (f.get('root_consumer', f['component']),)):
                root_findings[root].append(f)
    right = {key: {o.get('path', o.get('name')): o for o in b.get(key, [])} for key in set(SECTIONS.values())}
    from .elf_pairing import peers
    elf_peers = peers(a,b,pairing)
    output = {}
    scoped_only = set()
    for dim in DIMENSIONS:
        if dim not in config['analysis']['modes']:
            output[dim] = summarize([], True); continue
        units = []
        skipped_test = False
        if dim == 'linking':
            missing = [f for f in findings if f.get('reason_code') == 'LOADER_ENV_MISSING']
            if missing:
                output[dim] = summarize(obligation(f['component'] + ':loader environment', [
                    check('loader profile', reason=f['recommended_action'])], [f]) for f in missing)
                continue
        for obj in a.get(SECTIONS.get(dim, ''), []):
            path = obj.get('path') or (obj['name'] + ':' + obj['arch'] if dim == 'packages' else obj.get('name'))
            if test_scope is not None and (test_scope.scoped(path) or test_scope.matches(obj.get('package_path'))):
                skipped_test = True
                continue
            fs = grouped[(dim, path)]
            peer = (elf_peers.get(path) if SECTIONS.get(dim)=='elf_objects' else
                    right.get(SECTIONS.get(dim), {}).get(obj.get('path', obj.get('name'))))
            units.extend(guarded_units(path, fs, assess_object, dim, path, obj, peer, fs,
                                       root_findings, linking_details))
        if dim=='elf':
            for side,manifest in (('baseline',a),('candidate',b)):
                for gap in manifest.get('elf_inventory_gaps',[]):
                    units.append(obligation(side+':'+gap['path'],[check('ELF header inventory',reason=gap['reason_code'])]))
            baseline_paths={obj.get('path') for obj in a.get('elf_objects',[])}
            for obj in b.get('elf_objects',[]):
                if (obj.get('path') not in baseline_paths and not obj.get('complete')
                        and obj.get('elf_runtime_role')!='DEBUG_ONLY' and not classified_malformed(obj)):
                    if test_scope is not None and (test_scope.scoped(obj['path']) or test_scope.matches(obj.get('package_path'))):continue
                    units.append(obligation('candidate:'+obj['path'],[check('candidate ELF collection',reason='ELF_COLLECTION_INCOMPLETE')]))
        if dim == 'headers':
            for m in (a, b):
                for e in m.get('expected_tests', []):
                    if e['kind'] == 'header':
                        units.extend(guarded_units(e['id'], (), assess_obligation, e['id'], e['checks']))
        if dim == 'runtime':
            for cell in matrix:
                checks = cell.get('required_checks') or [check('expected test manifest', reason='No v1.2 expected test manifest')]
                name = cell['compiler'] + ':' + cell['image']
                units.extend(guarded_units(name, (), assess_obligation, name, checks))
            for m in (a, b):
                for e in m.get('expected_tests', []):
                    if e.get('compiler') == 'custom':
                        units.extend(guarded_units(e['id'], (), assess_obligation, e['id'], e['checks']))
        if not units and skipped_test:
            scoped_only.add(dim)
            units = [obligation('test binaries', [check('test scope','NOT_APPLICABLE')])]
        if not units: units = [obligation('inventory/assessment unavailable', [check('inventory', reason='Applicability unknown; no complete inventory/assessment')])]
        output[dim] = summarize(units)
    output['abi']['malformed_elf_files']={side:sum(classified_malformed(o) for o in m['elf_objects'])
        for side,m in (('baseline',a),('candidate',b))}
    failures = []
    for dim, minimum in config['ci']['minimum_coverage'].items():
        info=output[dim]
        actual = info['coverage_percent']
        unrounded=100*info['completely_verified']/info['applicable'] if info['applicable'] and not info['excluded'] else None
        if dim != 'performance' and dim not in scoped_only and (unrounded is None or unrounded < minimum): failures.append({'dimension': dim, 'minimum_percent': minimum, 'actual_percent': actual})
    threshold = SEVERITIES.index(config['ci']['fail_on'])
    incompatible = [f['id'] for f in findings if f['status'] == 'INCOMPATIBLE' and SEVERITIES.index(f['severity']) <= threshold]
    # Reused stage/obligation failures may have no surviving finding row. Treat these as HIGH.
    obligation_failures = [{'dimension': dim, 'interface': u['interface'], 'severity': 'HIGH'}
                          for dim, info in output.items() for u in info['units']
                          if u['status'] == 'INCOMPATIBLE' and not u['finding_ids'] and SEVERITIES.index('HIGH') <= threshold]
    strict = config['ci']['strict'] and any(c['partially_verified'] or c['unexecuted'] or c['unknown']
                                           for dim,c in output.items() if dim != 'performance')
    gate = {'status': 'FAIL' if failures or incompatible or obligation_failures or strict else 'PASS',
            'coverage_status': 'FAIL' if failures else 'PASS', 'compatibility_status': 'FAIL' if incompatible or obligation_failures else 'PASS',
            'strict_status': 'FAIL' if strict else 'PASS', 'failures': failures,
            'compatibility_failures': incompatible, 'compatibility_obligation_failures': obligation_failures, 'thresholds': config['ci']['minimum_coverage']}
    return output, gate
