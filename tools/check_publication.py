"""Read-only scan of tracked working-tree bytes for personal account prefixes."""
from pathlib import Path
import re
import os
import subprocess

PERSONAL=re.compile(rb'/(?:home|Users)/([^/\r\n]+)/')
SYNTHETIC={b'sample',b'fixture',b'test'}


def violations(root=Path('.')):
    errors=[]
    for raw in subprocess.check_output(['git','ls-files','-z'],cwd=root).split(b'\0'):
        if not raw:continue
        name=raw.decode();path=root/name
        if path.is_symlink():payload=os.readlink(path).encode()
        elif path.is_file():payload=path.read_bytes()
        else:continue
        for match in PERSONAL.finditer(payload):
            # Literal documentation metasyntax does not identify an account.
            if match[1]==b'<user>':continue
            if '/tests/' in name and match[1] in SYNTHETIC:continue
            errors.append(name);break
    return errors


if __name__=='__main__':
    problems=violations()
    if problems:raise SystemExit('Personal-path guard rejected: '+', '.join(problems))
    print('PASS tracked personal-path guard')
