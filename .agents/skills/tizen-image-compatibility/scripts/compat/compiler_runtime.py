"""Direct runtime dependencies and evidence-backed mixed-family observations."""
from collections import Counter, defaultdict
from pathlib import PurePosixPath
import re

from .core import finding
from .linker import dependency_checks
from .profile import runtime_object
from .report_io import csv_rows
from .repository_pairing import abi_key
from .requirements import Providers
from .resources import SIDES, package_sources, paired_objects

PREFIX = {'libgcc_s':'libgcc_s','libstdc++':'libstdcxx','libc++':'libcxx','libc++abi':'libcxx',
          'libunwind':'libunwind','libatomic':'libatomic','libgomp':'openmp','libomp':'openmp',
          'libasan':'sanitizer','libubsan':'sanitizer','libtsan':'sanitizer','liblsan':'sanitizer'}
FAMILIES = ('libgcc_s','libstdcxx','libcxx','libunwind','libatomic','openmp','compiler_rt','sanitizer')
MIXED = {'MIXED_CXX_RUNTIME':{'libstdcxx','libcxx'}, 'MIXED_UNWINDER':{'libgcc_s','libunwind'}}
FILE = 'compiler-runtime.csv'


def family(soname):
    name = PurePosixPath(soname).name
    if name.startswith('libclang_rt.'):
        return 'sanitizer' if 'san' in name.split('.so',1)[0] else 'compiler_rt'
    stem = name.split('.so',1)[0]
    return PREFIX.get(stem) if name == stem or re.fullmatch(re.escape(stem)+r'\.so(?:\..+)?',name) else None


def families(names):
    return {code for name in names if (code:=family(name))}


def available_scopes(objects, complete):
    if not complete:
        return {}
    providers = Providers(objects,symbols=False)
    scopes,cache = {},{}
    for obj in objects:
        abi = abi_key(obj)
        if not (obj.get('complete') and obj.get('export_inventory_complete') is True and all(abi)):
            continue
        key = abi,tuple(sorted(set(obj.get('needed',()))))
        if key not in cache:
            names,truncated = providers.closure_names(*key)
            cache[key] = names if not truncated and all(providers.total[abi,n]==providers.complete[abi,n]==1
                                                         for n in names) else None
        if cache[key] is not None:
            scopes[obj['path']] = cache[key]
    return scopes


def runtime_summary(a,b,config,repository,test_scope,*,pairing=None):
    if 'compiler_runtime' not in config['analysis']['modes']:
        return {},[],[]
    objects = [{o['path']:o for o in m['elf_objects'] if runtime_object(o)
                and not (test_scope.mode=='exclude' and test_scope.matches(o.get('package_path') or o['path']))}
               for m in (a,b)]
    owners = [package_sources(m)[0] for m in (a,b)]
    direct, scoped, gaps = [],[],{}
    data = {code:{'baseline_objects':0,'candidate_objects':0,'baseline_packages':0,'candidate_packages':0,
                  'gained_objects':0,'dropped_objects':0} for code in FAMILIES}
    mixed = {code:{'baseline':0,'candidate':0,'already_on_baseline':0} for code in MIXED}
    for index,(side,manifest,items) in enumerate(zip(SIDES,(a,b),objects)):
        mapping = {path:families(o.get('needed',())) for path,o in items.items()}
        direct.append(mapping)
        packages = defaultdict(set)
        for path,codes in mapping.items():
            for code in codes:
                data[code][side+'_objects'] += 1
                if package := owners[index].get(path):
                    packages[code].add(package)
        for code in FAMILIES:
            data[code][side+'_packages'] = len(packages[code])
        if repository:
            closure = available_scopes(list(items.values()), bool(manifest['repository'].get('inventory_complete')
                and manifest['repository'].get('scope')=='RPM_REPOSITORY_PAYLOAD'
                and all(row['extraction_status']=='COMPLETE' for row in manifest['repository']['archives'])))
        else:
            closure = {}
            profile = config['loader']['environments'].get(side,manifest.get('loader_environment'))
            if not profile:
                # Verify closure only within the observed image set. Unrelated unreadable
                # files cannot establish or refute the presence of these observed edges.
                closure = available_scopes(list(items.values()),
                                           manifest.get('filesystem_path_inventory_complete') is True)
            if profile:
                dependency_checks(manifest | {'loader_environment':profile},side,test_scope=test_scope,runtime_scopes=closure)
        scoped.append({path:{code for code,members in MIXED.items() if members <= families(names)}
                       for path,names in closure.items() if path in items})
        gaps[side] = {'objects':len(items),'verified':len(scoped[index]),'incomplete':len(items)-len(scoped[index])}
        if not repository:
            gaps[side]['scope'] = 'STATIC_LOADER_ENVIRONMENT' if profile else 'IMAGE_AVAILABLE_SET'
        for codes in scoped[index].values():
            for code in codes:
                mixed[code][side] += 1

    findings, transition_rows = [],[]
    transitions = Counter()
    for component,left,right in paired_objects(a,b,repository,pairing=pairing):
        old = left['path'] if left else None
        new = right['path'] if right else None
        if old in direct[0] and new in direct[1] and left.get('complete') and right.get('complete'):
            lost,gained = direct[0][old]-direct[1][new],direct[1][new]-direct[0][old]
            for code in lost:
                data[code]['dropped_objects'] += 1
            for code in gained:
                data[code]['gained_objects'] += 1
            for previous in sorted(lost):
                for current in sorted(gained):
                    transition = previous+'→'+current
                    transitions[transition] += 1
                    transition_rows.append({'row_type':'transition','transition':transition,'component':component})
        for code in sorted(scoped[1].get(new,())):
            existed = code in scoped[0].get(old,())
            mixed[code]['already_on_baseline'] += existed
            findings.append(finding('compiler_runtime',component,
                'mixed C++ runtimes' if code=='MIXED_CXX_RUNTIME' else 'mixed unwind runtimes',
                existed if old in scoped[0] else None, sorted(MIXED[code]),'UNKNOWN','MEDIUM',
                'static provider closure',right.get('resolution_metadata_evidence') or right.get('evidence'),
                action='Review runtime boundaries and verify mixed-runtime behavior on an authorized target.',
                reason_code=code))
    summary = {'families':data,'transitions':dict(sorted(transitions.items())),'mixed':mixed,'closure':gaps,
               'scope':('RPM_AVAILABLE_SET' if repository else gaps['baseline']['scope']
                        if gaps['baseline']['scope'] == gaps['candidate']['scope'] else 'MIXED_SCOPES')}
    return summary,[{'row_type':'family','family':code}|row for code,row in data.items()]+transition_rows,findings


def write_runtime_csv(output,rows):
    csv_rows(output/FILE,('row_type','family','baseline_objects','candidate_objects','baseline_packages',
                         'candidate_packages','gained_objects','dropped_objects','transition','component'),rows)
