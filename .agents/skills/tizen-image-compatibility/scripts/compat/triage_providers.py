"""Positive possible-provider observations only; not a loader or grading rule."""
from collections import defaultdict
from .observation import identity
from .elf import dynamic_exports,symbol_identity
from .requirements import Providers
from .repository_pairing import abi_key
from .profile import runtime_object

SCOPE='BASELINE_CONSUMER_NEEDED_IN_CANDIDATE_AVAILABLE_SET_NOT_RUNTIME_BINDING'
class Alternatives:
    def __init__(self,a,b,findings):
        self.consumers={o['path']:o for o in a.get('elf_objects',[]) if runtime_object(o)}
        self.providers=Providers(b.get('elf_objects',[]),symbols=False);self.symbols=defaultdict(set);self.cache={};self.imports={}
        wanted={identity(f['baseline'])[0] for f in findings if isinstance(f.get('baseline'),dict) and 'name' in f['baseline']}
        for obj in b.get('elf_objects',[]):
            if not (runtime_object(obj) and obj.get('complete') and obj.get('export_inventory_complete') is True and obj.get('soname') and all(abi_key(obj))):continue
            for row in dynamic_exports(obj):
                name,version=identity(row)
                if name not in wanted or row.get('visibility') not in ('DEFAULT','PROTECTED') or row.get('binding') not in ('GLOBAL','WEAK','UNIQUE','GNU_UNIQUE'):continue
                if row.get('section')=='UND':continue
                keys={(name,version,row.get('type'))}
                if not version or symbol_identity(row['name'])['default_version']:keys.add((name,None,row.get('type')))
                for key in keys:self.symbols[abi_key(obj),key].add((obj['soname'],obj['path']))
    def lookup(self,f,importers):
        if not importers or f.get('reason_code') not in ('EXPORT_REMOVED','DEFAULT_VERSION_LOOKUP_LOST'):return 0
        symbol=f.get('baseline')
        if not isinstance(symbol,dict) or not symbol.get('name'):return 0
        wanted=identity(symbol);kind=symbol.get('type');hits=0
        for path in importers:
            obj=self.consumers.get(path)
            if not obj or not obj.get('complete') or not all(abi_key(obj)):continue
            # Retain the baseline consumer contract when considering its candidate
            # environment. Never substitute a rebuilt consumer's changed imports.
            if path not in self.imports:self.imports[path]={identity(row) for row in (*obj.get('imports',[]),*obj.get('copy_relocations',[]))}
            actual=self.imports[path]
            requests={wanted} & actual
            if '@@' in symbol['name'] and (wanted[0],None) in actual:requests.add((wanted[0],None))
            if not requests:continue
            key=abi_key(obj),tuple(sorted(set(obj.get('needed',[]))))
            if key not in self.cache:self.cache[key]=self.providers.closure_names(*key)
            names,truncated=self.cache[key]
            if truncated:continue
            # The name graph can over-approximate search-path/namespace choices.
            # Positive hits are explicitly POSSIBLE, even with ambiguous edges.
            if all(any(soname in names and provider!=f['component'] for soname,provider in self.symbols[abi_key(obj),(name,version,kind)]) for name,version in requests):hits+=1
        return hits
