"""Report evidence at path, content and partition granularity."""
from collections import Counter, defaultdict

from .elf import content_digest,classified_malformed


def export_coverage(objects):
    paths = complete = unidentified = 0
    groups = {};malformed=0
    for obj in objects:
        malformed+=classified_malformed(obj)
        if obj.get('elf_runtime_role') == 'DEBUG_ONLY' or obj.get('export_inventory_status') == 'NOT_APPLICABLE':
            continue
        paths += 1
        measured = obj.get('export_inventory_complete') is True
        complete += measured
        sha = content_digest(obj)
        if sha is None:
            unidentified += 1
            continue
        row = groups.setdefault(sha, [0, set()])
        row[0] += 1
        if not measured:
            row[1].add(obj.get('export_inventory_reason_code') or 'OBJECT_INCOMPLETE')
    gaps = defaultdict(list)
    for count, reasons in groups.values():
        for reason in reasons:
            gaps[reason].append(count)
    return {'malformed_elf_files':malformed,'paths':{'complete':complete,'applicable':paths},
            'unique_content':{'complete':sum(not reasons for _,reasons in groups.values()),
                              'applicable':len(groups),'paths_without_digest':unidentified,
                              'top_gap_path_counts_by_reason':{r:sorted(v,reverse=True)[:10] for r,v in gaps.items()}}}


def boot_parts(manifest):
    if manifest.get('repository') or manifest.get('package_inventory',{}).get('installed_count') is not None:
        return None
    paths = {f['path'].split('/',2)[1] for f in manifest.get('filesystem',[]) if f['path'].startswith('/')}
    objects = manifest['elf_objects']
    if (not paths or paths - {'','modules','hal','boot','lost+found'} or
            not any(o['path'].startswith(('/hal/','/modules/','/boot/')) for o in objects)
            and 'boot' not in paths):
        return None
    buckets = defaultdict(list)
    for obj in objects:
        part = 'hal' if obj['path'].startswith('/hal/') else 'modules' if obj['path'].endswith('.ko') else 'other'
        buckets[part].append(obj)
    return {p:{'elf_paths':len(buckets[p]),'export_coverage':export_coverage(buckets[p]),
               'installed_rpm':'NOT_APPLICABLE'} for p in ('hal','modules','other')}


def not_executed(reason):
    return {'status':'NOT_EXECUTED','coverage':'NOT_EXECUTED','reason':reason}


def candidate_verdict(m,config,loader_counts=None):
    from .elf import duplicate_dynsym_names
    from .profile import runtime_object
    from .packed_rows import PackedRows
    from .requirements import Providers, abi_key, obligations, image_inventory_complete
    from .test_scope import TestScope
    if 'linking' not in config['analysis']['modes']:
        return not_executed('Linking checks were disabled.')
    if boot_parts(m) is not None:
        return not_executed('Boot partitions omit the candidate system provider set.')
    repo = m.get('repository')
    objects = m['elf_objects']
    if not repo and config['loader']['environments'].get('candidate',m.get('loader_environment')):
        counts = loader_counts or {}
        summary = Counter(satisfied=counts.get('COMPATIBLE',0),failed=counts.get('INCOMPATIBLE',0),
                          unknown=counts.get('UNKNOWN',0))
        model = 'STATIC_LOADER_ENVIRONMENT'
        complete = image_inventory_complete(m)
    else:
        if repo and repo.get('scope')!='RPM_REPOSITORY_PAYLOAD':
            return not_executed('Repository payload inspection was not requested.')
        if repo:
            from .repository import complete_payload
            complete = complete_payload(repo,objects)
        else:
            complete = image_inventory_complete(m)
        model = 'RPM_AVAILABLE_SET' if repo else 'IMAGE_AVAILABLE_SET'
        providers = Providers(objects)
        summary = Counter(satisfied=0, failed=0, unknown=0)
        evaluated = 0
        scoped = TestScope(config)
        for o in objects:
            if not runtime_object(o) or (scoped.mode=='exclude' and scoped.matches(o.get('package_path') or o['path'])):
                continue
            abi = abi_key(o)
            if not (o.get('complete') and o.get('resolution_metadata_complete') and o.get('export_inventory_complete')
                    and all(abi) and isinstance(o.get('imports'),(list,PackedRows)) and not duplicate_dynsym_names(o)):
                summary['unknown'] += 1
                continue
            for req in obligations(o):
                evaluated += 1
                state = providers.evaluate(abi,o.get('needed',[]),req)
                weak = req[0]!='COPY_RELOCATION' and req[-1]
                if state=='SATISFIED':
                    summary['satisfied'] += 1
                elif complete and not weak and state in ('MISSING','SIZE_MISMATCH','NO_PROVIDER') and req[0]!='UNVERSIONED_IMPORT':
                    summary['failed'] += 1
                else:
                    summary['unknown'] += 1
        if not evaluated:
            return not_executed('No candidate requirements could be evaluated from the collected inventories.')
    if not sum(summary.values()):
        return not_executed('No applicable candidate requirements were evaluated.')
    partial = summary['unknown'] or not complete
    return {'scope':model,'coverage':'PARTIAL' if partial else 'COMPLETE',**summary,
            'status':'FAILED' if summary['failed'] else 'UNKNOWN' if partial else 'SATISFIED'}


