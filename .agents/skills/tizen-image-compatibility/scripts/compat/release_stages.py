"""Content-checked preparation stages. A successful receipt selects one immutable generation."""
import json
import os
import shutil
import stat
import subprocess
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

from .core import DEFAULTS, InputError, Tools, canonical, digest, hash_file
from .images import Image
from .preparation import identity
from .release_plan import MOUNTS, RESERVE, fingerprint, remote, save
from .flash import identify, PROBE_BYTES


def space(path, required):
    free = shutil.disk_usage(path).free
    if free < required + RESERVE:
        raise InputError(f'Insufficient space: {free} free, {required} requested plus {RESERVE} reserve')
    return {'free':free,'estimated_bytes':required,'reserve':RESERVE}


class Stages:
    def __init__(self, root):
        self.root = root
        self.changed = False
        self.events = []
        self.current = None
        root.mkdir(parents=True, exist_ok=True)
        if root.is_symlink():
            raise InputError('Stage directory is a symbolic link')

    def run(self, name, inputs, estimate, build):
        self.current = name
        key = digest(canonical(inputs).encode())
        receipt = self.root/(name+'.json')
        if not self.changed and receipt.is_file() and not receipt.is_symlink():
            try:
                old = json.loads(receipt.read_text())
                if not all(isinstance(old.get(k),str) for k in ('generation','input_sha256','output_sha256')):
                    old = {}
            except (ValueError,AttributeError):
                old = {}
            generation = self.root/old.get('generation','')
            if (generation.parent==self.root and generation.name.startswith(name+'-')
                    and not generation.is_symlink() and generation.is_dir() and old['input_sha256']==key
                    and identity(generation,DEFAULTS)['sha256']==old['output_sha256']):
                self.events.append({'stage':name,'action':'SKIPPED'})
                return generation,old['output_sha256']
        self.changed = True
        budget = space(self.root,estimate)
        generation = Path(tempfile.mkdtemp(dir=self.root,prefix=name+'-'))
        event = {'stage':name,'action':'STARTED','space':budget}
        self.events.append(event)
        build(generation)
        checksum = identity(generation,DEFAULTS)['sha256']
        save(receipt,{'stage':name,'inputs':inputs,'input_sha256':key,'output_sha256':checksum,
                      'generation':generation.name,'space':budget})
        event['action'] = 'COMPLETED'
        return generation,checksum


def verify_archive(entry, out):
    if remote(entry['source']):
        with (out/'archive').open('xb') as dest:
            sha,size = fingerprint(entry['source'],dest,expected_bytes=entry['bytes'])
    else:
        sha,size = fingerprint(entry['source'])
    if sha!=entry['sha256'] or size!=entry['bytes']:
        raise InputError('Release archive no longer matches the plan; create a fresh plan')
    save(out/'identity.json',{'sha256':sha,'bytes':size})


def select(entry, archive, out, config=None):
    if entry['root_tree']:
        save(out/'root-tar.json',{'sha256':entry['sha256']})
        return
    selected = {p['name']:p for p in entry['partitions'] if p['extractable']}
    if not selected or set(selected)-MOUNTS.keys():
        raise InputError('No supported mapped partition selection')
    from .tar_limits import precheck
    precheck(archive,config)
    with tarfile.open(archive,'r|*') as tar:
        for member in tar:
            name = str(PurePosixPath(member.name))
            if name not in selected:
                continue
            part = selected.pop(name)
            if not member.isfile() or member.size!=part['bytes']:
                raise InputError('Partition member changed')
            with (out/name).open('xb') as dst:
                shutil.copyfileobj(tar.extractfile(member),dst,1024**2)
            with (out/name).open('rb') as src:
                if identify(src.read(PROBE_BYTES))!=part['format'] or part['format'] not in ('ext','erofs','vdfs'):
                    raise InputError('Partition signature mismatch')
    if selected or hash_file(archive)!=entry['sha256']:
        raise InputError('Partition or archive identity mismatch')


def ext_sandbox(image, target, tools):
    # The extractor sees only host tools, the one image and one writable subtree.
    cmd = [tools['bwrap'],'--unshare-all','--die-with-parent','--cap-drop','ALL',
           '--ro-bind','/usr','/usr','--symlink','usr/lib','/lib','--symlink','usr/lib64','/lib64',
           '--dev-bind','/dev/null','/dev/null','--proc','/proc','--dir','/etc','--symlink','/proc/mounts','/etc/mtab',
           '--ro-bind',str(image),'/input','--bind',str(target),'/out','--chdir','/out','--']
    commands=tools.copy()
    for name in ('e2fsck','debugfs'):
        if not Path(tools[name]).is_relative_to('/usr'):
            commands[name]='/tool-'+name
            cmd[-1:-1]=['--ro-bind',tools[name],commands[name]]
    return cmd, commands


