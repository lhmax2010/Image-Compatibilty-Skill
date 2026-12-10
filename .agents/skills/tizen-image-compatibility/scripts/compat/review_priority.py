"""Order existing review groups without changing owner decisions or finding IDs."""
from collections import Counter, defaultdict
import tempfile
import os
from pathlib import Path
import re

from .elf import dynamic_exports



def _host_demangler_elf(path):
    import platform
    try:
        with open(path,'rb') as stream:header=stream.read(20)
        machine=int.from_bytes(header[18:20],'little' if len(header)>5 and header[5]==1 else 'big')
        return len(header)==20 and header[:4]==b'\x7fELF' and machine=={
            'x86_64':62,'aarch64':183,'armv7l':40,'i686':3}.get(platform.machine())
    except OSError:return False


def checked_demangler(tools,path):
    """Never invoke a script or target-architecture candidate, including --version."""
    from .core import hash_file
    if not path:return {'status':'NOT_EXECUTED','reason_codes':['TOOL_UNAVAILABLE']}
    if not _host_demangler_elf(path):
        return {'status':'NOT_EXECUTED','reason_codes':['DEMANGLER_NOT_HOST_ELF']}
    try:
        sha=hash_file(Path(path));reply=tools.run([path,'--version'],max_capture_bytes=8192)
        text=reply['stdout'];llvm=re.search(r'\bLLVM version (\d+(?:\.\d+)*)',text)
        gnu=re.search(r'GNU[^\n]*?(\d+\.\d+(?:\.\d+)*)\b',text)
        valid=(llvm and int(llvm[1].split('.')[0])>=14) or gnu
        if (not valid or reply['returncode'] or reply.get('error') or reply.get('stdout_truncated')
                or reply.get('stderr_truncated') or hash_file(Path(path))!=sha):
            return {'status':'NOT_EXECUTED','reason_codes':['DEMANGLER_VERSION_UNVERIFIED']}
        return dict(status='COMPLETE',path=path,sha256=sha,version=(llvm or gnu)[0],reason_codes=[])
    except OSError:return {'status':'NOT_EXECUTED','reason_codes':['DEMANGLER_UNREADABLE']}


def _demangler_discovery_paths(tools):
    import glob
    versions=set()
    for directory in os.get_exec_path():
        try:
            versions.update(p.name for p in Path(directory or '.').glob('llvm-cxxfilt-*')
                            if re.fullmatch(r'llvm-cxxfilt-[0-9]+',p.name))
        except OSError:continue
    return [tools.path(n) for n in sorted(versions,key=lambda n:int(n.rsplit('-',1)[1]),reverse=True)]+sorted(glob.glob('/usr/lib/llvm-*/bin/llvm-cxxfilt'))


def select_demangler(tools):
    if tools is None:return None
    config=tools.config['tools'];explicit=next((k for k in ('demangler','llvm-cxxfilt','c++filt') if k in config),None)
    first=tools.path(explicit or 'llvm-cxxfilt');result=checked_demangler(tools,first)
    source='EXPLICIT' if explicit else 'DEFAULT';rejected=Counter()
    if result['status']!='COMPLETE':
        rejected.update(result['reason_codes'])
        if not explicit:
            seen={str(Path(first).resolve()) if first else None};valid=[]
            for candidate in _demangler_discovery_paths(tools):
                key=str(Path(candidate).resolve()) if candidate else None
                if key in seen:continue
                seen.add(key);checked=checked_demangler(tools,candidate)
                if checked['status']=='COMPLETE':
                    match=re.search(r'LLVM version (\d+(?:\.\d+)*)',checked['version'])
                    if match:valid.append((tuple(map(int,match[1].split('.'))),candidate,checked))
                    else:rejected['DEMANGLER_VERSION_UNVERIFIED']+=1
                else:rejected.update(checked['reason_codes'])
            if valid:result=max(valid,key=lambda v:(v[0],v[1]))[2];source='DISCOVERED'
            else:
                result=checked_demangler(tools,tools.path('c++filt'));source='DISCOVERED'
                if result['status']!='COMPLETE':rejected.update(result['reason_codes'])
    result=result|{'source':source,'rejected_candidates_by_reason':dict(sorted(rejected.items()))}
    tools.demangler_selection=result
    return result.get('path')


