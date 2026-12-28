"""Opt-in snapshot metadata, verified downloads and existing release-batch handoff."""
from contextlib import contextmanager
import fcntl
import hashlib
from http.client import HTTPException
import traceback
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import ssl
import time
import threading
from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.parse import unquote, urljoin, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, ProxyHandler, Request, build_opener, getproxies

from .core import InputError, hash_file, load_config
from .release_plan import SIDES, save

NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,239}')
SHA = re.compile(r'[a-fA-F0-9]{64}')
CHUNK = 1024**2


class SnapshotError(InputError):
    def __init__(self, code, reason):
        super().__init__(reason)
        self.code = code


def filename(name):
    if not NAME.fullmatch(name) or '..' in name:
        raise SnapshotError('NAME_REJECTED', 'Server name is not a plain safe filename')
    return name


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Listing(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.links.extend(value for key,value in attrs if key == 'href' and value)


class DownloadBudget:
    """Reserve a read before issuing it; retries share cumulative byte accounting."""
    def __init__(self,maximum):
        self.maximum=maximum;self.consumed=0;self.reserved=0;self.condition=threading.Condition()
    @contextmanager
    def reserve(self,wanted):
        with self.condition:
            while self.maximum-self.consumed-self.reserved<=0:
                if not self.reserved:raise SnapshotError('DOWNLOAD_BUDGET','Download byte limit exceeded')
                self.condition.wait()
            size=min(wanted,self.maximum-self.consumed-self.reserved);self.reserved+=size
        result=[0]
        try:yield size,result
        finally:
            with self.condition:
                self.reserved-=size;self.consumed+=result[0];self.condition.notify_all()


class Client:
    def __init__(self, config, journal, *, repository_paths=False):
        self.repository_paths=repository_paths
        self.config = config['snapshot']
        self.journal = journal
        if journal.is_symlink():
            raise InputError('Invalid snapshot request journal')
        self.requests = []
        self.downloaded = 0
        self.budget = None
        self.shared_budget = None
        proxies = getproxies()
        if any(urlsplit(value if '://' in value else 'http://'+value).username
               or urlsplit(value if '://' in value else 'http://'+value).password
               for key,value in proxies.items() if key in ('http','https')):
            raise InputError('Credential-bearing proxies are not supported')
        self.opener = build_opener(ProxyHandler(proxies), HTTPSHandler(context=ssl.create_default_context()), NoRedirect())

    def component(self,value):
        if not self.repository_paths:return filename(value)
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.+~:-]{0,239}',value) or '..' in value:
            raise SnapshotError('REPOSITORY_URL_COMPONENT_REJECTED','Repository URL has a noncanonical path component')
        return value

    def url(self, url):
        rejected='REPOSITORY_URL_COMPONENT_REJECTED' if self.repository_paths else 'NAME_REJECTED'
        if (not isinstance(url,str) or any(ord(c)<32 or ord(c)==127 for c in url)
                or self.repository_paths and any(c in url for c in ('?', '#', '\\'))):
            raise SnapshotError(rejected,'URL is outside the configured snapshot boundary')
        p = urlsplit(url)
        if (p.username is not None or p.password is not None or p.query or p.fragment or p.hostname not in set(self.config['allowed_hosts'])|set(self.config.get('http_allowed_hosts',[]))
                or any(self.component(unquote(part)) != part for part in p.path.split('/') if part)):
            raise SnapshotError(rejected, 'URL is outside the configured snapshot boundary')
        loopback = p.hostname in ('127.0.0.1','localhost') and self.config['allow_http_loopback']
        admitted_http = p.scheme=='http' and p.hostname in self.config.get('http_allowed_hosts',[])
        if p.scheme == 'http' and not (loopback or admitted_http):
            p = p._replace(scheme='https',netloc=p.hostname if p.port in (None,80) else p.netloc)
        if p.port not in (None,443) and not (loopback or admitted_http):
            raise SnapshotError('HTTP_ERROR','Nonstandard snapshot port refused')
        if p.scheme != 'https' and not ((loopback or admitted_http) and p.scheme == 'http'):
            raise SnapshotError('HTTP_ERROR','Snapshot requests require verified HTTPS')
        return urlunsplit(p)

    def record(self, row):
        self.requests.append(row)
        self.journal.parent.mkdir(parents=True,exist_ok=True)
        with self.journal.open('a',encoding='utf8') as stream:
            stream.write(json.dumps(row)+'\n')

    @contextmanager
    def request(self, url, method='GET', headers=None, *, allow_redirects=True, deadline=None):
        url = self.url(url)
        deadline=time.monotonic()+self.config['timeout_seconds'] if deadline is None else deadline
        for hop in range(6):
            row = dict(url=url, transport='HTTP_UNVERIFIED' if urlsplit(url).scheme=='http' else 'HTTPS_VERIFIED', method=method, status=None, bytes=0, seconds=0,
                       started_at=datetime.now(timezone.utc).isoformat(),
                       range=(headers or {}).get('Range'),if_range=(headers or {}).get('If-Range'))
            started = time.monotonic()
            reply = None
            try:
                try:
                    left=deadline-time.monotonic()
                    if left<=0:raise SnapshotError('DOWNLOAD_TIMEOUT','Request absolute deadline exceeded')
                    reply = self.opener.open(Request(url,method=method,headers=headers or {}),timeout=min(self.config['timeout_seconds'],left))
                except HTTPError as exc:
                    reply = exc
                if time.monotonic()>=deadline:raise SnapshotError('DOWNLOAD_TIMEOUT','Request absolute deadline exceeded')
                row['status'] = reply.code
                if reply.code in (301,302,303,307,308):
                    if not allow_redirects:
                        raise SnapshotError('HTTP_ERROR','Repository discovery redirects are not followed')
                    location = reply.headers.get('Location')
                    if not location or hop == 5:
                        raise SnapshotError('HTTP_ERROR','Invalid or excessive redirect')
                    redirect=urljoin(url,location)
                    if urlsplit(url).scheme=='https' and urlsplit(redirect).scheme=='http':
                        raise SnapshotError('HTTP_DOWNGRADE','HTTPS cannot redirect to HTTP')
                    url = self.url(redirect)
                    continue
                if reply.code not in (200,206):
                    raise SnapshotError('HTTP_ERROR',f'HTTP {reply.code}')
                yield reply,row
                return
            except BaseException as exc:
                row['error'] = type(exc).__name__
                raise
            finally:
                if reply is not None:
                    reply.close()
                row['seconds'] = round(time.monotonic()-started,6)
                self.record(row)

    def metadata(self, url, *, allow_redirects=True):
        deadline=time.monotonic()+self.config['timeout_seconds']
        with self.request(url,allow_redirects=allow_redirects,deadline=deadline) as (reply,row):
            chunks = []
            remaining = self.config['max_metadata_bytes']
            while block := self.read_body(reply,min(CHUNK,remaining+1),deadline):
                row['bytes'] += len(block)
                remaining -= len(block)
                if remaining < 0:
                    raise SnapshotError('HTTP_ERROR','Snapshot metadata exceeds limit')
                chunks.append(block)
            length = reply.headers.get('Content-Length')
            if length and (not length.isdecimal() or int(length)!=row['bytes']):
                raise SnapshotError('HTTP_ERROR','Metadata Content-Length mismatch')
            return b''.join(chunks)

    def read_body(self,reply,size,deadline):
        """A single socket read, bounded by the absolute response deadline.

        HTTPResponse.read(n) may consume an unbounded sequence of short reads.
        read1 returns available bytes so a trickle cannot reset the total clock.
        """
        left=deadline-time.monotonic()
        if left<=0:raise SnapshotError('DOWNLOAD_TIMEOUT','Request absolute deadline exceeded')
        sock=getattr(getattr(getattr(reply,'fp',None),'raw',None),'_sock',None)
        if sock is not None:sock.settimeout(min(self.config['timeout_seconds'],left))
        try:block=getattr(reply,'read1',reply.read)(size)
        except TimeoutError as exc:
            raise SnapshotError('DOWNLOAD_TIMEOUT','Request body read timed out') from exc
        if time.monotonic()>=deadline:raise SnapshotError('DOWNLOAD_TIMEOUT','Request absolute deadline exceeded')
        return block

    def head(self, url):
        with self.request(url,'HEAD') as (reply,row):
            size = reply.headers.get('Content-Length','')
            if not size.isdecimal():
                raise SnapshotError('HTTP_ERROR','Archive HEAD lacks an exact Content-Length')
            return dict(bytes=int(size), etag=reply.headers.get('ETag'), last_modified=reply.headers.get('Last-Modified'))


