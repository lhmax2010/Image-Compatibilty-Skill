"""Hash-only split-host protocol; no real SDB or target code is used."""
import base64,copy,datetime as dt,hashlib,json,os,time
from pathlib import Path
from unittest.mock import patch
from test_framework import Environment
from compat.core import canonical,digest


def pin(value):return digest(value.encode())


class ExchangeTests(Environment):
    def plan(self):
        from compat.plan_exchange import legacy_create_exchange as create_exchange
        obj={'path':'/usr/bin/fixture','sha256':'a'*64,'size':64,'machine':'ARM','interpreter':'/lib/fixture-loader'}
        loader={'path':'/lib/fixture-loader','sha256':'b'*64,'size':128,'machine':'ARM'}
        image={'name':'synthetic','architecture':['ARM'],'os_version':{'BUILD_ID':['synthetic-build']}}
        m={'image':image,'elf_objects':[obj,loader]}
        rows=[{'id':'TC-fixture','component':obj['path'],'reason_code':'UNSUPPORTED_ISA_CANDIDATE',
               'severity':'HIGH','interface':'ISA feature idiv at 1','observation_side':'candidate'}]
        return create_exchange(m,m,rows,created='2026-12-08T00:00:00Z'),rows

    def auth(self,p):
        from compat.plan_exchange import block_sha
        return {'schema':'device-authorization/1','sdb_serial':'synthetic-endpoint',
            'device_fingerprint_sha256':'c'*64,'fingerprint_source':'MACHINE_ID','build_id':'synthetic-build',
            'plan_sha256':p['plan_sha256'],'exchange_sha256':block_sha(p),
            'allowed_test_types':['CPU_FEATURES','FILE_IDENTITY','LOADER_RESOLVE'],
            'device_root_allowlist':['/usr/bin'],'per_test_timeout_seconds':10,'total_timeout_minutes':30,
            'expires_utc':'2099-01-01T00:00:00Z','signed_by':'OWNER'}

    def test_export_is_hash_only_bounded_stable_and_prioritized(self):
        from compat.plan_exchange import validate_plan,block_sha,legacy_create_exchange as create_exchange
        p,rows=self.plan();validate_plan(p)
        self.assertEqual(p['items'][0]['finding_ref'],pin('TC-fixture'))
        self.assertEqual(p['target_arch'],'armv7l')
        text=canonical(p)
        self.assertLessEqual(len(text.encode()),16384)
        for secret in ('fixture','/usr/','.so','@','GLIBC_'):self.assertNotIn(secret,text)
        self.assertEqual(block_sha(p),block_sha(copy.deepcopy(p)))
        m={'image':{'architecture':['ARM']},'elf_objects':[]}
        many=[rows[0]|{'id':str(i)} for i in range(50)]
        large=create_exchange(m,m,many,created='2026-12-08T00:00:00Z')
        self.assertEqual(len(large['items']),40);self.assertEqual(large['deferred_items'],10)
        p['items'][0]['target_sha256']='/private/fixture.so'
        with self.assertRaises(ValueError):validate_plan(p)

    def test_redaction_rejects_extra_fields_codes_and_nested_names(self):
        from compat.plan_exchange import validate_plan
        p,_=self.plan()
        for bad in ('/private','.so','fixture@NODE','GLIBC_FIXTURE'):
            for mutate in (lambda v:v.update(extra=bad),lambda v:v['items'][0]['expected'].update(extra=bad)):
                v=copy.deepcopy(p);mutate(v)
                with self.assertRaises(ValueError):validate_plan(v)

    def test_authorization_missing_expired_and_both_digest_mismatches_never_contact_device(self):
        from compat.device_verify import run_device
        from compat.plan_exchange import block_sha
        p,_=self.plan();auth=self.auth(p)
        for change in (None,{'expires_utc':'2000-01-01T00:00:00Z'}, {'plan_sha256':'d'*64},{'exchange_sha256':'e'*64}):
            a=None if change is None else auth|change
            transport=FakeTransport()
            value=run_device(p,block_sha(p),a,self.base/('attempt-'+str(len(list(self.base.glob('attempt-*'))))),phase='execute',transport=transport)
            self.assertEqual(value['totals'],{'NOT_EXECUTED':1});self.assertFalse(transport.calls)

    def test_generalized_admission_each_fingerprint_and_arch_without_writable_staging(self):
        from compat.device_verify import run_device
        from compat.plan_exchange import block_sha
        p,_=self.plan()
        for source in ('CPUINFO_SERIAL','MACHINE_ID','SDB_SERIAL'):
            a=self.auth(p)|{'fingerprint_source':source}
            if source=='SDB_SERIAL':a['device_fingerprint_sha256']=pin(a['sdb_serial'])
            t=FakeTransport(fingerprint=a['device_fingerprint_sha256'])
            v=run_device(p,block_sha(p),a,self.base/source,phase='admit',transport=t)
            self.assertEqual(v['reason_counts'],{'ADMISSION_ONLY':1})
            self.assertNotIn('CREATE',t.calls);self.assertNotIn('EXEC',t.calls)
        q=copy.deepcopy(p);q['target_arch']='aarch64';a=self.auth(q);t=FakeTransport(arch='aarch64')
        v=run_device(q,block_sha(q),a,self.base/'wide',phase='admit',transport=t)
        self.assertEqual(v['reason_counts'],{'ADMISSION_ONLY':1})

    def test_image_mismatch_unresolved_and_duplicate_targets(self):
        from compat.device_verify import run_device
        from compat.plan_exchange import block_sha
        p,_=self.plan()
        for mode,reason in (('image','IMAGE_MISMATCH'),('missing','TARGET_NOT_ON_DEVICE')):
            v=run_device(p,block_sha(p),self.auth(p),self.base/mode,phase='execute',transport=FakeTransport(mode))
            self.assertEqual(v['reason_counts'],{reason:1})
        v=run_device(p,block_sha(p),self.auth(p),self.base/'duplicate',phase='execute',transport=FakeTransport('duplicate'))
        self.assertEqual(v['totals'],{'REPRODUCED':1});self.assertEqual(v['multiple_matches'],1)
        private=self.base/'duplicate/resolve.private.json'
        self.assertEqual(private.stat().st_mode&0o777,0o600)
        proof=self.base/'duplicate/raw.private'/('item-'+v['items'][0]['plan_id']+'.private.json')
        self.assertEqual(hashlib.sha256(proof.read_bytes()).hexdigest(),v['items'][0]['evidence_sha256'])
        self.assertTrue(all(p.stat().st_mode&0o777==0o600 for p in (self.base/'duplicate/raw.private').iterdir()))

    def test_timeout_bad_cpu_evidence_and_changed_target_are_not_passes(self):
        from compat.device_verify import run_device
        from compat.plan_exchange import block_sha
        p,_=self.plan()
        for mode,state in (('timeout','INCONCLUSIVE'),('cpu_gap','INCONCLUSIVE'),('changed','NOT_EXECUTED')):
            v=run_device(p,block_sha(p),self.auth(p),self.base/mode,phase='execute',transport=FakeTransport(mode))
            self.assertEqual(v['totals'],{state:1})

    def test_all_loader_oracles_and_no_target_execution_guard(self):
        from compat.device_verify import classify_loader,run_device
        from compat.plan_exchange import block_sha
        for text,code in (('fixture => /synthetic/fixture (0x1234)', 'RESOLVED_ALL'),('undefined symbol: fixture','UNDEFINED_SYMBOL'),
            ('version `FIXTURE` not found','VERSION_NOT_FOUND'),('cannot open shared object file','LIB_NOT_FOUND'),
            ('unsupported dynamic tag','LOADER_REJECTED')):
            self.assertEqual(classify_loader(text,0)[0],code)
        self.assertEqual(classify_loader('',0)[0],'UNCLASSIFIED')
        self.assertEqual(classify_loader('fixture => not found',0)[0],'LIB_NOT_FOUND')
        self.assertEqual(classify_loader('unexpected diagnostic',0)[0],'UNCLASSIFIED')
        self.assertEqual(classify_loader('',124)[0],'TIMEOUT')
        p,rows=self.plan();p['items'][0].update(test_type='LOADER_RESOLVE',rule_code='TEXTREL_ADDED',expected={'oracles':['RESOLVED_ALL','LOADER_REJECTED','TIMEOUT'],'required_features':[]})
        p['plan_sha256']=digest(canonical(p['items']).encode());t=FakeTransport()
        v=run_device(p,block_sha(p),self.auth(p),self.base/'loader',phase='execute',transport=t)
        self.assertEqual(v['reason_counts'],{'TARGET_CODE_NONEXECUTION_UNPROVEN':1})
        self.assertNotIn('LOADER',t.calls)

    def test_end_to_end_ingest_keeps_static_records_history_and_synthetic_scope(self):
        from compat.plan_exchange import block_sha,ingest_exchange
        from compat.device_verify import run_device
        p,rows=self.plan();v=run_device(p,block_sha(p),self.auth(p),self.base/'device',phase='execute',transport=FakeTransport())
        original=copy.deepcopy(rows)
        state=ingest_exchange(p,v,rows,previous=None)
        self.assertEqual(state['totals'],{'REPRODUCED':1});self.assertEqual(rows,original)
        self.assertEqual(state['findings'][0]['evidence_level'],'SYNTHETIC_ONLY')
        again=ingest_exchange(p,v,rows,previous=state)
        self.assertEqual(len(again['findings'][0]['history']),1)
        full=copy.deepcopy(again);full['findings'][0]['history']=[{}]*100
        with self.assertRaisesRegex(ValueError,'VERIFICATION_HISTORY_BUDGET_EXCEEDED'):ingest_exchange(p,v,rows,full)
        wrong_history=copy.deepcopy(state);wrong_history['exchange_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'VERIFICATION_HISTORY_PLAN_MISMATCH'):ingest_exchange(p,v,rows,wrong_history)
        from compat.plan_exchange import save_validation
        escaped=copy.deepcopy(state);escaped['findings'][0]['finding_id']='<synthetic>'
        save_validation(self.base,escaped)
        markup=(self.base/'index.html').read_text();self.assertIn('&lt;synthetic&gt;',markup);self.assertNotIn('<synthetic>',markup)
        wrong=copy.deepcopy(v);wrong['plan_sha256']='f'*64
        with self.assertRaises(ValueError):ingest_exchange(p,wrong,rows)
        for secret in ('/private','.so','@','GLIBC_'):
            bad=copy.deepcopy(v);bad['items'][0]['reason_code']=secret
            with self.assertRaises(ValueError):ingest_exchange(p,bad,rows)

    def test_cli_redaction_stdout_does_not_expose_private_evidence_or_paths(self):
        from compat.device_verify import run_device
        from compat.plan_exchange import block_sha,print_block,validate_results
        import contextlib,io
        p,_=self.plan();v=run_device(p,block_sha(p),self.auth(p),self.base/'device',phase='execute',transport=FakeTransport())
        value=io.StringIO()
        with contextlib.redirect_stdout(value):print_block(v)
        text=value.getvalue()
        for marker in ('resolve.private','raw.private','/usr/','.so','@','GLIBC_'):self.assertNotIn(marker,text)
        bad=copy.deepcopy(v);bad['items'][0]['path']='/private'
        with self.assertRaises(ValueError):validate_results(bad,p)

    def test_cli_external_authorization_and_canonical_file_hash(self):
        import contextlib,io
        from compat.plan_exchange import save_block,block_sha
        from device_verify import main
        p,_=self.plan();plan=self.base/'plan.json';save_block(plan,p)
        auth=self.base/'owner.private.json';auth.write_text(json.dumps(self.auth(p)));auth.chmod(0o600)
        stdout=io.StringIO()
        with patch('device_verify.make_transport',return_value=FakeTransport()) as factory,contextlib.redirect_stdout(stdout):
            code=main(['execute','--plan',str(plan),'--plan-sha256',block_sha(p),'--authorization',str(auth),'--output',str(self.base/'cli')])
        self.assertEqual(code,0);factory.assert_called_once()
        raw=(self.base/'cli/device-results.json').read_bytes()
        lines=stdout.getvalue().splitlines()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),lines[1].split()[1])
        self.assertEqual(json.loads(lines[0]),json.loads(raw))
        self.assertNotIn('private',stdout.getvalue());self.assertNotIn('/usr/',stdout.getvalue())
        from compat.plan_exchange import legacy_create_exchange as create_exchange
        empty=create_exchange({'elf_objects':[]},{'elf_objects':[]},[],created='2026-12-08T00:00:00Z')
        empty_file=self.base/'empty-plan.json';save_block(empty_file,empty)
        with patch('device_verify.make_transport') as factory,contextlib.redirect_stdout(io.StringIO()):
            code=main(['execute','--plan',str(empty_file),'--plan-sha256',block_sha(empty),'--output',str(self.base/'empty-unauthorized')])
        self.assertEqual(code,3);factory.assert_not_called()
        auth.chmod(0o644)
        with patch('device_verify.make_transport') as factory,contextlib.redirect_stderr(io.StringIO()):
            code=main(['admit','--plan',str(plan),'--plan-sha256',block_sha(p),'--authorization',str(auth),'--output',str(self.base/'badmode')])
        self.assertEqual(code,3);factory.assert_not_called()

    def test_status_oracle_and_image_spoofing_are_rejected(self):
        from compat.plan_exchange import block_sha,validate_results
        from compat.device_verify import run_device
        p,_=self.plan();v=run_device(p,block_sha(p),self.auth(p),self.base/'device',phase='execute',transport=FakeTransport())
        for action in (lambda r:r['items'][0].update(oracle_code='FEATURE_PRESENT'),lambda r:r.update(build_id_sha256='d'*64)):
            bad=copy.deepcopy(v);action(bad)
            with self.assertRaises(ValueError):validate_results(bad,p)

    def test_streamed_legacy_export_and_cli_ingest_bind_to_original_report(self):
        import csv,contextlib,io
        from compat.plan_exchange import export_report,save_block,block_sha
        from compat.device_verify import run_device
        from verification_plan import main
        p,rows=self.plan();rows[0]['status']='UNKNOWN'
        obj={'path':'/usr/bin/fixture','sha256':'a'*64,'size':64,'machine':'ARM','interpreter':'/lib/fixture-loader'}
        loader={'path':'/lib/fixture-loader','sha256':'b'*64,'size':128,'machine':'ARM'}
        m={'image':{'name':'synthetic','os_version':{'BUILD_ID':['synthetic-build']}},'elf_objects':[obj,loader]}
        for side in ('baseline','candidate'):(self.output/(side+'-manifest.json')).write_text(json.dumps(m))
        with (self.output/'findings.csv').open('w',newline='') as out:
            w=csv.DictWriter(out,fieldnames=tuple(rows[0]));w.writeheader();w.writerows(rows)
        exported=self.base/'exchange'
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(['export-exchange','--report',str(self.output),'--output',str(exported)]),0)
        exchange=json.loads((exported/'plan-exchange.json').read_text())
        value=run_device(exchange,block_sha(exchange),self.auth(exchange),self.base/'device',phase='execute',transport=FakeTransport())
        result=self.base/'results.json';save_block(result,value)
        before={p.name:p.read_bytes() for p in self.output.iterdir() if p.is_file()}
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(['ingest-exchange','--report',str(self.output),'--exchange',str(exported/'plan-exchange.json'),
                                  '--results',str(result),'--output',str(self.base/'ingested')]),0)
        state=json.loads((self.base/'ingested/validation-summary.json').read_text())
        self.assertEqual(state['totals'],{'REPRODUCED':1})
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.output.iterdir() if p.is_file()})


