"""Streaming projections of verified detail; no compatibility detection."""
from collections import Counter,defaultdict
import csv
import io
from itertools import chain

from .analysis_detail import read_detail
from .artifacts import write_gzip
from .report_io import cell,digest

# Full detail records remain local; names never become filesystem components.
TABLES={'structure':(('sections','sections'),('segments','program_headers'),('dynamic','dynamic.entries')),
        'relocations':(('relocations','records'),),'symtab':(('internal-symbols','symbols'),),
        'build_evidence':(('build-evidence','records'),),
        'loader_profile':(('loader-cache','cache.entries'),('loader-config','config.files')),
        'functions':(('functions','functions'),('function-ranges','ranges'),('isa-observations','feature_observations'),('function-statistics','function_statistics'),('same-address-alias-groups','same_address_alias_groups')),
        'rootfs_content':(('rootfs-files','records'),)}
COLUMNS=('side','scope','object_path','package_id','source_sha256','detail_file','collection_status','index','record')


def records(detail,key):
    value=detail
    if key=='dynamic.entries':
        return [{'tag':name,'values':values} for name,values in sorted(detail.get('dynamic',{}).get('tags',{}).items())]
    for part in key.split('.'):value=value.get(part,[]) if isinstance(value,dict) else []
    if not isinstance(value,list):raise ValueError('Invalid analysis detail records')
    return value


def objects(manifest,scope='runtime'):
    for obj in manifest.get('elf_objects',[]):yield scope,obj
    if nested:=manifest.get('sdk_package_manifest'):yield from objects(nested,'sdk')


def projection(manifest,side,root,kind,table,check=lambda:None):
    owners=defaultdict(set)
    for archive in (manifest.get('repository') or {}).get('archives',[]):
        for path in archive.get('objects',[]):owners[path].add(archive['id'])
    selected=objects(manifest)
    selected=chain(selected,image_detail_objects(manifest,kind))
    for scope,obj in selected:
        summary=obj.get(kind,{})
        if not summary.get('detail_file'):continue
        detail=read_detail(root,summary['detail_file']);check()
        for index,row in enumerate(records(detail,table)):
            check()
            yield (side,scope,obj['path'],sorted(owners.get(obj['path'],())),obj.get('sha256'),
                   summary['detail_file'],detail['status'],index,row)


def gzip_csv(output,filename,columns,rows,artifacts):
    n=0
    def write(stream):
        nonlocal n
        n=0;text=io.TextIOWrapper(stream,encoding='utf-8',newline='',write_through=True)
        try:
            writer=csv.writer(text);writer.writerow(columns)
            for row in rows():
                writer.writerow([cell(value) for value in row]);n+=1
            text.flush()
        finally:text.detach()
    write_gzip(output/filename,write,records=artifacts,relative=filename)
    return n


def package_summary(a,b):
    for side,m in (('baseline',a),('candidate',b)):
        grouped=defaultdict(Counter)
        contents=defaultdict(set)
        owners=defaultdict(set)
        archives=(m.get('repository') or {}).get('archives',[])
        if archives:
            for p in archives:
                for path in p.get('objects',[]):owners[path].add(p['id'])
        else:
            for p in m.get('packages',[]):
                key=p.get('id') or str((p.get('name'),p.get('arch'),p.get('epoch'),p.get('version'),p.get('release')))
                for path in p.get('files',[]):owners[path].add(key)
        for scope,obj in objects(m):
            for owner in sorted(owners.get(obj['path'],())) or ['UNASSIGNED']:
                key=scope,owner;row=grouped[key];row['objects']+=1
                if obj.get('sha256'):contents[key].add(obj['sha256'])
                row['structure_complete']+=obj.get('structure',{}).get('status')=='COMPLETE'
                reloc=obj.get('relocations',{});value=reloc.get('counts',{})
                row['relocation_complete']+=reloc.get('status')=='COMPLETE'
                for metric in ('total','relr_encoded_entries','relr_decoded_relocations'):row[metric]+=value.get(metric,0)
                for metric,n in value.get('by_class',{}).items():row['class_'+metric]+=n
        for (scope,owner),row in sorted(grouped.items()):
            yield (side,scope,owner,row['objects'],len(contents[scope,owner]),row['structure_complete'],
                   row['relocation_complete'],row['total'],row['relr_encoded_entries'],row['relr_decoded_relocations'],
                   {key.removeprefix('class_'):n for key,n in sorted(row.items()) if key.startswith('class_')})