def optional(client,url):
    try:
        return client.metadata(url)
    except SnapshotError as exc:
        if str(exc) == 'HTTP 404':
            return None
        raise


def inspect_profile(client, base, snapshot_id, profile):
    entry = dict(profile=profile,status='HTTP_ERROR')
    try:
        expected = filename(snapshot_id+'_'+profile+'.tar.gz')
        directory = base+'images/standard/'+profile+'/'
        sums_url = directory+'SHA256SUMS'
        sums = optional(client,sums_url)
        entry['checksum_url'] = sums_url
        archive_url = directory+expected
        if sums is None:
            try:
                client.head(archive_url)
            except SnapshotError as exc:
                if str(exc) == 'HTTP 404':
                    raise SnapshotError('NO_ARCHIVE','Profile has no archive')
                raise
            raise SnapshotError('CHECKSUM_MISSING','Required SHA256SUMS is absent')
        archives = []
        for line in sums.decode('utf-8').splitlines():
            if not line.strip():
                continue
            fields = line.split(maxsplit=1)
            if len(fields)!=2 or not SHA.fullmatch(fields[0]):
                raise SnapshotError('CHECKSUM_ENTRY_MISSING','Malformed SHA256SUMS entry')
            name = filename(fields[1].removeprefix('*'))
            if name.endswith('.tar.gz'):
                archives.append((name,fields[0].lower()))
        if len(archives)>1:
            raise SnapshotError('MULTIPLE_ARCHIVES','More than one archive in SHA256SUMS')
        if not archives or archives[0][0]!=expected:
            raise SnapshotError('CHECKSUM_ENTRY_MISSING','Expected archive checksum entry is absent')
        try:
            header = client.head(archive_url)
        except SnapshotError as exc:
            if str(exc) == 'HTTP 404':
                raise SnapshotError('NO_ARCHIVE','Published archive is absent')
            raise
        manifest = optional(client,directory+'manifest.json')
        if manifest is not None:
            json.loads(manifest)
        entry.update(header,status='AVAILABLE',name=expected,sha256=archives[0][1],archive_url=archive_url,
                     snapshot_url=base,snapshot_id=snapshot_id,transport='HTTP_UNVERIFIED' if urlsplit(base).scheme=='http' else 'HTTPS_VERIFIED',
                     manifest_sha256=hashlib.sha256(manifest).hexdigest() if manifest is not None else None)
    except (SnapshotError,UnicodeError,ValueError,OSError) as exc:
        entry.update(status=getattr(exc,'code','HTTP_ERROR'),reason=str(exc))
    return entry


