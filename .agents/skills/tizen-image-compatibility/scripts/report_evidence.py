#!/usr/bin/env python3
"""Read verified object evidence without unpacking or executing target code."""
import argparse,gzip,json,sys
from pathlib import Path
from compat.artifacts import load_integrity,verify_gzip,ArtifactIntegrityError
from compat.evidence_shards import CATALOG,eligible,raw_stream
from compat.report_io import open_payload


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--report',type=Path,required=True)
    group=p.add_mutually_exclusive_group(required=True);group.add_argument('--object-id');group.add_argument('--list-objects',action='store_true');group.add_argument('--ref')
    p.add_argument('--kind',default='structure');p.add_argument('--output',type=Path);p.add_argument('--raw',action='store_true')
    args=p.parse_args(argv);root=args.report.resolve()
    try:
        summary=json.loads((root/'run-summary.json').read_text());pointer=summary.get('artifact_integrity',{})
        if pointer.get('status')!='VERIFIED':raise ValueError('Report integrity is not verified')
        ledger=load_integrity(root,pointer)
        if args.ref:
            ref=args.ref
        else:
            if CATALOG not in ledger:raise ValueError('Object catalog is not attested')
            verify_gzip(root/CATALOG,expected=ledger[CATALOG])
            with open_payload(root/CATALOG) as stream:payload=stream.read(128*1024**2+1)
            if len(payload)>128*1024**2:raise ValueError('Object catalog budget exceeded')
            catalog=json.loads(payload)
            if catalog.get('schema')!='tizen-object-evidence/1':raise ValueError('Invalid object catalog')
            if args.list_objects:
                for ident,row in sorted(catalog['objects'].items()):print(json.dumps(row,ensure_ascii=False,sort_keys=True))
                return 0
            row=catalog['objects'].get(args.object_id)
            if row is None:raise ValueError('Object ID not found; use --list-objects')
            ref=row['details'].get(args.kind)
            if ref is None:raise ValueError('Requested evidence kind is unavailable')
        if not eligible(ref) or ref not in ledger:raise ValueError('Invalid or unattested evidence reference')
        verify_gzip(root/ref,expected=ledger[ref],payload_sha256=Path(ref).name.split('.')[0])
        with (raw_stream(root/ref) if args.raw else open_payload(root/ref)) as stream:data=stream.read(128*1024**2+1)
        if len(data)>128*1024**2:raise ValueError('Evidence read budget exceeded')
        if args.output:
            target=args.output.resolve()
            if target.is_relative_to(root):raise ValueError('Output must be outside the immutable report')
            with target.open('xb') as out:out.write(data)
        elif args.raw:sys.stdout.buffer.write(data)
        else:sys.stdout.write(data.decode('utf-8'))
        return 0
    except (OSError,ValueError,KeyError,RecursionError,ArtifactIntegrityError) as exc:
        print('EVIDENCE_READ_FAILED '+type(exc).__name__,file=sys.stderr);return 3


if __name__=='__main__':raise SystemExit(main())
