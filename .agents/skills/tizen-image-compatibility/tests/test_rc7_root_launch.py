"""Synthetic launch-path enforcement; no SDB or target execution."""
import subprocess
import os
from test_rc7_session_identity import measured
import shutil
import platform
import re
from dataclasses import replace
from unittest.mock import patch
import test_plan_exchange as fixtures
from test_day2_device import Transport
from test_framework import Environment
from compat.device_verify import run_device, authorize
from compat.plan_exchange import block_sha
from compat import device_protocol as wire


class RootLaunchTests(Environment):
    def test_pinned_transport_wraps_every_operation_and_refuses_changed_helper(self):
        from compat.device_launch import ZeroCapsTransport, PIN, SESSION_CACHE
        from compat.sdb_runtime import SdbTransport, Response, SdbRuntimeError
        calls=[]; sha='d'*64
        def shell(_self,op,*args,**kwargs):
            calls.append((op,args))
            text='BOOT=fixture-boot\nUID=1000\n'
            if op==SESSION_CACHE:text='SESSION_UID_CLASS=NON_ROOT\nBASE=/fixture/.cache\nMOUNT=rw\nSCRATCH_BASE_CLASS=SESSION_CACHE\n'
            if op.startswith(PIN):text=text.replace('UID=1000\n','')+'LAUNCHER_PIN='+sha+'\n'+measured('1000')+'SESSION_UID_CLASS=NON_ROOT\n'
            return Response('fixture',text,0,0,('fixture-evidence',))
        t=ZeroCapsTransport(self.tools,'fixture-sdb','fixture-selector','/fixture/.cache/private/launcher',sha)
        with patch.object(SdbTransport,'shell',shell):
            for op in (wire.ADMIT,wire.INVENTORY,wire.IDENTITY,wire.CPU,wire.LOADER_LIST,wire.LOADER_RELOCATE):
                t.shell(op,'fixture',timeout=10)
        self.assertEqual(len(calls),13)
        calls[:]=[c for c in calls if c[0]!=SESSION_CACHE]
        for index in range(1,len(calls),2):
            op,args=calls[index]
            self.assertIn('--exec /bin/sh',op);self.assertIn('__COMPAT_ZERO_CAPS_INPUT__',op)
        calls.clear();sha='e'*64
        with patch.object(SdbTransport,'shell',shell),self.assertRaises(SdbRuntimeError):t.shell(wire.CPU,'fixture')
        self.assertEqual(len(calls),1)

    def test_real_transport_framing_is_bounded_and_boot_change_fails_closed(self):
        from compat.device_launch import ZeroCapsTransport
        from compat.sdb_runtime import SdbRuntimeError
        calls=[];sha='d'*64;changed=False
        def run(args,timeout):
            command=args[1];calls.append(command)
            marker=re.search(r'(__SR_[a-f0-9]{32}__)%s',command)[1]
            is_pin='LAUNCHER_PIN=' in command
            boot='other-boot' if changed and not is_pin else 'fixture-boot'
            text='BOOT='+boot+'\nUID=1000\n'
            if 'SCRATCH_BASE_CLASS=' in command:text='SESSION_UID_CLASS=NON_ROOT\nBASE=/fixture/.cache\nMOUNT=rw\nSCRATCH_BASE_CLASS=SESSION_CACHE\n'
            if is_pin:text=text.replace('UID=1000\n','')+'LAUNCHER_PIN='+sha+'\n'+measured('1000')+'SESSION_UID_CLASS=NON_ROOT\n'
            return dict(stdout=text+'\n'+marker+'0\n',stdout_evidence='out',stderr_evidence='err')
        t=ZeroCapsTransport(self.tools,'fixture-sdb','fixture-selector','/fixture/.cache/private/launcher',sha)
        with patch.object(t,'_run',side_effect=run):
            t.shell(wire.ADMIT,'armv7l','SDB_SERIAL','fixture-build','/lib/fixture-loader',timeout=10)
            self.assertEqual(len(calls),3)
            self.assertTrue(all(len(c.encode())<=1900 for c in calls))
            changed=True
            with self.assertRaises(SdbRuntimeError) as error:t.shell(wire.CPU,'fixture-boot','1000','armv7l')
            self.assertEqual(error.exception.code,'IMAGE_MISMATCH')

    def test_real_native_static_helper_sets_kernel_boundary_without_target_execution(self):
        if os.getuid()!=0 and os.getgroups():self.skipTest('Non-root host cannot remove supplementary groups; synthetic identity cases cover admission')
        cc=shutil.which('gcc')
        if not cc or platform.machine()!='x86_64':self.skipTest('Native static helper control requires x86-64 GCC')
        from test_framework import SKILL
        source=SKILL/'assets/device/zero_caps.c';binary=self.base/'native-helper'
        subprocess.run([cc,'-Os','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-pie','-no-pie',
                        '-nostdlib','-static','-Wl,--build-id=none,-e,_start,-z,noexecstack',str(source),'-o',str(binary)],
                       check=True,capture_output=True)
        p=subprocess.run([str(binary),'--status'],check=True,capture_output=True,text=True,timeout=3)
        fields=dict(line.split(':',1) for line in p.stdout.splitlines() if ':' in line)
        for key in ('CapInh','CapPrm','CapEff','CapAmb'):self.assertEqual(int(fields[key].strip(),16),0)
        self.assertEqual(fields['NoNewPrivs'].strip(),'1')

    def root_auth(self, p):
        return fixtures.ExchangeTests().auth(p) | {
            'launch_policy': 'NO_NEW_PRIVS_ZERO_CAPS',
            'launch_wrapper_path': '/fixture/.cache/private/launcher',
            'launch_wrapper_sha256': 'd'*64}

    def test_root_policy_requires_measured_zero_sets_and_no_new_privileges(self):
        p, _ = fixtures.ExchangeTests().plan()
        class Fake(Transport):
            def shell(self, op, *args, **kw):
                r = super().shell(op, *args, **kw)
                if op == wire.ADMIT:
                    return replace(r, text=r.text+'CAPS_PRM=0000\nCAPS_INH=0002\nCAPS_AMB=0000\nNO_NEW_PRIVS=0\n')
                return r
        t = Fake(); v = run_device(p, block_sha(p), self.root_auth(p), self.base/'blocked', phase='execute', transport=t)
        self.assertEqual(v['reason_counts'], {'LAUNCH_POLICY_UNVERIFIED': 1})
        self.assertNotIn('INVENTORY', t.calls)

    def test_partial_or_unknown_launch_contract_is_rejected_before_transport(self):
        p, _ = fixtures.ExchangeTests().plan(); a = self.root_auth(p)
        for change in ({'launch_policy': 'OTHER'}, {'launch_wrapper_path': '/bad/../path'},
                       {'launch_wrapper_sha256': None}):
            with self.assertRaises(ValueError): authorize(p, block_sha(p), a|change)

    def test_zero_path_admission_accepts_without_changing_unsigned_trust(self):
        p, _ = fixtures.ExchangeTests().plan()
        class Fake(Transport):
            def shell(self, op, *args, **kw):
                r = super().shell(op, *args, **kw)
                if op == wire.ADMIT:
                    return replace(r, text='\n'.join(x for x in r.text.splitlines() if not x.startswith(('UID=','CAPS=')))+'\n'+measured('1000'))
                return r
        v=run_device(p,block_sha(p),self.root_auth(p),self.base/'admit',phase='admit',transport=Fake())
        self.assertEqual(v['reason_counts'], {'ADMISSION_ONLY': 1})
        self.assertEqual(v['launch_policy'], 'NO_NEW_PRIVS_ZERO_CAPS')
        self.assertEqual(v['attestation'], 'SYNTHETIC_ONLY')
