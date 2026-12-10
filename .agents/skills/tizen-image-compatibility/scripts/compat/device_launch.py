"""Pinned, owner-enrolled static launch boundary; no deployment or discovery."""
import re
import shlex
from .sdb_runtime import SdbTransport, SdbRuntimeError, Response, safe_path, section_values
from .sdb_protocol import SESSION

POLICY='NO_NEW_PRIVS_ZERO_CAPS'
PIN=SESSION+r'''
p=$1; expected=$2
[ -f "$p" ] && [ ! -L "$p" ] && [ "$(readlink -f -- "$p")" = "$p" ]
[ "$(stat -c %u "$p")" = "$uid" ]
mode=$(stat -c %a "$p")
[ "$mode" = 500 ] || [ "$mode" = 700 ]
x=$(sha256sum "$p"); [ "${x%% *}" = "$expected" ]
printf 'LAUNCHER_PIN=%s\n' "${x%% *}"
'''


class ZeroCapsTransport(SdbTransport):
    """Apply the same static helper to every admitted operation, not one reader.

    Enrollment verifies the owner-only regular executable before every request.
    The helper itself calls prctl/capset/capget before exec and fails closed.
    Evidence is still an unsigned observation of an owner-controlled endpoint.
    """
    def __init__(self,tools,executable,serial,path,sha):
        if not safe_path(path) or not re.fullmatch('[a-f0-9]{64}',sha):
            raise ValueError('AUTHORIZATION_INVALID')
        super().__init__(tools,executable,serial);self.launcher=path;self.sha=sha

    def shell(self,operation,*args,timeout=4):
        before=super().shell(PIN,self.launcher,self.sha,timeout=timeout)
        pin=section_values(before.text)
        if before.returncode or pin.get('LAUNCHER_PIN')!=self.sha:
            raise SdbRuntimeError('Pinned zero-capability launcher unavailable','LAUNCH_POLICY_UNVERIFIED')
        # A here-document avoids a second level of quoting and stays within the
        # legacy SDB service bound. Only fixed operation text is sent as input.
        marker='__COMPAT_ZERO_CAPS_INPUT__'
        if marker in operation:raise ValueError('LAUNCH_POLICY_UNVERIFIED')
        body='set -- '+shlex.join([str(a) for a in args])+'\n'+operation
        wrapped='exec '+shlex.quote(self.launcher)+' --exec /bin/sh <<\''+marker+'\'\n'+body+'\n'+marker
        response=super().shell(wrapped,timeout=timeout)
        after=section_values(response.text)
        if any(after.get(k)!=pin.get(k) for k in ('BOOT','UID')):
            raise SdbRuntimeError('Launch context changed','IMAGE_MISMATCH')
        return Response(response.challenge,response.text,response.returncode,response.received,
                        tuple(before.evidence)+tuple(response.evidence))
