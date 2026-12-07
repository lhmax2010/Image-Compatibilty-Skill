"""Build, extract and accept a deterministic HQ delivery from one Git commit."""
import argparse
import hashlib
from ipaddress import IPv6Address
import os
from pathlib import Path, PurePosixPath
import re
import socket
import subprocess
import tempfile
from urllib.parse import unquote, urlsplit

SKILL = 'tizen-image-compatibility'
SOURCE = '.agents/skills/' + SKILL
HQ = 'docs/pm/hq-package'
CONFIG_EXAMPLES = {'workflow.json', 'runtime-workflow.json', 'synthetic-config.yaml'}
IP = re.compile(r'(?<!\d)(?:\d{1,3}\.){3}\d{1,3}(?!\d)')
IPV6 = re.compile(r'(?<!\w)(?:[0-9a-f]{0,4}:){2,}[0-9a-f:.]*(?![\w:])', re.I)
HOME = re.compile(r'/(?:home|Users)/[^/\s]+|[A-Za-z]:[\\/]Users[\\/]', re.I)
WORK_PACKAGE = re.compile(r'WP-(\d+[a-z]?)', re.I)
VERSIONS = {'1':'1.5.2','2':'1.5.2','3':'1.5.2','3b':'1.5.2','4':'1.5.3','6':'1.5.3','7':'1.5.3','8':'1.5.3','9':'1.6.0','10':'1.6.0','11':'1.6.0',
            '12':'1.6.0','13':'1.6.1','13b':'1.7.0','14':'1.7.0','15':'1.8.0'}


def git(*args):
    return subprocess.check_output(['git', *args])


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def omit(name):
    p = PurePosixPath(name)
    return ('__pycache__' in p.parts or name.startswith('scripts/arm_smoke_admission/') or
            name.startswith('tests/review/') and name!='tests/review/benchmark_v12.py' or
            p.match('tests/wp*.py') or p.name in {'wp1-sdk-tool.sh','measure_artifact_integrity.py',
            'test_arm_smoke_admission.py'} or name in {'references/implementation.md','examples/validation.txt'} or
            name.startswith('examples/') and name[9:] not in CONFIG_EXAMPLES)


def copy_tree(commit,root):
    entries = git('ls-tree','-rz',commit,'--',SOURCE,HQ+'/demo')
    for row in entries.split(b'\0'):
        if not row:
            continue
        header,raw = row.split(b'\t',1)
        mode,kind,oid = header.decode().split()
        path = raw.decode()
        if path.startswith(SOURCE+'/'):
            rel = path[len(SOURCE)+1:]
            if omit(rel):
                print('Excluded',rel,flush=True)
                continue
            dest = root/SKILL/rel
        else:
            dest = root/path[len(HQ)+1:]
        if kind!='blob' or mode not in ('100644','100755'):
            raise ValueError('Unexpected Git entry: '+path)
        payload = git('cat-file','blob',oid)
        if path == SOURCE+'/examples/runtime-workflow.json':
            payload = payload.replace(b'/path/to/', b'inputs/')
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(payload)
        dest.chmod(0o755 if mode=='100755' else 0o644)


def files(root):
    for path in sorted(root.rglob('*')):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise ValueError('Unexpected entry: '+str(path.relative_to(root)))
        if path.is_file():
            yield path


def slug(text):
    text=re.sub(r'<[^>]+>','',text).strip().lower()
    return re.sub(r'[^\w -]','',text).replace(' ','-')


def anchors(text):
    found=[];seen={}
    for match in re.finditer(r'^#{1,6}\s+(.+?)\s*#*$',text,re.M):
        key=slug(match[1]);n=seen.get(key,0);seen[key]=n+1
        found.append(key+('-'+str(n) if n else ''))
    found.extend(re.findall(r'<a\s+(?:id|name)=["\']([^"\']+)',text))
    return found


LINK=re.compile(r'(!?\[[^\]\n]*\]\()([^\s)]+)(\))')


