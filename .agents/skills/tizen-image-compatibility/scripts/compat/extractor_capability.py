"""Measure the one namespace capability allowed for suppressed VDFS content."""
import errno
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from .core import Tools, digest, hash_file
from .flash import PreparationError
from .xattr_filter import filter_fd

CAPABILITY='CAP_DAC_OVERRIDE'
MASK=2
CAP_FIELDS=('CapInh','CapPrm','CapEff','CapBnd','CapAmb')
PROBE=r'''import errno,json,os,sys
from pathlib import Path
status=dict(line.split(':',1) for line in Path('/proc/self/status').read_text().splitlines() if ':' in line)
result={key:status[key].strip() for key in ('CapInh','CapPrm','CapEff','CapBnd','CapAmb')}
result['NoNewPrivs']=int(status['NoNewPrivs'].strip())
try:
 with open('dac/item','wb') as stream:stream.write(b'probe')
 result['dac_create']=True
except OSError:result['dac_create']=False
try:
 with open(sys.argv[1],'ab') as stream:stream.write(b'changed')
 result['readonly_errno']=0
except OSError as exc:result['readonly_errno']=exc.errno
print(json.dumps(result))
'''


def validate_observation(value):
    try:
        if not isinstance(value,dict) or set(value)!=set(CAP_FIELDS)|{'NoNewPrivs','dac_create','readonly_errno'}:
            raise ValueError('Invalid capability probe fields')
        if not all(isinstance(value[k],str) and re.fullmatch(r'[0-9a-f]{16}',value[k]) for k in CAP_FIELDS):
            raise ValueError('Invalid capability masks')
        masks={k:int(value[k],16) for k in CAP_FIELDS}
        if (any(mask&~MASK for mask in masks.values()) or any(masks[k]!=MASK for k in ('CapPrm','CapEff','CapBnd'))
                or type(value['NoNewPrivs']) is not int or value['NoNewPrivs']!=1
                or value['dac_create'] is not True or type(value['readonly_errno']) is not int or value['readonly_errno']!=errno.EROFS):
            raise ValueError('Capability, no-new-privileges or read-only proof failed')
    except (ValueError,TypeError,KeyError) as exc:
        raise PreparationError('EXTRACTOR_CAPABILITY_UNAVAILABLE','Exact DAC_OVERRIDE/no-new-privileges/read-only admission was not proven') from exc
    return value


def admit_dac(work,tools,payload,*,record=None):
    """Reviewed host Python only; same bwrap flags/filter, private writable probe.

    A read-only host projection supplies the already-running Python runtime;
    no bootstrap shell or compiled helper is required. Both writable canaries
    belong to a new temporary directory below this extraction's private work.
    The canary has an explicit read-only bind, independent of host submounts.
    """
    from .trusted_extractor import sandbox
    proof={'status':'NOT_VERIFIED','expected_capabilities':[CAPABILITY],
           'probe_scope':'HOST_USER_NAMESPACE_ADMISSION','uid_mapping':'UNCHANGED'}
    if record is not None:record['capability_admission']=proof
    try:
        with tempfile.TemporaryDirectory(prefix='.capability-',dir=work) as temporary:
            private=Path(temporary).resolve();directory=private/'dac';directory.mkdir();directory.chmod(0o644)
            control=private/'control';control.write_bytes(b'admission')
            try:
                with filter_fd(payload) as fd:
                    argv=sandbox(Path('/'),sys.executable,['-I','-S','-B','-c',PROBE,'/run/compat/readonly-control'],private,tools,
                                 seccomp_fd=fd,dac_override=True)
                    index=argv.index('--remount-ro')
                    argv[index:index]=['--ro-bind',str(control),'/run/compat/readonly-control']
                    out,err=io.BytesIO(),io.BytesIO()
                    timeout=min(10,tools.config['analysis']['timeout_seconds'],tools.config['analysis']['extract_timeout_seconds'])
                    limit=min(65536,tools.config['analysis']['max_text_bytes'])
                    code,error,cleanup=Tools.capture_bounded(argv,{'PATH':'/usr/bin:/bin','LC_ALL':'C'},out,err,timeout,limit,private,pass_fds=(fd,))
                proof.update(exit_code=code,cleanup=cleanup,evidence=[])
                for stream in (out,err):
                    stream.seek(0);proof['evidence'].append(tools.store_evidence(stream,digest(stream.getvalue())))
                if error=='interrupted':raise KeyboardInterrupt
                if code!=0 or error or cleanup!='VERIFIED' or len(out.getvalue())+len(err.getvalue())>=limit:
                    raise ValueError('Capability probe execution or cleanup failed')
                observed=validate_observation(json.loads(out.getvalue()))
                directory.chmod(0o700)
                if control.read_bytes()!=b'admission' or (directory/'item').read_bytes()!=b'probe':
                    raise ValueError('Capability canary identity mismatch')
                proof.update(status='VERIFIED',retained_capabilities=[CAPABILITY],observed=observed,
                    bwrap_sha256=hash_file(Path(tools.path('bwrap'))),probe_program_sha256=hash_file(Path(sys.executable)),
                    filter_sha256=digest(payload))
            finally:directory.chmod(0o700)
    except (OSError,ValueError,TypeError) as exc:
        proof['status']='NOT_VERIFIED';proof['reason_code']='EXTRACTOR_CAPABILITY_UNAVAILABLE'
        raise PreparationError('EXTRACTOR_CAPABILITY_UNAVAILABLE','Unable to verify isolated DAC_OVERRIDE, NoNewPrivs and read-only mounts') from exc
    return proof