def fallback_demangler(tools, primary):
    def admit(candidate,source):
        checked=checked_demangler(tools,candidate)
        tools.demangler_fallback_selection=checked|{'source':source,
            'rejected_candidates_by_reason':dict(Counter(checked.get('reason_codes',[])))}
        return candidate if checked['status']=='COMPLETE' and candidate and Path(candidate).resolve()!=Path(primary).resolve() else None
    if 'demangler_fallback' in tools.config['tools']:
        candidate=tools.path('demangler_fallback')
        return admit(candidate,'EXPLICIT')
    if 'llvm' in Path(primary).name:
        candidate=tools.path('c++filt')
        return admit(candidate,'DISCOVERED')
    config={'tools':{k:v for k,v in tools.config['tools'].items() if k not in ('demangler','c++filt')}}
    class LLVMTools:
        def path(self,name):return None if name=='c++filt' else tools.path(name)
        def run(self,*a,**kw):return tools.run(*a,**kw)
    chooser=LLVMTools();chooser.config=config
    candidate=select_demangler(chooser)
    tools.demangler_fallback_selection=chooser.demangler_selection
    return candidate if candidate and Path(candidate).resolve()!=Path(primary).resolve() else None


def decode_batch(names, binary, tools, directory):
    info=dict(path=binary,version=[],status='NOT_EXECUTED',names=len(names),decoded_names=0)
    version = tools.run([binary,'--version'],max_capture_bytes=8192)
    info['version'] = version['stdout'].strip().splitlines()[:6]
    info['version_status'] = ('UNKNOWN' if version['returncode'] or version.get('stdout_truncated')
                              or version.get('stderr_truncated') else 'COMPLETE')
    decoded = {}
    for start in range(0,len(names),2048):
        batch = names[start:start+2048]
        with tempfile.TemporaryFile(dir=directory) as stream:
            stream.write(('\n'.join(batch)+'\n').encode())
            stream.seek(0)
            result = tools.run([binary],stdin=stream,max_capture_bytes=8*1024**2,full_output=True)
        lines = result['stdout'].splitlines()
        if (result['returncode'] or result.get('error') or result.get('stdout_truncated')
                or result.get('stderr_truncated') or len(lines)!=len(batch) or any(not line.strip() for line in lines)):
            info['status']='FAILED'
            return {},info
        decoded.update((n,v) for n,v in zip(batch,lines) if n!=v)
    info.update(status='COMPLETE',decoded_names=len(decoded))
    return decoded,info


def demangle(names, tools, directory):
    names=sorted(n for n in set(names) if n.startswith('_Z') and '\n' not in n and '\r' not in n)
    binary=select_demangler(tools)
    info=dict(path=binary,version=[],status='NOT_EXECUTED',names=len(names),undemangled_names=len(names),selection=getattr(tools,'demangler_selection',{}))
    if tools is not None:tools.review_demangler=info
    if not binary:return {},'Demangler unavailable; all review groups are tier 3.'
    decoded,primary=decode_batch(names,binary,tools,directory)
    info.update(primary)
    if primary['status']=='FAILED':
        return {},'Demangling incomplete; all review groups are tier 3.'
    remaining=[name for name in names if name not in decoded]
    info['primary_undemangled_names']=len(remaining)
    fallback=fallback_demangler(tools,binary)
    info['fallback']=dict(path=fallback,version=[],status='NOT_NEEDED' if not remaining else 'UNAVAILABLE',
                          names=len(remaining),decoded_names=0)
    if remaining and fallback:
        extra,secondary=decode_batch(remaining,fallback,tools,directory)
        info['fallback']=secondary
        if secondary['status']=='COMPLETE':decoded.update(extra)
    info['fallback']['selection']=getattr(tools,'demangler_fallback_selection',{})
    info['undemangled_names']=len(names)-len(decoded)
    info['status'] = 'PARTIAL' if info['undemangled_names'] else 'COMPLETE'
    identity=binary+(' and '+fallback if remaining and fallback else '')
    note = (f"{info['undemangled_names']} names could not be demangled by {identity}; "
            "MANGLING_CHANGED may be incomplete. Install llvm-cxxfilt for full coverage."
            if info['undemangled_names'] else None)
    return decoded,note



