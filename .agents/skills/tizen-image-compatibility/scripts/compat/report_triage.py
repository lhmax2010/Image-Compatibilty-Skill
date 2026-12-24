"""Report projections only; observed imports do not prove runtime binding."""
from .observation import Importers, identity


def confirmed(findings):
    return (f for f in findings if f.get('status')=='INCOMPATIBLE' and
            f.get('removal_context',{}).get('observed_importers',{}).get('baseline',0)>0)


def confirmed_rows(findings,a,b):
    index=Importers(a['elf_objects'],b['elf_objects']).sides['baseline']
    for f in confirmed(findings):
        symbol=f.get('baseline')
        symbol=symbol if isinstance(symbol,dict) else {'name':str(symbol or f['interface'])}
        key=identity(symbol);paths=set(index.get(key,()))
        if key[1] is not None and '@@' in symbol.get('name',''):paths.update(index.get((key[0],None),()))
        paths.discard(f['component'])
        yield {'finding_id':f['id'],'reason_code':f.get('reason_code'),'symbol':symbol.get('name',f['interface']),
               'library':f['component'],'baseline_importer_count':f['removal_context']['observed_importers']['baseline'],
               'example_importers':sorted(paths)[:5]}
