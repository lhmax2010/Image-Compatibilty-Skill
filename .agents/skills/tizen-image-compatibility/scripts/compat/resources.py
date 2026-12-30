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
TOTAL_COLUMNS = ('baseline','candidate','delta','paired_delta','added_bytes','removed_bytes','paired_objects',
                 'baseline_measured_objects','candidate_measured_objects',
                 'baseline_unmeasured_objects','candidate_unmeasured_objects')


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


def paired_objects(a,b,repository,*,pairing=None):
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
        from .elf_pairing import image_pairs
        for row in image_pairs(a,b) if pairing is None else pairing:
            yield row['component'],sides[0].get(row['baseline_object']),sides[1].get(row['candidate_object'])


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
        identity = tuple(package.get(k) for k in ('epoch','version','release'))
        sizes[key].append((identity,{k:package.get(k) for k in RPM_FIELDS} | {'rpm_bytes':archive_bytes}))
        for path in paths:
            owners[path].add(key)
    return {p:next(iter(keys)) for p,keys in owners.items() if len(keys)==1},sizes


def group_measurements(groups, keys, left, right):
    for key in set(keys) - {None}:
        groups[key].append((left if keys[0]==key else None,
                            right if keys[1]==key else None, left is None or right is None))


def package_pairs(left, right):
    # A unique name/arch pair can be an upgrade. With parallel versions,
    # compare unique exact identities and keep ambiguous duplicates unmatched.
    if len(left)==len(right)==1:
        yield left[0][1],right[0][1],False
        return
    indexed = [defaultdict(list),defaultdict(list)]
    for index,records in zip(indexed,(left,right)):
        for identity,values in records:
            index[identity].append(values)
    for identity in indexed[0].keys() | indexed[1].keys():
        old,new = (index.get(identity,[]) for index in indexed)
        if len(old)==len(new)==1:
            yield old[0],new[0],False
        else:
            yield from ((values,None,not new) for values in old)
            yield from ((None,values,not old) for values in new)


def measure_totals(pairs, fields):
    data = {key:{'baseline':0,'candidate':0,'paired_delta':0,'paired_objects':0,
                 'paired_baseline_bytes':0,'added_bytes':0,'removed_bytes':0,
                 'measured_objects':dict.fromkeys(SIDES,0),'unmeasured_objects':dict.fromkeys(SIDES,0)}
            for key in fields}
    for left,right,one_sided in pairs:
        for key in fields:
            total = data[key]
            before = left.get(key) if left is not None else None
            after = right.get(key) if right is not None else None
            for side,present,value in (('baseline',left is not None,before),('candidate',right is not None,after)):
                if value is not None:
                    total[side] += value
                    total['measured_objects'][side] += 1
                elif present:
                    total['unmeasured_objects'][side] += 1
            if before is not None and after is not None:
                total['paired_delta'] += after-before
                total['paired_objects'] += 1
                total['paired_baseline_bytes'] += before
            elif one_sided and left is None and after is not None:
                total['added_bytes'] += after
            elif one_sided and right is None and before is not None:
                total['removed_bytes'] += before
    for total in data.values():
        total['delta'] = total['paired_delta']
        for side in SIDES:
            if not total['measured_objects'][side] and total['unmeasured_objects'][side]:
                total[side] = None
    return data


def comparison(left,right,fields):
    return {key:{'baseline':left.get(key),'candidate':right.get(key),
                 'delta':growth(left.get(key),right.get(key))[0]} for key in fields}


def comparable_growth(values):
    if 'paired_delta' not in values:
        return growth(values['baseline'],values['candidate'])
    paired = values['paired_baseline_bytes']
    return growth(paired + values['removed_bytes'],paired + values['paired_delta'] + values['added_bytes'])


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


