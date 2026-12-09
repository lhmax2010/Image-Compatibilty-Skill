"""Day-two owner-gated loader operations; fake transport only, never SDB."""
import copy
from test_framework import Environment
import test_plan_exchange as fixtures
FakeTransport=fixtures.FakeTransport
from compat.core import canonical,digest
from compat.plan_exchange import block_sha,ORACLES,ingest_exchange
from compat.device_verify import run_device
from compat import device_protocol as wire


def elf_header(arch='armv7l'):
    b=bytearray(20);b[:6]=b'\x7fELF'+bytes([1 if arch=='armv7l' else 2,1]);b[18]=40 if arch=='armv7l' else 183
    return ' '.join(str(x) for x in b)


class Transport(FakeTransport):
    def __init__(self,*,kernel='aarch64',loader_arch='armv7l',text='fixture => /lib/fixture (0x1234)',code=0,mode=''):
        super().__init__(mode);self.kernel=kernel;self.loader_arch=loader_arch;self.text=text;self.code=code;self.argv=[]
    def shell(self,operation,*args,timeout=4):
        from compat.sdb_runtime import Response
        import time
        self.argv.append((operation,args,timeout))
        if operation in (getattr(wire,'LOADER_LIST',None),getattr(wire,'LOADER_RELOCATE',None)):
            self.calls.append(wire.name(operation))
            return Response('synthetic','UID=1000\nBOOT=12345678-1234-1234-1234-123456789abc\n'+self.text+'\n',self.code,time.monotonic(),())
        r=super().shell(operation,*args,timeout=timeout)
        if operation==wire.ADMIT:
            # Response tuple fields are implementation details; preserve other values.
            r=Response('synthetic','\n'.join(line for line in r.text.splitlines() if not line.startswith(('KERNEL=','LOADER_ELF=')))+'\nKERNEL='+self.kernel+'\nLOADER_ELF='+elf_header(self.loader_arch)+'\n',0,time.monotonic(),())
            if self.mode=='machine_missing':r=Response('synthetic','ADMISSION_REASON=MACHINE_ID_UNAVAILABLE\n',1,time.monotonic(),())
        elif operation==wire.INVENTORY and self.mode=='unreadable':
            r=Response('synthetic',r.text+'UNREADABLE=1\n',0,time.monotonic(),())
        return r


