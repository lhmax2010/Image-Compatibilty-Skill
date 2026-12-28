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
from urllib.parse import unquote,urljoin,urlsplit
import xml.etree.ElementTree as ET
from .core import InputError, canonical, hash_file, write_json
from .snapshot import Client, Listing, SnapshotError, DownloadBudget, download
from concurrent.futures import ThreadPoolExecutor
from collections import deque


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
            if exc.code.startswith('REPOSITORY_') or exc.code=='DOWNLOAD_TIMEOUT':raise
            code=('REPOSITORY_URL_COMPONENT_REJECTED' if exc.code=='NAME_REJECTED' else
                  'REPOSITORY_HTTP_ERROR' if exc.code.startswith('HTTP') else 'REPOSITORY_'+exc.code)
            raise RepositoryError(code,'Repository acquisition failed ('+exc.code+').') from exc
        except (URLError,HTTPException,TimeoutError) as exc:
            raise RepositoryError('REPOSITORY_HTTP_ERROR','Repository transport failed ('+type(exc).__name__+').') from exc
        except (ET.ParseError,gzip.BadGzipFile,EOFError,UnicodeError) as exc:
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


def required(node,name):
    value=node.find('{*}'+name)
    if value is None:raise InputError('REPOSITORY_METADATA_INVALID')
    return value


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


class RepositoryListing(Listing):
    """At most 64 entries; only one canonical child component is followed."""
    def __init__(self):
        super().__init__();self.entries=0
    def handle_starttag(self,tag,attrs):
        if tag!='a':return
        for key,value in attrs:
            if key!='href' or not value or value in ('../','./','/') or value.startswith('?'):continue
            self.entries+=1
            if self.entries>64:raise RepositoryError('REPOSITORY_DISCOVERY_LIMIT','Directory listing exceeds 64 entries.')
            self.links.append(value)


def _metadata_or_none(client,url,*,discovery=False):
    try:return client.metadata(url,allow_redirects=not discovery)
    except SnapshotError as exc:
        if exc.code=='HTTP_ERROR' and str(exc)=='HTTP 404':return None
        raise


def _children(client,url):
    raw=_metadata_or_none(client,url,discovery=True)
    if raw is None:return []
    listing=RepositoryListing();listing.feed(raw.decode('utf8'));listing.close();names=set()
    for link in listing.links:
        # Directory-listing spellings only; explicit input URLs stay canonical.
        if link.startswith('./'):link=link[2:]
        if not link.endswith('/'):continue
        name=unquote(link[:-1])
        if '/' in name or '\\' in name:continue
        try:client.component(name)
        except SnapshotError:continue
        if re.search(r'(?:^|[-_.:])debug(?:info)?(?:$|[-_.:])',name,re.I):continue
        names.add(name)
    return sorted(names)


def repository_root(admitted,config):
    """Direct and parent roots, then exactly the bounded snapshot repository shape."""
    client,base=admitted['client'],admitted['base']
    for candidate in dict.fromkeys((base,urljoin(base,'../'))):
        value=_metadata_or_none(client,candidate+'repodata/repomd.xml')
        if value is not None:
            return candidate,value,{'discovered':False,'selected_relative_path':None,
                'root_selection':'DIRECT' if candidate==base else 'PARENT_REPODATA'}
    # Concatenating a validated child (instead of urljoin) keeps a literal
    # project colon in the path; links can never select a scheme or authority.
    repos=base+'repos/';requested=config['rpm_repository']['discovery_arch'];found={};first=None
    for repo in _children(client,repos):
        repo_url=repos+repo+'/'
        for arch in _children(client,repo_url):
            if requested and arch!=requested:continue
            arch_url=repo_url+arch+'/'
            if 'packages' not in _children(client,arch_url):continue
            packages=arch_url+'packages/'
            for candidate in (packages,arch_url):
                value=_metadata_or_none(client,candidate+'repodata/repomd.xml',discovery=True)
                if value is None:continue
                if not found:first=(candidate,value,arch)
                found[candidate]=arch
                break
    count=len(found)
    if count!=1:
        code='REPOSITORY_ROOT_NOT_FOUND' if not count else 'REPOSITORY_ROOT_AMBIGUOUS'
        raise RepositoryError(code,'Repository root candidates='+str(count)+'.',candidate_count=count)
    candidate,value,arch=first
    return candidate,value,{'discovered':True,'selected_relative_path':candidate[len(base):],
        'root_selection':'SNAPSHOT_REPOSITORY','discovery_arch':arch}


