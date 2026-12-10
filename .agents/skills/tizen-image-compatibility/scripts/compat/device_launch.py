"""Pinned, owner-enrolled static launch boundary; no deployment or discovery."""
import re
import hashlib
import hmac
import shlex
from .sdb_runtime import SdbTransport, SdbRuntimeError, Response, safe_path, section_values
from .sdb_protocol import SESSION

def drop_identity(value="65534:65534"):
    if not isinstance(value,str) or not re.fullmatch(r"[1-9][0-9]{0,9}:[1-9][0-9]{0,9}",value) or any(int(x)>=4294967295 for x in value.split(":")):
        raise ValueError("AUTHORIZATION_INVALID")
    return value

def valid_identity(fields):
    return (all(re.fullmatch(r"[1-9][0-9]*",fields.get(k,"")) for k in ("UID","EUID","SUID","GID","EGID","SGID"))
            and fields.get("GROUP_COUNT")=="0" and fields.get("NO_NEW_PRIVS")=="1"
            and all(re.fullmatch("0+",fields.get(k,"")) for k in ("CAPS","CAPS_PRM","CAPS_INH","CAPS_AMB")))

MEASURE=r'''
set -eu
printf 'BOOT=%s\n' "$(cat /proc/sys/kernel/random/boot_id)"
awk '/^Uid:/{print "UID="$2"\nEUID="$3"\nSUID="$4} /^Gid:/{print "GID="$2"\nEGID="$3"\nSGID="$4} /^Groups:/{print "GROUP_COUNT="NF-1} /^CapEff:/{print "CAPS="$2} /^CapPrm:/{print "CAPS_PRM="$2} /^CapInh:/{print "CAPS_INH="$2} /^CapAmb:/{print "CAPS_AMB="$2} /^NoNewPrivs:/{print "NO_NEW_PRIVS="$2}' /proc/self/status
'''

# Pre-drop, read-only session admission. The owner supplies this directory;
# neither this operation nor the dropped operation creates or repairs it.
SESSION_CACHE=r'''
set -eu
uid=$(id -u)
if [ "$uid" = 0 ]; then echo SESSION_UID_CLASS=ROOT; else echo SESSION_UID_CLASS=NON_ROOT; fi
b="$HOME/.cache"
reject() { echo ADMISSION_REASON=SCRATCH_BASE_UNAVAILABLE; exit 3; }
[ -d "$b" ] && [ ! -L "$b" ] && [ -w "$b" ] && [ -x "$b" ] || reject
[ "$(readlink -f -- "$b")" = "$b" ] && [ "$(stat -c %u "$b")" = "$uid" ] || reject
opts=$(awk -v p="$b" '($5=="/" || $5==p || index(p,$5"/")==1) && length($5)>=n {n=length($5); opts=$6} END {print opts}' /proc/self/mountinfo)
case ",$opts," in *,rw,*) ;; *) reject;; esac
case ",$opts," in *,noexec,*) reject;; esac
printf 'BASE=%s\nMOUNT=%s\nSCRATCH_BASE_CLASS=SESSION_CACHE\n' "$b" "$opts"
'''

def verify_operation_bytes(body,expected):
    # Used by the diagnostic echo gate; the producer mitigation does not claim
    # that an uninstrumented normal transport now verifies every operation.
    if (not isinstance(body,bytes) or not isinstance(expected,str)
            or not re.fullmatch('[a-f0-9]{64}',expected)
            or not hmac.compare_digest(hashlib.sha256(body).hexdigest(),expected)):
        raise SdbRuntimeError('Operation bytes differ','OPERATION_TRANSPORT_ALTERED')

POLICY='NO_NEW_PRIVS_ZERO_CAPS'
from .device_protocol import DIGEST_FIELD
PIN=DIGEST_FIELD+r'''
set -eu
uid=$(id -u)
if [ "$uid" = 0 ]; then echo SESSION_UID_CLASS=ROOT; else echo SESSION_UID_CLASS=NON_ROOT; fi
p=$1; expected=$2
[ -f "$p" ] && [ ! -L "$p" ] && [ "$(readlink -f -- "$p")" = "$p" ]
[ "$(stat -c %u "$p")" = "$uid" ]
mode=$(stat -c %a "$p")
if [ "$uid" = 0 ]; then [ "$mode" = 555 ]; else [ "$mode" = 500 ] || [ "$mode" = 700 ]; fi
x=$(sha256sum "$p"); d=$(s256 "$x"); [ "$d" = "$expected" ]
printf 'LAUNCHER_PIN=%s\n' "$d"
'''