def ext_tree(image, target, log, config=None):
    from .release_plan import PlanTools
    tools = {name:PlanTools(config or DEFAULTS).path(name) for name in ('bwrap','e2fsck','debugfs')}
    if missing := [name for name,path in tools.items() if not path]:
        raise InputError('TOOL_UNAVAILABLE: '+', '.join(missing))
    if target.is_symlink() or target.exists() and (not target.is_dir() or any(target.iterdir())):
        raise InputError('Partition mountpoint must be an empty directory')
    target.mkdir(mode=0o700,exist_ok=True)
    cmd, commands = ext_sandbox(image,target,tools)
    with log.open('wb') as stream:
        subprocess.run(cmd+[commands['e2fsck'],'-fn','/input'],stdout=stream,stderr=subprocess.STDOUT,
                       timeout=300,check=True)
    with log.open('ab') as stream:
        stream.write(b'\nEXTRACT\n')
        stream.flush()
        subprocess.run(cmd+[commands['debugfs'],'-R','rdump / /out','/input'],stdout=stream,
                       stderr=subprocess.STDOUT,timeout=600,check=True)
    extracting = False
    with log.open('rb') as stream:
        for line in stream:
            if line==b'EXTRACT\n':
                extracting = True
            elif extracting and line.strip() and not line.startswith(b'debugfs ') and b' while changing ownership of /out/' not in line:
                raise InputError('Unexpected filesystem extraction diagnostic; inspect the stage log')
    if not any(target.iterdir()):
        raise InputError('Extractor produced an empty partition')
    normalize_copy_modes(target,log.with_suffix('.modes.json'))


def normalize_copy_modes(target,record):
    # Only the new, private extraction is adjusted. Keep the observed modes in
    # a separate receipt and leave original-image permission coverage unknown.
    changed = {}
    def accessible(path, mode):
        original = stat.S_IMODE(mode)
        required = 0o700 if stat.S_ISDIR(mode) else 0o400
        access = (original & ~0o6000) | required
        if original != access:
            changed[path.relative_to(target).as_posix()] = {'extracted':original,'working_copy':access}
            path.chmod(access)
    accessible(target,target.stat().st_mode)
    def fail(error):
        raise error
    for directory, dirs, files in os.walk(target,followlinks=False,onerror=fail):
        for name in dirs+files:
            path = Path(directory)/name
            mode = path.lstat().st_mode
            if not (stat.S_ISREG(mode) or stat.S_ISDIR(mode) or stat.S_ISLNK(mode)):
                raise InputError('Unusable special file in extracted tree')
            if not stat.S_ISLNK(mode):
                accessible(path,mode)
    save(record,changed)


def filesystem(entry, archive, parts, out, config):
    if entry['root_tree']:
        Image(archive,out,Tools(out,config),'root',prepare_input=False)
        if hash_file(archive)!=entry['sha256']:
            raise InputError('Archive changed during filesystem extraction')
        return
    root = out/'root'
    root.mkdir()
    for name,mount in MOUNTS.items():
        if (parts/name).is_file():
            kind = next(p['format'] for p in entry['partitions'] if p['name']==name)
            target = root/mount
            if kind=='ext':
                ext_tree(parts/name,target,out/(name+'.log'),config)
            else:
                if target.is_symlink() or target.exists() and any(target.iterdir()):
                    raise InputError('Adapter mountpoint must be an empty directory')
                from .preparation import prepare
                work = out/(name+'-prepared')
                work.mkdir()
                record = prepare(parts/name,work,Tools(work,config))
                if record['status']!='READY' or not record['coverage']['complete']:
                    raise InputError('Extractor did not attest complete coverage')
                (work/'rootfs').replace(target)


def prepare_side(stages,entry,config=None):
    config = config or DEFAULTS
    # Local sources are rehashed on every invocation, including a resume.
    local = not remote(entry['source'])
    sha = hash_file(Path(entry['source'])) if local else entry['sha256']
    if sha!=entry['sha256']:
        raise InputError('Archive changed; refresh release plan')
    stored,h1 = stages.run('archive',entry,0 if local else entry['bytes'],lambda out:verify_archive(entry,out))
    archive = Path(entry['source']) if local else stored/'archive'
    parts,h2 = stages.run('partitions',[h1,entry['partitions']],entry['expanded_bytes'],
                          lambda out:select(entry,archive,out,config))
    commands = ['bwrap','debugfs','e2fsck'] if any(p['format']=='ext' for p in entry['partitions']) else []
    for kind in ('erofs','vdfs'):
        if any(p['extractable'] and p['format']==kind for p in entry['partitions']):
            adapter = config['preparation'][kind+'_adapter'].get('command',[])
            commands.extend([adapter[0]] if adapter else ['fsck.erofs','bwrap','tar'])
    from .release_plan import PlanTools
    resolved = {tool:PlanTools(config).path(tool) for tool in commands}
    extractors = {tool:hash_file(Path(path)) if path else None for tool,path in resolved.items()}
    tree,h3 = stages.run('filesystem',[h2,h1,config['preparation'],extractors,hash_file(Path(__file__))],entry['expanded_bytes'],lambda out:filesystem(entry,archive,parts,out,config))
    return tree/'root',h3