def write_csvs(output,a,b,artifacts=None,*,findings=(),repository=None,config=None):
    counts={}
    for kind,tables in TABLES.items():
        targets=(obj for m in (a,b) for _,obj in objects(m))
        targets=chain(targets,(obj for m in (a,b) for _,obj in image_detail_objects(m,kind)))
        if not any(obj.get(kind,{}).get('detail_file') for obj in targets):continue
        for name,table in tables:
            filename='structure-'+name+'.csv.gz'
            def rows():
                for side,m in (('baseline',a),('candidate',b)):yield from projection(m,side,output,kind,table)
            counts[filename]=gzip_csv(output,filename,COLUMNS,rows,artifacts)
    if any(m.get('object_formats') for m in (a,b)):
        def members():
            for side,m in (('baseline',a),('candidate',b)):
                for obj in m.get('object_formats',[]):
                    detail=read_detail(output,obj['detail_file'])
                    for index,row in enumerate(detail.get('members',[])):
                        yield (side,'runtime',obj['path'],[],obj.get('source_sha256'),obj['detail_file'],
                               detail['status'],index,row)
        counts['structure-static-members.csv.gz']=gzip_csv(output,'structure-static-members.csv.gz',COLUMNS,members,artifacts)
    counts.update(identity_csvs(output,a,b,artifacts,repository))
    counts.update(symbol_inventory_csvs(output,a,b,artifacts,config))
    if not counts:return counts
    if any(obj.get('functions',{}).get('detail_file') for m in (a,b) for _,obj in objects(m)):
        from .codegen import function_pairs
        for side,manifest in (('baseline',a),('candidate',b)):
            folder=output/'functions'
            if folder.is_symlink():raise ValueError('Invalid function export directory')
            folder.mkdir(exist_ok=True)
            name='functions/'+side+'.csv.gz'
            counts[name]=gzip_csv(output,name,COLUMNS,
                lambda manifest=manifest,side=side:projection(manifest,side,output,'functions','functions'),artifacts)
        columns=('component','function_key','match','size_delta','baseline','candidate','baseline_detail','candidate_detail')
        counts['codegen-diff.csv.gz']=gzip_csv(output,'codegen-diff.csv.gz',columns,
            lambda:([row.get(key) for key in columns] for row in function_pairs(a,b,output,repository)),artifacts)
    columns=('side','scope','package_id','objects','unique_contents','structure_complete','relocation_complete',
             'relocations','relr_encoded_entries','relr_decoded_relocations','by_class')
    counts['structure-package-summary.csv.gz']=gzip_csv(output,'structure-package-summary.csv.gz',columns,
        lambda:package_summary(a,b),artifacts)
    columns=('id','component','interface','status','severity','reason_code','baseline','candidate','analysis_details')
    counts['structure-diff.csv.gz']=gzip_csv(output,'structure-diff.csv.gz',columns,
        lambda:([f.get(k) for k in columns] for f in findings if f.get('analysis_origin')=='structured_analysis_v1_4'),artifacts)
    return counts


def index_object(store,side,scope,obj):
    """Preserve content-addressed payloads in a disk-backed relational projection."""
    from .report_store import pack
    for kind,tables in TABLES.items():
        summary=obj.get(kind,{})
        if not summary.get('detail_file'):continue
        ref=summary['detail_file'];detail=read_detail(store.source,ref);store.check()
        for name,table in tables:
            store.db.execute('INSERT INTO analysis_objects VALUES(?,?,?,?,?,?)',
                (side,scope,obj['path'],name,ref,detail['status']))
            for index,row in enumerate(records(detail,table)):
                store.db.execute('INSERT INTO analysis_records VALUES(?,?,?,?,?,?,?)',
                    (side,scope,obj['path'],name,index,pack(row),digest(row)))
                store.check()


def counts(manifest,kind):
    totals=Counter();types=Counter();classes=Counter()
    for _,obj in objects(manifest):
        record=obj.get(kind,{})
        if kind=='relocations':
            value=record.get('counts',{});totals.update({k:value.get(k,0) for k in ('total','relr_encoded_entries','relr_decoded_relocations')})
            types.update(value.get('by_type',{}));classes.update(value.get('by_class',{}))
    return dict(totals)|{'by_type':dict(sorted(types.items())),'by_class':dict(sorted(classes.items()))}


