#!/usr/bin/env python3
"""Reproduce a SYNTHETIC hash-exchange chain; no SDB executable or device access."""
import argparse,base64,contextlib,copy,csv,io,json,time
from pathlib import Path
from unittest.mock import patch
from compat.core import canonical,write_json
from compat.plan_exchange import create_exchange,block_sha,save_block,print_block
from compat.device_verify import run_device
from compat.report_io import csv_reader


class FakeDevice:
    synthetic=True
    def shell(self,operation,*args,timeout=4):
        from compat import device_protocol as wire
        from compat.sdb_runtime import Response
        session=['UID=1000','BOOT=12345678-1234-1234-1234-123456789abc']
        if operation==wire.ADMIT:
            rows=session+['ARCH=armv7l','BUILD=synthetic-build','DEVICE='+'c'*64,'LOADER='+'b'*64,'CAPS=0000','KERNEL=aarch64',
                'LOADER_ELF='+' '.join(str(x) for x in b'\x7fELF\x01\x01'+bytes(12)+bytes([40,0]))]
        elif operation==wire.INVENTORY:
            rows=session+['ENTRY|'+'a'*64+'|64|'+base64.b64encode(b'/usr/bin/fixture').decode()]
        elif operation==wire.IDENTITY:rows=session+['SHA='+'a'*64,'SIZE=64']
        elif operation==wire.CPU:
            rows=session+['AUXV_ELF_CLASS=1','CPUINFO='+base64.b64encode(b'Features : vfp\n').decode(),
                          'AUXV='+base64.b64encode(b'16 0 26 0 0 0\n').decode()]
        elif operation in (wire.LOADER_LIST,wire.LOADER_RELOCATE):rows=session+['fixture => /synthetic/provider (0x1000)']
        else:raise AssertionError('Fixture does not permit this operation')
        return Response('synthetic','\n'.join(rows)+'\n',0,1.0,())


def create(report,output):
    from verification_plan import main
    output=Path(output);output.mkdir(exist_ok=False)
    # This catalog explicitly supplies fake build/loader/object identities so
    # absent real device identity never becomes an invented native observation.
    rows=[]
    with (Path(report)/'findings.csv').open(newline='') as stream:
        for row in csv_reader(stream):
            if row['reason_code']=='UNSUPPORTED_ISA_CANDIDATE':
                rows.append({'id':row['id'],'reason_code':row['reason_code'],'status':row['status'],'severity':'HIGH',
                             'component':'/usr/bin/fixture','interface':'ISA feature idiv','observation_side':'candidate'})
    if not rows:raise ValueError('Expected synthetic ISA candidates')
    isa_count=len(rows)
    rows.append({'id':'TC-synthetic-requirement','reason_code':'ALSO_UNSATISFIED_IN_BASELINE','status':'UNKNOWN','severity':'INFO',
        'component':'/usr/bin/fixture','consumer':'/usr/bin/fixture','kind':'UNVERSIONED_IMPORT',
        'interface':'AVAILABLE_SET UNVERSIONED_IMPORT synthetic'})
    catalog=output/'synthetic-catalog';catalog.mkdir()
    obj={'path':'/usr/bin/fixture','sha256':'a'*64,'size':64,'machine':'ARM','interpreter':'/lib/fixture-loader'}
    loader={'path':'/lib/fixture-loader','sha256':'b'*64,'size':128,'machine':'ARM'}
    m={'image':{'name':'synthetic','format':'SYNTHETIC_EXCHANGE_FIXTURE','os_version':{'BUILD_ID':['synthetic-build']}},'elf_objects':[obj,loader]}
    for side in ('baseline','candidate'):write_json(catalog/(side+'-manifest.json'),m)
    with (catalog/'findings.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=tuple(dict.fromkeys(k for row in rows for k in row)));writer.writeheader();writer.writerows(rows)
    plan=create_exchange(m,m,rows,created='2026-12-08T00:00:00Z');save_block(catalog/'plan-exchange.json',plan)
    captured=io.StringIO()
    with contextlib.redirect_stdout(captured):
        code=main(['export-exchange','--report',str(catalog),'--output',str(output/'exported')])
    if code:raise ValueError('Synthetic export failed')
    (output/'plan-block.txt').write_text(captured.getvalue())
    auth={'schema':'device-authorization/1','sdb_serial':'synthetic-fixture','device_fingerprint_sha256':'c'*64,
          'fingerprint_source':'MACHINE_ID','build_id':'synthetic-build','plan_sha256':plan['plan_sha256'],
          'exchange_sha256':block_sha(plan),'allowed_test_types':['CPU_FEATURES','FILE_IDENTITY','LOADER_LIST','LOADER_RELOCATE'],'allow_target_resolver_code':True,
          'device_root_allowlist':['/usr/bin'],'expires_utc':'2099-01-01T00:00:00Z','signed_by':'OWNER'}
    # Fake pins cannot attest a real image. Rehearsal uses an in-process transport only.
    private=output/'authorization.synthetic.json';save_block(private,auth);private.chmod(0o600)
    with patch('compat.device_verify.time.monotonic',return_value=1.0):
        results=run_device(plan,block_sha(plan),auth,output/'fake-device',phase='execute',transport=FakeDevice())
    text=io.StringIO()
    with contextlib.redirect_stdout(text):print_block(results)
    (output/'results-block.txt').write_text(text.getvalue())
    with contextlib.redirect_stdout(io.StringIO()):
        code=main(['ingest-exchange','--report',str(catalog),'--exchange',str(output/'exported/plan-exchange.json'),
                   '--results',str(output/'fake-device/device-results.json'),'--output',str(output/'observed')])
    if code:raise ValueError('Synthetic ingest failed')
    state=json.loads((output/'observed/validation-summary.json').read_text())
    compact={key:state[key] for key in ('schema','plan_sha256','totals','evidence_source','formal_compatibility')}
    text=io.StringIO()
    with contextlib.redirect_stdout(text):print_block(compact)
    (output/'validation-block.txt').write_text(text.getvalue())
    (output/'README.md').write_text('# Synthetic split-host exchange\n\n'
        'No device, SDB client, target program or loader runs. The catalog uses explicit fake build, loader and target identities. '
        'It links the input ISA observations without claiming those fake identities were collected from an image.\n\n'
        'The three compact pasted blocks and their canonical SHA256 lines are '
        '[plan](plan-block.txt), [fake-device results](results-block.txt) and [ingested counts](validation-block.txt). '
        'The [derived observation report](observed/index.html) stays SYNTHETIC; original static records stay unchanged.\n\n'
        'Expected: one aggregate CPU_FEATURES item plus one unknown-requirement consumer LOADER_RELOCATE item; '+str(isa_count)+' synthetic reproduced ISA observations and one resolved synthetic requirement. '
        'zero target executions, formal compatibility UNKNOWN. These are protocol controls, never real Runtime PASS.\n')
    return state


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--report',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();result=create(args.report,args.output)
    print(canonical({key:result[key] for key in ('schema','totals','evidence_source','formal_compatibility')}))
