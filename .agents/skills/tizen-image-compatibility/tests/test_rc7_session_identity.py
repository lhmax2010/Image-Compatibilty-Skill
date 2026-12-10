"""Owner-approved session/process boundary, entirely synthetic host evidence."""
from dataclasses import replace
from unittest.mock import patch
import test_plan_exchange as fixtures
from test_day2_device import Transport
from test_framework import Environment, SKILL
from compat.device_verify import run_device, authorize
from compat.plan_exchange import block_sha
from compat import device_protocol as wire


def measured(uid='65534', groups='0', cap='0000'):
    return '\n'.join([*(k+'='+uid for k in ('UID','EUID','SUID','GID','EGID','SGID')),
        'GROUP_COUNT='+groups,'CAPS='+cap,'CAPS_PRM=0000','CAPS_INH=0000',
        'CAPS_AMB=0000','NO_NEW_PRIVS=1'])+'\n'


class SessionIdentityTests(Environment):
    def auth(self,p):
        return fixtures.ExchangeTests().auth(p)|{'launch_policy':'NO_NEW_PRIVS_ZERO_CAPS',
            'launch_wrapper_path':'/fixture/launcher','launch_wrapper_sha256':'d'*64}

    def observation(self, uid='65534', session='ROOT'):
        class Fake(Transport):
            def shell(self,op,*a,**kw):
                r=super().shell(op,*a,**kw)
                lines=[x for x in r.text.splitlines() if not x.startswith(('UID=','CAPS='))]
                return replace(r,text='\n'.join(lines)+'\n'+measured(uid)+'SESSION_UID_CLASS='+session+'\n')
        return Fake()

    def test_root_session_root_process_zero_caps_rejected(self):
        p,_=fixtures.ExchangeTests().plan();t=self.observation(uid='0')
        v=run_device(p,block_sha(p),self.auth(p),self.base/'root',phase='admit',transport=t)
        self.assertEqual(v['reason_counts'],{'LAUNCH_POLICY_UNVERIFIED':len(p['items'])})
        self.assertNotIn('INVENTORY',t.calls)

    def test_root_session_nonzero_process_accepted_and_recorded(self):
        import json
        p,_=fixtures.ExchangeTests().plan();out=self.base/'dropped'
        v=run_device(p,block_sha(p),self.auth(p),out,phase='admit',transport=self.observation())
        self.assertEqual(v['reason_counts'],{'ADMISSION_ONLY':len(p['items'])})
        self.assertEqual(json.loads((out/'device-run-receipt.json').read_text())['session_uid_class'],'ROOT')
        from compat.device_rehearsal import FakeTransport
        a=self.auth(p)
        dry=run_device(p,block_sha(p),a,self.base/'dry',phase='admit',transport=FakeTransport(p,a))
        self.assertEqual(dry['reason_counts'],{'ADMISSION_ONLY':len(p['items'])})
        self.assertEqual(dry['attestation'],'SYNTHETIC_ONLY')

    def test_nonroot_session_boundary_preserves_result(self):
        p,_=fixtures.ExchangeTests().plan()
        v=run_device(p,block_sha(p),self.auth(p),self.base/'normal',phase='admit',transport=self.observation(session='NON_ROOT'))
        self.assertEqual(v['reason_counts'],{'ADMISSION_ONLY':len(p['items'])})
        self.assertEqual(v['attestation'],'SYNTHETIC_ONLY')

    def test_pin_and_armed_nonzero_group_or_cap_rejected(self):
        from compat.device_launch import valid_identity
        for key in ('GROUP_COUNT','CAPS','CAPS_PRM','CAPS_INH','CAPS_AMB'):
            d=dict(x.split('=',1) for x in measured().splitlines());d[key]='1'
            self.assertFalse(valid_identity(d),key)
        from compat.device_launch import ZeroCapsTransport
        from compat.sdb_runtime import SdbTransport, Response, SdbRuntimeError
        for key in ('GROUP_COUNT','CAPS','CAPS_PRM','CAPS_INH','CAPS_AMB'):
            fields=dict(x.split('=',1) for x in measured().splitlines());fields[key]='1'
            text='BOOT=fixture\nLAUNCHER_PIN='+'d'*64+'\nSESSION_UID_CLASS=ROOT\n'+'\n'.join(k+'='+v for k,v in fields.items())+'\n'
            t=ZeroCapsTransport(self.tools,'fixture','fixture','/fixture/launcher','d'*64)
            with patch.object(SdbTransport,'shell',return_value=Response('fixture',text,0,0,())) as call, self.assertRaises(SdbRuntimeError):
                t.shell(wire.CPU,'fixture')
            self.assertEqual(call.call_count,1)
        from compat.sdb_protocol import ARMED_IDENTITY
        for key in ('PROC_GIDS','PROC_GROUP_COUNT','CapInh','CapAmb','NoNewPrivs'):
            self.assertIn(key,ARMED_IDENTITY)

    def test_invalid_drop_identity_rejected_before_contact(self):
        p,_=fixtures.ExchangeTests().plan()
        for identity in ('0:0','1:0','0:1','bad','1:2:3','-1:2','4294967295:1'):
            with self.subTest(identity=identity), self.assertRaises(ValueError):
                authorize(p,block_sha(p),self.auth(p)|{'unprivileged_identity':identity})

    def test_launcher_drop_order_and_irreversibility_fail_closed(self):
        s=(SKILL/'assets/device/zero_caps.c').read_text()
        start=s.index('/* Irreversible root identity drop')
        ordered=[s.index('call('+k,start) for k in ('NR_SETGROUPS','NR_SETRESGID','NR_SETRESUID')]
        self.assertEqual(ordered,sorted(ordered))
        for k in ('NR_GETRESUID','NR_GETRESGID','NR_GETGROUPS'):
            self.assertIn('call('+k,s)
        self.assertIn('call(NR_SETRESUID,0,0,0,0,0)>=0)fail()',s)
        self.assertLess(start,s.index('call(NR_EXECVE'))

    def test_gid_regex_equivalent_without_address_like_syntax(self):
        import ast
        import itertools
        import re
        text=(SKILL/'scripts/compat/sdb_runtime.py').read_text()
        candidates=[]
        for node in ast.walk(ast.parse(text)):
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=='fullmatch':
                if len(node.args)>1 and 'PROC_GIDS' in ast.unparse(node.args[1]):
                    candidates.append(ast.literal_eval(node.args[0]))
        self.assertEqual(len(candidates),1)
        pattern=candidates[0]
        self.assertNotIn(':'*2,pattern)
        previous='[1-9][0-9]*('+'?'+':'+':'+'[1-9][0-9]*){3}'
        for values in itertools.product(('0','1','42','01','-1','x',''),repeat=4):
            value=':'.join(values)
            self.assertEqual(bool(re.fullmatch(pattern,value)),bool(re.fullmatch(previous,value)),value)
        for value in ('1:2:3','1:2:3:4:5','1:2:3:4\n'):
            self.assertIsNone(re.fullmatch(pattern,value))
