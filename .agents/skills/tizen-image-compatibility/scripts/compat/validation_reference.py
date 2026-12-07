"""Count-only finding-ID transitions; stream CSV/JSON, keep joins in private work."""
from collections import Counter
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import tempfile

from .core import hash_file
from .core import STATUSES
from .observation import valid_reason_code
from .report_io import csv_reader,manifest_path,ReportStream


class AttributionError(ValueError):
    pass


def code(value):
    return value if valid_reason_code(value) else 'UNSPECIFIED'


def findings(db,root,table,hashes):
    path=root/'findings.csv'
    if path.is_symlink() or not path.is_file():raise AttributionError('FINDINGS_UNREADABLE')
    before=hash_file(path)
    db.execute('CREATE TABLE '+table+'(id TEXT PRIMARY KEY,status TEXT,reason TEXT,component TEXT)')
    with path.open(newline='') as stream:
        reader=csv_reader(stream)
        if not {'id','status','reason_code','component'}<=set(reader.fieldnames or ()):
            raise AttributionError('FINDINGS_COLUMNS_MISSING')
        for ordinal,row in enumerate(reader):
            if not row.get('id') or row.get('status') not in STATUSES or row.get(None):raise AttributionError('FINDING_ROW_INVALID')
            component=row.get('component') or ''
            if len(component)>1 and component.startswith("'") and component[1] in '=+-@\t\r':component=component[1:]
            try:db.execute('INSERT INTO '+table+' VALUES(?,?,?,?)',(row['id'],row['status'],code(row['reason_code']),component))
            except sqlite3.IntegrityError as exc:raise AttributionError('DUPLICATE_FINDING_ID') from exc
            if ordinal%4096==0 and shutil.disk_usage(Path(db.execute('PRAGMA database_list').fetchone()[2]).parent).free<64*1024**2:
                raise AttributionError('ATTRIBUTION_STORAGE_LIMIT')
    if hash_file(path)!=before:raise AttributionError('REFERENCE_INPUT_CHANGED')
    hashes[table+'_findings']=before


def inventories(root,label,components,hashes,errors):
    result={}
    # Consume every large manifest array one record at a time, including SDK arrays.
    names=('elf_objects','filesystem','packages','public_headers','configurations','commands','services','hardware',
        'network','security_interfaces','available_packages','kernel','ipc','runtime_libraries','development',
        'test_results','expected_tests','sdk_headers','limitations','capabilities')
    arrays={(name,) for name in names}|{('sdk_package_manifest',name) for name in names}
    for side in ('baseline','candidate'):
        rows={};duplicates=set();path=manifest_path(root/(side+'-manifest.json'))
        try:
            if path.is_symlink() or not path.is_file():raise AttributionError('MANIFEST_UNREADABLE')
            before=hash_file(path)
            def record(parts,obj):
                if parts!=('elf_objects',):return
                name=obj.get('path')
                if name not in components:return
                if name in rows:duplicates.add(name)
                status=obj.get('export_inventory_status') or ('COMPLETE' if obj.get('export_inventory_complete') is True else 'UNKNOWN')
                if status not in ('COMPLETE','NOT_APPLICABLE'):status='UNKNOWN'
                rows[name]={'status':status,'reason_code':code(obj.get('export_inventory_reason_code'))}
            metadata,stream_hash=ReportStream(path,arrays,{('sdk_package_manifest',)},record).read()
            if 'elf_objects' not in metadata:raise AttributionError('MANIFEST_OBJECTS_MISSING')
            if stream_hash!=before or hash_file(path)!=before:raise AttributionError('REFERENCE_INPUT_CHANGED')
            hashes[label+'_'+side+'_manifest']=before
            for name in duplicates:rows[name]={'status':'UNKNOWN','reason_code':'OBJECT_IDENTITY_AMBIGUOUS'}
            result[side]={'complete':True,'rows':rows}
        except Exception as exc:
            reason=str(exc) if isinstance(exc,AttributionError) else 'MANIFEST_UNREADABLE'
            errors[code(reason)]+=1
            result[side]={'complete':False,'rows':{}}
    return result


def object_inventory(catalog,component):
    return {side:entry['rows'].get(component,{'status':'NOT_PRESENT' if entry['complete'] else 'UNKNOWN',
        'reason_code':'OBJECT_NOT_PRESENT' if entry['complete'] else 'MANIFEST_UNREADABLE'}) for side,entry in catalog.items()}


