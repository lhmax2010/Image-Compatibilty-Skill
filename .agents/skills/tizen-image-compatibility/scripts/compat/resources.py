"""Static resource measurements and an independent budget gate."""
from collections import defaultdict
import json
from pathlib import PurePosixPath

from .report_io import csv_rows

SIDES = ('baseline','candidate')
SCOPES = ('runtime','debug','test')
CATEGORIES = ('text','rodata','data','bss','eh','dynlink','debug','symtab','other')
ELF_FIELDS = ('file_bytes','load_file_bytes','load_mem_bytes','section_total_bytes',*CATEGORIES)
RPM_FIELDS = ('size','archivesize','longsize','longarchivesize','rpm_bytes')
FILES = ('resource-summary.csv','resource-objects.csv','resource-packages.csv','resource-partitions.csv')


def configured_budgets(config):
    budgets = config['resource']['budgets'].copy()
    if config['performance']['enabled']:
        budgets.setdefault('object_growth_percent', config['performance']['tolerance_percent'])
    return {key:value for key,value in budgets.items() if value is not None}


def growth(before, after):
    if before is None or after is None:
        return None, None
    delta = after - before
    return delta, 100 * delta / before if before else None


def measurement(obj):
    if obj is None:
        return dict.fromkeys(ELF_FIELDS,0)
    raw = obj.get('resource_bytes',{})
    return ({key:raw.get(key) for key in ELF_FIELDS[:4]}
            | {'file_bytes':raw.get('file_bytes',obj.get('size'))}
            | {key:(raw.get('section_bytes') or {}).get(key) for key in CATEGORIES})


def scope_of(obj, package, test_scope):
    path = obj.get('package_path') or obj['path']
    name = package[0] if package else ''
    if obj.get('elf_runtime_role') == 'DEBUG_ONLY' or path.endswith('.debug') or name.endswith(('-debuginfo','-debugsource')):
        return 'debug'
    return 'test' if test_scope.matches(path) else 'runtime'


def paired_objects(a,b,repository):
    sides = [{obj['path']:obj for obj in m['elf_objects']} for m in (a,b)]
    used = [set(),set()]
    if repository:
        for pair in repository['elf_pairs']:
            left,right = (pair.get(side+'_object') for side in SIDES)
            for index,key in enumerate((left,right)):
                if key:
                    used[index].add(key)
            if left and right and not pair['safe_pair']:
                yield pair['component']+'/baseline',sides[0][left],None
                yield pair['component']+'/candidate',None,sides[1][right]
            else:
                yield pair['component'],sides[0].get(left),sides[1].get(right)
        for index,objects in enumerate(sides):
            for path in sorted(objects.keys() - used[index]):
                yield path,objects[path] if index==0 else None,objects[path] if index==1 else None
    else:
        for path in sorted(sides[0].keys() | sides[1].keys()):
            yield path,sides[0].get(path),sides[1].get(path)


def package_sources(manifest):
    repo = manifest.get('repository') or {}
    if repo:
        records = [(row['package'],row.get('archive_bytes'),row.get('objects',()))
                   for row in repo['archives'] if row.get('metadata_status')=='COMPLETE']
    else:
        records = [(row,None,row.get('files',())) for row in manifest.get('packages',())]
    owners = defaultdict(set)
    sizes = defaultdict(list)
    for package, archive_bytes, paths in records:
        key = package['name'],package['arch']
        sizes[key].append({k:package.get(k) for k in RPM_FIELDS} | {'rpm_bytes':archive_bytes})
        for path in paths:
            owners[path].add(key)
    return {p:next(iter(keys)) for p,keys in owners.items() if len(keys)==1},sizes


def measure_totals(source, fields):
    data = dict.fromkeys(fields,0)
    for row in source:
        for key in fields:
            value = row.get(key)
            data[key] = data[key] + value if data[key] is not None and value is not None else None
    return data


def comparison(left,right,fields):
    return {key:{'baseline':left.get(key),'candidate':right.get(key),
                 'delta':growth(left.get(key),right.get(key))[0]} for key in fields}


