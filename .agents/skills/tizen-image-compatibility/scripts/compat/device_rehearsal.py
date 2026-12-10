"""In-process protocol simulator. It cannot construct SDB or execute a command."""
import base64,time
from . import device_protocol as wire
from .sdb_runtime import Response
from .core import digest


class FakeTransport:
    synthetic=True
    def __init__(self,plan,authorization):
        self.plan,self.auth=plan,authorization;self.paths={}
        root=authorization.get('device_root_allowlist',['/usr/bin'])[0].rstrip('/')
        for item in plan['items']:
            targets=item['expected'].get('identity_targets',[]) or [{'sha256':item['target_sha256'],'size':item['target_size']}]
            for target in targets:
                if target['sha256']:self.paths[root+'/synthetic-'+target['sha256'][:20]]=target
    def shell(self,operation,*args,timeout=4):
        rows=['UID=1000','BOOT=12345678-1234-1234-1234-123456789abc'];arch=self.plan['target_arch']
        if operation==wire.ADMIT:
            side=next(s for s in ('candidate','baseline') if self.plan['image_binding'][s+'_build_id_sha256']==digest(self.auth['build_id'].encode()))
            rows += ['KERNEL='+arch,'ARCH='+arch,'BUILD='+self.auth['build_id'],'DEVICE='+self.auth['device_fingerprint_sha256'],
                     'LOADER='+self.plan['image_binding'][side+'_loader_sha256'],'CAPS=0000',
                     'LOADER_ELF='+' '.join(map(str,b'\x7fELF'+bytes([1 if arch=='armv7l' else 2,1])+bytes(12)+bytes([40 if arch=='armv7l' else 183,0])))]
            if self.auth.get('launch_policy')=='NO_NEW_PRIVS_ZERO_CAPS':
                rows+=['CAPS_PRM=0000','CAPS_INH=0000','CAPS_AMB=0000','NO_NEW_PRIVS=1',
                       'EUID=1000','SUID=1000','GID=1000','EGID=1000','SGID=1000',
                       'GROUP_COUNT=0','SESSION_UID_CLASS=NON_ROOT']
        elif operation==wire.INVENTORY:
            for path,target in self.paths.items():
                if path.startswith(str(args[2]).rstrip('/')+'/') and target['size']==args[3]:
                    rows.append('ENTRY|'+target['sha256']+'|'+str(target['size'])+'|'+base64.b64encode(path.encode()).decode())
        elif operation==wire.IDENTITY:
            target=self.paths[args[2]];rows+=['SHA='+target['sha256'],'SIZE='+str(target['size'])]
        elif operation==wire.CPU:
            rows+=['AUXV_ELF_CLASS='+('1' if arch=='armv7l' else '2'),
                   'CPUINFO='+base64.b64encode(b'Synthetic protocol fixture only\n').decode(),
                   'AUXV='+base64.b64encode(b'16 4294967295 26 4294967295 0 0\n').decode()]
        elif operation in (wire.LOADER_LIST,wire.LOADER_RELOCATE):rows+=['synthetic => /synthetic/provider (0x1000)']
        else:raise ValueError('Unrecognized synthetic protocol operation')
        return Response('synthetic','\n'.join(rows)+'\n',0,time.monotonic(),())