def preflight(admitted,config,*,progress=None):
    """Bounded metadata only. No RPM/cache/signature operations occur here."""
    client,base=admitted['client'],admitted['base']
    if progress:progress.stage(admitted['prefix']+'_METADATA',unit='metadata_steps')
    base,repomd,selection=repository_root(admitted,config)
    root=xml(repomd)
    if root.tag.rsplit('}',1)[-1]!='repomd':raise InputError('REPOSITORY_METADATA_INVALID')
    choices=[n for n in root if n.get('type')=='primary']
    if len(choices)!=1:raise InputError('REPOSITORY_PRIMARY_UNRESOLVED')
    item=choices[0];location=href(required(item,'location').get('href'));checksum=digest_spec(item.find('{*}checksum'))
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
        location=href(required(node,'location').get('href'));sha=digest_spec(node.find('{*}checksum'))
        size=required(node,'size').get('package','')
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
    provenance.update(selection)
    return dict(admitted,base=base,entries=entries,provenance=provenance)



def fetch_many(prepared,config,*,progress=None):
    """One bounded shared pool, ordered observations, unchanged per-side byte caps.

    Workers only fetch verified cache entries. Signature checks, deployment links,
    journals, receipts and progress are published by this single ordered consumer.
    """
    workers=config['download']['workers'];jobs=[];aliases={};budgets={}
    for side,value in prepared.items():
        budgets[side]=DownloadBudget(config['analysis']['max_extract_bytes'])
        for entry in value['entries']:
            key=(side,entry['sha256'])
            if key in aliases:
                if aliases[key]['bytes']!=entry['bytes']:raise InputError('REPOSITORY_PACKAGE_METADATA_INVALID')
                continue
            aliases[key]=entry;jobs.append((side,entry))
    def fetch_one(job):
        side,entry=job;value=prepared[side]
        client=Client(config,value['work']/'requests.jsonl',repository_paths=True)
        # Do not write the journal from a worker. The ordered consumer owns it.
        client.record=client.requests.append;client.shared_budget=budgets[side]
        try:return download(client,entry,value['work']/'cache'),client.requests,None
        except Exception as exc:return None,client.requests,exc
    results={};waiting=deque();iterator=iter(jobs)
    if progress:progress.stage('REPOSITORY_DOWNLOADS',len(jobs),unit='verified_archives')
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for _ in range(workers):
            if job:=next(iterator,None):waiting.append((job,pool.submit(fetch_one,job)))
        while waiting:
            (side,entry),future=waiting.popleft();value,rows,error=future.result()
            for row in rows:prepared[side]['client'].record(row)
            if error is not None:
                # Drain already-started requests in canonical order, even on failure.
                # Queued work is cancelled; no further job is submitted.
                for (other_side,_),pending in waiting:
                    if pending.cancel():continue
                    _,other_rows,_=pending.result()
                    for row in other_rows:prepared[other_side]['client'].record(row)
                raise error
            path,action=value
            if path.stat().st_size!=entry['bytes'] or hash_file(path)!=entry['sha256']:
                raise InputError('REPOSITORY_CACHE_CHANGED')
            results[(side,entry['sha256'])]=value
            if progress:progress.advance('REPOSITORY_DOWNLOADS')
            if job:=next(iterator,None):waiting.append((job,pool.submit(fetch_one,job)))
    # Only a fully successful acquisition may publish a COMPLETE source receipt.
    output={}
    for side,value in prepared.items():
        work,entries,prefix=(value[k] for k in ('work','entries','prefix'))
        target=work/'rpms'
        if target.is_symlink():raise InputError('REPOSITORY_CACHE_UNSAFE')
        target.mkdir(exist_ok=True);records=[];seen=set()
        if progress:progress.stage(prefix+'_PACKAGES',len(entries),unit='verified_archives')
        for entry in entries:
            key=(side,entry['sha256']);path,action=results[key]
            if key in seen:action='REUSED'
            seen.add(key)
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
        provenance=dict(value['provenance'],status='COMPLETE')
        write_json(work/'repository-source.json',dict(provenance,artifacts=records))
        output[side]=(target,provenance)
    return output


def fetch(prepared,config,*,progress=None):
    return fetch_many({'single':prepared},config,progress=progress)['single']


@repository_operation
def acquire(url,work,config,*,progress=None,label=None):
    prepared=preflight(admit(url,work,config,label=label),config,progress=progress)
    return fetch(prepared,config,progress=progress)


@repository_operation
def acquire_many(inputs,work,config,*,progress=None):
    """Both URL admissions, then both metadata checks, then one shared pool."""
    admitted={side:admit(url,Path(work)/side,config,label=side) for side,url in inputs.items()}
    prepared={side:preflight(value,config,progress=progress) for side,value in admitted.items()}
    return fetch_many(prepared,config,progress=progress)