def discover(client,url,profiles=None):
    base = client.url(url).rstrip('/')+'/'
    snapshot_id = filename(urlsplit(base).path.rstrip('/').rsplit('/',1)[-1])
    listing = Listing()
    listing.feed(client.metadata(base+'images/standard/').decode('utf-8'))
    entries = {}
    for link in listing.links:
        if link in ('../','./','/') or link.startswith('?') or urlsplit(link).scheme or urlsplit(link).netloc:
            continue
        if not link.endswith('/'):
            continue
        if len(entries)>=client.config['max_profiles']:
            raise InputError('Snapshot profile inventory exceeds configured limit')
        raw = unquote(link[:-1])
        try:
            profile = filename(raw)
        except SnapshotError:
            key = 'rejected-'+hashlib.sha256(link.encode()).hexdigest()[:12]
            entries[key] = dict(profile=key,status='NAME_REJECTED',reason='Unsafe profile directory link')
            continue
        if profiles is None or profile in profiles:
            try:
                entries[profile] = inspect_profile(client,base,snapshot_id,profile)
            except Exception as exc:
                entries[profile] = dict(profile=profile,status='HTTP_ERROR',reason=type(exc).__name__)

    if profiles:
        for profile in profiles:
            if profile not in entries:
                entries[profile] = dict(profile=profile,status='ABSENT')
    return entries