def neutralize_markdown(root):
    def version(match):
        key=match[1].lower()
        if key not in VERSIONS:raise ValueError('Missing release mapping for '+match[0])
        return 'v'+VERSIONS[key]
    docs={p:p.read_text() for p in files(root) if p.suffix.lower()=='.md'}
    revised={p:WORK_PACKAGE.sub(version,t) for p,t in docs.items()}
    maps={}
    for path in docs:
        old,new=anchors(docs[path]),anchors(revised[path])
        maps[path.resolve()]={key:newkey for key,newkey in zip(old,new)}
        maps[path.resolve()].update({WORK_PACKAGE.sub(version,key):value for key,value in zip(old,new)})
    for path,text in revised.items():
        def rewrite(match):
            url=urlsplit(match[2])
            if url.scheme or url.netloc or not url.fragment:return match[0]
            target=(path.parent/unquote(url.path)).resolve() if url.path else path.resolve()
            fragment=maps.get(target,{}).get(url.fragment,url.fragment)
            if target in revised or target in maps:
                valid=set(anchors(revised.get(target,'')))
                if fragment not in valid and fragment.replace('.','') in valid:fragment=fragment.replace('.','')
            return match[1]+url.path+'#'+fragment+match[3]
        path.write_text(LINK.sub(rewrite,text))


def verify_anchors(root):
    errors=[]
    for path in files(root):
        if path.suffix.lower()!='.md':continue
        for match in LINK.finditer(path.read_text()):
            url=urlsplit(match[2])
            if url.scheme or url.netloc or not url.fragment:continue
            target=(path.parent/unquote(url.path)).resolve() if url.path else path.resolve()
            if target.suffix.lower()!='.md':continue
            if not target.is_relative_to(root.resolve()) or not target.is_file() or unquote(url.fragment) not in anchors(target.read_text()):
                errors.append(str(path.relative_to(root))+': '+match[2])
    if errors:raise ValueError('Unresolved Markdown anchor: '+', '.join(errors))
    print('PASS internal Markdown anchors',flush=True)



def verify_scripts(commit, root):
    prefix = SOURCE+'/scripts/'
    tracked = git('ls-tree', '-rz', '--name-only', commit, '--', prefix).decode().split('\0')
    expected = {name[len(prefix):] for name in tracked if name and not omit(name[len(SOURCE)+1:])}
    scripts = root/SKILL/'scripts'
    actual = {path.relative_to(scripts).as_posix() for path in files(scripts)}
    if expected != actual:
        raise ValueError('Script inventory mismatch: '+', '.join(sorted(expected ^ actual)))
    for name in sorted(actual):
        if (scripts/name).read_bytes() != git('show', commit+':'+prefix+name):
            raise ValueError('Script bytes differ: '+name)
    print(f'PASS all {len(actual)} shipped scripts equal Git commit {commit}', flush=True)


def forbidden_address(text, name):
    for match in IP.finditer(text):
        octets = [int(n) for n in match[0].split('.')]
        if max(octets) <= 255 and octets[0] != 127 and any(octets):
            return True
    # These strings in the frozen Python tree are syntax, not address literals.
    # Remove only the specific slice, cgroup record or tokenizer alternatives.
    if name == SKILL+'/tests/test_frozen_runtime.py':
        text = re.sub(r'sys\.argv\[\d+::\d+\]', '', text)
    elif name == SKILL+'/scripts/compat/report_io.py':
        text = text.replace("line.startswith('0::')", '')
    elif name == SKILL+'/tests/test_wp1.py':
        text = text.replace("'/proc/self/cgroup':'0::/", "'/proc/self/cgroup':'/")
    elif name == SKILL+'/scripts/compat/source.py':
        text = text.replace('##|::|->', '##|->')
    for match in IPV6.finditer(text):
        try:
            address = IPv6Address(match[0].rstrip('.'))
        except ValueError:
            continue
        if not address.is_loopback:
            return True
    return False