def structure_counts(manifest):
    from .structured_compare import textrel
    totals=Counter();sections=Counter();programs=Counter();flags=Counter();initializers=Counter()
    attrs=Counter();complete_attrs=0;with_attrs=0
    for obj in manifest.get('elf_objects',[]):
        record=obj.get('structure') or {}
        if not isinstance(record,dict):record={}
        known=all(type(record.get(k)) is int for k in ('section_count','program_header_count'))
        totals['measured_objects' if known else 'unmeasured_objects']+=1
        if known:
            totals['section_count']+=record['section_count'];totals['program_header_count']+=record['program_header_count']
        sections.update(record.get('sections_by_category',{}));programs.update(record.get('programs_by_type',{}))
        dynamic=record.get('dynamic_flags',{});flags.update(dynamic.keys());initializers.update(record.get('initialization',{}).keys())
        totals['textrel_objects']+=textrel(dynamic)
        totals['bind_now_objects']+=('BIND_NOW' in dynamic or any(v&8 for v in dynamic.get('FLAGS',[])) or
                                     any(v&1 for v in dynamic.get('FLAGS_1',[])))
        attributes=obj.get('arm_attributes') or {}
        if not isinstance(attributes,dict):attributes={}
        attrs.update(attributes.keys());with_attrs+=bool(attributes)
        complete_attrs+=bool(attributes) and obj.get('complete') is True and obj.get('arch_attributes_status')!='NOT_VERIFIED'
    return dict(totals)|{'sections_by_category':dict(sections),'programs_by_type':dict(programs),
        'objects_with_dynamic_tag':dict(flags),'objects_with_initialization_tag':dict(initializers),
        'arm_attributes':{'objects':len(manifest.get('elf_objects',[])),'objects_with_attributes':with_attrs,
                          'complete_attribute_objects':complete_attrs,'by_key':dict(attrs)}}


def runtime_symbols(manifest):
    """Name-pattern observations only; no inference about linked-in code."""
    counts=Counter()
    for _,obj in objects(manifest):
        for role in ('exports','imports'):
            for symbol in obj.get(role,[]):
                name=symbol['name']
                if name.startswith('__aeabi_'):
                    counts['aeabi_'+role]+=1
                    group=('floating_point' if name.startswith(('__aeabi_f','__aeabi_d')) else
                           'memory' if name.startswith(('__aeabi_mem','__aeabi_read_tp')) else
                           'integer' if name.startswith(('__aeabi_i','__aeabi_l','__aeabi_u')) else 'other')
                    counts['aeabi_'+role+'_'+group]+=1
                if name.startswith('_Z') and ('7__cxx11' in name or 'B5cxx11' in name):counts['cxx11_abi_'+role]+=1
    return {'observed':dict(counts),'static_runtime_components':'UNKNOWN',
            'interpretation':'Dynamic symbol name patterns; does not prove interface equivalence or closed-world runtime behavior.'}


def index_container(store,side,scope,record):
    from .report_store import pack
    ref=record.get('detail_file')
    if not ref:return
    detail=read_detail(store.source,ref);kind='static-members'
    store.db.execute('INSERT INTO analysis_objects VALUES(?,?,?,?,?,?)',
        (side,scope,record['path'],kind,ref,detail['status']))
    for index,row in enumerate(detail.get('members',[])):
        store.db.execute('INSERT INTO analysis_records VALUES(?,?,?,?,?,?,?)',
            (side,scope,record['path'],kind,index,pack(row),digest(row)))
        store.check()


def image_build_objects(manifest):
    yield from image_detail_objects(manifest,'build_evidence')


def image_detail_objects(manifest,kind=None):
    for scope,m in (('image',manifest),('sdk-image',manifest.get('sdk_package_manifest') or {})):
        for key in ('build_evidence','loader_profile','rootfs_content'):
            if kind is not None and kind!=key:continue
            record=m.get(key) or {}
            if not isinstance(record,dict):raise ValueError('Invalid image analysis summary')
            if key=='rootfs_content':
                for index,ref in enumerate(record.get('detail_files',[])):
                    yield scope+'-content',{'path':'/'+str(index),'rootfs_content':{'detail_file':ref}}
            elif record.get('detail_file'):yield scope,{'path':'/',key:record}