def partition_rows(directory):
    sides = []
    for side in SIDES:
        source = directory/(side+'-extraction-manifest.json')
        records = {}
        if source.is_file():
            receipt = json.loads(source.read_text())
            root = receipt.get('output',{}).get('identity',{}).get('bytes')
            if type(root) is int:
                records['extracted-tree'] = (root,'rootfs','extracted_tree')
            for index,layer in enumerate(receipt.get('layers',())):
                if layer.get('format') == 'gpt':
                    for number,part in enumerate(layer.get('partitions',())):
                        key = f"{index}:{part.get('name') or 'partition'}:{number}"
                        records[key] = (part.get('length'),part.get('payload_format'),'partition')
                if layer.get('format') in ('erofs','ext','squashfs','vdfs'):
                    size = layer.get('filesystem_bytes')
                    blocks = layer.get('blocks',layer.get('blocks_low'))
                    if (size is None and type(blocks) is int and type(layer.get('block_size')) is int
                            and not layer.get('unknown_incompat_mask')):
                        size = blocks*layer['block_size']
                    records[f"{index}:{layer['format']}"] = (size,layer['format'],'filesystem')
        sides.append(records)
    for key in sorted(sides[0].keys()|sides[1].keys()):
        left,right = (records.get(key,(None,None,None)) for records in sides)
        yield {'name':key,'kind':left[2] or right[2], 'baseline_format':left[1],'candidate_format':right[1],
               'baseline':left[0],'candidate':right[0],'delta':growth(left[0],right[0])[0]}


def resource_report(a,b,config,repository,test_scope):
    if 'performance' not in config['analysis']['modes']:
        return {'gate':'NOT_CONFIGURED'},{}
    budgets = configured_budgets(config)
    minimum = config['resource']['min_delta_bytes']
    top = config['resource']['top_n']
    owners, headers = zip(*(package_sources(m) for m in (a,b)))
    scopes = [{scope:[] for scope in SCOPES} for _ in SIDES]
    packages = [defaultdict(list) for _ in SIDES]
    dirs = [defaultdict(list) for _ in SIDES]
    contributions = defaultdict(list)
    objects, package_rows, hits = [],[],[]

    def check(budget,subject,values):
        if budget not in budgets:
            return
        before,after = values['baseline'], values['candidate']
        delta,pct = growth(before,after)
        if delta is not None and delta > 0 and delta >= minimum and (pct is None or pct > budgets[budget]):
            hits.append({'budget':budget,'subject':subject,'delta_bytes':delta,'growth_percent':pct})

    for path,left,right in paired_objects(a,b,repository):
        data = [measurement(o) for o in (left,right)]
        locations = []
        object_owners = []
        for i,obj in enumerate((left,right)):
            package = owners[i].get(obj['path']) if obj else None
            object_owners.append(':'.join(package) if package else None)
            kind = scope_of(obj,package,test_scope) if obj else None
            locations.append(kind)
            if obj:
                scopes[i][kind].append(data[i])
                parts = PurePosixPath(obj.get('package_path') or obj['path']).parts
                dirs[i][parts[1] if len(parts)>2 else '/'].append(data[i])
                if package:
                    packages[i][package].append(data[i])
        metrics = comparison(*data,ELF_FIELDS)
        state = ('added' if left is None else 'removed' if right is None else 'changed'
                 if metrics['file_bytes']['delta'] or (left.get('sha256') and right.get('sha256')
                    and left['sha256'] != right['sha256']) or data[0]!=data[1] else 'same_size')
        contributions[state].append(metrics['file_bytes']['delta'])
        row = {'path':path,'baseline_path':left.get('package_path',left['path']) if left else None,
               'candidate_path':right.get('package_path',right['path']) if right else None,
               'baseline_scope':locations[0],'candidate_scope':locations[1],
               'baseline_package':object_owners[0],'candidate_package':object_owners[1],
               'change':state,'metrics':metrics}
        objects.append(row)
        if left and right:
            check('object_growth_percent',path,metrics['file_bytes'])
            check('load_mem_growth_percent',path,metrics['load_mem_bytes'])
    totals = {scope:comparison(*(measure_totals(s[scope],ELF_FIELDS) for s in scopes),ELF_FIELDS) for scope in SCOPES}
    check('total_growth_percent','runtime',totals['runtime']['file_bytes'])
    for key in sorted(set().union(*(h.keys() for h in headers),*(p.keys() for p in packages))):
        elf = comparison(*(measure_totals(p.get(key,()),ELF_FIELDS) for p in packages),ELF_FIELDS)
        rpm = comparison(*(measure_totals(h.get(key,()),RPM_FIELDS) for h in headers),RPM_FIELDS)
        name = ':'.join(key)
        row = {'package':name,'metrics':elf|rpm}
        package_rows.append(row)
        metric = next((k for k in ('longsize','size') if rpm[k]['baseline'] is not None and rpm[k]['candidate'] is not None
                       and all(key in h for h in headers)),None)
        row['growth_metric'] = metric or 'file_bytes'
        if all(key in h or key in p for h,p in zip(headers,packages)):
            check('package_growth_percent',name,rpm[metric] if metric else elf['file_bytes'])

    def leading(rows,field):
        by_bytes, by_percent = [],[]
        for row in rows:
            values = row['metrics'][row.get('growth_metric','file_bytes')]
            delta,pct = growth(values['baseline'],values['candidate'])
            if delta is None or delta <= 0 or delta < minimum:
                continue
            item = {'name':row[field],'delta_bytes':delta,'growth_percent':pct}
            by_bytes.append(item)
            if pct is not None:
                by_percent.append(item)
        return {'by_bytes':sorted(by_bytes,key=lambda row:(-row['delta_bytes'],row['name']))[:top],
                'by_percent':sorted(by_percent,key=lambda row:(-row['growth_percent'],row['name']))[:top]}

    directories = {key:comparison(*(measure_totals(d.get(key,()),ELF_FIELDS) for d in dirs),ELF_FIELDS)
                   for key in sorted(dirs[0].keys()|dirs[1].keys())}
    counts = {key:sum(hit['budget']==key for hit in hits) for key in budgets}
    summary = {'gate':'FAIL' if hits else 'PASS' if budgets else 'NOT_CONFIGURED','budgets':budgets,
               'violation_counts':counts,'totals':totals,'object_counts':{scope:dict(zip(SIDES,(len(s[scope]) for s in scopes))) for scope in SCOPES},
               'contributions':{key:{'objects':len(rows),'delta_bytes':None if None in rows else sum(rows)}
                                for key,rows in sorted(contributions.items())}}
    detail = {'objects':objects,'packages':package_rows,'directories':directories,'violations':hits,
              'top_growth':{'objects':leading(objects,'path'),'packages':leading(package_rows,'package')}}
    return summary,detail