def guard(root,deny):
    errors = []
    for p in files(root):
        name = p.relative_to(root).as_posix()
        contents = p.read_text(encoding='utf-8')
        text = name+'\n'+contents
        if (any(v in text.casefold() for v in deny) or HOME.search(text)
                or forbidden_address(text, name)
                or (not name.startswith(SKILL+'/tests/') and WORK_PACKAGE.search(text))):
            errors.append(name)
    if errors:
        raise ValueError('Disclosure guard rejected: '+', '.join(errors))
    print('PASS disclosure guards',flush=True)


def checks(root):
    return ''.join(sha(p)+'  ./'+p.relative_to(root).as_posix()+'\n'
                   for p in files(root) if p!=root/'SHA256SUMS')


SANDBOX_PATH='/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin'


def restricted_tools_path(work, search_path=SANDBOX_PATH):
    """Keep ordinary host tools while excluding optional discovery by basename."""
    dest=work/'acceptance-bin'
    dest.mkdir()
    for directory in search_path.split(os.pathsep):
        if not directory:continue
        try:entries=sorted(Path(directory).iterdir())
        except (FileNotFoundError,NotADirectoryError,PermissionError):continue
        for entry in entries:
            if entry.name=='bwrap' or entry.name.startswith('llvm-cxxfilt'):continue
            target=dest/entry.name
            if target.is_symlink() or target.exists():continue
            if entry.is_file() and os.access(entry,os.X_OK):target.symlink_to(entry.absolute())
    return dest


MISSING_TOOLS_SUITE='''import os,shutil,sys,unittest
from pathlib import Path
assert shutil.which('bwrap') is None, 'bubblewrap leaked into restricted PATH'
assert shutil.which('llvm-cxxfilt') is None, 'LLVM demangler leaked into restricted PATH'
assert not any(p.name.startswith('llvm-cxxfilt') for d in os.get_exec_path() for p in Path(d).iterdir()), 'versioned LLVM demangler leaked'
suite=unittest.defaultTestLoader.discover(sys.argv[1])
result=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(0 if result.wasSuccessful() else 1)
'''


