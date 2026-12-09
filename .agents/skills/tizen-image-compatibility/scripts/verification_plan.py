#!/usr/bin/env python3
"""Show static risk plans or append an independently reviewed device observation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

from compat.core import InputError,write_json
from compat.verification_plan import read_plans,dispatch,ingest


def payload(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):raise InputError('VERIFICATION_INPUT_NOT_REGULAR')
        data=stream.read(16*1024**2+1);after=os.fstat(stream.fileno())
        if (before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns):
            raise InputError('VERIFICATION_INPUT_CHANGED')
    if len(data)>16*1024**2:raise InputError('VERIFICATION_INPUT_BUDGET_EXCEEDED')
    return data


def decode(data):
    value=json.loads(data)
    if not isinstance(value,dict):raise InputError('VERIFICATION_DOCUMENT_INVALID')
    return value


def document(path):return decode(payload(path))


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=('show','run','ingest','export-exchange','ingest-exchange'))
    parser.add_argument('--report',required=True,type=Path)
    parser.add_argument('--plan-id')
    parser.add_argument('--config',type=Path)
    parser.add_argument('--receipt',type=Path)
    parser.add_argument('--exchange',type=Path)
    parser.add_argument('--results',type=Path)
    parser.add_argument('--previous',type=Path)
    parser.add_argument('--regenerate-exchange',action='store_true',help='Create a new bounded plan from immutable existing evidence')
    parser.add_argument('--review',type=Path)
    parser.add_argument('--output',type=Path)
    flag=parser.add_mutually_exclusive_group()
    flag.add_argument('--execute',action='store_true');flag.add_argument('--admit',action='store_true')
    args=parser.parse_args(argv)
    try:
        root=args.report.resolve()
        if args.phase in ('export-exchange','ingest-exchange'):
            from compat.plan_exchange import export_report,load_document,save_block,print_block,ingest_exchange,save_validation
            from compat.report_io import csv_reader
            if args.execute or args.admit:raise InputError('Device dispatch cannot apply to exchange I/O')
            if args.output is None:raise InputError('Exchange output required')
            output=args.output.resolve()
            for source in (root,*[p.resolve() for p in (args.exchange,args.results,args.previous) if p]):
                if source==output or source in output.parents or output in source.parents:
                    raise InputError('Exchange output overlaps input')
            output.mkdir(parents=True,exist_ok=False,mode=0o700)
            if args.phase=='export-exchange':
                value=export_report(root,regenerate=args.regenerate_exchange);save_block(output/'plan-exchange.json',value);print_block(value);return 0
            if args.exchange is None or args.results is None:raise InputError('Exchange and results required')
            plan=load_document(args.exchange);results=load_document(args.results)
            expected=export_report(root,created=plan.get('created_utc'),regenerate=args.regenerate_exchange)
            if any(plan.get(key)!=expected.get(key) for key in ('plan_sha256','report_run_id','image_binding','target_arch','deferred_items')):
                raise InputError('Exchange does not belong to this report')
            previous=load_document(args.previous,limit=16*1024**2) if args.previous else None
            with (root/'findings.csv').open(newline='') as stream:
                value=ingest_exchange(plan,results,csv_reader(stream),previous=previous)
            save_block(output/'plan-exchange.json',plan);save_block(output/'device-results.json',results)
            save_validation(output,value)
            print(json.dumps({'schema':value['schema'],'totals':value['totals'],'formal_compatibility':'UNKNOWN'},sort_keys=True))
            return 0
        summary=document(root/'verification-plans.json')
        if args.phase=='show' and args.plan_id is None:
            print(json.dumps({key:summary.get(key) for key in ('schema','status','counts','reason_codes','target_executions')},sort_keys=True))
            return 0
        plan=next((p for p in read_plans(root,summary) if p['plan_id']==args.plan_id),None)
        if plan is None:raise InputError('VERIFICATION_PLAN_NOT_FOUND')
        if args.phase=='show':print(json.dumps(plan,sort_keys=True));return 0
        if args.output is None:raise InputError('VERIFICATION_OUTPUT_REQUIRED')
        output=args.output.resolve()
        runtime_config=None;runtime_inputs=[]
        if args.phase=='run':
            if args.config is None:raise InputError('VERIFICATION_RUNTIME_CONFIG_REQUIRED')
            runtime_config=document(args.config)
            from runtime_workflow import input_paths
            runtime_inputs=[Path(p).resolve() for p in input_paths(runtime_config)]
        for source in (root,*[p.resolve() for p in (args.config,args.receipt,args.review) if p],*runtime_inputs):
            if output==source or source in output.parents or output in source.parents:
                raise InputError('VERIFICATION_OUTPUT_OVERLAPS_INPUT')
        output.mkdir(parents=True,exist_ok=False,mode=0o700)
        if args.phase=='run':
            result=dispatch(plan,runtime_config,output,execute=args.execute,admit=args.admit)
        else:
            if args.execute or args.admit:raise InputError('Device flags cannot apply to observation import')
            if args.receipt is None:raise InputError('VERIFICATION_RECEIPT_REQUIRED')
            raw=payload(args.receipt);receipt=decode(raw)
            reviewed=payload(args.review) if args.review else None
            review=decode(reviewed) if reviewed is not None else None
            pin=hashlib.sha256(raw).hexdigest()
            result=ingest(plan,receipt,receipt_sha256=pin,review=review)
            evidence=output/'evidence';evidence.mkdir(mode=0o700)
            # Preserve reviewed data; never execute imported content.
            (evidence/'runtime-receipt.json').write_bytes(raw)
            if reviewed is not None:(evidence/'owner-review.json').write_bytes(reviewed)
        write_json(output/'verification-observation.json',result)
        print(json.dumps(result,sort_keys=True))
        return 0 if result['state']=='NOT_EXECUTED' else 3
    except (InputError,OSError,ValueError,KeyError,TypeError) as error:
        print('Verification plan error: '+type(error).__name__,file=sys.stderr);return 3


if __name__=='__main__':raise SystemExit(main())
