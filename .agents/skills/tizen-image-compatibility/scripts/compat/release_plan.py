"""Inspect release archives without extracting members or executing their contents."""
import hashlib
from http.client import HTTPException
import json
import re
import shutil
import tarfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener

from .core import InputError, atomic_output, load_config
from .flash import identify, PROBE_BYTES
from .erofs import blocker, decode_superblock

SIDES = ('baseline', 'candidate')
MOUNTS = {'rootfs.img': '.', 'system-data.img': 'opt', 'hal.img': 'hal', 'modules.img': 'modules', 'boot.img': 'boot'}
LIMIT = 100 * 1024**3
RESERVE = 256 * 1024**2


def save(path, data):
    with atomic_output(path, 'w', encoding='utf8') as stream:
        json.dump(data, stream, indent=2)
        stream.write('\n')


def remote(source):
    return source.startswith('https://')


class HTTPSOnlyRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not remote(newurl):
            raise InputError('RELEASE_HTTPS_DOWNGRADE: Release redirects require HTTPS')
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def source_stream(source):
    if remote(source):
        reply = build_opener(HTTPSOnlyRedirect()).open(source, timeout=30)
        if not remote(reply.geturl()):
            reply.close()
            raise InputError('Release downloads require HTTPS')
        return reply
    return Path(source).open('rb')


def fingerprint(source, dest=None, expected_bytes=None):
    checksum = hashlib.sha256()
    size = 0
    with source_stream(source) as stream:
        limit = expected_bytes if expected_bytes is not None else LIMIT
        while chunk := stream.read(min(1024**2,limit-size+1)):
            size += len(chunk)
            if size > limit:
                raise InputError('DOWNLOAD_SIZE_MISMATCH' if expected_bytes is not None else 'Archive exceeds byte limit')
            checksum.update(chunk)
            if dest is not None:
                dest.write(chunk)
    if expected_bytes is not None and size != expected_bytes:
        raise InputError('DOWNLOAD_SIZE_MISMATCH')
    return checksum.hexdigest(), size


def entries(items, base):
    result = {}
    for item in items:
        spec = {'source':item} if isinstance(item,str) else item
        source = str(spec['source'])
        path = Path(urlsplit(source).path) if remote(source) else (base/source).resolve()
        if not remote(source) and (path == Path(path.anchor) or path.is_mount()):
            raise InputError('Filesystem root is not an admitted release source')
        if not remote(source) and path.is_dir():
            found = entries([str(p) for p in sorted(path.rglob('*.tar*')) if p.is_file()
                             and not p.is_symlink() and p.name.endswith(('.tar.gz','.tar','.tar.xz'))],base)
            if result.keys() & found.keys():
                raise InputError('Multiple archives for one profile on one side')
            result.update(found)
            continue
        name = re.sub(r'\.tar(?:\.gz|\.xz)?$', '', path.name)
        profile = spec.get('profile') or name.rsplit('_',1)[-1]
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,160}',profile) or profile in result:
            raise InputError('Invalid or duplicate profile identity')
        expected = spec.get('sha256')
        sums = path.parent/'SHA256SUMS'
        if not remote(source) and sums.is_file():
            for line in sums.read_text().splitlines():
                fields = line.split(maxsplit=1)
                if len(fields)==2 and fields[1].lstrip('*')==path.name.removesuffix('.part'):
                    if expected and expected.lower()!=fields[0].lower():
                        raise InputError('Conflicting published archive checksums')
                    expected = fields[0]
        result[profile] = {'source':source if remote(source) else str(path),'published_sha256':expected}
        if 'snapshot' in spec:
            result[profile]['snapshot'] = spec['snapshot']
    return result


class PlanTools:
    def __init__(self,config):
        self.config = config

    def path(self,name):
        command = self.config['tools'].get(name,name)
        return shutil.which(command) if command else None


