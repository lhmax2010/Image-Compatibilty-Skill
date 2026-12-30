"""Durable workflow completion independent of a terminal or controller's stdout."""
import fcntl
import json
import os
from pathlib import Path
import stat
import time
import uuid

from .core import InputError, atomic_output, hash_file
from .run_summary import SCHEMA, blocked_summary, save

FILE='run-receipt.json'
SCHEMA_RECEIPT='tizen-workflow-receipt/1'


def write(path,value):
    with atomic_output(path,'w',encoding='utf-8') as stream:
        json.dump(value,stream,indent=2);stream.write('\n')


def read(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size>128*1024**2:
        raise InputError('Invalid workflow metadata file')
    value=json.loads(path.read_text())
    if not isinstance(value,dict):raise InputError('Invalid workflow metadata object')
    return value


def managed(output,command,work):
    output=Path(output).absolute()
    if output.is_symlink():raise InputError('Workflow output cannot be a symlink')
    entries=list(output.iterdir()) if output.exists() else []
    resumed=command=='batch' and any((output/p).is_file() and not (output/p).is_symlink()
                                  for p in ('.compat-batch','.snapshot-batch'))
    if command=='batch' and not resumed and entries and {p.name for p in entries}<={'run.log','.workflow-lock','run-summary.json',FILE,'run-progress.json'}:
        try:resumed=read(output/FILE).get('schema')==SCHEMA_RECEIPT and read(output/FILE).get('command')=='batch'
        except (OSError,ValueError,InputError):pass
    if entries and not resumed and any(p.name!='run.log' or p.is_symlink() or not p.is_file()
            or p.stat().st_uid!=os.getuid() or p.stat().st_nlink!=1 for p in entries):
        raise InputError('Choose a new workflow output; only a regular run.log may pre-exist')
    output.mkdir(parents=True,exist_ok=True)
    lock=output/'.workflow-lock'
    fd=os.open(lock,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'r+') as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):raise InputError('Invalid workflow lock')
        fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        attempt=uuid.uuid4().hex;start=time.monotonic()
        stream.seek(0);stream.truncate();stream.write(attempt);stream.flush()
        initial=blocked_summary(None,'RUNNING','Requested work is running.')
        initial['attempt_id']=attempt;save(output,initial)
        write(output/FILE,dict(schema=SCHEMA_RECEIPT,attempt_id=attempt,command=command,
              exit={'code':None,'meaning':'RUNNING'},end_state='RUNNING',wall_seconds=0))
        failure=None
        from .progress import Progress
        observer=Progress(output,attempt)
        try:
            observer.stage('WORKFLOW_START');code=work(attempt)
        except KeyboardInterrupt:code=130;failure='Workflow interrupted.'
        except SystemExit as exc:code=exc.code if type(exc.code) is int else 2;failure='Workflow arguments were refused.'
        except Exception as exc:code=3;failure=exc
        try:
            summary=read(output/'run-summary.json')
            if summary.get('schema')!=SCHEMA:raise ValueError('Unexpected summary schema')
        except (OSError,ValueError,InputError):
            summary=blocked_summary(None,'FAILED','Workflow did not produce a usable summary.')
        if failure:
            summary=blocked_summary(summary.get('requested_objective'),'INTERRUPTED' if code==130 else 'FAILED',failure)
            if isinstance(failure,BaseException):
                from .exception_locations import log
                log(output,summary['errors'][0],command)
        if summary.get('execution_status')=='RUNNING':
            summary=blocked_summary(summary.get('requested_objective'),'FAILED',
                'COMPLETION_RECEIPT_MISSING: Workflow returned without a final summary.')
        complete=summary.get('report_status')=='COMPLETE'
        if code in (0,1) and not complete:
            code=3
            summary['errors']=[{'reason_code':'COMPLETION_RECEIPT_MISSING','reason':'Workflow returned without a complete report.'}]
        state='INTERRUPTED' if code==130 else 'COMPLETE' if code in (0,1) else 'PARTIAL' if code==3 and complete else 'FAILED'
        meaning={0:'CONFIGURED_GATE_PASSED',1:'COMPATIBILITY_GATE_FAILED',2:'INPUT_ERROR',130:'INTERRUPTED'}.get(
            code,'REQUESTED_EVIDENCE_PARTIAL' if complete else 'EXECUTION_FAILURE')
        elapsed=round(time.monotonic()-start,6)
        summary.update(attempt_id=attempt,exit={'code':code,'meaning':meaning},end_state=state,wall_seconds=elapsed)
        summary.setdefault('report_paths',{})[FILE]=FILE
        save(output,summary)
        receipt=dict(schema=SCHEMA_RECEIPT,attempt_id=attempt,command=command,exit=summary['exit'],
                     end_state=state,wall_seconds=elapsed,summary_sha256=hash_file(output/'run-summary.json'))
        observer.stage(state)
        write(output/FILE,receipt)
        return code