def cached(cache, entry):
    if entry.get('status')!='AVAILABLE':
        return None
    if not SHA.fullmatch(entry['sha256']):
        raise InputError('Invalid content-addressed cache key')
    directory = cache/entry['sha256']
    path = directory/'archive.tar.gz'
    if directory.is_symlink() or path.is_symlink():
        raise InputError('Snapshot cache must not contain symbolic links')
    if path.is_file():
        if path.stat().st_size!=entry['bytes'] or hash_file(path)!=entry['sha256']:
            raise SnapshotError('CACHE_INVALID','Cached archive failed identity verification')
        return path
    return None


def source(entry, cache):
    path = cached(cache,entry)
    provenance = {key:entry[key] for key in ('snapshot_url','snapshot_id','archive_url','sha256','profile','manifest_sha256')}
    provenance['transport']=entry.get('transport','HTTPS_VERIFIED')
    return dict(source=str(path) if path else entry['archive_url'], profile=entry['profile'],
                sha256=entry['sha256'], snapshot=provenance)


def sources_for(rows,cache,paired_only=False):
    result = {side:[] for side in SIDES}
    result['snapshot_metadata'] = {side:{} for side in SIDES}
    for row in rows:
        if paired_only and row['status']!='PAIRED':
            continue
        for side,entry in row['inputs'].items():
            if entry.get('status')=='AVAILABLE':
                spec = source(entry,cache)
                result[side].append(spec['source'])
                result['snapshot_metadata'][side][spec['source']] = spec
    return result


