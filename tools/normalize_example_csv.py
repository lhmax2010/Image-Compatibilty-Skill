#!/usr/bin/env python3
"""Canonical LF record separators for the checked-in synthetic snapshot only."""
from pathlib import Path
import csv,json,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.agents/skills/tizen-image-compatibility/scripts'))
from compat.artifacts import load_integrity,publish_integrity,record_report_artifact
from compat.report_io import csv_reader
csv.field_size_limit(256*1024**2)

def normalize(root):
    summary=json.loads((root/'run-summary.json').read_text());ledger=load_integrity(root,summary['artifact_integrity'])
    for p in root.glob('*.csv'):
        with p.open(newline='') as f:rows=list(csv.reader(f))
        with p.open('w',newline='') as f:csv.writer(f,lineterminator='\n').writerows(rows)
        if p.name in ledger:ledger[p.name]=ledger[p.name]|record_report_artifact(p)
    for p in root.glob('*.md'):
        p.write_text('\n'.join(line.rstrip() for line in p.read_text().splitlines()).rstrip()+'\n')
        if p.name in ledger:ledger[p.name]=ledger[p.name]|record_report_artifact(p)
    ref=publish_integrity(root,ledger)
    for name in ('run-summary.json','results.json'):
        p=root/name;data=json.loads(p.read_text());data['artifact_integrity']=ref
        if isinstance(data.get('run_summary'),dict):data['run_summary']['artifact_integrity']=ref
        p.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
if __name__=='__main__':normalize(Path(sys.argv[1]))
