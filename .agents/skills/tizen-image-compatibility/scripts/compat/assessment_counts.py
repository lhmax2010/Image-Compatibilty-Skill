"""Count attributable static gaps without changing coverage or inferring objects."""
from collections import Counter,defaultdict
from .coverage import SECTIONS,coverage_reason,gap_reasons,missing_check_reason
from .observation import valid_reason_code


def gap_counts(result,summary,manifests,excluded,reference_ids):
    """Only publish object/instance totals when every gap has a known identity.

    Named check groups are the execution/coverage keys. Required-check instance
    identities are (dimension, obligation interface, required-check id). Objects
    are distinct literal inventory paths across either image, not unique contents
    or per-side counts. Repository paths are not globally unique: omit that count.
    """
    paths={row['path'] for m in manifests for section in set(SECTIONS.values())
        for row in m.get(section,()) if isinstance(row,dict) and isinstance(row.get('path'),str) and row['path'].startswith('/')}
    path_scope=result.get('scope')=='RUNTIME_ROOTFS' and bool(paths)
    def object_path(interface):
        if not path_scope or not isinstance(interface,str):return None
        if interface in paths:return interface
        name=interface
        for side in ('baseline:','candidate:'):
            if name.startswith(side):name=name[len(side):];break
        if name in paths:return name
        for suffix in (':exports',':type-layout',':loader environment'):
            if name.endswith(suffix) and name[:-len(suffix)] in paths:return name[:-len(suffix)]
        return None
    unknown={f['id']:coverage_reason(f) for f in result.get('findings',()) if f['status']=='UNKNOWN'}
    slots=defaultdict(lambda:{'objects':set(),'checks':set(),'objects_complete':True,'checks_complete':True})
    for kind in ('execution','coverage'):
        for dimension,row in summary.get(kind,{}).get('partial_reasons',{}).items():
            wanted={code:max(0,n-excluded[dimension,code]) if kind=='coverage' else n for code,n in row.get('by_reason',{}).items()}
            wanted={code:n for code,n in wanted.items() if n>0}
            if kind!='coverage':
                for code in wanted:slots[code].update(objects_complete=False,checks_complete=False)
                continue
            totals=Counter()
            for unit in result.get('coverage',{}).get(dimension,{}).get('units',()):
                if unit.get('verification') in ('COMPLETE','NOT_APPLICABLE'):continue
                if not isinstance(unit.get('required_checks'),(list,tuple)):continue
                counts=Counter(gap_reasons(dimension,{'excluded':False,'units':[unit]},unknown))
                ignored=Counter(unknown[ident] for ident in set(unit.get('finding_ids',())) if ident in reference_ids and ident in unknown)
                counts.subtract(ignored)
                active={code:n for code,n in counts.items() if code in wanted and n>0}
                totals.update(active)
                checks=defaultdict(set)
                for check in unit.get('required_checks',()):
                    if check.get('verification') in ('COMPLETE','NOT_APPLICABLE'):continue
                    codes={c for c,n in check.get('reason_counts',{}).items() if n>0}
                    reason=check.get('reason','')
                    if valid_reason_code(reason):codes.add('EXPORT_COLLECTION_INCOMPLETE' if reason=='EXPORT_INVENTORY_INCOMPLETE' else reason)
                    elif not codes:codes.add(missing_check_reason(dimension,check['id']))
                    for code in codes:
                        if isinstance(unit.get('interface'),str) and isinstance(check.get('id'),str):checks[code].add((dimension,unit['interface'],check['id']))
                for code in active:
                    slot=slots[code];path=object_path(unit.get('interface'))
                    if path is None:slot['objects_complete']=False
                    else:slot['objects'].add(path)
                    if not checks[code] or ignored[code]:slot['checks_complete']=False
                    slot['checks'].update(checks[code])
            for code,n in wanted.items():
                if totals[code]!=n:slots[code].update(objects_complete=False,checks_complete=False)
    return {code:{'affected_required_checks':len(slot['checks']) if slot['checks_complete'] else None,
                  'deduplicated_object_paths':len(slot['objects']) if slot['objects_complete'] else None}
            for code,slot in slots.items()}
