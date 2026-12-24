"""Measured byte deltas/ratios, separate axes and evidence-based file deduplication."""
from collections import defaultdict
from .analysis_detail import read_detail
from .file_facts import rows as file_rows
from .resources import paired_objects,package_sources

METRICS=('file_bytes','section_file_union','load_file_union','load_mem_union')


def union(ranges):
    total=0;end=None
    for lo,hi in sorted(ranges):
        if type(lo) is not int or type(hi) is not int or lo<0 or hi<lo:return None
        total+=max(0,hi-max(lo,end if end is not None else lo));end=max(hi,end if end is not None else hi)
    return total


def metrics(root,obj):
    raw=obj.get('resource_bytes',{});value={'file_bytes':raw.get('file_bytes',obj.get('size')),
        'section_file_union':None,'load_file_union':None,'load_mem_union':None}
    summary=obj.get('structure',{})
    if not summary.get('detail_file'):return value
    detail=read_detail(root,summary['detail_file'])
    if detail.get('status')!='COMPLETE':return value
    sections=[s for s in detail.get('sections',()) if s.get('type_id')!=8 and s.get('type')!='NOBITS']
    loads=[p for p in detail.get('program_headers',()) if p.get('type')=='LOAD']
    def ranges(items,start,size):
        if any(type(x.get(k)) is not int or x[k]<0 for x in items for k in (start,size)):return None
        return union((x[start],x[start]+x[size]) for x in items)
    value['section_file_union']=ranges(sections,'offset','size')
    value['load_file_union']=ranges(loads,'offset','filesz')
    value['load_mem_union']=ranges(loads,'vaddr','memsz')
    return value


def bucket():return {'value':0,'measured':0,'unmeasured':0}


def add(total,value):
    if type(value) is int and value>=0:total['value']+=value;total['measured']+=1
    else:total['unmeasured']+=1


def measured(total):
    return total['value'] if total['measured'] or not total['unmeasured'] else None


def side_data(root,m):
    try:owners,headers=package_sources(m);package_metadata_complete=True
    except (KeyError,TypeError,ValueError):owners,headers={},{ };package_metadata_complete=False
    objects={o['path']:o for o in m.get('elf_objects',())}
    meta={};seen={};totals=defaultdict(bucket);packages=defaultdict(lambda:defaultdict(bucket));unique={}
    if 'detail_files' in m.get('file_facts',{}):
        source=file_rows(root,m);complete=m['file_facts'].get('status')=='COMPLETE'
    else:
        from .rootfs_content import read_records
        source=read_records(root,m.get('rootfs_content',{}));complete=False
    observed_files=0
    for row in source:
        if row.get('record_type','METADATA')!='METADATA' or row.get('type')!='file':continue
        path=row['path'];observed_files+=1;identity=row.get('file_identity');size=row.get('size')
        representative=seen.setdefault(identity,path) if identity else None
        charge=(representative==path) if identity else None
        owner=owners.get(path);package='UNASSIGNED' if owner is None else repr(owner)
        contribution=(size if charge else 0) if charge is not None else None
        add(totals['file_bytes'],contribution);add(packages[package]['file_bytes'],contribution)
        if path in objects:meta[path]={'identity':identity,'representative':representative,'charge':charge}
    if not observed_files and not complete:add(totals['file_bytes'],None)
    raw={}
    for path,obj in objects.items():
        raw[path]=metrics(root,obj);fact=meta.get(path,{})
        owner=owners.get(path);package='UNASSIGNED' if owner is None else repr(owner)
        for metric in METRICS[1:]:
            value=raw[path][metric]
            contribution=(value if fact.get('charge') else 0) if fact.get('charge') is not None and value is not None else None
            add(totals[metric],contribution);add(packages[package][metric],contribution)
    if not objects and not m.get('collection_complete'):
        for metric in METRICS[1:]:add(totals[metric],None)
    for package,records in headers.items():
        for _,record in records:
            for field in ('size','rpm_bytes'):add(packages[repr(package)]['rpm_header_'+field],record.get(field))
    return {'objects':raw,'meta':meta,'image':dict(totals),'packages':dict(packages),'path_scope_complete':complete,
            'package_scope':'RPM_AVAILABLE_ARCHIVES' if m.get('repository') else 'OBSERVED_INSTALLED_OWNERSHIP',
            'unassigned_paths_present':'UNASSIGNED' in packages,'package_metadata_complete':package_metadata_complete,
            'unique_files':len(seen)}


