"""Static RPM header observations. Script bodies remain in collector evidence."""
from collections import Counter, defaultdict

from .core import canonical, digest, finding

WEAK = ('recommends','suggests','supplements','enhances')
SCRIPTS = ('pretrans','prein','postin','preun','postun','posttrans','verifyscript')
REASONS = ('WEAK_DEPENDENCY_CHANGED','SCRIPTLET_CHANGED','TRIGGER_CHANGED')
FIELDS = (*WEAK,'scriptlets','triggers')


def dependency_rows(tags, prefix):
    names,flags,versions = (tags.get(prefix+suffix,[]) for suffix in ('name','flags','version'))
    return sorted(({'name':name,'flags':flags[i] if i<len(flags) else '',
                    'version':versions[i] if i<len(versions) else ''} for i,name in enumerate(names)),key=canonical)


def script(body, interpreter):
    raw = body.encode('utf-8')
    return {'interpreter':interpreter,'sha256':digest(raw),'length':len(raw)}


def trigger_rows(tags):
    rows = []
    for kind in ('trigger','filetrigger','transfiletrigger'):
        names, flags, versions, indices = (tags.get(kind+suffix,[]) for suffix in ('name','flags','version','index'))
        programs, bodies = (tags.get(kind+suffix,[]) for suffix in ('scriptprog','scripts'))
        if not (len(names)==len(flags)==len(versions)==len(indices) and len(programs)==len(bodies)):
            return None
        for name,flag,version,index in zip(names,flags,versions,indices):
            if not index.isascii() or not index.isdecimal() or int(index)>=len(bodies):
                return None
            offset=int(index)
            rows.append({'kind':kind,'name':name,'flags':flag,'version':version,
                         'script':script(bodies[offset],[programs[offset]])})
    return sorted(rows,key=canonical)


def extended_fields(tags):
    scriptlets = {key:script(tags[key][0],tags.get(key+'prog',[]))
                  for key in SCRIPTS if tags.get(key)}
    return {key:dependency_rows(tags,key[:-1]) for key in WEAK} | {
        'scriptlets':scriptlets,'triggers':trigger_rows(tags)}


def compare_fields(component,left,right,evidence):
    changes = []
    def emit(label,before,after,code):
        weak = code=='WEAK_DEPENDENCY_CHANGED'
        changes.append(finding('packages',component,label,before,after,'COMPATIBLE' if weak else 'UNKNOWN',
            'INFO' if weak else 'LOW','RPM header comparison',evidence,
            action='' if weak else 'Review the script change. Install and upgrade behavior is unverified statically.',
            reason_code=code))
    for key in WEAK:
        before,after = left.get(key),right.get(key)
        if before is not None and after is not None and before!=after:
            emit(key,before,after,REASONS[0])
    before,after = left.get('scriptlets'),right.get('scriptlets')
    if before is not None and after is not None:
        for key in sorted(before.keys() | after.keys()):
            if before.get(key)!=after.get(key):
                emit('scriptlet '+key,before.get(key),after.get(key),REASONS[1])
    before,after = left.get('triggers'),right.get('triggers')
    if before is not None and after is not None and before!=after:
        emit('triggers',before,after,REASONS[2])
    return changes


def field_summary(a,b,repository,findings):
    if repository:
        maps = [{row['id']:row['package'] for row in m['repository']['archives'] if 'package' in row} for m in (a,b)]
        pairs = ((maps[0].get(p['baseline_archives'][0],{}),maps[1].get(p['candidate_archives'][0],{}))
                 for p in repository['packages'] if p['inventory_status'] in ('COMMON','VERSION_CHANGED'))
    else:
        maps = [defaultdict(list) for _ in range(2)]
        for records,manifest in zip(maps,(a,b)):
            for row in manifest.get('packages',[]):
                records[row['name'],row['arch']].append(row)
        pairs = ((maps[0][key][0],maps[1][key][0]) for key in maps[0].keys() & maps[1].keys()
                 if len(maps[0][key])==len(maps[1][key])==1)
    missing = sum(any(l.get(field) is None or r.get(field) is None for field in FIELDS) for l,r in pairs)
    counts = Counter(item.get('reason_code') for item in findings)
    return {'by_reason':{key:counts[key] for key in REASONS},'incomplete_pairs':missing,
            'coverage_note':'Extended RPM header fields were not recorded or could not be verified for some paired packages.'
            if missing else None}