class Day2DeviceTests(Environment):
    plan=fixtures.ExchangeTests.plan
    auth=fixtures.ExchangeTests.auth
    def loader_plan(self,kind,rule):
        p,rows=self.plan();p['items'][0].update(test_type=kind,rule_code=rule,expected={'oracles':sorted(ORACLES.get(kind,ORACLES['LOADER_RESOLVE'])),'required_features':[]})
        p['plan_sha256']=digest(canonical(p['items']).encode());rows[0]['reason_code']=rule
        return p,rows
    def run_case(self,p,t,**auth):
        a=self.auth(p)|{'allowed_test_types':['CPU_FEATURES','FILE_IDENTITY','LOADER_LIST','LOADER_RELOCATE']}|auth
        return run_device(p,block_sha(p),a,self.base/('attempt-'+str(len(list(self.base.glob('attempt-*'))))),phase='execute',transport=t)

    def test_list_uses_pinned_loader_exact_argv_and_clean_environment(self):
        p,_=self.loader_plan('LOADER_LIST','LOADER_RELOCATION_CAPABILITY_UNKNOWN');t=Transport()
        v=self.run_case(p,t);self.assertEqual(v['totals'],{'NOT_REPRODUCED':1})
        op,args,_=next(row for row in t.argv if row[0]==wire.LOADER_LIST)
        self.assertEqual(args,('12345678-1234-1234-1234-123456789abc','1000','/lib/ld-linux.so.3','/usr/bin/fixture',10))
        for name in ('LD_PRELOAD','LD_AUDIT','LD_LIBRARY_PATH','LD_BIND_NOW','LD_WARN'):self.assertIn(name,op)
        self.assertIn('--list',op);self.assertNotIn('LD_BIND_NOW=1',op);self.assertIn('cd /',op);self.assertIn('! -w',op);self.assertIn('timeout -k 2',op)

    def test_relocate_needs_explicit_flag_even_with_type_authorized(self):
        p,_=self.loader_plan('LOADER_RELOCATE','TEXTREL_ADDED');t=Transport()
        v=self.run_case(p,t);self.assertEqual(v['reason_counts'],{'TARGET_CODE_NONEXECUTION_UNPROVEN':1});self.assertNotIn('LOADER_RELOCATE',t.calls)
        v=self.run_case(p,t,allow_target_resolver_code=True);self.assertEqual(v['totals'],{'NOT_REPRODUCED':1})
        op=next(op for op,args,timeout in t.argv if op==wire.LOADER_RELOCATE)
        for text in ('LD_TRACE_LOADED_OBJECTS=1','LD_BIND_NOW=1','LD_WARN=1','LD_PRELOAD','LD_AUDIT','LD_LIBRARY_PATH','timeout -k 2'):self.assertIn(text,op)
        self.assertNotIn('export LD_TRACE',op);self.assertIn('env LD_TRACE_LOADED_OBJECTS=1',op)

    def test_each_loader_oracle_and_nonzero_exit_are_observed_not_transport_failure(self):
        samples={'RESOLVED_ALL':('fixture => /lib/fixture (0x1234)',0),'UNDEFINED_SYMBOL':('undefined symbol: fixture',1),
          'VERSION_NOT_FOUND':('version FIXTURE not found',1),'LIB_NOT_FOUND':('fixture => not found',1),
          'LOADER_REJECTED':('unsupported relocation',1),'TIMEOUT':('',124),'UNCLASSIFIED':('unexpected diagnostic',1)}
        for kind,rule in (('LOADER_LIST','LOADER_RELOCATION_CAPABILITY_UNKNOWN'),('LOADER_RELOCATE','TEXTREL_ADDED')):
            p,_=self.loader_plan(kind,rule)
            for oracle,(text,code) in samples.items():
                v=self.run_case(p,Transport(text=text,code=code),allow_target_resolver_code=True)
                expected=oracle if oracle in ORACLES.get(kind,set()) else 'UNCLASSIFIED'
                self.assertEqual(v['items'][0]['oracle_code'],expected,(kind,oracle,v))

    def test_loader_elf_not_kernel_binds_userland_and_wrong_loader_refuses(self):
        p,_=self.plan()
        v=self.run_case(p,Transport(kernel='aarch64'));self.assertEqual(v['kernel_machine'],'aarch64');self.assertEqual(v['totals'],{'REPRODUCED':1})
        v=self.run_case(p,Transport(loader_arch='aarch64'));self.assertEqual(v['reason_counts'],{'IMAGE_MISMATCH':1})

    def test_unreadable_inventory_does_not_abort_and_is_counted(self):
        p,_=self.plan();v=self.run_case(p,Transport(mode='unreadable'))
        self.assertEqual(v['unreadable_files'],1);self.assertEqual(v['totals'],{'REPRODUCED':1})
        self.assertIn('UNREADABLE=1',wire.INVENTORY);self.assertIn('continue',wire.INVENTORY)

    def test_machine_id_missing_has_distinct_refusal(self):
        p,_=self.plan();v=self.run_case(p,Transport(mode='machine_missing'))
        self.assertEqual(v['reason_counts'],{'MACHINE_ID_UNAVAILABLE':1});self.assertIn('MACHINE_ID_UNAVAILABLE',wire.ADMIT)

    def test_owner_unsigned_label_never_upgrades_fake_observations(self):
        p,rows=self.plan();v=self.run_case(p,Transport())
        self.assertEqual(v['attestation'],'SYNTHETIC_ONLY');before=copy.deepcopy(rows)
        self.assertEqual(ingest_exchange(p,v,rows)['findings'][0]['evidence_level'],'SYNTHETIC_ONLY')
        v['evidence_source']='SDB_OBSERVATION_UNATTESTED';v['attestation']='OWNER_AUTHORIZED_UNSIGNED'
        state=ingest_exchange(p,v,rows)
        self.assertEqual(state['findings'][0]['evidence_level'],'DEVICE_REPRODUCED');self.assertEqual(state['attestation'],'OWNER_AUTHORIZED_UNSIGNED')
        self.assertEqual(rows,before);self.assertEqual(state['formal_compatibility'],'UNKNOWN')

    def test_legacy_unsigned_result_is_accepted_but_not_trusted_and_header_required(self):
        from compat.plan_exchange import validate_results
        p,rows=self.plan();v=self.run_case(p,Transport())
        for key in ('attestation','kernel_machine','unreadable_files'):v.pop(key)
        validate_results(v,p)
        v['evidence_source']='SDB_OBSERVATION_UNATTESTED'
        self.assertEqual(ingest_exchange(p,v,rows)['findings'][0]['evidence_level'],'UNATTESTED_DEVICE_OBSERVATION')
        q=copy.deepcopy(v);q['evidence_source']='SYNTHETIC';q['attestation']='OWNER_AUTHORIZED_UNSIGNED'
        with self.assertRaises(ValueError):validate_results(q,p)

    def test_fixed_commands_fit_service_limit_for_normal_pins(self):
        import shlex
        for op,args in ((wire.ADMIT,('armv7l','MACHINE_ID','synthetic-build','/lib/ld-linux.so.3')),
                        (wire.LOADER_LIST,('12345678-1234-1234-1234-123456789abc','1000','/lib/ld-linux.so.3','/usr/bin/fixture',10)),
                        (wire.LOADER_RELOCATE,('12345678-1234-1234-1234-123456789abc','1000','/lib/ld-linux.so.3','/usr/bin/fixture',10))):
            request='( set -- '+shlex.join([str(x) for x in args])+'\n'+op+'\n)'+'\nrc=$?; printf "\\n__SR_'+('a'*32)+'__%s\\n" "$rc"'
            self.assertLessEqual(len(request.encode()),1900)

    def test_generator_defaults_list_and_uses_relocate_only_when_needed(self):
        from compat.plan_exchange import legacy_create_exchange as create_exchange
        p,rows=self.plan();a={'elf_objects':[]}
        for reason,kind in (('DEFAULT_VERSION_LOOKUP_LOST','LOADER_LIST'),('EXPORT_REMOVED','LOADER_RELOCATE'),('TEXTREL_ADDED','LOADER_RELOCATE')):
            q=create_exchange(a,a,[rows[0]|{'reason_code':reason}]);self.assertEqual(q['items'][0]['test_type'],kind)

    def test_auxv_reader_abi_must_match_loader_userland(self):
        from compat.device_verify import cpu_features
        import base64
        text='CPUINFO='+base64.b64encode(b'Features : vfp neon\n').decode()+'\nAUXV='+base64.b64encode(b'16 0 26 0 0 0\n').decode()
        self.assertEqual(cpu_features(text+'\nAUXV_ELF_CLASS=2','armv7l',['IDIV']),('UNCLASSIFIED','INCONCLUSIVE'))
        self.assertEqual(cpu_features(text,'armv7l',['IDIV']),('UNCLASSIFIED','INCONCLUSIVE'))
        self.assertEqual(cpu_features(text+'\nAUXV_ELF_CLASS=1','armv7l',['IDIV']),('FEATURE_ABSENT','REPRODUCED'))
