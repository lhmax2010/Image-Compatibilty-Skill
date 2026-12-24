"""Exact-scope, expiring owner annotations; never suppress or mutate Findings."""
from collections import Counter,defaultdict
import datetime as dt
import hashlib,json,os,re,stat
from .core import canonical,digest
from .waivers import KINDS

MAX_BYTES=1024*1024


def load(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size>MAX_BYTES:raise ValueError('WAIVER_FILE_UNSAFE_OR_TOO_LARGE')
        raw=stream.read(MAX_BYTES+1);after=os.fstat(stream.fileno())
        if len(raw)>MAX_BYTES:raise ValueError('WAIVER_FILE_TOO_LARGE')
        if (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns):
            raise ValueError('WAIVER_FILE_CHANGED')
    value=json.loads(raw)
    if not isinstance(value,dict) or set(value)!={'schema','entries'} or value['schema']!='tizen-compat-exceptions/1':raise ValueError('WAIVER_SCHEMA_INVALID')
    if not isinstance(value['entries'],list) or len(value['entries'])>1000:raise ValueError('WAIVER_ENTRY_LIMIT')
    return value['entries'],hashlib.sha256(raw).hexdigest()


def validate(entry):
    keys={'id','scope','reason','approver','approval_record','image_scope','expires_utc','invalidation'}
    if not isinstance(entry,dict) or set(entry)!=keys:raise ValueError('WAIVER_FIELDS_REQUIRED')
    for name,limit in (('id',128),('reason',2000),('approver',256),('approval_record',1000)):
        if not isinstance(entry[name],str) or not entry[name].strip() or len(entry[name])>limit:raise ValueError('WAIVER_APPROVAL_REQUIRED')
    scope=entry['scope']
    if not isinstance(scope,dict) or not scope or set(scope)-{'rules','objects'}:raise ValueError('WAIVER_SCOPE_REQUIRED')
    if not any(scope.values()):raise ValueError('WAIVER_SCOPE_REQUIRED')
    for key,values in scope.items():
        if not isinstance(values,list) or not values or len(values)>1000:raise ValueError('WAIVER_SCOPE_REQUIRED')
        for value in values:
            if not isinstance(value,str) or not value.strip() or len(value)>4096 or any(c in value for c in '*?[]') or value in ('ALL','ANY'):
                raise ValueError('WAIVER_SCOPE_TOO_BROAD')
            if key=='rules' and not re.fullmatch(r'[A-Z][A-Z0-9_]{1,100}',value):raise ValueError('WAIVER_RULE_INVALID')
        if len(set(values))!=len(values):raise ValueError('WAIVER_DUPLICATE_SELECTOR')
    images=entry['image_scope']
    if not isinstance(images,dict) or set(images)!={'baseline','candidate'}:raise ValueError('WAIVER_IMAGE_SCOPE_REQUIRED')
    for identity in images.values():
        if (not isinstance(identity,dict) or set(identity)!={'kind','sha256'} or not isinstance(identity['kind'],str)
                or identity['kind'] not in KINDS or not isinstance(identity['sha256'],str) or not re.fullmatch(r'[a-f0-9]{64}',identity['sha256'])):
            raise ValueError('WAIVER_IMAGE_SCOPE_REQUIRED')
    if entry['invalidation']!='INPUT_IDENTITY_OR_EXPIRY':raise ValueError('WAIVER_INVALIDATION_UNSUPPORTED')
    try:expiry=dt.datetime.fromisoformat(entry['expires_utc'].replace('Z','+00:00'))
    except (ValueError,AttributeError,TypeError):raise ValueError('WAIVER_EXPIRY_INVALID') from None
    if expiry.tzinfo is None or expiry.utcoffset()!=dt.timedelta(0):raise ValueError('WAIVER_EXPIRY_INVALID')
    return expiry


def observations(entries,file_sha,result,now=None):
    now=now or dt.datetime.now(dt.timezone.utc);inputs=result.get('provenance',{}).get('inputs',{})
    ids=Counter(e.get('id') for e in entries if isinstance(e,dict) and isinstance(e.get('id'),str))
    by_rule=defaultdict(list);by_object=defaultdict(list)
    for f in result.get('findings',()):by_rule[f.get('reason_code')].append(f);by_object[f.get('component')].append(f)
    for entry in entries:
        row={'status':'REJECTED','reason_code':'WAIVER_INVALID','waiver_id':entry.get('id') if isinstance(entry,dict) else None,
             'file_sha256':file_sha,'entry_sha256':digest(canonical(entry).encode()),'trust':'UNSIGNED_OWNER_LEDGER_NOT_EXECUTION_AUTHORITY'}
        try:expiry=validate(entry)
        except ValueError as exc:yield row|{'reason_code':str(exc)};continue
        row.update(approver=entry['approver'],approval_record=entry['approval_record'],reason=entry['reason'],
                   expires_utc=entry['expires_utc'],scope=entry['scope'],image_scope=entry['image_scope'],invalidation=entry['invalidation'])
        if ids[entry['id']]!=1:yield row|{'reason_code':'WAIVER_DUPLICATE_ID'};continue
        if expiry<=now:yield row|{'status':'EXPIRED','reason_code':'WAIVER_EXPIRED'};continue
        if not all(inputs.get(side,{}).get('kind') and inputs.get(side,{}).get('sha256') for side in ('baseline','candidate')):
            yield row|{'status':'UNMATCHED','reason_code':'WAIVER_INPUT_IDENTITY_UNAVAILABLE'};continue
        if not all(all(inputs[side].get(k)==v for k,v in ident.items()) for side,ident in entry['image_scope'].items()):
            yield row|{'status':'UNMATCHED','reason_code':'WAIVER_INPUT_IDENTITY_MISMATCH'};continue
        scope=entry['scope'];index=by_rule if scope.get('rules') else by_object;selectors=scope.get('rules') or scope['objects'];seen=set();matched=False
        for selector in selectors:
            for f in index.get(selector,()):
                if f['id'] in seen or (scope.get('rules') and f.get('reason_code') not in scope['rules']) or (scope.get('objects') and f.get('component') not in scope['objects']):continue
                seen.add(f['id']);matched=True
                yield row|{'status':'APPROVED_EXCEPTION','reason_code':'OWNER_EXCEPTION_RECORDED','finding_id':f['id'],
                    'component':f.get('component'),'original_status':f['status'],'original_reason_code':f.get('reason_code'),
                    'policy':'Annotation only; original Finding and CI gates are unchanged.'}
        if not matched:yield row|{'status':'UNMATCHED','reason_code':'WAIVER_NO_FINDING_MATCH'}


def write(output,a,b,result,config,artifacts):
    from .observation_reports import emit
    path=config.get('observation_review',{}).get('waiver_file','')
    def records():
        if not path:return
        try:entries,sha=load(path)
        except (OSError,ValueError) as exc:
            code=str(exc) if type(exc) is ValueError and str(exc).startswith('WAIVER_') else 'WAIVER_FILE_UNAVAILABLE'
            yield {'status':'REJECTED','reason_code':code,'exception_class':type(exc).__name__};return
        yield from observations(entries,sha,result)
    summary=emit(output,'waiver-observations.csv',records(),config,artifacts)
    summary['request_status']='REQUESTED' if path else 'NOT_REQUESTED'
    summary['trust']='UNSIGNED_OWNER_LEDGER_NOT_EXECUTION_AUTHORITY'
    return summary