def difference(level,component,metric,old,new,**extra):
    before,after=measured(old),measured(new);delta=None if before is None or after is None else after-before
    ratio=None if delta is None or before==0 else 100*delta/before
    return {'level':level,'component':component,'metric':metric,'status':'UNKNOWN' if delta is None or old['unmeasured'] or new['unmeasured'] else 'OBSERVATION',
        'reason_code':'SCOPED_RESOURCE_DELTA','baseline':before,'candidate':after,'absolute_delta':delta,'percent_delta':ratio,
        'ratio_status':'UNKNOWN' if delta is None else 'N_A_ZERO_BASELINE' if before==0 else 'MEASURED',
        'baseline_measured':old['measured'],'baseline_unmeasured':old['unmeasured'],
        'candidate_measured':new['measured'],'candidate_unmeasured':new['unmeasured'],
        'axes_are_not_additive':True,**extra}


def rows(root,a,b,result):
    sides=[side_data(root,m) for m in (a,b)]
    for component,left,right in paired_objects(a,b,result.get('repository')):
        for metric in METRICS:
            values=[];facts=[]
            for index,obj in enumerate((left,right)):
                values.append(sides[index]['objects'][obj['path']][metric] if obj else 0 if (a,b)[index].get('collection_complete') else None)
                facts.append(sides[index]['meta'].get((obj or {}).get('path'),{}))
            totals=[]
            for value in values:q=bucket();add(q,value);totals.append(q)
            yield difference('ELF',component,metric,*totals,baseline_physical_fact=facts[0],candidate_physical_fact=facts[1],
                             aggregate_policy='Raw per-object axes; sum only evidenced unique-file contributions, never alias paths.')
    for metric in METRICS:
        totals=[side['image'].get(metric,bucket()) for side in sides]
        row=difference('IMAGE','DECLARED_INPUT_REPRESENTATION',metric,*totals,
            baseline_path_scope_complete=sides[0]['path_scope_complete'],candidate_path_scope_complete=sides[1]['path_scope_complete'],
            baseline_unique_files=sides[0]['unique_files'],candidate_unique_files=sides[1]['unique_files'],
            aggregate_policy='Measured unique source-file extents only; not allocated disk/container size. LOAD memory is static virtual extent, never process RSS.')
        if not all(side['path_scope_complete'] for side in sides):row.update(status='UNKNOWN',coverage_reason='FILE_FACT_SCOPE_INCOMPLETE')
        yield row
    for package in sorted(sides[0]['packages'].keys()|sides[1]['packages'].keys()):
        fields=set(sides[0]['packages'].get(package,{}))|set(sides[1]['packages'].get(package,{}))
        for metric in sorted(fields):
            totals=[]
            for side,m in zip(sides,(a,b)):
                value=side['packages'].get(package,{}).get(metric,bucket())
                if package not in side['packages'] and m.get('package_inventory',{}).get('status')!='COMPLETE':
                    value=bucket();add(value,None)
                totals.append(value)
            row=difference('PACKAGE',package,metric,*totals,
                baseline_scope=sides[0]['package_scope'],candidate_scope=sides[1]['package_scope'],
                aggregate_policy='Physical files charged once to the first observed representative; sharing is not exclusive ownership. Header sizes are a separate non-additive axis.')
            if package=='UNASSIGNED' or not all(side['package_metadata_complete'] for side in sides):
                row.update(status='UNKNOWN',coverage_reason='PACKAGE_OWNERSHIP_UNVERIFIED')
            yield row


def write(output,a,b,result,config,artifacts):
    from .observation_reports import emit
    columns=('level','component','metric','status','reason_code','baseline','candidate','absolute_delta','percent_delta',
             'ratio_status','baseline_measured','baseline_unmeasured','candidate_measured','candidate_unmeasured','record')
    return emit(output,'resource-level-deltas.csv',rows(output,a,b,result),config,artifacts,columns)