def inspect(entry, tools, config):
    source = entry['source']
    sha,size = fingerprint(source)
    expected = entry.get('published_sha256')
    entry.update(bytes=size, sha256=sha, checksum='MATCH' if expected and sha==expected.lower()
                 else 'MISMATCH' if expected else 'UNPUBLISHED')
    if entry['checksum']=='MISMATCH':
        raise InputError('Published archive checksum mismatch')
    parts = []
    root_tree = False
    total = 0
    names = set()
    from .tar_limits import precheck_stream
    validation={}
    with source_stream(source) as raw:
        precheck_stream(raw,config,report=validation)
    if validation.get('status')=='PARTIAL':
        entry['input_validation']=validation
        raise InputError(validation['reason_code'])
    with source_stream(source) as stream, tarfile.open(fileobj=stream,mode='r|*') as tar:
        for member in tar:
            path = PurePosixPath(member.name)
            if path.is_absolute() or '..' in path.parts or len(names)>=2_000_000:
                raise InputError('Invalid archive member or inventory limit')
            if path in names:
                raise InputError('Duplicate archive member')
            names.add(path)
            total += member.size
            if total > LIMIT:
                raise InputError('Expanded archive exceeds size limit')
            root_tree |= bool(path.parts and path.parts[0] in ('usr','etc'))
            if not member.isfile() or len(path.parts)!=1:
                continue
            prefix = tar.extractfile(member).read(PROBE_BYTES)
            fmt = identify(prefix)
            if not fmt and not path.name.endswith('.img'):
                continue
            part = {'name':path.name,'bytes':member.size,'format':fmt or 'unrecognized','mount':MOUNTS.get(path.name)}
            part['extractable'] = fmt=='ext' and part['mount'] is not None and all(tools[t] for t in ('debugfs','e2fsck','bwrap'))
            if fmt=='ext' and part['mount'] is not None:
                missing = [t for t in ('debugfs','e2fsck','bwrap') if not tools[t]]
                if missing:
                    part.update(reason='TOOL_UNAVAILABLE: '+', '.join(missing),reason_code='TOOL_UNAVAILABLE',missing_tools=missing)
            if fmt in ('erofs','vdfs'):
                command = config['preparation'][fmt+'_adapter'].get('command',[])
                adapter = bool(command and Path(command[0]).is_absolute() and shutil.which(command[0]))
                reason = None if adapter else 'VDFS_EXTRACTOR_UNAVAILABLE'
                if fmt=='erofs':
                    layer = decode_superblock(prefix[1024:1152],member.size)
                    part['superblock'] = layer
                    reason = blocker(layer,PlanTools(config))
                    if adapter and not layer['extra_devices']:
                        reason = None
                part['extractable'] = not reason and part['mount'] is not None
                if reason:
                    part['reason'] = reason
            if not part['extractable']:
                part.setdefault('reason','Partition has no admitted batch extractor or mount mapping')
            parts.append(part)
    if not root_tree and not any(p['extractable'] for p in parts):
        raise_reason = 'No extractable root tree or mapped partition'
    elif any(p['name'] in ('rootfs.img','system-data.img') and not p['extractable'] for p in parts):
        raise_reason = 'Root partition cannot be extracted'
    else:
        raise_reason = None
    with source_stream(source) as raw:
        magic = raw.read(6)
    compression = 'gzip' if magic.startswith(b'\x1f\x8b') else 'xz' if magic.startswith(b'\xfd7zXZ') else None
    entry.update(layers=([compression] if compression else [])+['tar'],partitions=parts,root_tree=root_tree,expanded_bytes=total)
    if raise_reason:
        if any(p.get('reason_code')=='TOOL_UNAVAILABLE' for p in parts):
            raise InputError('; '.join(p['reason'] for p in parts if p.get('reason_code')=='TOOL_UNAVAILABLE'))
        raise InputError(raise_reason)


def create(sources, output, base, work=None, engine_config=None):
    if not isinstance(sources,dict) or any(not isinstance(sources.get(s),list) or
            any(not isinstance(v,str) or not v.strip() for v in sources[s]) for s in SIDES):
        raise InputError('Each source side must be a JSON array of non-empty strings')
    # Validate both sides before walking either one.
    for side in SIDES:
        for source in sources[side]:
            if not remote(source):
                path=(base/source).resolve()
                if (path == Path(path.anchor) or path.is_mount()):
                    raise InputError('Filesystem root is not an admitted release source')
    if output.exists() and any(output.iterdir()):
        raise InputError('Use an empty plan output directory')
    work = (work or output).resolve()
    free = shutil.disk_usage(next(p for p in (work,*work.parents) if p.is_dir())).free
    config = load_config(engine_config)
    tools = {t:PlanTools(config).path(t) for t in ('debugfs','e2fsck','bwrap','readelf','rpm','fsck.erofs','tar')}
    metadata = sources.get('snapshot_metadata',{})
    if not isinstance(metadata,dict) or any(not isinstance(metadata.get(side,{}),dict) for side in SIDES):
        raise InputError('Invalid snapshot source metadata')
    sides={}
    for side in SIDES:
        descriptors=[]
        for source in sources[side]:
            item=metadata.get(side,{}).get(source)
            if item is not None:
                if not isinstance(item,dict) or item.get('source')!=source or set(item)-{'source','profile','sha256','snapshot'}:
                    raise InputError('Invalid snapshot source descriptor')
                descriptors.append(item)
            else:descriptors.append(source)
        sides[side]=entries(descriptors,base)
    pairs = []
    for profile in sorted(set.union(*(set(v) for v in sides.values()))):
        row = {'profile':profile,'inputs':{},'reasons':[]}
        blocked = False
        for side in SIDES:
            entry = sides[side].get(profile)
            if entry is None:
                blocked = True
                row['reasons'].append(side+' archive absent')
                continue
            row['inputs'][side] = entry
            try:
                inspect(entry,tools,config)
            except Exception as exc:
                blocked = True
                row['reasons'].append(side+' '+type(exc).__name__+': '+str(exc))
                row.setdefault('failures',[]).append(dict(side=side,exception_type=type(exc).__name__,
                    reason_code='TOOL_UNAVAILABLE' if 'TOOL_UNAVAILABLE' in str(exc) else 'INPUT_INSPECTION_FAILED'))
            else:
                if any(not p['extractable'] for p in entry['partitions']):
                    row['reasons'].append(side+' has excluded partitions')
        expanded = sum(e.get('expanded_bytes',0) for e in row['inputs'].values())
        row.update(temporary_bytes=expanded*2,report_bytes=max(RESERVE,expanded),free_bytes=free)
        if row['temporary_bytes']+row['report_bytes']+RESERVE>free:
            blocked = True
            row['reasons'].append('Insufficient work space')
        if not tools['readelf']:
            blocked = True
            row['reasons'].append('TOOL_UNAVAILABLE: readelf')
        row['status'] = 'BLOCKED' if blocked else 'PARTIAL' if row['reasons'] else 'READY'
        pairs.append(row)
    if not pairs:
        raise InputError('Release sources contain no archive profiles')
    plan = {'schema':'tizen-release-plan/1','work':str(work),'host_tools':tools,'pairs':pairs}
    output.mkdir(parents=True,exist_ok=True)
    save(output/'plan.json',plan)
    (output/'plan.md').write_text('# Release plan\n\n'+'\n'.join(
        f"- {r['profile']} — {r['status']}. "+', '.join(r['reasons']) for r in pairs)+'\n')
    return plan
