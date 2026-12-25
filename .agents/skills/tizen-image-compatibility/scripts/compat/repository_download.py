"""Explicit repository acquisition; checksums are integrity, never authentication."""
import gzip
from functools import wraps
from http.client import HTTPException
from urllib.error import URLError
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import tempfile
from .core import Tools
from urllib.parse import urljoin,urlsplit
import xml.etree.ElementTree as ET
from .core import InputError, canonical, hash_file, write_json
from .snapshot import Client, SnapshotError, download


class RepositoryError(SnapshotError):
    """Stable, address-free acquisition failure with optional candidate count."""
    def __init__(self,code,message,*,candidate_count=None):
        super().__init__(code,code+': '+message)
        if candidate_count is not None:self.candidate_count=candidate_count


def repository_operation(operation):
    @wraps(operation)
    def guarded(*args,**kwargs):
        try:return operation(*args,**kwargs)
        except SnapshotError as exc:
            if exc.code.startswith('REPOSITORY_'):raise
            code=('REPOSITORY_URL_COMPONENT_REJECTED' if exc.code=='NAME_REJECTED' else
                  'REPOSITORY_HTTP_ERROR' if exc.code.startswith('HTTP') else 'REPOSITORY_'+exc.code)
            raise RepositoryError(code,'Repository acquisition failed ('+exc.code+').') from exc
        except (URLError,HTTPException,TimeoutError) as exc:
            raise RepositoryError('REPOSITORY_HTTP_ERROR','Repository transport failed ('+type(exc).__name__+').') from exc
        except (ET.ParseError,gzip.BadGzipFile,EOFError) as exc:
            raise RepositoryError('REPOSITORY_METADATA_INVALID','Repository metadata could not be decoded.') from exc
        except OSError as exc:
            raise RepositoryError('REPOSITORY_IO_ERROR','Repository local I/O failed ('+type(exc).__name__+').') from exc
    return guarded


def xml(data):
    if b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper():
        raise InputError('REPOSITORY_XML_UNSAFE')
    return ET.fromstring(data)


def package_rows(data,config):
    if b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper():raise InputError('REPOSITORY_XML_UNSAFE')
    from .analysis_budget import current_rss
    root=None;depth=0;events=0
    for event,node in ET.iterparse(io.BytesIO(data),events=('start','end')):
        events+=1
        if events%256==1 and current_rss()>config['analysis']['max_rss_bytes']:raise InputError('REPOSITORY_RSS_LIMIT')
        if event=='start':
            depth+=1
            if root is None:
                root=node
                if node.tag.rsplit('}',1)[-1]!='metadata':raise InputError('REPOSITORY_METADATA_INVALID')
        else:
            if depth==2:
                if node.tag.rsplit('}',1)[-1]=='package':yield node
                root.remove(node)
                node.clear()
            depth-=1


def digest_spec(node):
    if node is None or node.get('type')!='sha256' or not re.fullmatch('[0-9a-fA-F]{64}',node.text or ''):
        raise InputError('REPOSITORY_CHECKSUM_UNSUPPORTED: SHA256 is required')
    return node.text.lower()


def href(value):
    p=PurePosixPath(value or '')
    if not value or p.is_absolute() or '..' in p.parts or str(p)!=value or any(c in value for c in ('\\','?','#','\0',':')):
        raise InputError('REPOSITORY_PATH_UNSAFE')
    return value


