"""Existing SONAME/ABI available-set traversal; never actual loaded/bound evidence."""
from collections import defaultdict
from .requirements import Providers
from .repository_pairing import abi_key
from .compiler_runtime import family,families
from .elf import symbol_identity,dynamic_exports

def process(obj):
    return bool(obj and (str(obj.get('type','')).startswith('EXEC') or obj.get('interpreter') or obj.get('structure',{}).get('exec_kind') in ('PIE_EXECUTABLE','NON_PIE_EXECUTABLE','STATIC_EXECUTABLE')))

class Context:
    def __init__(self,a,b,config,repository):self.manifests=(a,b);self.config=config;self.repository=repository;self.indices={}
    def closure(self,root,index=1):
        manifest=self.manifests[index]
        if not (manifest.get('filesystem_path_inventory_complete') is True or self.repository and manifest.get('repository',{}).get('inventory_complete') is True):
            return None,'PATH_INVENTORY_INCOMPLETE'
        if not root.get('complete') or not all(abi_key(root)):return None,'ROOT_ABI_OR_INVENTORY_INCOMPLETE'
        if index not in self.indices:
            objects=manifest.get('elf_objects',[]);catalog=defaultdict(list)
            for obj in objects:
                if obj.get('soname'):catalog[abi_key(obj),obj['soname']].append(obj)
            self.indices[index]=(Providers(objects,symbols=False),catalog)
        providers,catalog=self.indices[index];abi=abi_key(root);names,truncated=providers.closure_names(abi,root.get('needed',[]))
        if truncated:return None,'CLOSURE_DEPTH_LIMIT'
        result=[root]
        for name in sorted(names):
            bucket=abi,name;objects=catalog[bucket]
            if providers.total[bucket]!=1 or providers.complete[bucket]!=1 or len(objects)!=1:return None,'PROVIDER_AMBIGUOUS_OR_INCOMPLETE'
            result.append(objects[0])
        return result,'STATIC_AVAILABLE_SET_NOT_ACTUAL_LOADING'

def runtime_families(obj):
    values=families(obj.get('needed',[]));own=family(obj.get('soname') or obj['path'])
    if own:values.add(own)
    return values

def cxx_family(obj):
    primary=family(obj.get('soname') or obj['path'])
    if primary in ('libstdcxx','libcxx'):return primary
    values=runtime_families(obj)&{'libstdcxx','libcxx'}
    return next(iter(values)) if len(values)==1 else None

def identities(row,exports=False):
    value=symbol_identity(row.get('name',''));version=value['version'] or row.get('version')
    if isinstance(version,dict):version=version.get('name')
    result={(value['base_name'],version)}
    if exports and (not version or value['default_version']):result.add((value['base_name'],None))
    return result