def resource_report(a,b,config,repository,test_scope,*,pairing=None):
    if 'performance' not in config['analysis']['modes']:
        return {'gate':'NOT_CONFIGURED'},{}
    budgets = configured_budgets(config)
    minimum = config['resource']['min_delta_bytes']
    top = config['resource']['top_n']
    owners, headers = zip(*(package_sources(m) for m in (a,b)))
    scopes = {scope:[] for scope in SCOPES}
    packages = defaultdict(list)
    dirs = defaultdict(list)
    scope_counts = {scope:dict.fromkeys(SIDES,0) for scope in SCOPES}
    contributions = defaultdict(list)
    objects, package_rows, hits = [],[],[]

    def check(budget,subject,values):
        if budget not in budgets:
            return
        delta,pct = comparable_growth(values)
        if delta is not None and delta > 0 and delta >= minimum and (pct is None or pct > budgets[budget]):
            hits.append({'budget':budget,'subject':subject,'delta_bytes':delta,'growth_percent':pct})

    for path,left,right in paired_objects(a,b,repository,pairing=pairing):
        data = [measurement(o) for o in (left,right)]
        locations, package_keys, directories = [],[],[]
        object_owners = []
        for i,obj in enumerate((left,right)):
            package = owners[i].get(obj['path']) if obj else None
            package_keys.append(package)
            object_owners.append(':'.join(package) if package else None)
            kind = scope_of(obj,package,test_scope) if obj else None
            locations.append(kind)
            if obj:
                scope_counts[kind][SIDES[i]] += 1
                parts = PurePosixPath(obj.get('package_path') or obj['path']).parts
                directories.append(parts[1] if len(parts)>2 else '/')
            else:
                directories.append(None)
        samples = [values if obj is not None else None for values,obj in zip(data,(left,right))]
        group_measurements(scopes,locations,*samples)
        group_measurements(packages,package_keys,*samples)
        group_measurements(dirs,directories,*samples)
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
    totals = {scope:measure_totals(scopes[scope],ELF_FIELDS) for scope in SCOPES}
    check('total_growth_percent','runtime',totals['runtime']['file_bytes'])
    rpm_pairs = []
    for key in sorted(set(packages) | headers[0].keys() | headers[1].keys()):
        elf = measure_totals(packages.get(key,()),ELF_FIELDS)
        pairs = list(package_pairs(*(h.get(key,()) for h in headers)))
        rpm_pairs.extend(pairs)
        rpm = measure_totals(pairs,RPM_FIELDS)
        name = ':'.join(key)
        row = {'package':name,'metrics':elf|rpm}
        package_rows.append(row)
        metric = next((k for k in ('longsize','size') if rpm[k]['paired_objects']),None)
        row['growth_metric'] = metric or 'file_bytes'
        if (all(key in h for h in headers) or
                all(any(pair[index] is not None for pair in packages.get(key,())) for index in range(2))):
            check('package_growth_percent',name,rpm[metric] if metric else elf['file_bytes'])

    def leading(rows,field):
        by_bytes, by_percent = [],[]
        for row in rows:
            values = row['metrics'][row.get('growth_metric','file_bytes')]
            delta,pct = comparable_growth(values)
            if delta is None or delta <= 0 or delta < minimum:
                continue
            item = {'name':row[field],'delta_bytes':delta,'growth_percent':pct}
            by_bytes.append(item)
            if pct is not None:
                by_percent.append(item)
        return {'by_bytes':sorted(by_bytes,key=lambda row:(-row['delta_bytes'],row['name']))[:top],
                'by_percent':sorted(by_percent,key=lambda row:(-row['growth_percent'],row['name']))[:top]}

    directories = {key:measure_totals(dirs[key],ELF_FIELDS) for key in sorted(dirs)}
    counts = {key:sum(hit['budget']==key for hit in hits) for key in budgets}
    summary = {'gate':'FAIL' if hits else 'PASS' if budgets else 'NOT_CONFIGURED','budgets':budgets,
               'violation_counts':counts,'totals':totals,'object_counts':scope_counts,
               'package_totals':measure_totals(rpm_pairs,RPM_FIELDS),
               'contributions':{key:{'objects':len(rows),'delta_bytes':None if None in rows else sum(rows)}
                                for key,rows in sorted(contributions.items())}}
    detail = {'objects':objects,'packages':package_rows,'directories':directories,'violations':hits,
              'top_growth':{'objects':leading(objects,'path'),'packages':leading(package_rows,'package')}}
    return summary,detail


def write_resource_csvs(output, summary, detail):
    def total_fields(metric):
        return ({key:metric[key] for key in TOTAL_COLUMNS if key in metric} |
                {side+'_'+field:metric[field][side] for field in ('measured_objects','unmeasured_objects') for side in SIDES})

    def flat(rows, aggregate):
        for row in rows:
            yield ({key:value for key,value in row.items() if key!='metrics'} |
                   {f'{key}_{side}':value if value is not None else 'not recorded'
                    for key,metric in row['metrics'].items()
                    for side,value in (total_fields(metric) if aggregate else metric).items()})
    def total_rows():
        for label,items in (('scope',summary['totals']),('directory',detail['directories']),
                            ('package_inventory',{'all':summary['package_totals']})):
            for name,metrics in items.items():
                for field,values in metrics.items():
                    yield {'group':label,'name':name,'metric':field} | total_fields(values)
        for name,values in summary['contributions'].items():
            yield {'group':'change','name':name,'metric':'file_bytes','delta':values['delta_bytes'],'objects':values['objects']}
        for hit in detail['violations']:
            yield {'group':'budget','name':hit['subject'],'metric':hit['budget'],
                   'delta':hit['delta_bytes'],'growth_percent':hit['growth_percent']}
    def write(name,fields,rows):
        csv_rows(output/name,fields,({k:'not recorded' if v is None else v for k,v in row.items()} for row in rows))
    write(FILES[0],('group','name','metric','baseline','candidate','delta','objects','growth_percent',*TOTAL_COLUMNS[3:]),total_rows())
    for name,keys,metrics,rows in (
        (FILES[1],('path','baseline_path','candidate_path','baseline_scope','candidate_scope','baseline_package','candidate_package','change'),ELF_FIELDS,detail['objects']),
        (FILES[2],('package','growth_metric'),ELF_FIELDS+RPM_FIELDS,detail['packages'])):
        columns = TOTAL_COLUMNS if name==FILES[2] else (*SIDES,'delta')
        write(name,(*keys,*(f'{metric}_{side}' for metric in metrics for side in columns)),flat(rows,name==FILES[2]))
    if partitions := list(partition_rows(output)):
        write(FILES[3],('name','kind','baseline_format','candidate_format','baseline','candidate','delta'),partitions)
    return [name for name in FILES if (output/name).is_file()]