def status(output):
    output=Path(output)
    summary=read(output/'run-summary.json')
    if summary.get('schema')!=SCHEMA:raise InputError('Unsupported run summary schema')
    keys=('scope','requested_objective','objective_completion','execution_status','compatibility_status','coverage_status')
    value={key:summary.get(key) for key in keys}
    value['reason_codes']=sorted({row['reason_code'] for row in summary.get('errors',[]) if isinstance(row,dict) and row.get('reason_code')})
    if (output/FILE).exists():
        receipt=read(output/FILE)
        if receipt.get('schema')!=SCHEMA_RECEIPT:raise InputError('Unsupported workflow receipt')
        if receipt.get('end_state')!='RUNNING' and (receipt.get('summary_sha256')!=hash_file(output/'run-summary.json')
                or receipt.get('attempt_id')!=summary.get('attempt_id')):
            raise InputError('Workflow receipt and summary identities differ')
        value.update({key:receipt[key] for key in ('exit','end_state','wall_seconds')})
    progress=output/'run-progress.json'
    if progress.exists():
        row=read(progress)
        if row.get('schema')!='tizen-run-progress/1':raise InputError('Unsupported progress record')
        if not (output/FILE).exists() or row.get('attempt_id')==receipt.get('attempt_id'):value['progress']=row
    return value


def batch_summary(output,result):
    rows=result.get('release_batch',result).get('pairs',[])
    total=result.get('release_batch',result).get('totals',{})
    valid=bool(rows) and all(r.get('report_generated') for r in rows)
    value=blocked_summary('STATIC_REPORT','COMPLETE' if valid else 'PARTIAL','See batch-summary.json for per-profile evidence.')
    value.update(scope='RELEASE_BATCH',report_status='COMPLETE' if valid else 'INCOMPLETE',
                 objective_completion='COMPLETE' if valid and all(r.get('required_checks_completed') for r in rows)
                     and not result.get('failed') else 'PARTIAL',statistics={'batch':total},
                 compatibility_status='INCOMPATIBLE' if total.get('incompatible') else 'UNKNOWN',
                 report_paths={'batch-summary.json':'batch-summary.json'})
    reasons={key:n for key,n in {'EMPTY_PLAN':int(not rows),'UNPAIRED_PROFILE':len(result.get('failed',[])),
             'INCOMPLETE_PAIR':sum(not r.get('required_checks_completed') for r in rows)}.items() if n}
    value['execution']={'partial_reasons':{'batch':{'status':'PARTIAL','by_reason':reasons}} if reasons else {}}
    save(Path(output),value)


def active_metadata(output):
    """Allow only this workflow's live reserved files through legacy empty-dir gates."""
    output=Path(output)
    try:
        lock=output/'.workflow-lock'
        if lock.is_symlink() or not lock.is_file():return set()
        token=lock.read_text()
        receipt=read(output/FILE)
        if receipt.get('schema')!=SCHEMA_RECEIPT or receipt.get('attempt_id')!=token or receipt.get('end_state')!='RUNNING':return set()
        names={'.workflow-lock',FILE,'run-summary.json','run.log','run-progress.json'}
        return {p.name for p in output.iterdir() if p.name in names and p.is_file() and not p.is_symlink()
                and p.stat().st_uid==os.getuid() and p.stat().st_nlink==1}
    except (OSError,ValueError,InputError):return set()