def plan(baseline,candidate,output,work,config,profiles=None,export_sources=None):
    output,work = Path(output).resolve(),Path(work).resolve()
    output.mkdir(parents=True,exist_ok=True)
    if any(output.iterdir()):
        raise InputError('Snapshot plan output must be empty')
    work.mkdir(parents=True,exist_ok=True)
    cache = work/'downloads'
    cache.mkdir(exist_ok=True)
    client = Client(config,output/'requests.jsonl')
    selected = {filename(p) for p in profiles.split(',')} if profiles else None
    sides = {}
    for side,url in (('baseline',baseline),('candidate',candidate)):
        if not url:continue
        try:
            sides[side]=discover(client,url,selected)
        except (OSError,HTTPException) as exc:
            sides[side]={'snapshot-input':dict(profile='snapshot-input',status='HTTP_ERROR',reason=type(exc).__name__)}
    rows = []
    unique = {}
    for profile in sorted(set().union(*(set(v) for v in sides.values()))):
        inputs = {s:entries[profile] for s,entries in sides.items() if profile in entries and entries[profile]['status']!='ABSENT'}
        bad = next((e for e in inputs.values() if e['status']!='AVAILABLE'),None)
        status = 'NO_ARCHIVE' if not inputs else bad['status'] if bad else ('PAIRED' if len(inputs)==2 else 'ONLY_IN_BASELINE' if 'baseline' in inputs else 'ONLY_IN_CANDIDATE')
        arch = re.search(r'(?:^|-)(armv7l|armv7hl|aarch64|x86_64|i586)(?:-|$)',profile)
        reasons = [side+': '+e.get('reason',e['status']) for side,e in inputs.items() if e['status']!='AVAILABLE']
        if not reasons and status!='PAIRED':
            reasons = ['One-side inventory'] if not candidate else [side+' profile absent' for side in SIDES if side not in inputs]
        row = dict(profile=profile,architecture=arch[1] if arch else None,status=status,inputs=inputs,reasons=reasons)
        for entry in inputs.values():
            if entry['status']=='AVAILABLE':
                path = cached(cache,entry)
                entry['cached'] = bool(path)
                unique[entry['sha256']] = entry
        rows.append(row)
    if not rows:
        raise InputError('Snapshot directory inventory contains no profiles')
    inventory_bytes = sum(e['bytes'] for e in unique.values())
    selected_entries = {e['sha256']:e for r in rows if not candidate or r['status']=='PAIRED'
                        for e in r['inputs'].values() if e['status']=='AVAILABLE'}
    total = sum(e['bytes'] for e in selected_entries.values())
    available = sum(e['bytes'] for e in selected_entries.values() if e['cached'])
    value = dict(schema='tizen-snapshot-plan/1',pairs=rows,cache=str(cache),work=str(work),
                 download_bytes=total-available,archive_bytes=total,inventory_archive_bytes=inventory_bytes,cached_bytes=available,
                 free_bytes=shutil.disk_usage(cache).free,requests=client.requests)
    value['space_sufficient'] = value['download_bytes']<=value['free_bytes']
    save(output/'plan.json',value)
    lines = ['# Snapshot plan','','| Profile | Architecture | Status | Baseline bytes | Candidate bytes | Reasons |','|---|---|---|---:|---:|---|']
    lines += [f"| {r['profile']} | {r['architecture'] or 'UNKNOWN'} | {r['status']} | "
              f"{r['inputs'].get('baseline',{}).get('bytes','—')} | {r['inputs'].get('candidate',{}).get('bytes','—')} | {'; '.join(r['reasons'])} |" for r in rows]
    lines += ['',f"Archive bytes: {total}. Verified cached bytes: {available}. To download: {total-available}. Free bytes: {value['free_bytes']}."]
    (output/'plan.md').write_text('\n'.join(lines)+'\n')
    if export_sources:
        save(Path(export_sources),sources_for(rows,cache))
    return value


