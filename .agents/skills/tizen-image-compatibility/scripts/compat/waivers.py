"""Owner ledger annotations, scoped to exact input bytes. Never change grading."""
from collections import Counter,defaultdict
import datetime as dt
import re
from .core import InputError,canonical,digest
from .report_io import csv_rows

KINDS={'archive_or_image','manifest','collection_manifest'}


def validate(entries,now=None):
    now=now or dt.datetime.now(dt.timezone.utc)
    if not isinstance(entries,list) or len(entries)>1000:raise InputError('WAIVER_INVALID')
    for entry in entries:
        required={'finding_id_pattern','reason','approver','image_scope','expires_utc'}
        if not isinstance(entry,dict) or not required<=entry.keys() or entry.keys()-required-{'reason_code'}:raise InputError('WAIVER_INVALID')
        pattern=entry['finding_id_pattern']
        if not isinstance(pattern,str) or not re.fullmatch(r'TC-(?:[a-f0-9]{16}|[a-f0-9]{8,16}\*)',pattern):raise InputError('WAIVER_PATTERN_TOO_BROAD_OR_INVALID')
        for key,bound in (('reason',2000),('approver',256)):
            if not isinstance(entry[key],str) or not entry[key].strip() or len(entry[key])>bound:raise InputError('WAIVER_REVIEW_REQUIRED')
        if 'reason_code' in entry and (not isinstance(entry['reason_code'],str) or not re.fullmatch(r'[A-Z][A-Z0-9_]{1,100}',entry['reason_code'])):raise InputError('WAIVER_INVALID')
        scope=entry['image_scope']
        if not isinstance(scope,dict) or set(scope)!={'baseline','candidate'}:raise InputError('WAIVER_IMAGE_SCOPE_REQUIRED')
        for side,identity in scope.items():
            if (not isinstance(identity,dict) or set(identity)!={'kind','sha256'} or not isinstance(identity['kind'],str) or identity['kind'] not in KINDS
                    or not isinstance(identity['sha256'],str) or not re.fullmatch('[a-f0-9]{64}',identity['sha256'])):raise InputError('WAIVER_IMAGE_SCOPE_REQUIRED')
        try:expiry=dt.datetime.fromisoformat(entry['expires_utc'].replace('Z','+00:00'))
        except (ValueError,TypeError,AttributeError):raise InputError('WAIVER_EXPIRY_INVALID')
        if expiry.tzinfo is None or expiry.utcoffset()!=dt.timedelta(0):raise InputError('WAIVER_EXPIRY_INVALID')
        if expiry<=now:raise InputError('WAIVER_EXPIRED')
    return entries


def apply(result,entries,now=None):
    validate(entries,now);source=result.get('provenance',{}).get('inputs',{})
    eligible=[];mismatches=0
    for entry in entries:
        if all(all(source.get(side,{}).get(k)==value for k,value in ident.items()) for side,ident in entry['image_scope'].items()):eligible.append(entry)
        else:mismatches+=1
    exact=defaultdict(list);prefixes=defaultdict(lambda:defaultdict(list))
    for entry in eligible:
        pattern=entry['finding_id_pattern'];key=digest(canonical(entry).encode())
        if pattern.endswith('*'):prefixes[len(pattern)-1][pattern[:-1]].append((entry,key))
        else:exact[pattern].append((entry,key))
    counts=Counter();used=set()
    for row in result['findings']:
        matches=[]
        candidates=list(exact.get(row['id'],()))
        for width,table in prefixes.items():candidates.extend(table.get(row['id'][:width],()))
        for entry,key in candidates:
            if 'reason_code' not in entry or entry['reason_code']==row.get('reason_code'):
                matches.append(dict(entry_sha256=key,**entry));used.add(key)
        if matches:
            row['waived']=True;row['waiver_records']=matches;counts[row['status']]+=1
    result['waivers']=dict(status='ANNOTATED' if counts else 'NOT_MATCHED' if entries else 'NOT_REQUESTED',entries=len(entries),
        waived=sum(counts.values()),waived_by_status=dict(counts),scope_mismatches=mismatches,
        unmatched_entries=len({digest(canonical(e).encode()) for e in eligible}-used),
        policy='ANNOTATION_ONLY; compatibility, coverage and CI exit rules are unchanged.',trust='UNSIGNED_OWNER_LEDGER_NOT_EXECUTION_AUTHORITY')
    return result['waivers']


def note(summary):
    return f"Waived findings: {summary['waived']}; incompatible findings retain their original status. Waivers do not change compatibility, coverage or CI exit rules."


def write(output,result):
    rows=[]
    for finding in result['findings']:
        for entry in finding.get('waiver_records',[]):
            rows.append(entry|dict(id=finding['id'],status=finding['status'],reason_code=finding.get('reason_code')))
    csv_rows(output/'waived-findings.csv',('id','status','reason_code','entry_sha256','finding_id_pattern','reason','approver','expires_utc','image_scope'),rows)
