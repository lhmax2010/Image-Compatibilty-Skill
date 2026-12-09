"""Additive source-package associations and low-confidence RPM/ELF correlations."""
from collections import Counter,defaultdict
from .core import canonical
from .report_io import csv_rows


def identity(package):
    source=package.get('sourcerpm')
    source=source if source and source not in ('(none)','None') else None
    return dict(binary_package=package.get('name'),binary_nevra=[package.get(k) for k in ('name','epoch','version','release','arch')],
                source_rpm=source,source_status='OBSERVED' if source else 'UNAVAILABLE')


class Index:
    def __init__(self,manifest):
        self.repository='repository' in manifest;self.scope=('AVAILABLE_RPM_PAYLOAD' if self.repository else 'INSTALLED_RPMDB' if manifest.get('package_inventory',{}).get('source_kind')=='installed_rpmdb' else 'UNVERIFIED_RPM_METADATA')
        self.by_path=defaultdict(list);self.by_package_component=defaultdict(list);self.by_archive={};self.objects={o['path']:o for o in manifest.get('elf_objects',[])}
        self.rows=manifest.get('repository',{}).get('archives',[]) if self.repository else []
        if self.repository:
            for row in self.rows:
                if row.get('metadata_status')=='COMPLETE':
                    self.by_archive[row['id']]=row['package']
                    for path in row.get('objects',[]):self.by_path[path].append(row['package'])
        else:
            for package in manifest.get('packages',[]):
                self.by_package_component[package['name']+':'+package.get('arch','')].append(package)
                for path in package.get('files',[]):self.by_path[path].append(package)
        self.complete=self.repository or (self.scope=='INSTALLED_RPMDB' and manifest.get('package_inventory',{}).get('status')=='COMPLETE')

    def owners(self,path):
        rows=self.by_path.get(path,[])
        return dict(scope=self.scope,status='COMPLETE' if len(rows)==1 and self.complete else 'UNKNOWN',packages=[identity(p) for p in rows])

    def observations(self,side):
        conflicts=[];crosschecks=[];paths=defaultdict(list)
        for row in self.rows:
            if row.get('metadata_status')!='COMPLETE':continue
            for item in row.get('payload_files',[]):
                if item.get('type')=='file':paths[item['path']].append((row['id'],item.get('sha256')))
            requirements={r['name'] for r in row['package'].get('requires',[])}
            for path in row.get('objects',[]):
                obj=self.objects.get(path,{})
                for needed in sorted(set(obj.get('needed',[]))):
                    match=sorted(r for r in requirements if r==needed or r.startswith(needed+'('))
                    crosschecks.append(dict(side=side,archive_id=row['id'],component=path,needed=needed,requires=match,
                        reason_code='RPM_NEEDED_DECLARATION_OBSERVED' if match else 'RPM_NEEDED_DECLARATION_NOT_OBSERVED',
                        status='UNKNOWN',severity='LOW',evidence_level='METADATA_CORRELATION_ONLY',
                        limitation='A SONAME declaration is not proof of installed dependency resolution; named-package or indirect requirements may be sufficient.'))
        for path,rows in sorted(paths.items()):
            if len({r[0] for r in rows})<2:continue
            hashes={r[1] for r in rows if r[1]}
            missing=any(not r[1] for r in rows)
            if len(hashes)>1 or missing:
                conflicts.append(dict(side=side,path=path,package_count=len({r[0] for r in rows}),archive_ids=sorted({r[0] for r in rows}),
                    distinct_contents=len(hashes),reason_code='PACKAGE_FILE_CONTENT_UNAVAILABLE' if missing else 'PACKAGE_FILE_CONTENT_CONFLICT',
                    status='UNKNOWN',severity='LOW',limitation='Available archives are not evidence that conflicting files are simultaneously installed.'))
        return conflicts,crosschecks


def enrich(result,a,b):
    indexes={side:Index(m) for side,m in (('baseline',a),('candidate',b))}
    sdk_indexes={side:Index(m.get('sdk_package_manifest',{})) for side,m in (('baseline',a),('candidate',b))}
    pairs={p['component']:p for p in result.get('repository',{}).get('elf_pairs',[])}
    package_pairs={'/@repository/'+p['id']:p for p in result.get('repository',{}).get('packages',[])}
    for f in result['findings']:
        association={}
        active=sdk_indexes if f.get('package_ownership',{}).get('scope')=='sdk' else indexes
        for side,index in active.items():
            path=pairs.get(f['component'],{}).get(side+'_object',f['component'])
            current=index.owners(path)
            if f.get('dimension')=='packages' and f['component'] in index.by_package_component:
                records=index.by_package_component[f['component']]
                current=dict(scope=index.scope,status='COMPLETE' if index.complete and len(records)==1 else 'UNKNOWN',packages=[identity(p) for p in records])
            if pair:=package_pairs.get(f['component']):
                rows=[index.by_archive[k] for k in pair.get(side+'_archives',[]) if k in index.by_archive]
                current=dict(scope=index.scope,status='COMPLETE' if len(rows)==1 else 'UNKNOWN',packages=[identity(p) for p in rows])
            association[side]=current
        if any(v['packages'] for v in association.values()):f['binary_source_packages']=association
    conflicts=[];checks=[]
    for side,index in indexes.items():
        c,x=index.observations(side);conflicts.extend(c);checks.extend(x)
    result['package_metadata_observations']=dict(file_conflicts=conflicts,needed_crosschecks=checks,
        counts_by_reason=dict(sorted(Counter(row['reason_code'] for row in conflicts+checks).items())),
        limitation='Correlations and available-file conflicts only; no finding grade, ID or reason changes.')
    for row in result.get('package_results',[]):
        row.update(baseline_sourcerpm=(row.get('baseline_package') or {}).get('sourcerpm'),candidate_sourcerpm=(row.get('candidate_package') or {}).get('sourcerpm'))
    for row in result.get('repository',{}).get('packages',[]):
        for side,index in indexes.items():
            row[side+'_sourcerpm']=sorted({index.by_archive[k]['sourcerpm'] for k in row.get(side+'_archives',[]) if k in index.by_archive and index.by_archive[k].get('sourcerpm')})


def write(output,result):
    rows=[dict(finding_id=f['id'],**f['binary_source_packages']) for f in result['findings'] if f.get('binary_source_packages')]
    csv_rows(output/'package-attribution.csv',('finding_id','baseline','candidate'),rows)
    data=result['package_metadata_observations']
    csv_rows(output/'package-conflicts.csv',('side','path','package_count','archive_ids','distinct_contents','reason_code','status','severity','limitation'),data['file_conflicts'])
    csv_rows(output/'package-needed-crosscheck.csv',('side','archive_id','component','needed','requires','reason_code','status','severity','evidence_level','limitation'),data['needed_crosschecks'])