class ZeroCapsTransport(SdbTransport):
    """Apply the same static helper to every admitted operation, not one reader.

    Enrollment verifies the owner-only regular executable before every request.
    The helper itself calls prctl/capset/capget before exec and fails closed.
    Evidence is still an unsigned observation of an owner-controlled endpoint.
    """
    def __init__(self,tools,executable,serial,path,sha,identity='65534:65534'):
        if not safe_path(path) or not re.fullmatch('[a-f0-9]{64}',sha):
            raise ValueError('AUTHORIZATION_INVALID')
        self.identity=drop_identity(identity)
        super().__init__(tools,executable,serial);self.launcher=path;self.sha=sha

    def _run(self,args,timeout):
        if getattr(self,'_dispatching',False):self.operation_dispatched=True
        return super()._run(args,timeout)

    def shell(self,operation,*args,timeout=4):
        self.operation_dispatched=False
        cache_class=None;cache_evidence=()
        from .device_protocol import ADMIT
        if operation==ADMIT:
            cache=super().shell(SESSION_CACHE,timeout=timeout)
            fields=section_values(cache.text)
            base=fields.get('BASE','');opts=set(fields.get('MOUNT','').split(','))
            if (cache.returncode or fields.get('SCRATCH_BASE_CLASS')!='SESSION_CACHE'
                    or not safe_path(base) or not base.endswith('/.cache')
                    or not self.launcher.startswith(base+'/') or 'rw' not in opts or 'noexec' in opts
                    or fields.get('SESSION_UID_CLASS') not in ('ROOT','NON_ROOT')):
                raise SdbRuntimeError('Owner-provided session cache unavailable','SCRATCH_BASE_UNAVAILABLE')
            cache_class=fields['SESSION_UID_CLASS'];cache_evidence=tuple(cache.evidence)
        probe=PIN+'exec '+shlex.quote(self.launcher)+' --identity '+shlex.quote(self.identity)+" --exec /bin/sh <<'__COMPAT_MEASURE__'\n"+MEASURE+'\n__COMPAT_MEASURE__'
        before=super().shell(probe,self.launcher,self.sha,timeout=timeout)
        pin=section_values(before.text)
        if before.returncode or pin.get('LAUNCHER_PIN')!=self.sha or not valid_identity(pin) or pin.get('SESSION_UID_CLASS') not in ('ROOT','NON_ROOT'):
            raise SdbRuntimeError('Pinned zero-capability launcher unavailable','LAUNCH_POLICY_UNVERIFIED')
        if cache_class is not None and pin['SESSION_UID_CLASS']!=cache_class:
            raise SdbRuntimeError('Session identity changed','IMAGE_MISMATCH')
        # A here-document avoids a second level of quoting and stays within the
        # legacy SDB service bound. Only fixed operation text is sent as input.
        marker='__COMPAT_ZERO_CAPS_INPUT__'
        if marker in operation:raise ValueError('LAUNCH_POLICY_UNVERIFIED')
        body='set -- '+shlex.join([str(a) for a in args])+'\n'+operation
        wrapped='exec '+shlex.quote(self.launcher)+' --identity '+shlex.quote(self.identity)+' --exec /bin/sh <<\''+marker+'\'\n'+body+'\n'+marker
        self._dispatching=True
        try:response=super().shell(wrapped,timeout=timeout)
        finally:self._dispatching=False
        after=section_values(response.text)
        if any(after.get(k)!=pin.get(k) for k in ('BOOT','UID')):
            raise SdbRuntimeError('Launch context changed','IMAGE_MISMATCH')
        proof='\n'.join(k+'='+pin[k] for k in ('EUID','SUID','GID','EGID','SGID','GROUP_COUNT','SESSION_UID_CLASS'))+'\n'
        return Response(response.challenge,response.text+'\n'+proof,response.returncode,response.received,
                        cache_evidence+tuple(before.evidence)+tuple(response.evidence))
