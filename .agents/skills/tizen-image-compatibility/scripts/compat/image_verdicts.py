"""Report evidence at path, content and partition granularity."""
from collections import Counter, defaultdict

from .elf import content_digest


def export_coverage(objects):
    paths = complete = unidentified = 0
    groups = {}
    for obj in objects:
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
    return {'paths':{'complete':complete,'applicable':paths},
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