def verify_signature(path,keys,directory,config):
    if not keys:return {'status':'NOT_REQUESTED_NO_KEYS'}
    rpm=shutil.which(config['tools'].get('rpm','rpm'))
    if not rpm:raise InputError('RPM_SIGNATURE_TOOL_UNAVAILABLE')
    db=directory/'signature-db';db.mkdir(mode=0o700,exist_ok=True)
    # Private database only; never install a package or execute scriptlets.
    env={'PATH':'/usr/bin:/bin','LC_ALL':'C','HOME':str(directory),'TMPDIR':str(directory)}
    def run(argv):
        with tempfile.TemporaryFile(dir=directory) as out,tempfile.TemporaryFile(dir=directory) as err:
            code,error,cleanup=Tools.capture_bounded(argv,env,out,err,config['analysis']['timeout_seconds'],config['analysis']['max_text_bytes'],directory)
            out.seek(0);data=out.read(config['analysis']['max_text_bytes']+1)
            err.seek(0);stderr=err.read(config['analysis']['max_text_bytes']+1)
        if code or error or cleanup!='VERIFIED' or len(data)+len(stderr)>=config['analysis']['max_text_bytes']:
            raise InputError('RPM_SIGNATURE_VERIFICATION_FAILED')
        return data
    for key in keys:
        key=Path(key)
        if key.is_symlink() or not key.is_file():raise InputError('RPM_KEY_UNAVAILABLE')
        run([rpm,'--dbpath',str(db),'--import',str(key.resolve())])
    result=run([rpm,'--dbpath',str(db),'--checksig','--verbose',str(path)])
    prefix=os.fsencode(str(path))+b':'
    if not result.startswith(prefix):raise InputError('RPM_SIGNATURE_RESULT_UNPARSED')
    text=result[len(prefix):].decode('utf8','replace')
    lines=[line for line in text.splitlines() if line.strip()]
    signatures=[line for line in lines if re.search(r'\bsignature\b',line,re.I)]
    signed=re.compile(r'\s*(?:Header\s+)?V\d+\s+[^\s]+\s+Signature,\s*key\s+ID\s+[0-9a-f]+:\s*OK\s*',re.I)
    if signatures and not all(signed.fullmatch(line) for line in signatures):raise InputError('RPM_SIGNATURE_RESULT_UNPARSED')
    if not lines or (not signatures and not any(re.search(r'digest:\s*OK\s*$',line,re.I) for line in lines)):
        raise InputError('RPM_SIGNATURE_RESULT_UNPARSED')
    return {'status':'VERIFIED' if signatures else 'NOT_PRESENT','key_sha256':[hash_file(Path(k)) for k in keys]}


def admit(url,work,config,*,label=None):
    """Validate a supplied URL without issuing even a metadata request."""
    work=Path(work)
    if work.is_symlink():raise InputError('REPOSITORY_CACHE_UNSAFE')
    work.mkdir(parents=True,mode=0o700,exist_ok=True);work=work.resolve()
    client=Client(config,work/'requests.jsonl',repository_paths=True)
    try:base=client.url(url).rstrip('/')+'/'
    except SnapshotError:raise
    except ValueError as exc:raise RepositoryError('REPOSITORY_URL_COMPONENT_REJECTED','Repository URL is malformed.') from exc
    return {'client':client,'base':base, 'work':work,
            'prefix':'REPOSITORY_'+label.upper() if label in ('baseline','candidate') else 'REPOSITORY'}


