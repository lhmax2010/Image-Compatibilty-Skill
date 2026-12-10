#!/usr/bin/env python3
"""Admit or collect owner-authorized hash-bound read-only device observations."""
import argparse,os,shutil,sys
from pathlib import Path
from compat.plan_exchange import load_document,validate_plan,print_block
from compat.device_verify import run_device


def make_transport(auth,raw):
    from compat.core import Tools,load_config
    from compat.sdb_runtime import SdbTransport,SdbRuntimeError
    executable=shutil.which('sdb')
    if executable is None:raise SdbRuntimeError('SDB unavailable','TRANSPORT_ERROR')
    tools=Tools(raw,load_config(None))
    tools.raw.chmod(0o700)
    if auth.get('launch_policy')=='NO_NEW_PRIVS_ZERO_CAPS':
        from compat.device_launch import ZeroCapsTransport
        return ZeroCapsTransport(tools,executable,auth['sdb_serial'],auth['launch_wrapper_path'],auth['launch_wrapper_sha256'],auth.get('unprivileged_identity','65534:65534'))
    return SdbTransport(tools,executable,auth['sdb_serial'])


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=('admit','execute'))
    parser.add_argument('--plan',required=True,type=Path)
    parser.add_argument('--plan-sha256',required=True)
    parser.add_argument('--authorization',type=Path)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--dry-run',action='store_true',help='Use only an in-process synthetic transport; never contact SDB')
    args=parser.parse_args(argv)
    try:
        plan=validate_plan(load_document(args.plan));auth=None
        if args.authorization and args.authorization.exists():auth=load_document(args.authorization,limit=65536,private=True)
        output=args.output.resolve()
        for path in [args.plan,*([args.authorization] if args.authorization else [])]:
            source=path.resolve()
            if output==source or output in source.parents:raise ValueError('OUTPUT_OVERLAP')
        # No factory is called until the external owner file and both plan pins pass.
        if args.dry_run:
            from compat.device_rehearsal import FakeTransport
            factory=lambda authorization,raw:FakeTransport(plan,authorization)
        else:factory=make_transport
        value=run_device(plan,args.plan_sha256,auth,output,phase=args.phase,factory=factory)
        print_block(value)
        return 3 if value['evidence_source']=='NOT_CONTACTED' or value['side']=='UNKNOWN' or any(i['status'] in ('NOT_EXECUTED','INCONCLUSIVE') for i in value['items']) else 0
    except (OSError,ValueError,KeyError,TypeError):
        print('DEVICE_VERIFICATION_BLOCKED',file=sys.stderr);return 3


if __name__=='__main__':raise SystemExit(main())
