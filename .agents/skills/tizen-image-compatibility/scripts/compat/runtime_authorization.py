"""Owner-supplied authorization for the legacy build/runtime matrix only.

This file is an allowlist, not evidence of conversation consent or execution.
Frozen/profile-scoped runners retain their own independent enrollment gates.
"""
import json
import os
from pathlib import Path
import stat

from .core import canonical,digest,hash_file


def load(tools,roots):
    name=tools.config['runtime'].get('authorization_file','')
    if not name:return None,'RUNTIME_AUTHORIZATION_FILE_REQUIRED'
    try:
        path=Path(name)
        if not path.is_absolute() or path.is_symlink():return None,'RUNTIME_AUTHORIZATION_INVALID'
        resolved=path.resolve();info=path.stat()
        if (not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_nlink!=1
                or info.st_mode&0o077 or info.st_size>128*1024
                or resolved.is_relative_to(tools.output.resolve())
                or any(resolved.is_relative_to(Path(root.root).resolve()) for root in roots or ())):
            return None,'RUNTIME_AUTHORIZATION_INVALID'
        raw=path.read_bytes();value=json.loads(raw)
        if (not isinstance(value,dict) or value.get('schema')!='tizen-compat-runtime-authorization/v1'
                or value.get('execute') is not True or not isinstance(value.get('allow'),list)):
            return None,'RUNTIME_AUTHORIZATION_INVALID'
        return {'sha256':digest(raw),'allow':value['allow']},None
    except (OSError,ValueError):return None,'RUNTIME_AUTHORIZATION_INVALID'


def permits(record,environment,source,args,companion=None):
    if not record or not source or not source.is_file():return False
    sha=hash_file(source);env_sha=digest(canonical(environment).encode())
    companion_sha=hash_file(companion) if companion else None
    return any(isinstance(row,dict) and row.get('environment_id')==environment['id']
        and row.get('environment_sha256')==env_sha and row.get('artifact_sha256')==sha
        and row.get('argv')==args and row.get('companion_sha256')==companion_sha
        for row in record['allow'])