def sandbox(work, cmd, *, without_optional_tools=False):
    # All writable host storage is in work. The temporary namespace has no network.
    args = ['bwrap','--unshare-all','--die-with-parent','--ro-bind','/usr','/usr',
            '--ro-bind','/etc','/etc','--ro-bind','/sys','/sys','--proc','/proc','--dev','/dev']
    for name in ('bin','sbin','lib','lib64'):
        if Path('/'+name).exists():
            args += ['--symlink','usr/'+name,'/'+name]
    # RPM checks the payload prefix for free space even during a database-only test.
    # Present a private writable share directory with read-only host entries.
    share = work/'test-share'
    if not share.exists():
        share.mkdir()
        for entry in Path('/usr/share').iterdir():
            (share/entry.name).symlink_to('/run/readonly-share/'+entry.name)
    args += ['--ro-bind','/usr/share','/run/readonly-share','--bind',str(share),'/usr/share']
    args += ['--bind',str(work),'/work','--size',str(4*1024**3),'--tmpfs','/tmp',
             '--dir','/var/tmp','--chdir','/work','--clearenv']
    path='/work/'+restricted_tools_path(work).name if without_optional_tools else SANDBOX_PATH
    for k,v in {'PATH':path,'HOME':'/work/home',
                'TMPDIR':'/tmp','LC_ALL':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1','PYTHONHASHSEED':'0'}.items():
        args += ['--setenv',k,v]
    subprocess.run(args+['--',*cmd],check=True)


def archive(root,out):
    # GNU tar sorts directory entries and normalizes headers, gzip -n omits host metadata.
    with out.open('xb') as stream, subprocess.Popen(['tar','--format=gnu','--sort=name',
            '--mtime=@0','--owner=0','--group=0','--numeric-owner','--mode=u+rwX,go+rX,go-w',
            '-cf','-','-C',str(root.parent),root.name],stdout=subprocess.PIPE) as tar:
        try:
            subprocess.run(['gzip','-n','-9'],stdin=tar.stdout,stdout=stream,check=True)
        finally:
            tar.stdout.close()
        if tar.wait():
            raise RuntimeError('tar failed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--commit',default='HEAD')
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    commit = git('rev-parse','--verify','--end-of-options',args.commit+'^{commit}').decode().strip()
    version = git('show',commit+':'+SOURCE+'/VERSION').decode().strip()
    if not re.fullmatch(r'\d+\.\d+\.\d+(?:-rc\d+)?',version):
        raise ValueError('Invalid version')
    # Recover project-specific private identifiers from the fixed packaging specification.
    prompt = git('show',commit+':docs/pm/work-packages/WP-12/PROMPT.md').decode()
    org = re.search(r'`github\.com/([\w-]+)`',prompt)[1]
    remote = git('config','--get','remote.origin.url').decode().strip()
    repo = re.split(r'[:/]',remote)[-1].removesuffix('.git')
    deny = {org,repo.casefold(),'docs/pm',socket.gethostname().casefold()}
    lists = [git('show',commit+':'+HQ+'/hostname-denylist.txt').decode()]
    if extra := os.environ.get('HQ_EXTRA_DENYLIST'):
        lists.append(Path(extra).read_text())
    deny.update(v.strip().casefold() for txt in lists for v in txt.splitlines() if v.strip() and not v.lstrip().startswith('#'))
    dest = args.output.resolve()
    dest.mkdir(parents=True,exist_ok=True)
    name = SKILL+'-'+version
    completed = dest/(name+'.tar.gz')
    if completed.exists():
        raise FileExistsError(completed)
    with tempfile.TemporaryDirectory(dir=dest,prefix='.hq-') as stage:
        work = Path(stage)
        (work/'home').mkdir()
        root = work/name
        copy_tree(commit,root)
        template = git('show',commit+':'+HQ+'/README.template.md').decode()
        (root/'README.md').write_text(template.replace('@VERSION@',version))
        sandbox(work,['bash',name+'/demo/run_demo.sh','/tmp/example-run','/work/'+name+'/'+SKILL+'/examples'])
        neutralize_markdown(root)
        verify_anchors(root)
        (root/'SHA256SUMS').write_text(checks(root))
        candidate = work/completed.name
        archive(root,candidate)
        fresh = work/'unpacked'
        fresh.mkdir()
        subprocess.run(['tar','-xzf',candidate,'-C',fresh],check=True)
        installed = fresh/name
        subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=installed,check=True)
        if checks(installed)!=(installed/'SHA256SUMS').read_text():
            raise ValueError('Unexpected installed file inventory')
        verify_scripts(commit, installed)
        sandbox(work,['python3','-m','unittest','discover','-s','unpacked/'+name+'/'+SKILL+'/tests','-v'])
        print('Acceptance: full unpacked suite without bubblewrap or LLVM demangler on PATH',flush=True)
        sandbox(work,['python3','-c',MISSING_TOOLS_SUITE,'unpacked/'+name+'/'+SKILL+'/tests'],without_optional_tools=True)
        sandbox(work,['bash','unpacked/'+name+'/demo/run_demo.sh','/tmp/acceptance-run'])
        if checks(installed) != (root/'SHA256SUMS').read_text() or (installed/'SHA256SUMS').read_bytes() != (root/'SHA256SUMS').read_bytes():
            raise ValueError('Package changed during acceptance')
        print('Rebuilt archive',sha(candidate),candidate.stat().st_size,'bytes,',sum(1 for _ in files(installed)),'files',flush=True)
        guard(installed,deny)
        os.link(candidate,completed)
        print('PASS',sha(completed),completed.name,completed.stat().st_size,'bytes,',sum(1 for _ in files(installed)),'files')


if __name__=='__main__':
    main()
