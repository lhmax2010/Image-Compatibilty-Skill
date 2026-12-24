"""Directional compatibility: can baseline consumers use candidate interfaces?"""
from __future__ import annotations

from pathlib import Path
from collections import defaultdict
from typing import Any
from .core import DIMENSIONS, SEVERITIES, Tools, canonical, digest, finding
from .elf import elf_object_kind, duplicate_dynsym_names, dynamic_exports, symbol_identity, symbol_multimap, target_abi_matches, arm_abi, version_nodes
from .linker import dependency_checks, loader_missing
from .profile import INSTRUMENTATION_EXPORTS, instrumentation
from .debuginfo import advanced_abi
from .source import declaration_reachability, header_inventory_complete
from .elf import byte_identical, normalized_symbol_name,same_binding,export_inventory_incomplete
from .symbol_rules import classify_symbol_change
from .observation import Importers
from .test_scope import TestScope
from .package_fields import compare_fields


def index(items: list[dict[str, Any]], key: str = 'path') -> dict[str, dict[str, Any]]:
    return {str(x[key]): x for x in items}


def evidence(a: dict[str, Any], b: dict[str, Any]) -> list[str]:
    return sorted(set(a.get('evidence', []) + b.get('evidence', [])))


def virtual_alias(path: str, files: dict[str, dict[str, Any]]) -> str:
    for _ in range(40):
        if path in files and files[path].get('resolved'):
            path = files[path]['resolved']
            continue
        parts = Path(path).parts
        match = next((str(Path(*parts[:n])) for n in range(len(parts) - 1, 1, -1)
                      if files.get(str(Path(*parts[:n])), {}).get('resolved')), None)
        if not match:
            return path
        path = files[match]['resolved'].rstrip('/') + path[len(match):]
    return path