def download(client,entry,cache):
    if not SHA.fullmatch(entry['sha256']):
        raise InputError('Invalid content-addressed cache key')
    directory = cache/entry['sha256']
    directory.mkdir(parents=True,exist_ok=True)
    if directory.is_symlink():
        raise InputError('Invalid snapshot cache directory')
    if (directory/'download.lock').is_symlink():
        raise InputError('Invalid snapshot download lock')
    with (directory/'download.lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if ready := cached(cache,entry):
            return ready,'REUSED'
        target = directory/'archive.tar.gz'
        partial = directory/'archive.tar.gz.part'
        receipt = directory/'partial.json'
        if partial.is_symlink() or receipt.is_symlink():
            raise InputError('Invalid snapshot partial path')
        mismatches = 0
        started = time.monotonic();deadline=started+client.config['download_timeout_seconds']
        for attempt in range(client.config['retries']+2):
            try:
                offset,validator = 0,None
                if partial.exists() and receipt.exists():
                    old = json.loads(receipt.read_text())
                    if old.get('sha256')==entry['sha256'] and old.get('url')==entry['archive_url']:
                        validator = old.get('etag') or old.get('last_modified')
                        offset = partial.stat().st_size if validator else 0
                if offset>=entry['bytes']:
                    offset=0
                headers = {'Range':f'bytes={offset}-','If-Range':validator} if offset else {}
                with client.request(entry['archive_url'],headers=headers,deadline=deadline) as (reply,row):
                    current = reply.headers.get('ETag') or reply.headers.get('Last-Modified')
                    if reply.code==206:
                        match = re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)',reply.headers.get('Content-Range',''))
                        if not (offset and match and int(match[1])==offset and int(match[3])==entry['bytes']
                                and int(match[2])==entry['bytes']-1 and current==validator):
                            partial.unlink(missing_ok=True)
                            receipt.unlink(missing_ok=True)
                            raise SnapshotError('RANGE_RESTART','Range or validator changed')
                    else:
                        offset=0
                    length = reply.headers.get('Content-Length','')
                    if not length.isdecimal() or int(length)!=entry['bytes']-offset:
                        raise SnapshotError('DOWNLOAD_SIZE_MISMATCH','Archive response length changed after planning')
                    save(receipt,dict(sha256=entry['sha256'],url=entry['archive_url'],
                                     etag=reply.headers.get('ETag'),last_modified=reply.headers.get('Last-Modified')))
                    total=offset
                    with partial.open('ab' if offset else 'wb') as dest:
                        while total<entry['bytes']:
                            if time.monotonic()>=deadline:
                                raise SnapshotError('DOWNLOAD_TIMEOUT','Download wall-clock limit exceeded')
                            allowance = CHUNK if client.budget is None else min(CHUNK,client.budget-client.downloaded)
                            if allowance<=0:
                                raise SnapshotError('DOWNLOAD_BUDGET','Download byte limit exceeded')
                            wanted=min(allowance,entry['bytes']-total)
                            if client.shared_budget is not None:
                                with client.shared_budget.reserve(wanted) as (size,used):
                                    block=client.read_body(reply,size,deadline);used[0]=len(block)
                            else:block=client.read_body(reply,wanted,deadline)
                            if not block:
                                break
                            row['bytes'] += len(block)
                            client.downloaded += len(block)
                            if client.budget is not None and client.downloaded>client.budget:
                                raise SnapshotError('DOWNLOAD_BUDGET','Download byte limit exceeded')
                            total += len(block)
                            if total>entry['bytes']:
                                raise SnapshotError('DOWNLOAD_SIZE_MISMATCH','Archive body exceeds advertised size')
                            dest.write(block)
                    if total!=entry['bytes']:
                        raise SnapshotError('INTERRUPTED_TRANSFER','Archive transfer ended early')
                    if client.read_body(reply,1,deadline):
                        row['bytes']+=1;client.downloaded+=1
                        raise SnapshotError('DOWNLOAD_SIZE_MISMATCH','Archive body exceeds planned size')
                if hash_file(partial)!=entry['sha256']:
                    partial.unlink()
                    receipt.unlink(missing_ok=True)
                    mismatches += 1
                    if mismatches>=2:
                        raise SnapshotError('CHECKSUM_MISMATCH','Archive SHA-256 mismatch after one retry')
                    continue
                partial.replace(target)
                receipt.unlink(missing_ok=True)
                return target,'DOWNLOADED'
            except (OSError,ValueError,RuntimeError,HTTPException) as exc:
                if getattr(exc,'code',None) in ('CHECKSUM_MISMATCH','DOWNLOAD_BUDGET','DOWNLOAD_TIMEOUT'):
                    raise
                if attempt>=client.config['retries']+1:
                    raise SnapshotError(getattr(exc,'code','HTTP_ERROR'),str(exc)) from exc
                time.sleep(client.config['backoff_seconds']*(attempt+1))
        raise SnapshotError('CHECKSUM_MISMATCH','Archive SHA-256 mismatch')


