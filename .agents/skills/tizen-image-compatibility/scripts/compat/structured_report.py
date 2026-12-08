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
        'build_evidence':(('build-evidence','records'),)}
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
    if kind=='build_evidence':
        selected=chain(selected,image_build_objects(manifest))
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


def write_csvs(output,a,b,artifacts=None,*,findings=()):
    counts={}
    for kind,tables in TABLES.items():
        targets=(obj for m in (a,b) for _,obj in objects(m))
        if kind=='build_evidence':targets=chain(targets,(obj for m in (a,b) for _,obj in image_build_objects(m)))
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
    if not counts:return counts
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
    for scope,m in (('image',manifest),('sdk-image',manifest.get('sdk_package_manifest') or {})):
        record=m.get('build_evidence') or {}
        if not isinstance(record,dict):raise ValueError('Invalid image build summary')
        if record.get('detail_file'):yield scope,{'path':'/','build_evidence':record}