def template_key(text):
    """Remove only a function's own template arguments, retaining its signature."""
    if not text or 'operator' in text:
        return None
    depth = 0
    for end, char in enumerate(text):
        if char == '<':
            depth += 1
        elif char == '>':
            depth -= 1
            if depth < 0:
                return None
        elif char == '(' and depth == 0:
            prefix = text[:end].rstrip()
            if not prefix.endswith('>'):
                return None
            depth = 0
            for start in range(len(prefix)-1, -1, -1):
                if prefix[start] == '>':
                    depth += 1
                elif prefix[start] == '<':
                    depth -= 1
                    if depth == 0:
                        return prefix[:start] + text[end:]
            return None
    return None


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
    info = getattr(tools,'review_demangler',{}) if tools is not None else {}
    if info.get('status') in ('COMPLETE','PARTIAL'):
        candidate_names = set().union(*candidates.values()) if candidates else set()
        info['undemangled_candidate_names'] = len(candidate_names - decoded.keys())
        info['undemangled_removed_names'] = len({n for n in originals.values() if n.startswith('_Z') and '\n' not in n and '\r' not in n} - decoded.keys())
    by_label = {}
    by_template = {}
    for component, symbols in candidates.items():
        labels = defaultdict(set)
        templates = defaultdict(set)
        for symbol in symbols:
            if symbol in decoded:
                labels[decoded[symbol]].add(symbol)
                if key := template_key(decoded[symbol]):
                    templates[key].add(symbol)
        by_label[component] = labels
        by_template[component] = templates
    groups = defaultdict(list)
    for f in relevant:
        original = originals.get(f['id'])
        replacements = sorted(by_label[f['component']].get(decoded.get(original),set())-{original})
        match = 'exact'
        if not replacements and (key := template_key(decoded.get(original))):
            replacements = sorted(by_template[f['component']].get(key,set())-{original})
            match = 'template_args'
        if replacements:
            f['mangling_change'] = {'tag':'MANGLING_CHANGED','match':match,'candidate_exports':replacements}
        if row := f.get('review'):
            row['demangled'] = decoded.get(original,'')
            if replacements:
                row.update(symbol_tag='MANGLING_CHANGED',replacement_names=replacements,match=match)
            groups[row['group_review_id']].append(row)
    tiers = Counter()
    for group in groups.values():
        tier = 3
        if decoded and all(r.get('demangled') for r in group) and group[0]['package'] in public:
            tier = 2 if all(r.get('symbol_tag')=='MANGLING_CHANGED' for r in group) else 1
        for r in group:
            r['priority_tier'] = tier
        tiers[tier] += 1
    identity = ('Demangler: ' + str(info['path']) + ' — ' + ' / '.join(info['version'])
                if info.get('path') else 'Demangler unavailable')
    if fallback:=info.get('fallback',{}):
        if fallback.get('path') and fallback.get('names'):
            identity+='; fallback: '+fallback['path']+' — '+' / '.join(fallback.get('version',[]))
    return {'tier_counts':dict(tiers),'coverage_note':note,'demangler':info,
            'priority_note': identity + ('. '+note if note else '')}