def batch(snapshot_plan, output, config, engine_config=None, max_download_bytes=None):
    from .release_plan import create
    from .release_batch import batch as release_batch
    output = Path(output).resolve()
    output.mkdir(parents=True,exist_ok=True)
    marker = output/'.snapshot-batch'
    from .workflow_receipts import active_metadata
    reserved=active_metadata(output)
    if marker.is_symlink() or (not marker.exists() and any(p.name not in reserved for p in output.iterdir())):
        raise InputError('Use a dedicated snapshot batch directory')
    cache = Path(snapshot_plan['cache'])
    with marker.open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        client = Client(config,output/'requests.jsonl')
        client.budget = max_download_bytes
        selected,failures,events,need,seen = [],[],[],0,set()
        def failed(row,exc,stage):
            log=stage+'-failure-'+hashlib.sha256(row['profile'].encode()).hexdigest()[:24]+'.log'
            with (output/log).open('a') as stream:
                traceback.print_exception(type(exc),exc,exc.__traceback__,file=stream)
            failures.append(dict(profile=row['profile'],status='FAILED',failure_stage=stage,
                exception_type=type(exc).__name__,failure_log=log,reason=getattr(exc,'code','HTTP_ERROR')))
        for row in snapshot_plan['pairs']:
            if row['status']!='PAIRED':
                failures.append(dict(profile=row['profile'],reason=row['status']))
                continue
            try:
                pending = {e['sha256']:e['bytes'] for e in row['inputs'].values()
                           if e['sha256'] not in seen and not cached(cache,e)}
                cost = sum(pending.values())
                if max_download_bytes is not None and need+cost>max_download_bytes:
                    failures.append(dict(profile=row['profile'],reason='DOWNLOAD_BUDGET'))
                    continue
                need += cost
                seen.update(e['sha256'] for e in row['inputs'].values())
                selected.append(row)
            except Exception as exc:failed(row,exc,'cache')
        # Initialize failure-safe indexes before transfer or preparation can fail.
        empty_report = release_batch({'schema':'tizen-release-plan/1','pairs':[]},output/'reports',engine_config)
        if need>shutil.disk_usage(cache).free:
            save(output/'snapshot-batch.json',dict(state='FAILED',reason='INSUFFICIENT_DOWNLOAD_SPACE',download_bytes=need,snapshot_plan=snapshot_plan))
            raise InputError('Insufficient download space for selected snapshot pairs')
        from .progress import Progress
        observer=Progress(output,(output/'.workflow-lock').read_text() if (output/'.workflow-lock').is_file() else None)
        observer.stage('SNAPSHOT_DOWNLOADS',sum(len(r['inputs']) for r in selected),unit='verified_archives')
        ready = []
        try:
            for row in selected:
                try:
                    for side,entry in row['inputs'].items():
                        path,action = download(client,entry,cache)
                        observer.advance('SNAPSHOT_DOWNLOADS')
                        events.append(dict(profile=row['profile'],side=side,action=action,sha256=entry['sha256'],bytes=entry['bytes']))
                    ready.append(row)
                except Exception as exc:failed(row,exc,'download')
                save(output/'snapshot-batch.json',dict(state='DOWNLOADING',snapshot_plan=snapshot_plan,downloads=events,failed=failures,requests=client.requests))
            sources = sources_for(ready,cache,paired_only=True)
            save(output/'sources.json',sources)
            local = output/'local-plan'
            if local.exists():
                # Re-inspection is cheap relative to collection and verifies the current sources.
                local = output/('local-plan-'+str(time.time_ns()))
            plan_value = create(sources,local,output,Path(snapshot_plan['work']),engine_config) if ready else None
            result = release_batch(plan_value or {'schema':'tizen-release-plan/1','pairs':[]},output/'reports',engine_config)
            state = dict(state='COMPLETE',snapshot_plan=snapshot_plan,downloads=events,failed=failures,requests=client.requests,
                         download_bytes=client.downloaded,release_batch=result)
            save(output/'snapshot-batch.json',state)
            return state
        except (KeyboardInterrupt,SystemExit):
            save(output/'snapshot-batch.json',dict(state='INTERRUPTED',snapshot_plan=snapshot_plan,downloads=events,failed=failures,
                                                  requests=client.requests,download_bytes=client.downloaded))
            raise
        except Exception as exc:
            failed({'profile':'batch'},exc,'handoff')
            state=dict(state='FAILED',snapshot_plan=snapshot_plan,downloads=events,failed=failures,
                       requests=client.requests,download_bytes=client.downloaded,release_batch=empty_report)
            save(output/'snapshot-batch.json',state)
            return state