def exports(obj: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    return symbol_multimap(dynamic_exports(obj))


def runtime_requirements(obj):
    runtimes = ('libstdc++.', 'libc++.', 'libc++abi.', 'libgcc_s.', 'libunwind.', 'libclang_rt.', 'compiler-rt')
    imports = ('__cxa_throw', '__cxa_begin_catch', '__cxa_thread_atexit', '__gxx_personality',
               '_Unwind_', '_ZTI', 'pthread_cancel', 'pthread_setcancelstate')
    return {'libraries': sorted(n for n in obj.get('needed', []) if n.startswith(runtimes)),
            'imports': sorted({s['name'] for s in obj.get('imports', []) if s['name'].startswith(imports)}),
            'unwind_sections': obj.get('unwind_sections', [])}


def compare_elf(a: dict[str, Any], b: dict[str, Any], *, importers=None, dynamic_weak=False, review=None, package_for=None, test_scope=None, policy=None) -> list[dict[str, Any]]:
    if importers is None:
        importers = Importers(a['elf_objects'], b['elf_objects'])
    findings = []
    old, new = index(a['elf_objects']), index(b['elf_objects'])
    for path, obj in old.items():
        scoped = test_scope is not None and test_scope.register(path,obj.get('package_path') or path)
        if scoped and test_scope.mode == 'exclude':
            continue
        other = new.get(path)
        if obj.get('elf_runtime_role') == 'DEBUG_ONLY':
            findings.append(finding('abi',path,'dynamic export applicability',None,None,'NOT_APPLICABLE','INFO',
                                    evidence=obj.get('evidence',[]),
                                    impact='Split debug ELF remains eligible for type/layout analysis.'))
            continue
        if other and other.get('elf_runtime_role') == 'DEBUG_ONLY':
            other = None
        if not other and obj.get('soname'):
            matches = [x for x in new.values() if x.get('soname') == obj['soname'] and x.get('elf_runtime_role') != 'DEBUG_ONLY']
            if len(matches) == 1:
                other = matches[0]
        if other is None:
            findings.append(finding('abi', path, 'ELF availability', path, None, 'UNKNOWN', 'HIGH',
                impact='The baseline binary/library path is missing; aliases or replacement implementations need verification.'))
            continue
        ev = evidence(obj, other)
        if byte_identical(obj, other):
            incomplete = any(not o.get('complete') or o.get('export_inventory_complete') is not True
                             or duplicate_dynsym_names(o) for o in (obj,other))
            item = finding('abi', path, 'byte-identical ELF object', obj['sha256'], other['sha256'],
                           'IDENTICAL', 'INFO', 'SHA-256 of collected ELF bytes', ev,
                           impact='The paired ELF bytes are identical. Loader and deployment scope are evaluated separately.',
                           reason_code='BYTE_IDENTICAL_OBJECT')
            findings.append(item | {'incomplete_inventory':incomplete})
            continue
        if not obj.get('complete') or not other.get('complete'):
            findings.append(finding('abi', path, 'collection coverage', obj.get('complete'), other.get('complete'), evidence=ev))
            continue
        for key in ('class', 'endianness', 'machine', 'osabi', 'abi_version', 'type', 'soname', 'interpreter', 'rpath', 'runpath'):
            if obj.get(key) != other.get(key):
                incompatible = key in ('class', 'endianness', 'machine')
                findings.append(finding('elf' if key != 'soname' else 'linking', path, key, obj.get(key), other.get(key),
                    'INCOMPATIBLE' if incompatible else 'UNKNOWN', 'CRITICAL' if incompatible else 'HIGH', evidence=ev,
                    impact='Existing binary consumers may require a different ABI or dynamic loader.'))
        if obj.get('machine') == other.get('machine') == 'ARM':
            old_arm, new_arm = obj.get('arm_abi') or arm_abi(obj), other.get('arm_abi') or arm_abi(other)
            contradictory = old_arm.get('conflict') or new_arm.get('conflict')
            for key in ('eabi', 'float'):
                if old_arm.get(key) and new_arm.get(key) and old_arm[key] != new_arm[key]:
                    findings.append(finding('elf', path, 'ARM ' + key, old_arm[key], new_arm[key],
                                            'UNKNOWN' if contradictory else 'INCOMPATIBLE', 'CRITICAL', evidence=ev))
            before, after = obj.get('arm_inventory'), other.get('arm_inventory')
            if before != after and (before or after):
                findings.append(finding('elf', path, 'ARM ISA, TLS, relocations and unwind', before, after,
                    'UNKNOWN', 'MEDIUM', 'ARM ELF requirement inventory', ev,
                    'Observed requirements differ or are incomplete. Verify interworking, relocation and unwind on the target.'))
        findings.append(finding('elf', path, 'target ABI metadata',
            {k: obj.get(k) for k in ('class', 'machine', 'endianness', 'arm_abi')},
            {k: other.get(k) for k in ('class', 'machine', 'endianness', 'arm_abi')},
            'COMPATIBLE' if target_abi_matches(obj, other) else 'UNKNOWN', 'INFO', 'ELF target ABI metadata only', ev))
        duplicates = [duplicate_dynsym_names(item) for item in (obj,other)]
        instrumented = instrumentation(obj) != instrumentation(other)
        ambiguous = duplicates[0] | duplicates[1]
        left, right = ({name:entries[0] for name,entries in exports(item).items() if name not in ambiguous}
                       for item in (obj,other))
        old_exports_complete = obj.get('export_inventory_complete') is True and not export_inventory_incomplete(obj) and not duplicates[0]
        new_exports_complete = other.get('export_inventory_complete') is True and not export_inventory_incomplete(other) and not duplicates[1]
        if ambiguous:
            findings.append(finding('abi',path,'duplicate dynamic symbol identities',*map(sorted,duplicates),
                'UNKNOWN','HIGH','ELF dynamic symbol identity validation',ev,
                reason_code='DUPLICATE_DYNSYM_IDENTITY'))
        if not (old_exports_complete and new_exports_complete):
            findings.append(finding('abi', path, 'dynamic export collection coverage',
                obj.get('export_inventory_complete'), other.get('export_inventory_complete'), 'UNKNOWN', 'HIGH',
                'ELF dynamic export inventory completeness', ev,
                'Observed symbols remain usable evidence; an incomplete inventory cannot prove absence.'))
        export_differences_start=len(findings)
        if old_exports_complete:
            old_nodes, new_nodes = version_nodes(obj), version_nodes(other)
            for name in sorted(old_nodes.keys() - new_nodes.keys()):
                findings.append(finding('abi', path, 'version definition:' + name, old_nodes[name], None,
                    'INCOMPATIBLE' if new_exports_complete else 'UNKNOWN', 'HIGH',
                    'GNU version definition comparison', ev,
                    'A previously provided GNU version definition was not observed on the candidate.'))
        versions = {}
        defaults = {}
        for exported in right.values():
            identity = symbol_identity(exported['name'])
            versions.setdefault((identity['base_name'], identity['version']), []).append(exported)
            if identity['default_version'] or identity['version'] is None:
                defaults.setdefault(identity['base_name'], []).append(exported)
        def removal_info(symbol):
            return importers.removal(symbol,obj.get('inventory_path',obj['path']),
                                     other.get('inventory_path',other['path']))

        def review_removal(item, symbol):
            if review is not None and not scoped and old_exports_complete and new_exports_complete:
                review.grade(item,obj,package_for(path) if package_for else '',policy=policy,symbol=symbol)

        for name, symbol in left.items():
            identity = symbol_identity(name)
            # Explicit version imports accept either default or non-default definition.
            alternatives = versions.get((identity['base_name'], identity['version']), [])
            if identity['version'] is None and not alternatives:
                alternatives = defaults.get(identity['base_name'], [])
            next_symbol = right.get(name) or (alternatives[0] if alternatives else None)
            if identity['default_version']:
                default_candidates = defaults.get(identity['base_name'], [])
                if not default_candidates:
                    findings.append(finding('abi', path, identity['base_name'] + ':default lookup', name, None,
                        'INCOMPATIBLE' if new_exports_complete else 'UNKNOWN',
                        'HIGH', 'ELF default-version lookup', ev))
                    if review is not None and not scoped and old_exports_complete and new_exports_complete and elf_object_kind(obj)=='executable':
                        findings[-1]['removal_context'] = removal_info(symbol)
                        review_removal(findings[-1],symbol)
                elif normalized_symbol_name(default_candidates[0]['name']) != name:
                    findings.append(finding('abi', path, identity['base_name'] + ':default lookup', name, default_candidates[0]['name'],
                        'UNKNOWN', 'HIGH', 'ELF default-version lookup', ev) |
                        {'reason_code': 'DEFAULT_VERSION_CHANGED'})
            if next_symbol is None:
                findings.append(finding('abi', path, name, symbol, None, 'INCOMPATIBLE' if new_exports_complete else 'UNKNOWN', 'HIGH',
                    'ELF dynamic export/version comparison', ev, 'Previously linkable symbol or default symbol version is absent.' if new_exports_complete else 'Symbol not observed in an incomplete dynamic export inventory; absence is unproven.',
                    'Restore the exported ABI/version or rebuild and validate all affected consumers.', 'high') |
                    {'reason_code': 'EXPORT_REMOVED' if new_exports_complete else 'EXPORT_NOT_OBSERVED',
                     'removal_context':removal_info(symbol)})
                review_removal(findings[-1],symbol)
            else:
                if '@' not in name and symbol['name'] != next_symbol['name']:
                    findings.append(finding('abi', path, name + ':default symbol version', symbol['name'], next_symbol['name'],
                        'UNKNOWN', 'HIGH', evidence=ev, impact='Unversioned lookup now selects a different symbol version.'))
                keys = ('type', 'visibility', 'binding') + (('size',) if symbol['type'] in ('OBJECT', 'TLS') else ())
                for key in keys:
                    before, after = symbol.get(key), next_symbol.get(key)
                    if before != after and not (key=='binding' and same_binding(before,after)):
                        status,severity,reason = classify_symbol_change(key,before,after,dynamic_weak=dynamic_weak)
                        impact = ('GNU unique binding changes process-wide identity and may affect RTLD_LOCAL and dlclose.'
                                  if reason=='GNU_UNIQUE_DROPPED' else '')
                        if key=='size' and instrumented:
                            status,severity,reason = 'UNKNOWN','MEDIUM','INSTRUMENTATION_MISMATCH'
                            impact = 'Instrumentation differs across the pair and can pad data independently of its source ABI.'
                        findings.append(finding('abi',path,name+':'+key,before,after,status,severity,evidence=ev,
                                                impact=impact,reason_code=reason))
        for name in sorted(set(right) - set(left)):
            reason = 'INSTRUMENTATION_SYMBOL' if name.startswith(INSTRUMENTATION_EXPORTS) else None
            findings.append(finding('abi', path, name, None, right[name], 'COMPATIBLE' if old_exports_complete and not ambiguous else 'UNKNOWN', 'INFO', evidence=ev,
                                    impact='Additional exported interface; existing exports are compared separately.',reason_code=reason))
        if export_inventory_incomplete(obj) or export_inventory_incomplete(other):
            for item in findings[export_differences_start:]:
                if item['baseline'] is not None and item['status'] in ('INCOMPATIBLE','UNKNOWN'):
                    original={'EXPORT_NOT_OBSERVED':'EXPORT_REMOVED','VERSION_DEFINITION_NOT_OBSERVED':'VERSION_DEFINITION_REMOVED'}.get(
                        item.get('reason_code'),item.get('reason_code'))
                    item.update(status='UNKNOWN',reason_code='EXPORT_INVENTORY_INCOMPLETE',
                        scope_original_reason=original,export_inventory_guarded=True)
                    item['potential_impact']='Export inventory evidence is incomplete on at least one side; the observed difference cannot confirm an incompatible contract.'
        if obj.get('needed') != other.get('needed'):
            findings.append(finding('linking', path, 'DT_NEEDED', obj.get('needed'), other.get('needed'), 'UNKNOWN', 'MEDIUM', evidence=ev,
                impact='Runtime implementation/dependency changed; dependency availability is checked separately.') |
                {'needed_added':sorted(set(other.get('needed') or [])-set(obj.get('needed') or [])),
                 'needed_removed':sorted(set(obj.get('needed') or [])-set(other.get('needed') or []))})
        before_runtime, after_runtime = runtime_requirements(obj), runtime_requirements(other)
        if before_runtime != after_runtime and any(before_runtime[k] or after_runtime[k] for k in ('libraries', 'imports')):
            findings.append(finding('compiler_runtime', path, 'C++ runtime boundary requirements', before_runtime, after_runtime,
                'UNKNOWN', 'MEDIUM', 'ELF runtime requirement inventory', ev,
                'Runtime names, imports and unwind metadata describe observed requirements.',
                'Run cross-DSO exception, RTTI, object lifecycle, TLS and cancellation probes on the selected target.'))
        if (old_exports_complete and new_exports_complete and left == right and version_nodes(obj).keys() == version_nodes(other).keys()
                and all(obj.get(k) == other.get(k) for k in ('needed', 'soname', 'machine', 'class'))):
            findings.append(finding('abi', path, 'dynamic interface surface', 'collected ELF surface', 'same collected ELF surface',
                'IDENTICAL', 'INFO', evidence=ev, impact='Symbol-level surface matches; type/layout and behavioral coverage remain separate.'))
    return findings



def compare_api(a: dict[str, Any], b: dict[str, Any]) -> list[dict[str, Any]]:
    findings = []
    left, right = index(a['public_headers']), index(b['public_headers'])
    for path, header in left.items():
        other = right.get(path)
        if not other:
            complete = header_inventory_complete(b, path)
            findings.append(finding('api', path, 'public header', path, None, 'INCOMPATIBLE' if complete else 'UNKNOWN', 'HIGH', evidence=header.get('evidence'),
                impact='Header path absent from a complete header inventory.' if complete else 'Header not observed; incomplete header inventory cannot prove removal.'))
            continue
        ev = evidence(header, other)
        if all(header[k] == other[k] for k in ('tokens', 'macros', 'conditions', 'includes')):
            findings.append(finding('api', path, 'normalized public declarations', 'same token sequence', 'same token sequence',
                'UNKNOWN', 'INFO', 'C/C++ token normalization (lexical evidence only)', ev,
                'Tokens match; SDK, macros, target ABI and included declarations have not been semantically verified.'))
            continue
        for name in sorted(set(header['declarations']) | set(other['declarations'])):
            old, new = header['declarations'].get(name), other['declarations'].get(name)
            if old != new:
                reach = declaration_reachability(b, path, name, old) if old is not None and new is None else None
                baseline_simple = old is not None and declaration_reachability(a, path, name, old)['state'] == 'PROVEN_PRESENT'
                status = ('COMPATIBLE' if reach and baseline_simple and reach['state'] == 'PROVEN_PRESENT' else
                          'INCOMPATIBLE' if reach and baseline_simple and reach['state'] == 'PROVEN_ABSENT' else 'UNKNOWN')
                closure_evidence = [ref for h in b['public_headers'] if reach and h['path'] in reach['visited'] for ref in h.get('evidence', [])]
                item = finding('api', path, name, old, new, status, 'HIGH',
                    'lexical function declaration comparison', ev,
                    'Declaration changed; literal include closure can establish only identical plain C prototype availability. Other contexts require SDK compilation.')
                if reach:
                    item['declaration_reachability'] = reach
                    item['evidence'] = sorted(set(item['evidence'] + closure_evidence))
                    item['id'] = 'TC-' + digest(canonical({k: v for k, v in item.items() if k != 'id'}).encode())[:16]
                findings.append(item)
        for name in sorted(set(header['macros']) | set(other['macros'])):
            old, new = header['macros'].get(name), other['macros'].get(name)
            if old != new:
                findings.append(finding('api', path, '#define ' + name, old, new, 'UNKNOWN', 'MEDIUM', evidence=ev,
                    impact='Macro change may affect compiler/architecture/feature/SDK configuration: ' + ', '.join(sorted(set(header['context_hints'] + other['context_hints'])))))
        findings.append(finding('api', path, 'types, inline bodies and conditional source',
            header['body_tokens'], other['body_tokens'], 'UNKNOWN', 'MEDIUM', 'token-level C/C++ surface comparison', ev,
            'Struct/union/enum/typedef/class/template/inline differences require matching preprocessor context and semantic verification.'))
    return findings


def compare_packages(a: dict[str, Any], b: dict[str, Any]) -> list[dict[str, Any]]:
    old = defaultdict(list); new = defaultdict(list)
    # New collector metadata must not enter the legacy ambiguity finding identity.
    # Untagged legacy/operator manifests retain their original payload contract.
    for manifest,table in ((a,old),(b,new)):
        for record in manifest['packages']:
            view=({k:v for k,v in record.items() if k!='sourcerpm'}
                  if manifest.get('source_package_fields_version')==1 else record)
            table[(record['name'],record['arch'])].append(view)
    findings = []
    for key, packages in old.items():
        candidates = new.get(key, [])
        if len(packages) != 1 or len(candidates) > 1:
            findings.append(finding('packages', ':'.join(key), 'package identity', packages, candidates, 'UNKNOWN', 'HIGH', impact='Multiple installed NEVRAs require explicit identity resolution; none were overwritten.'))
            continue
        package = packages[0]
        other = candidates[0] if candidates else None
        if not other:
            findings.append(finding('packages', ':'.join(key), 'package availability', package['name'], None, 'UNKNOWN', 'HIGH',
                impact='Package may be renamed, split or replaced; check its provided interfaces and file consumers.'))
            continue
        ev = evidence(package, other)
        findings.extend(compare_fields(':'.join(key),package,other,ev))
        for field in ('epoch', 'version', 'release', 'provides', 'requires', 'conflicts', 'obsoletes', 'files'):
            if package.get(field) != other.get(field):
                release = field == 'release'
                findings.append(finding('packages', ':'.join(key), field, package.get(field), other.get(field),
                    'COMPATIBLE' if release else 'UNKNOWN', 'INFO' if release else 'MEDIUM', evidence=ev,
                    impact='Release number alone is not an interface.' if release else 'RPM metadata changed; version/dependency constraints require a target package-solver check.'))
    return findings


def compare_static(a: dict[str, Any], b: dict[str, Any], config: dict[str, Any], *, linking_details=None, review=None,
                   test_scope=None) -> list[dict[str, Any]]:
    test_scope = test_scope or TestScope(config)
    if 'repository' in a and 'repository' in b:
        from .repository import compare_repository
        return compare_repository(a,b,config,review=review,test_scope=test_scope)[1]
    test_scope.consume_manifest(a,b)
    profiles = config['loader']['environments']
    candidate = profiles.get('candidate', b.get('loader_environment')) or {}
    if review is None:
        from .weak_review import Review
        review = Review()
    from .package_analysis import Ownership
    owners = Ownership(a) if review is not None else None

    def package_for(path):
        matches = owners.lookup(path)['owners']
        return owners.records[matches[0]]['name'] if len(matches) == 1 else ''

    out = compare_elf(a, b, review=review, package_for=package_for, test_scope=test_scope, policy=config['policy'],
                      dynamic_weak=candidate.get('ld_dynamic_weak') is True) + compare_api(a, b) + compare_packages(a, b)
    if not config['analysis']['ignore_build_ids']:
        other = index(b['elf_objects'])
        for obj in a['elf_objects']:
            peer = other.get(obj['path'], {})
            if obj.get('build_id') != peer.get('build_id'):
                out.append(finding('elf', obj['path'], 'build ID (non-interface metadata)', obj.get('build_id'), peer.get('build_id'),
                    'COMPATIBLE', 'INFO', impact='Build ID differences do not establish ABI differences.'))
    if 'linking' in config['analysis']['modes']:
        profiles = config['loader']['environments']
        baseline = profiles.get('baseline', a.get('loader_environment'))
        candidate = profiles.get('candidate', b.get('loader_environment'))
        for side, profile in (('baseline', baseline), ('candidate', candidate)):
            if not profile:
                out.append(loader_missing(side))
        if candidate:
            target = b | {'loader_environment': candidate}
            out += dependency_checks(target, 'candidate', details=linking_details, test_scope=test_scope)
            if baseline:
                out += dependency_checks(target, 'baseline consumers on candidate', a['elf_objects'],
                                         consumer_manifest=a, details=linking_details, test_scope=test_scope)
    for dimension, key in [('filesystem', 'filesystem'), ('commands', 'commands'), ('services', 'services'),
        ('filesystem', 'configurations'), ('security', 'security_interfaces'), ('kernel', 'kernel'),
        ('hardware', 'hardware'), ('network', 'network'), ('packages', 'development'), ('compiler_runtime', 'runtime_libraries')]:
        old, new = index(a.get(key, [])), index(b.get(key, []))
        for path, value in old.items():
            other = new.get(path)
            if other is None:
                other = new.get(virtual_alias(path, index(b.get('filesystem', []))))
            if other is None:
                # Incomplete collection must not manufacture removals.
                missing = b.get('collection_complete') is True and not any(
                    x['component'] in (path, '*') and x['dimension'] == 'filesystem' for x in b['limitations'])
                status = 'INCOMPATIBLE' if missing and dimension == 'commands' else 'UNKNOWN'
                out.append(finding(dimension, path, key + ' availability', path, None, status, 'HIGH', evidence=value.get('evidence')))
                continue
            left = {k: v for k, v in value.items() if k not in ('evidence', 'sha256')}
            right = {k: v for k, v in other.items() if k not in ('evidence', 'sha256')}
            if left != right:
                out.append(finding(dimension, path, key, left, right, 'UNKNOWN',
                    'HIGH' if dimension == 'security' else 'MEDIUM', evidence=evidence(value, other)))
    old, new = {}, {}
    for manifest, by_name in ((a, old), (b, new)):
        for member in manifest.get('ipc', []):
            by_name.setdefault(member['name'], []).append(member)
    documents = b.get('ipc_documents')
    for name, members in old.items():
        member = members[0]
        peers = new.get(name, [])
        other = peers[0] if len(peers) == 1 else None
        if other is None or any(member.get(k) != other.get(k) for k in ('args', 'attributes')):
            known_baseline = a.get('ipc_documents', {}).get(member['path']) == 'COMPLETE'
            known_candidate = isinstance(documents, dict) and (documents.get(other['path']) == 'COMPLETE' if other else
                b.get('collection_complete') is True and all(status == 'COMPLETE' for status in documents.values()))
            complete = known_baseline and known_candidate and len(members) == 1 and len(peers) <= 1
            out.append(finding('ipc', member['path'], name, member, other, 'INCOMPATIBLE' if complete else 'UNKNOWN', 'HIGH',
                               'D-Bus introspection contract comparison', evidence(member, other or {}),
                               confidence='high' if complete else 'low'))
    if a['image'].get('os_version') != b['image'].get('os_version'):
        out.append(finding('kernel', 'image', 'OS/SDK provenance', a['image'].get('os_version'), b['image'].get('os_version'), 'UNKNOWN', 'LOW',
            impact='Environment versions differ; do not attribute all findings to GCC versus LLVM.'))
    for manifest, label in ((a, 'baseline'), (b, 'candidate')):
        for limit in manifest['limitations']:
            out.append(finding(limit['dimension'], label + ':' + limit['component'], 'coverage', None, limit['reason'], 'UNKNOWN', 'INFO',
                'capability/coverage assessment', impact=limit['reason'], action='Provide the required tool, debug information, SDK or authorized target environment.'))
        for cap in manifest.get('capabilities', []):
            out.append(finding(cap['dimension'], label, 'subsystem detection', None, cap['reason'], cap['status'], 'INFO'))
    return finalize(out, config, test_scope)



def finalize(findings: list[dict[str, Any]], config: dict[str, Any], test_scope=None) -> list[dict[str, Any]]:
    active = set(config['analysis']['modes'])
    unique = {}
    payloads = {}
    for item in findings:
        if item['dimension'] in active:
            if test_scope is not None:
                item = test_scope.apply(item)
                if item is None:
                    continue
            if item.get('reason_code') != 'TEST_BINARY_SCOPE':
                item = dict(item, severity=config['severity_overrides'].get(item['dimension'], item['severity']))
            else:
                item = dict(item)
            ident = item['id']
            payload = canonical({k: v for k, v in item.items() if k != 'occurrences'})
            if ident in unique:
                if payloads[ident] != payload:
                    raise ValueError('Conflicting finding ID: ' + ident)
                unique[ident]['occurrences'] = unique[ident].get('occurrences', 1) + item.get('occurrences', 1)
            else:
                unique[ident] = item
                payloads[ident] = payload
    return sorted(unique.values(), key=lambda x: (SEVERITIES.index(x['severity']), x['dimension'], x['component'], x['id']))