def image_fact_rows(result):
    rows=[]
    for side in ('baseline','candidate'):
        content=result.get('rootfs_content',{}).get(side,{})
        if content:
            counts=content.get('counts',{})
            rows.append((side+' RootFS byte inventory',content.get('status','NOT_EXECUTED')+'; '+
                str(counts.get('hashed_files',0))+' hashed regular files; '+str(counts.get('unmeasured_files',0))+
                ' unmeasured; '+str(counts.get('hashed_bytes',0))+' bytes; '+
                ('; '.join(content.get('reason_codes',[])) or 'no observed collection gaps')))
        profile=result.get('loader_profile',{}).get(side,{})
        if profile:
            cache=profile.get('cache',{});config=profile.get('config',{})
            rows.append((side+' image loader facts',profile.get('status','NOT_EXECUTED')+'; '+
                str(cache.get('entry_count',0))+' cache records; '+str(config.get('configured_cache_dirs_count',len(config.get('configured_cache_dirs',[]))))+
                ' cache-construction directories; process context NOT_VERIFIED; '+
                ('; '.join(profile.get('reason_codes',[])) or 'no observed collection gaps')))
        functions=result.get('functions',{}).get(side,{})
        if functions:
            n=functions.get('counts',{})
            rows.append((side+' function inventory',str(n.get('functions',0))+' observed functions; '+
                str(n.get('decoded_bytes',0))+' decoded bytes; '+str(n.get('decode_failed_bytes',0))+
                ' decode-failure bytes; '+str(n.get('undecoded_bytes',0))+' undecoded attributed bytes; '+
                str(n.get('unattributed_bytes',0))+' unattributed bytes; '+
                ('; '.join(code+': '+str(count) for code,count in sorted(functions.get('by_status',{}).items())) or 'NOT_EXECUTED')))
            if functions.get('synthetic_fixture_objects'):
                rows.append((side+' fixture-only decoder evidence',str(functions['synthetic_fixture_objects'])+
                             ' synthetic decoder fixtures; these are not real tool runs or target executions.'))
    plans=result.get('verification_plans',{})
    if plans:
        counts=plans.get('counts',{})
        rows.append(('Finding verification plans',str(counts.get('plans',0))+' plans; '+
            str(counts.get('by_state',{}).get('NOT_EXECUTED',0))+' NOT_EXECUTED; '+
            str(counts.get('omitted',0))+' omitted by budget. Device authorization and independently reviewed proof remain required.'))
    return rows


def identity_csvs(output,a,b,artifacts,repository=None):
    from .elf_inventory import for_object,differences
    if not any(m.get('elf_objects') for m in (a,b)):return {}
    def rows(kind):
        for side,m in (('baseline',a),('candidate',b)):
            for scope,obj in objects(m):
                detail=for_object(output,obj);summary=obj.get('structure',{})
                values=[{'header_fields':detail['header_fields'],'execution':detail['execution'],
                         'reason_codes':detail['reason_codes'],'error_class':detail.get('error_class')}] if kind=='identity' else detail['architecture_fields']
                for index,value in enumerate(values):
                    yield (side,scope,obj['path'],[],obj.get('sha256'),summary.get('inventory_file') or summary.get('detail_file'),detail['status'],index,value)
    result={}
    for name,kind in (('structure-elf-identity.csv.gz','identity'),('structure-architecture-fields.csv.gz','architecture')):
        result[name]=gzip_csv(output,name,COLUMNS,lambda kind=kind:rows(kind),artifacts)
    def changes():
        from .structured_compare import paired_objects
        for component,left,right in paired_objects(a,b,repository):
            x=for_object(output,left or {});y=for_object(output,right or {})
            for row in differences(x,y):yield (component,row['field'],row['observation'],row['baseline'],row['candidate'])
    name='structure-architecture-diff.csv.gz'
    result[name]=gzip_csv(output,name,('component','field','observation','baseline','candidate'),changes,artifacts)
    return result


def symbol_inventory_csvs(output,a,b,artifacts,config=None):
    from .symtab import for_object
    if not any(m.get('elf_objects') for m in (a,b)):return {}
    def rows(table_kind):
        for side,m in (('baseline',a),('candidate',b)):
            for scope,obj in objects(m):
                limit=min(4*1024**2,(config or {}).get('analysis',{}).get('max_readelf_bytes',4*1024**2))
                detail=for_object(output,obj,limit=limit);summary=obj.get('symbol_inventory',{})
                for name,table in detail['tables'].items():
                    records=table['symbols'] if table_kind=='rows' else table['candidates'] if table_kind=='candidates' else [
                        {'counts':table['counts'],'reason_codes':table['reason_codes'],'counts_scope':table['counts_scope'],
                         'classification_axes':table['classification_axes'],'byte_scope':table['byte_scope'],
                         'byte_summary':detail['byte_summary']}]
                    for index,row in enumerate(records):
                        yield (side,scope,obj['path'],[],obj.get('sha256'),summary.get('detail_file'),table['status'],index,{'table':name,**row})
    result={}
    for name,kind in (('structure-symbol-inventory.csv.gz','rows'),('structure-symbol-counts.csv.gz','counts'),('structure-symbol-candidates.csv.gz','candidates')):
        result[name]=gzip_csv(output,name,COLUMNS,lambda kind=kind:rows(kind),artifacts)
    return result
