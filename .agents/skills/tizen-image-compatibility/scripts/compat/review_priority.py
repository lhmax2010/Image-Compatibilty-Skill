"""Order existing review groups without changing owner decisions or finding IDs."""
from collections import Counter, defaultdict
import tempfile

from .elf import dynamic_exports


def demangle(names, tools, directory):
    names = sorted(n for n in names if n.startswith('_Z') and '\n' not in n and '\r' not in n)
    binary = tools.path('c++filt') if tools else None
    if not binary:
        return {}, 'c++filt unavailable; all review groups are tier 3.'
    decoded = {}
    for start in range(0,len(names),2048):
        batch = names[start:start+2048]
        with tempfile.TemporaryFile(dir=directory) as stream:
            stream.write(('\n'.join(batch)+'\n').encode())
            stream.seek(0)
            result = tools.run([binary],stdin=stream,max_capture_bytes=8*1024**2,full_output=True)
        lines = result['stdout'].splitlines()
        if result['returncode'] or result.get('stdout_truncated') or len(lines)!=len(batch):
            return {}, 'Demangling incomplete; all review groups are tier 3.'
        decoded.update((n,v) for n,v in zip(batch,lines) if n!=v)
    return decoded,None


def prioritize(findings,a,b,pairs,tools,output):
    relevant = [f for f in findings if 'review' in f or (f.get('status')=='INCOMPATIBLE' and
                f.get('reason_code') in ('EXPORT_REMOVED','DEFAULT_VERSION_LOOKUP_LOST'))]
    packages = [p for m in (a,b) for k in ('packages','available_packages') for p in m.get(k,[])]
    public = {p['name'] for p in packages if any('/include/' in path for path in p.get('files',[]))}
    names_in_input = {p['name'] for p in packages}
    public.update(req['name'] for p in packages if p['name'].endswith('-devel')
                  for req in p.get('requires',[]) if req.get('name') in names_in_input and
                  req.get('name') in (p['name'][:-6],'lib'+p['name'][:-6]))
    public.update(p['name'][:-6] for p in packages if p['name'].endswith('-devel'))
    objects = {o['path']:o for o in b.get('elf_objects',[])}
    mapping = {p['component']:p['candidate_object'] for p in pairs if p.get('safe_pair')}
    candidates = {}
    originals = {}
    names = set()
    for f in relevant:
        component = f['component']
        if component not in candidates:
            obj = objects.get(mapping.get(component,component),{})
            candidates[component] = {s['name'].partition('@')[0] for s in dynamic_exports(obj)
                                    if s['name'].startswith('_Z')}
            names.update(candidates[component])
        original = f.get('review',{}).get('symbol') or f.get('baseline')
        if isinstance(original,dict):
            original = original.get('name')
        if isinstance(original,str):
            originals[f['id']] = original.partition('@')[0]
            names.add(originals[f['id']])
    decoded,note = demangle(names,tools,output)
    by_label = {}
    for component, symbols in candidates.items():
        labels = defaultdict(set)
        for symbol in symbols:
            if symbol in decoded:
                labels[decoded[symbol]].add(symbol)
        by_label[component] = labels
    groups = defaultdict(list)
    for f in relevant:
        original = originals.get(f['id'])
        replacements = sorted(by_label[f['component']].get(decoded.get(original),set())-{original})
        if replacements:
            f['mangling_change'] = {'tag':'MANGLING_CHANGED','candidate_exports':replacements}
        if row := f.get('review'):
            row['demangled'] = decoded.get(original,'')
            if replacements:
                row.update(symbol_tag='MANGLING_CHANGED',replacement_names=replacements)
            groups[row['group_review_id']].append(row)
    tiers = Counter()
    for group in groups.values():
        tier = 3
        if not note and group[0]['package'] in public:
            tier = 2 if all(r.get('symbol_tag')=='MANGLING_CHANGED' for r in group) else 1
        for r in group:
            r['priority_tier'] = tier
        tiers[tier] += 1
    return {'tier_counts':dict(tiers),'coverage_note':note}
