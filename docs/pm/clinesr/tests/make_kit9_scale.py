"""Generate a full-size synthetic KIT-9 benchmark inside .local-work."""
import csv
import gzip
import json
from pathlib import Path
import sys

workspace = Path(__file__).resolve().parents[4]
work = Path(sys.argv[1]).resolve()
local = workspace / '.local-work'
if local.is_symlink() or not work.is_relative_to(local) or work == local:
    raise SystemExit('Choose a new WORK directory under .local-work')
work.mkdir(parents=True)
for side in ('base','cand'):
    (work/side).mkdir()
for side in ('BASE','CAND'):
    (work/f'{side}.map').touch()

tag = 'f000009'
report = work/f'report-{tag}'
report.mkdir()
N=1_500_000
EX=19022
DF=1257
objects=24_000
pkgs=5689
TARGET=EX+DF
fields='id dimension component interface baseline candidate status reason_code text_ref evidence'.split()

def emit_array(stream,items):
    for i,row in enumerate(items):
        if i:
            stream.write(',')
        stream.write(json.dumps(row,separators=(',',':')))

def make_row(i):
    code='EXPORT_REMOVED' if i<EX else 'DEFAULT_VERSION_LOOKUP_LOST'
    j=0 if i<1600 else i%797
    leaf=f'/artefact/{j:05d}' + ('_test' if j%31==0 else '')
    name='contract'+ ('@@V1' if code=='DEFAULT_VERSION_LOOKUP_LOST' else '')
    return dict(id=f'F-{i:09d}',dimension='abi',component=leaf,interface=name,
                baseline={'name':name,'binding':'GLOBAL'} if i<EX else name,
                candidate=None,status='INCOMPATIBLE',reason_code=code,text_ref=0,
                removal_context={'binding':'GLOBAL','versioned':'@@' in name,
                                 'observed_importers':{'baseline':i%3,'candidate':0}} if i<EX else {})

with (report/'findings.csv').open('w',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(fields)
    for i in range(TARGET):
        row=make_row(i)
        writer.writerow([json.dumps(row[k],separators=(',',':')) if isinstance(row.get(k),dict) else row.get(k,'') for k in fields])
    payload=','.join(('linking','/artefact/observed','static contract','baseline','candidate','UNKNOWN',
                      'CONTRACT_UNVERIFIED','0','"['+'x'*1295+']"'))+'\n'
    for i in range(TARGET,N):
        f.write(f'F-{i:09d},'+payload)
with (report/'results.json').open('w') as f:
    f.write('{"texts":[{}],"manifest_files":{'+','.join(f'"{side}":"{side}-manifest.json.gz"' for side in ('baseline','candidate'))+'},"findings":[')
    emit_array(f,(make_row(i) for i in range(TARGET)))
    row=json.dumps(dict(dimension='linking',status='UNKNOWN',reason_code='CONTRACT_UNVERIFIED',
                        evidence=['K'*346],component='/artefact/observed'),separators=(',',':'))[1:]
    for i in range(TARGET,N):
        f.write(f',{{"id":"F-{i:09d}",'+row)
    f.write(']}')
with (report/'elf-symbol-summary.csv').open('w',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(('component','baseline_path','baseline_package_id'))
    for j in range(objects):
        leaf=f'/artefact/{j:05d}'+('_test' if j%31==0 else '')
        writer.writerow((leaf,leaf,'P-'+str(j%pkgs)))
for side in ('baseline','candidate'):
    with gzip.open(report/f'{side}-manifest.json.gz','wt',compresslevel=3) as f:
        f.write('{"elf_objects":[')
        def elfs():
            for j in range(objects):
                leaf=f'/artefact/{j:05d}'+('_test' if j%31==0 else '')
                q=dict(path=leaf,package_path=leaf,build_id=f'{j:040x}',sha256=f'{j:064x}',size=4096,
                       elf_runtime_role='RUNTIME',type='DYN (Shared object file)',
                       imports=[{'name':f'reference{n}','binding':'GLOBAL'} for n in range(32)],
                       exports=[{'name':'contract@@V1','binding':'WEAK'},{'name':'contract','binding':'GLOBAL'}]+
                               [{'name':f'inventory{n}','binding':'WEAK'} for n in range(32)])
                if j<343:
                    q.update(export_inventory_status='UNKNOWN',export_inventory_reason_code='DUPLICATE_DYNSYM_IDENTITY',
                             duplicate_dynsym_identities=['contract'],complete=True)
                    q['exports'].append(q['exports'][1])
                yield q
        emit_array(f,elfs())
        f.write(']}')
with (report/'weak-export-review.csv').open('w') as f:
    f.write('review_id,symbols\n')
    for i in range(698):
        f.write(f'R-{i},{210 if i<190 else 209}\n')
(report/'run-summary.json').write_text(json.dumps(dict(
    finding_counts={'INCOMPATIBLE':TARGET,'UNKNOWN':N-TARGET},
    statistics={'baseline':{'rpm_total':pkgs},'candidate':{'rpm_total':pkgs},
                'requirements':{'by_kind':{'UNVERSIONED_IMPORT':{'satisfied':610656,'failed':0,'unknown':N-TARGET}}}},
    removed_exports={'findings':EX,'by_reason':{'EXPORT_REMOVED':EX}},
    review={'groups_required':698,'required':146072},scope='RPM_REPOSITORY_PAYLOAD'),indent=2))
(work/f'run-{tag}.metrics').write_text(f'{tag} exit=1 wall_seconds=0.00 peak_rss_mb=0.00\n')
for file in sorted(report.iterdir()):
    print(file.name,file.stat().st_size)
print('total',sum(f.stat().st_size for f in report.iterdir()))
