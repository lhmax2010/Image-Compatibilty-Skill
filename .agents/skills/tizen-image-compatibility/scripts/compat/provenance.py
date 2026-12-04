"""Small offline run identity receipt."""
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import platform
import subprocess

from .core import VERSION, canonical, hash_file

SKILL = Path(__file__).resolve().parents[2]


def now():
    return datetime.now(timezone.utc).isoformat()


def tool_identity(root):
    def git(*args):
        return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.DEVNULL,
            env=os.environ | {'GIT_OPTIONAL_LOCKS':'0'},text=True,timeout=10).strip()
    try:
        git('ls-files','--error-unmatch','--','SKILL.md')
        return {'git_commit':git('rev-parse','HEAD'),'dirty':bool(git('status','--porcelain'))}
    except (OSError,subprocess.SubprocessError):
        items = [(p.relative_to(root).as_posix(),hash_file(p)) for p in sorted(root.rglob('*'))
                 if p.is_file() and not p.is_symlink() and '__pycache__' not in p.parts
                 and p.suffix != '.pyc' and '.git' not in p.relative_to(root).parts]
        return {'packaged_files_sha256':hashlib.sha256(canonical(items).encode()).hexdigest()}


def provenance(start, sources, config, tools):
    return {'tool_version':VERSION,**tool_identity(SKILL),'inputs':sources,
            **({'snapshots':config['analysis']['source_snapshots']} if config['analysis']['source_snapshots'] else {}),
            'effective_config_sha256':hashlib.sha256(canonical(config).encode()).hexdigest(),
            'host_os':platform.system()+' '+platform.release(),'python_version':platform.python_version(),
            'readelf_version':tools.versions.get('readelf',{}).get('version'),
            'started_at':start,'ended_at':now()}
