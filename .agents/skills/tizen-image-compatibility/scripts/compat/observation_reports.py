"""Additive, streamed observations; never feed Finding classification or CI gates."""
from collections import Counter
from importlib import import_module
from .report_io import csv_rows
from .artifacts import record_report_artifact

WRITERS=('external_referral','exception_review','symbol_views','resource_levels','filesystem_metadata','dependency_graph','rpm_contracts','nonelf_views','toolchain_matrix')


WRITER_FILES={
    'external_referral':('external-referrals.csv',),
    'exception_review':('waiver-observations.csv',),
    'symbol_views':('export-compatibility-observations.csv','import-requirements.csv',
                    'internal-symbol-differences.csv','symbol-type-statistics.csv','symbol-view-gaps.csv'),
    'resource_levels':('resource-level-deltas.csv',),
    'filesystem_metadata':('filesystem-metadata-observations.csv','hardlink-groups.csv'),
    'dependency_graph':('dependency-edges.csv','dependency-edge-changes.csv','dependency-missing.csv','dependency-impact.csv'),
    'rpm_contracts':('rpm-contract-declarations.csv','rpm-contract-differences.csv'),
    'nonelf_views':('nonelf-change-observations.csv',),
    'toolchain_matrix':('static-toolchain-edges.csv','static-toolchain-matrix.csv'),
}


def emit(output,name,rows,config,artifacts,columns=('status','reason_code','component','finding_id','record')):
    counts=Counter();total=0
    def measured():
        nonlocal total
        for row in rows:
            total+=1;counts[row.get('status','UNKNOWN')]+=1
            yield dict(row,record=dict(row))
    if config['report']['csv']:
        csv_rows(output/name,columns,measured())
        if artifacts is not None:artifacts[name]=record_report_artifact(output/name)
        files={name:total}
    else:
        for _ in measured():pass
        files={}
    return {'status':'OBSERVATIONS_ONLY','rows':total,'by_status':dict(counts),'files':files,
            'csv_status':'WRITTEN' if files else 'DISABLED',
            'policy':'Original Findings, compatibility and CI gates are unchanged.'}


def write(output,a,b,result,config,artifacts):
    reports={}
    for name in WRITERS:
        owned=WRITER_FILES.get(name,())
        pending={} if artifacts is not None else None
        try:
            if not owned:raise ValueError('Unregistered observation writer')
            summary=import_module('.'+name,__package__).write(output,a,b,result,config,pending)
            if (not isinstance(summary,dict) or type(summary.get('rows')) is not int
                    or summary['rows']<0 or not isinstance(summary.get('files'),dict)
                    or set(summary['files'])-set(owned)
                    or pending is not None and set(pending)-set(owned)):
                raise ValueError('Invalid observation writer result')
        except Exception as exc:
            cleanup_errors=Counter()
            for filename in owned:
                if artifacts is not None:artifacts.pop(filename,None)
                try:(output/filename).unlink(missing_ok=True)
                except OSError as failure:cleanup_errors[type(failure).__name__]+=1
            summary={'status':'FAILED','reason_code':'OBSERVATION_WRITER_FAILED',
                'exception_class':type(exc).__name__,'rows':0,'by_status':{},'files':{},'csv_status':'DISCARDED',
                'cleanup_status':'NOT_VERIFIED' if cleanup_errors else 'VERIFIED',
                'cleanup_error_classes':dict(cleanup_errors),
                'policy':'Optional observation failed; original Findings, report and CI gates are unchanged.'}
        else:
            if artifacts is not None:
                for filename,record in pending.items():artifacts[filename]=record
        reports[name]=summary
    return reports


def markdown(reports):
    if not reports:return []
    lines=['## Additional scoped observations','',
        'These observations do not alter original Findings or establish specialist/Runtime PASS.','']
    for kind,summary in reports.items():
        lines.append('- '+kind+': '+str(summary['rows'])+' records; '+summary['status']+'.')
        if summary['status']=='FAILED':
            lines.append('- '+summary['reason_code']+'; exception '+summary['exception_class']+'; cleanup '+summary['cleanup_status']+'.')
        lines.extend('- ['+name+']('+name+') — '+str(count)+' records' for name,count in summary['files'].items())
    return lines+['']
