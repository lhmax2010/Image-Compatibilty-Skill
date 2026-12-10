"""Shell-variant and pre-execution receipt regressions, host synthetic only."""
import base64
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch
from dataclasses import replace
from test_framework import Environment
import test_plan_exchange as fixtures
from test_day2_device import Transport
from compat import device_protocol as wire
from compat.device_verify import run_device
from compat.plan_exchange import block_sha,validate_results
from compat.sdb_runtime import SdbRuntimeError

LEGACY_BODY=r'''root=$1
exec timeout -k 2 3 find "$root" -type f -exec sh -c '
 for p do
  x=$(sha256sum "$p")
  printf "ENTRY|%s|1|fixture\n" "${x%% *}"
 done
' sh {} +
'''


class DigestReceiptTests(Environment):
    def test_path_shell_control_old_103_and_current_strict_field(self):
        if not all(shutil.which(p) for p in ('find','timeout','readlink','stat','base64')):
            self.skipTest('Host producer control needs standard filesystem tools')
        fake=self.base/'bin';fake.mkdir();tree=self.base/'tree';tree.mkdir();(tree/'item').write_text('x')
        shell=fake/'sh'
        shell.write_text('#!'+sys.executable+'\nimport os,sys\na=sys.argv[1:]\nif a and a[0]=="-c": a[1]=a[1].replace("${x%% *}","$x")\nos.execv("/bin/sh",["/bin/sh",*a])\n');shell.chmod(0o755)
        sumtool=fake/'sha256sum';sumtool.write_text('#!/bin/sh\nprintf "%s  %s\\n" "'+'a'*64+'" "/'+'p'*36+'"\n');sumtool.chmod(0o755)
        env=os.environ|{'PATH':str(fake)+os.pathsep+os.environ.get('PATH','')}
        def run(body):
            p=subprocess.run(['/bin/sh','-c',body,'fixture',str(tree),'1','3'],env=env,capture_output=True,text=True,timeout=5)
            self.assertEqual(p.returncode,0,p.stderr)
            return p.stdout.splitlines()
        old=run(LEGACY_BODY);self.assertEqual(len(old[0].split('|')[1]),103)
        body=wire.INVENTORY.removeprefix(wire.BIND)
        new=run(body);self.assertTrue(new)
        for row in new:
            if row.startswith('ENTRY|'):self.assertRegex(row.split('|')[1],r'^[a-f0-9]{64}$')
            else:self.assertEqual(row,'UNREADABLE=1')

    def test_admission_transport_failure_writes_valid_zero_execution_receipt(self):
        p,_=fixtures.ExchangeTests().plan();a=fixtures.ExchangeTests().auth(p)
        class Broken(Transport):
            def shell(self,op,*args,**kw):
                if op==wire.INVENTORY:raise SdbRuntimeError('Synthetic inventory error','TRANSPORT_ERROR')
                return super().shell(op,*args,**kw)
        out=self.base/'blocked'
        v=run_device(p,block_sha(p),a,out,phase='admit',transport=Broken())
        self.assertEqual(v['totals'],{'NOT_EXECUTED':len(p['items'])});validate_results(v,p)
        receipt=json.loads((out/'device-run-receipt.json').read_text())
        self.assertEqual(receipt['executed_count'],0);self.assertEqual(receipt['stage_reached'],'INVENTORY')
        self.assertIn(receipt['scratch_cleanup_status'],('NOT_APPLICABLE','NOT_VERIFIED'))
        self.assertEqual(receipt['reason_counts'],{'ADMISSION_TRANSPORT':len(p['items'])})

    def test_attached_path_is_rejected_without_dispatch_or_repair(self):
        p,_=fixtures.ExchangeTests().plan();a=fixtures.ExchangeTests().auth(p)
        class BadField(Transport):
            def shell(self,op,*args,**kw):
                r=super().shell(op,*args,**kw)
                if op==wire.INVENTORY:
                    lines=r.text.splitlines();prefix='\n'.join(x for x in lines if not x.startswith('ENTRY|'))
                    entry='ENTRY|'+'a'*64+'  /synthetic/item|64|'+base64.b64encode(b'/usr/bin/fixture').decode()
                    return replace(r,text=prefix+'\n'+entry+'\n')
                return r
        t=BadField();out=self.base/'bad-field';v=run_device(p,block_sha(p),a,out,phase='execute',transport=t)
        self.assertEqual(v['totals'],{'NOT_EXECUTED':len(p['items'])})
        self.assertEqual(v['reason_counts'],{'ADMISSION_INVENTORY_PROTOCOL':len(p['items'])})
        self.assertNotIn('CPU',t.calls);self.assertNotIn('LOADER_RELOCATE',t.calls)
        self.assertEqual(json.loads((out/'device-run-receipt.json').read_text())['executed_count'],0)

    def test_post_dispatch_inconclusive_result_keeps_existing_schema(self):
        p,_=fixtures.ExchangeTests().plan();a=fixtures.ExchangeTests().auth(p)
        v=run_device(p,block_sha(p),a,self.base/'executed',phase='execute',transport=Transport(mode='cpu_gap'))
        validate_results(v,p);self.assertEqual(v['totals'],{'INCONCLUSIVE':1})

    def test_bad_producer_digest_is_unreadable_not_an_entry(self):
        fake=self.base/'bin';fake.mkdir();tree=self.base/'tree';tree.mkdir();(tree/'item').write_text('x')
        tool=fake/'sha256sum';tool.write_text('#!/bin/sh\nprintf "bad-digest  fixture\\n"\n');tool.chmod(0o755)
        code=wire.INVENTORY.removeprefix(wire.BIND)
        r=subprocess.run(['/bin/sh','-c',code,'fixture',str(tree),'1','3'],
            env=os.environ|{'PATH':str(fake)+os.pathsep+os.environ.get('PATH','')},
            capture_output=True,text=True,timeout=5)
        self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,'UNREADABLE=1\n')
        for op in (wire.ADMIT,wire.IDENTITY):self.assertNotIn('${x%% *}',op)
        from compat.device_launch import PIN
        self.assertNotIn('${x%% *}',PIN);self.assertIn('-exec /bin/sh -c',wire.INVENTORY)

    def test_identity_transport_error_before_test_is_not_executed(self):
        p,_=fixtures.ExchangeTests().plan();a=fixtures.ExchangeTests().auth(p)
        class Broken(Transport):
            def shell(self,op,*args,**kw):
                if op==wire.IDENTITY:raise SdbRuntimeError('Synthetic pre-test identity failure','TRANSPORT_ERROR')
                return super().shell(op,*args,**kw)
        out=self.base/'identity-failure';t=Broken()
        v=run_device(p,block_sha(p),a,out,phase='execute',transport=t)
        self.assertEqual(v['totals'],{'NOT_EXECUTED':1});self.assertNotIn('CPU',t.calls)
        self.assertEqual(json.loads((out/'device-run-receipt.json').read_text())['executed_count'],0)

    def test_pin_transport_error_is_not_counted_as_test_dispatch(self):
        p,_=fixtures.ExchangeTests().plan();a=fixtures.ExchangeTests().auth(p)
        class Broken(Transport):
            operation_dispatched=False
            def shell(self,op,*args,**kw):
                if op==wire.CPU:raise SdbRuntimeError('Synthetic pin transport failure','TRANSPORT_ERROR')
                return super().shell(op,*args,**kw)
        out=self.base/'pin-failure';v=run_device(p,block_sha(p),a,out,phase='execute',transport=Broken())
        self.assertEqual(v['totals'],{'NOT_EXECUTED':1})
        r=json.loads((out/'device-run-receipt.json').read_text());self.assertEqual(r['executed_count'],0)
        self.assertEqual(r['dispatch_attempted_count'],0)

    def test_missing_receipt_is_explicitly_blocked(self):
        from compat.device_verify import load_results_receipt
        p,_=fixtures.ExchangeTests().plan()
        with self.assertRaisesRegex(ValueError,'DEVICE_RESULTS_RECEIPT_MISSING'):
            load_results_receipt(self.base/'absent',p)
