"""Read-only scan of tracked working-tree bytes for personal account prefixes."""
from pathlib import Path
import re
import subprocess

PERSONAL=re.compile(rb'/(?:home|Users)/([A-Za-z0-9_.-]+)/')
SYNTHETIC={b'sample',b'fixture',b'test'}


def violations(root=Path('.')):
    errors=[]
    for raw in subprocess.check_output(['git','ls-files','-z'],cwd=root).split(b'\0'):
        if not raw:continue
        name=raw.decode();path=root/name
        if not path.is_file() or path.is_symlink():continue
        for match in PERSONAL.finditer(path.read_bytes()):
            if '/tests/' in name and match[1] in SYNTHETIC:continue
            errors.append(name);break
    return errors


if __name__=='__main__':
    problems=violations()
    if problems:raise SystemExit('Personal-path guard rejected: '+', '.join(problems))
    print('PASS tracked personal-path guard')
