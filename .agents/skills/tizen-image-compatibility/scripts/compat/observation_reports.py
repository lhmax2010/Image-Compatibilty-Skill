"""Additive, streamed observations; never feed Finding classification or CI gates."""
from collections import Counter
from importlib import import_module
from .report_io import csv_rows
from .artifacts import record_report_artifact

WRITERS=('external_referral','exception_review','symbol_views','resource_levels','filesystem_metadata','dependency_graph','rpm_contracts','nonelf_views','toolchain_matrix')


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
    return {name:import_module('.'+name,__package__).write(output,a,b,result,config,artifacts)
            for name in WRITERS}


def markdown(reports):
    if not reports:return []
    lines=['## Additional scoped observations','',
        'These observations do not alter original Findings or establish specialist/Runtime PASS.','']
    for kind,summary in reports.items():
        lines.append('- '+kind+': '+str(summary['rows'])+' records; '+summary['status']+'.')
        lines.extend('- ['+name+']('+name+') — '+str(count)+' records' for name,count in summary['files'].items())
    return lines+['']