def attribute(reference,current,work):
    """Optional attribution failure never blocks the actual image comparison."""
    output={'component_attribution':'PARTIAL','source_hashes':{},'reason_counts':{}}
    errors=Counter();hashes=output['source_hashes']
    directions=('no_longer_incompatible','new_incompatible')
    for key in directions:output[key]={'count':None,'by_reason':{},'objects':[],'status':'UNAVAILABLE'}
    try:
        roots=[Path(reference),Path(current)]
        if any(root.is_symlink() or not root.is_dir() for root in roots):raise AttributionError('REPORT_UNREADABLE')
        with tempfile.TemporaryDirectory(prefix='.reference-attribution-',dir=work) as scratch:
            with closing(sqlite3.connect(Path(scratch)/'identities.sqlite')) as db:
                db.execute('PRAGMA cache_size=-8192')
                db.execute('PRAGMA temp_store=MEMORY')  # No ORDER/GROUP sort or SQLite temp-file path is needed.
                findings(db,roots[0],'reference',hashes);findings(db,roots[1],'current',hashes)
                if db.execute('SELECT 1 FROM reference a JOIN current b ON a.id=b.id WHERE a.component!=b.component LIMIT 1').fetchone():
                    raise AttributionError('FINDING_ID_COMPONENT_MISMATCH')
                transitions={};components=set()
                for direction,left,right in zip(directions,('reference','current'),('current','reference')):
                    groups={};total=Counter();states=Counter()
                    query=('SELECT a.reason,a.component,b.status FROM '+left+' a LEFT JOIN '+right+
                           " b ON a.id=b.id WHERE a.status='INCOMPATIBLE' AND (b.status IS NULL OR b.status!='INCOMPATIBLE')")
                    for reason,component,peer in db.execute(query):
                        state='ABSENT' if peer is None else 'NOT_INCOMPATIBLE'
                        row=groups.setdefault(component,{'by_reason':Counter(),'counterpart_status':Counter()})
                        row['by_reason'][reason]+=1;row['counterpart_status'][state]+=1
                        total[reason]+=1;states[state]+=1;components.add(component)
                    transitions[direction]=groups
                    output[direction].update(count=sum(total.values()),by_reason=dict(total),counterpart_status=dict(states),
                        status='OBSERVED_FINDING_ID_TRANSITIONS',unattributed_findings=0)
                catalogs=[inventories(root,label,components,hashes,errors) for root,label in zip(roots,('reference','current'))]
                indices={component:i+1 for i,component in enumerate(sorted(components))}
                for direction in directions:
                    for component,row in sorted(transitions[direction].items()):
                        before,after=(object_inventory(catalog,component) for catalog in catalogs)
                        identified=bool(component) and any(component in item['rows'] for catalog in catalogs for item in catalog.values())
                        verified=(identified and all(item['complete'] for catalog in catalogs for item in catalog.values())
                            and not any(entry['reason_code']=='OBJECT_IDENTITY_AMBIGUOUS' for inv in (before,after) for entry in inv.values()))
                        count=sum(row['by_reason'].values())
                        if not verified:
                            output[direction]['unattributed_findings']+=count
                            errors['OBJECT_ATTRIBUTION_INCOMPLETE']+=count
                        output[direction]['objects'].append({'object_index':indices[component],'count':count,
                            'by_reason':dict(row['by_reason']),'counterpart_status':dict(row['counterpart_status']),
                            'reference_inventory':before,'current_inventory':after,'attribution':'VERIFIED' if verified else 'PARTIAL'})
                # Recheck the whole observed snapshot after the join and reads,
                # not just each individual reader's before/after window.
                for root,label in zip(roots,('reference','current')):
                    observed={label+'_findings':root/'findings.csv'}|{
                        label+'_'+side+'_manifest':manifest_path(root/(side+'-manifest.json')) for side in ('baseline','candidate')}
                    for key,path in observed.items():
                        if key in hashes and (path.is_symlink() or hash_file(path)!=hashes[key]):
                            raise AttributionError('REFERENCE_INPUT_CHANGED')
                if not errors:output['component_attribution']='VERIFIED'
    except Exception as exc:
        reason=str(exc) if isinstance(exc,AttributionError) else 'ATTRIBUTION_UNAVAILABLE'
        errors[code(reason)]+=1;output['exception_class']=type(exc).__name__
    output['reason_counts']=dict(errors)
    return output