def write_resource_csvs(output, summary, detail):
    def flat(rows):
        for row in rows:
            yield ({key:value for key,value in row.items() if key!='metrics'} |
                   {f'{key}_{side}':value if value is not None else 'not recorded'
                    for key,metric in row['metrics'].items() for side,value in metric.items()})
    def total_rows():
        for label,items in (('scope',summary['totals']),('directory',detail['directories'])):
            for name,metrics in items.items():
                for field,values in metrics.items():
                    yield {'group':label,'name':name,'metric':field} | values
        for name,values in summary['contributions'].items():
            yield {'group':'change','name':name,'metric':'file_bytes','delta':values['delta_bytes'],'objects':values['objects']}
        for hit in detail['violations']:
            yield {'group':'budget','name':hit['subject'],'metric':hit['budget'],
                   'delta':hit['delta_bytes'],'growth_percent':hit['growth_percent']}
    def write(name,fields,rows):
        csv_rows(output/name,fields,({k:'not recorded' if v is None else v for k,v in row.items()} for row in rows))
    write(FILES[0],('group','name','metric','baseline','candidate','delta','objects','growth_percent'),total_rows())
    for name,keys,metrics,rows in (
        (FILES[1],('path','baseline_path','candidate_path','baseline_scope','candidate_scope','baseline_package','candidate_package','change'),ELF_FIELDS,detail['objects']),
        (FILES[2],('package','growth_metric'),ELF_FIELDS+RPM_FIELDS,detail['packages'])):
        write(name,(*keys,*(f'{metric}_{side}' for metric in metrics for side in (*SIDES,'delta'))),flat(rows))
    if partitions := list(partition_rows(output)):
        write(FILES[3],('name','kind','baseline_format','candidate_format','baseline','candidate','delta'),partitions)
    return [name for name in FILES if (output/name).is_file()]