def preflight(admitted,config,*,progress=None):
    """Bounded metadata only. No RPM/cache/signature operations occur here."""
    client,base=admitted['client'],admitted['base']
    if progress:progress.stage(admitted['prefix']+'_METADATA',unit='metadata_steps')
    try:repomd=client.metadata(urljoin(base,'repodata/repomd.xml'))
    except SnapshotError as exc:
        if str(exc)!='HTTP 404' or not urlsplit(base).path.rstrip('/').endswith('/packages'):raise
        base=urljoin(base,'../');repomd=client.metadata(urljoin(base,'repodata/repomd.xml'))
    root=xml(repomd)
    choices=[n for n in root if n.get('type')=='primary']
    if len(choices)!=1:raise InputError('REPOSITORY_PRIMARY_UNRESOLVED')
    item=choices[0];location=href(item.find('{*}location').get('href'));checksum=digest_spec(item.find('{*}checksum'))
    packed=client.metadata(urljoin(base,location))
    if hashlib.sha256(packed).hexdigest()!=checksum:raise InputError('REPOSITORY_METADATA_CHECKSUM_MISMATCH')
    maximum=config['rpm_payload']['max_metadata_bytes']
    if packed.startswith(b'\x1f\x8b'):
        with gzip.GzipFile(fileobj=io.BytesIO(packed)) as stream:data=stream.read(maximum+1)
    else:data=packed
    if len(data)>maximum:raise InputError('REPOSITORY_METADATA_LIMIT')
    entries=[];total=0
    for node in package_rows(data,config):
        if len(entries)>=config['rpm_payload']['max_packages']:raise InputError('REPOSITORY_PACKAGE_LIMIT')
        location=href(node.find('{*}location').get('href'));sha=digest_spec(node.find('{*}checksum'))
        size=node.find('{*}size').get('package','')
        if not size.isdecimal() or not location.endswith('.rpm'):raise InputError('REPOSITORY_PACKAGE_METADATA_INVALID')
        size=int(size);total+=size
        if size>config['rpm_payload']['max_bytes'] or total>config['analysis']['max_extract_bytes']:raise InputError('REPOSITORY_BYTE_LIMIT')
        entries.append({'status':'AVAILABLE','location':location,'sha256':sha,'bytes':size,'archive_url':urljoin(base,location)})
    if not entries or len({v['location'] for v in entries})!=len(entries):raise InputError('REPOSITORY_PACKAGE_METADATA_INVALID')
    # Revalidate every URL before downloading even one package.
    for entry in entries:entry['archive_url']=client.url(entry['archive_url'])
    provenance={'kind':'RPM_REPOSITORY','url':base,'transport':'HTTP_UNVERIFIED' if urlsplit(base).scheme=='http' else 'HTTPS_VERIFIED',
        'repomd_sha256':hashlib.sha256(repomd).hexdigest(),'primary_sha256':checksum,'packages':len(entries),'bytes':total,
        'authentication':'NOT_PROVEN_BY_CHECKSUM'}
    return dict(admitted,base=base,entries=entries,provenance=provenance)


def fetch(prepared,config,*,progress=None):
    client,work,entries,prefix=(prepared[k] for k in ('client','work','entries','prefix'))
    client.budget=config['analysis']['max_extract_bytes']
    target=work/'rpms'
    if target.is_symlink():raise InputError('REPOSITORY_CACHE_UNSAFE')
    target.mkdir(exist_ok=True);records=[]
    if progress:progress.stage(prefix+'_PACKAGES',len(entries),unit='verified_archives')
    for entry in entries:
        path,action=download(client,entry,work/'cache')
        destination=target/entry['sha256']/(PurePosixPath(entry['location']).name)
        if destination.parent.is_symlink():raise InputError('REPOSITORY_CACHE_UNSAFE')
        destination.parent.mkdir(exist_ok=True)
        if destination.is_symlink():raise InputError('REPOSITORY_CACHE_UNSAFE')
        if destination.exists():
            if hash_file(destination)!=entry['sha256']:raise InputError('REPOSITORY_CACHE_CHANGED')
        else:os.link(path,destination)
        signature=verify_signature(destination,config['rpm_repository']['public_keys'],work,config)
        records.append({**entry,'action':action,'signature':signature})
        if progress:progress.advance(prefix+'_PACKAGES')
    provenance=dict(prepared['provenance'],status='COMPLETE')
    write_json(work/'repository-source.json',dict(provenance,artifacts=records))
    return target,provenance


@repository_operation
def acquire(url,work,config,*,progress=None,label=None):
    prepared=preflight(admit(url,work,config,label=label),config,progress=progress)
    return fetch(prepared,config,progress=progress)


@repository_operation
def acquire_many(inputs,work,config,*,progress=None):
    """Both URL admissions, then both metadata checks, then any RPM download."""
    admitted={side:admit(url,Path(work)/side,config,label=side) for side,url in inputs.items()}
    prepared={side:preflight(value,config,progress=progress) for side,value in admitted.items()}
    return {side:fetch(value,config,progress=progress) for side,value in prepared.items()}