def prebuilt_export_findings(result):
    codes = {'EXPORT_REMOVED','DEFAULT_VERSION_LOOKUP_LOST','VERSION_DEFINITION_REMOVED',
             'DATA_SIZE_DECREASED','DATA_SIZE_INCREASED','GNU_UNIQUE_DROPPED','TLS_KIND_CHANGED','KIND_CHANGED'}
    return [f for f in result['findings'] if f['dimension']=='abi' and f.get('reason_code') in codes
               and f['status']=='INCOMPATIBLE' and f.get('scope')!='TEST'] if result['findings'] else []


def prebuilt_verdict(result,stats,config):
    measured = [stats[side]['export_coverage']['paths'] for side in ('baseline','candidate')]
    if 'abi' not in config['analysis']['modes'] or not all(s['complete'] for s in measured):
        return not_executed('Two measured export inventories are required for the prebuilt comparison.')
    changes=prebuilt_export_findings(result)
    # The three explicitly admitted structural rules are not export removals.
    # Keep their population separate so importer/export statistics retain meaning.
    structured = Counter(f['reason_code'] for f in result['findings']
        if f.get('analysis_origin') == 'structured_analysis_v1_4'
        and f.get('status') == 'INCOMPATIBLE' and f.get('scope') != 'TEST'
        and f.get('reason_code') in {'PT_LOAD_PAGE_SIZE_UNSUPPORTED',
            'LOADER_RELOCATION_UNSUPPORTED', 'ARM_ABI_REPRESENTATION_CHANGED'})
    extra = ({'confirmed_structured_contract_failures':sum(structured.values()),
              'structured_contract_failures_by_reason':dict(sorted(structured.items()))}
             if structured else {})
    pending = result.get('review',{}).get('groups_pending',0)
    partial = any(s['complete']<s['applicable'] for s in measured)
    return {'status':'RISK_OBSERVED' if changes or structured else 'REVIEW_REQUIRED' if pending else
            'UNKNOWN' if partial else 'NO_CONFIRMED_EXPORT_RISK','coverage':'PARTIAL' if partial else 'COMPLETE',
            **extra, 'incompatible_exports':len(changes),'pending_review_groups':pending,
            'with_observed_baseline_importers':sum(bool(f.get('removal_context',{}).get(
                'observed_importers',{}).get('baseline')) for f in changes),
            'importer_population':'CONFIRMED_NON_TEST_PREBUILT_EXPORT_RISKS',
            'test_scope_findings':sum(f.get('scope')=='TEST' for f in result['findings'])}