class FakeTransport:
    synthetic=True
    def __init__(self,mode='',fingerprint='c'*64,arch='armv7l'):
        self.mode,self.fingerprint,self.arch=mode,fingerprint,arch;self.calls=[]
    def shell(self,operation,*args,timeout=4):
        from compat import device_protocol as wire
        from compat.sdb_runtime import Response,SdbRuntimeError
        self.calls.append(wire.name(operation))
        values=['UID=1000','BOOT=12345678-1234-1234-1234-123456789abc']
        if operation==wire.ADMIT:
            values+=['ARCH='+self.arch,'BUILD='+('wrong-build' if self.mode=='image' else 'synthetic-build'),
                     'DEVICE='+self.fingerprint,'LOADER='+('b'*64),'CAPS=0000000000000000',
                     'KERNEL='+self.arch,'LOADER_ELF='+' '.join(str(x) for x in (b'\x7fELF'+bytes([1 if self.arch=='armv7l' else 2,1])+bytes(12)+bytes([40 if self.arch=='armv7l' else 183,0])))]
        elif operation==wire.INVENTORY:
            if self.mode!='missing':
                paths=['/usr/bin/fixture','/usr/bin/second'] if self.mode=='duplicate' else ['/usr/bin/fixture']
                values += ['ENTRY|'+'a'*64+'|64|'+base64.b64encode(p.encode()).decode() for p in paths]
        elif operation==wire.IDENTITY:values+=['SHA='+('d'*64 if self.mode=='changed' else 'a'*64),'SIZE=64']
        elif operation==wire.CPU:
            if self.mode=='timeout':raise SdbRuntimeError('synthetic timeout','TRANSPORT_TIMEOUT')
            values+=['AUXV_ELF_CLASS='+('1' if self.arch=='armv7l' else '2'),'CPUINFO='+base64.b64encode(b'Features : vfp neon\n').decode(),
                     'AUXV='+base64.b64encode((b'' if self.mode=='cpu_gap' else b'16 0 26 0 0 0\n')).decode()]
        else:raise AssertionError('Unknown or disallowed remote operation')
        return Response('synthetic','\n'.join(values)+'\n',0,time.monotonic(),())
