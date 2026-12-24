"""RPM header declarations, not installation or dependency-solver conclusions."""
from collections import defaultdict
import json
from .package_fields import WEAK

FIELDS=('provides','requires','conflicts','obsoletes',*WEAK)
# Public RPM flag values also exposed by the installed RPM Python binding.
PHASES={32:'POSTTRANS',128:'PRETRANS',256:'SCRIPT_INTERPRETER',512:'PRE',1024:'POST',2048:'PREUN',4096:'POSTUN',8192:'VERIFY',
 65536:'TRIGGERIN',131072:'TRIGGERUN',262144:'TRIGGERPOSTUN',33554432:'TRIGGERPREIN'}
KNOWN_MASK=sum((2,4,8,64,16384,32768,524288,16777216,67108864,268435456,*PHASES))


def stage(value):
    if isinstance(value,bool):return ['UNKNOWN'],'FLAGS_UNAVAILABLE'
    try:
        if isinstance(value,str) and not value.isdecimal():raise ValueError()
        number=int(value)
        if number<0:raise ValueError()
    except (ValueError,TypeError):return ['UNKNOWN'],'FLAGS_UNAVAILABLE'
    if number&~KNOWN_MASK:return ['UNKNOWN'],'FLAGS_UNRECOGNIZED'
    phases=[name for bit,name in PHASES.items() if number&bit]
    if number&64:phases.append('LEGACY_PREREQ_UNSPECIFIED')
    return phases or ['RUNTIME'],'RECORDED_RPM_FLAGS'


def records(manifest):
    repo=manifest.get('repository')
    if repo:
        for archive in repo.get('archives',()):
            yield 'AVAILABLE',archive.get('package'),archive.get('metadata_status')=='COMPLETE',archive.get('id')
        return
    for scope,key in (('INSTALLED','packages'),('AVAILABLE','available_packages')):
        for record in manifest.get(key,()):
            yield ('AVAILABLE' if record.get('provenance',{}).get('kind')=='rpm_archive' else scope),record,record.get('collection_status')=='COMPLETE' and record.get('provenance',{}).get('kind') in ('rpm_archive','installed_rpmdb'),record.get('identity')


def declarations(side,manifest):
    any_record=False
    for scope,p,valid,source in records(manifest):
        any_record=True;p=p or {};identity={k:p.get(k) for k in ('name','epoch','version','release','arch')}
        for field in FIELDS:
            rows=p.get(field)
            if not valid or not isinstance(rows,list):
                yield {'side':side,'scope':scope,'component':p.get('name'),'package':identity,'field':field,'status':'UNKNOWN',
                    'reason_code':'RPM_HEADER_FIELD_UNAVAILABLE','source_record':source};continue
            if not rows:
                yield {'side':side,'scope':scope,'component':p.get('name'),'package':identity,'field':field,'status':'OBSERVATION',
                    'reason_code':'EMPTY_RECORDED_HEADER_FIELD','source_record':source};continue
            for entry in rows:
                if not isinstance(entry,dict) or not isinstance(entry.get('name'),str):
                    yield {'side':side,'scope':scope,'component':p.get('name'),'package':identity,'field':field,'status':'UNKNOWN','reason_code':'RPM_DEPENDENCY_ROW_INVALID'};continue
                name=entry['name'];phases,reason=stage(entry.get('flags'))
                yield {'side':side,'scope':scope,'component':p.get('name'),'package':identity,'field':field,
                    'dependency':name,'version':entry.get('version'),'flags':entry.get('flags'),'phases':phases,
                    'kind':'FILE' if name.startswith('/') else 'RICH_EXPRESSION' if name.startswith('(') else 'CAPABILITY',
                    'strength':'WEAK' if field in WEAK else 'REQUIRED' if field=='requires' else 'DECLARATION',
                    'status':'UNKNOWN' if phases==['UNKNOWN'] else 'OBSERVATION','reason_code':reason,'source_record':source,
                    'solver_status':'NOT_VERIFIED','evidence':p.get('evidence',[])}
    if not any_record:
        inventory=manifest.get('package_inventory',{})
        yield {'side':side,'status':'NOT_APPLICABLE' if inventory.get('status')=='COMPLETE' else 'UNKNOWN',
            'reason_code':'EMPTY_RECORDED_PACKAGE_INVENTORY' if inventory.get('status')=='COMPLETE' else 'RPM_HEADERS_UNAVAILABLE'}


def differences(a,b):
    groups=[defaultdict(list),defaultdict(list)]
    for index,m in enumerate((a,b)):
        for scope,p,valid,_ in records(m):
            if p:groups[index][(scope,p.get('name'),p.get('arch'))].append((p,valid))
    for key in sorted(groups[0].keys()|groups[1].keys(),key=repr):
        left,right=(g.get(key,[]) for g in groups)
        if len(left)!=1 or len(right)!=1:
            yield {'scope':key[0],'component':key[1],'arch':key[2],'status':'UNKNOWN','reason_code':'RPM_PAIR_UNAVAILABLE_OR_MULTIVERSION',
                'baseline_records':len(left),'candidate_records':len(right)};continue
        (old,va),(new,vb)=left[0],right[0]
        for field in FIELDS:
            before,after=old.get(field),new.get(field)
            if not va or not vb or not isinstance(before,list) or not isinstance(after,list):
                yield {'scope':key[0],'component':key[1],'field':field,'status':'UNKNOWN','reason_code':'RPM_HEADER_FIELD_UNAVAILABLE'};continue
            encode=lambda rows:{json.dumps(r,sort_keys=True,separators=(',',':')) for r in rows}
            l,r=encode(before),encode(after)
            for change,values in (('REMOVED',l-r),('ADDED',r-l)):
                for value in sorted(values):yield {'scope':key[0],'component':key[1],'arch':key[2],'field':field,'change':change,
                    'declaration':json.loads(value),'status':'OBSERVATION','reason_code':'RPM_DECLARATION_DIFFERENCE','solver_status':'NOT_VERIFIED'}


def write(output,a,b,result,config,artifacts):
    from .observation_reports import emit
    reports=[emit(output,'rpm-contract-declarations.csv',(r for side,m in (('baseline',a),('candidate',b)) for r in declarations(side,m)),config,artifacts),
        emit(output,'rpm-contract-differences.csv',differences(a,b),config,artifacts)]
    return {'status':'OBSERVATIONS_ONLY','rows':sum(r['rows'] for r in reports),'files':{k:v for r in reports for k,v in r['files'].items()},
        'policy':'Available archives and installed headers are separate; declarations do not prove installation or script behavior.'}
