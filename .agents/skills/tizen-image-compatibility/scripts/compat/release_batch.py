"""Serial release comparisons with verified stage reuse and a bounded batch index."""
from collections import Counter
import fcntl
import html
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import traceback

from .core import InputError, canonical, digest, hash_file, load_config
from .report_text import html_text
from .run_summary import verdict_rows
from .release_plan import SIDES, save
from .release_stages import Stages, prepare_side


def engine_identity():
    scripts = Path(__file__).resolve().parents[1]
    root = scripts.parent
    sources = [root/'VERSION',scripts/'tizen_compat.py',*sorted((scripts/'compat').glob('*.py')),
               *sorted(p for p in (root/'assets').rglob('*') if p.is_file())]
    return digest(canonical([(p.relative_to(root).as_posix(),hash_file(p)) for p in sources]).encode())


def collect_report(roots, out, engine_config, snapshot_sources=None):
    # Record unavailable metadata explicitly for nonprivileged extraction.
    config = load_config(engine_config)
    for side in SIDES:
        scope = config['analysis']['input_scope'].setdefault(side,{})
        scope.update(dict.fromkeys(('uid_gid_mode','xattrs','acl','smack','file_capabilities','hardlinks',
                                    'ramdisk','special_files'),False))
    if snapshot_sources:
        config['analysis']['source_snapshots'] = snapshot_sources
    save(out/'config.json',config)
    script = Path(__file__).resolve().parents[1]/'tizen_compat.py'
    cmd = [sys.executable,str(script),'--baseline',str(roots[0]),'--candidate',str(roots[1]),
           '--config',str(out/'config.json'),'--objective','STATIC_REPORT','--mode','static','--output',str(out/'report')]
    with (out/'collection.log').open('w') as stream:
        rc = subprocess.run(cmd,stdout=stream,stderr=subprocess.STDOUT,check=False).returncode
    summary = out/'report'/'run-summary.json'
    if rc not in (0,1) or not summary.is_file():
        raise InputError(f'Inventory/report process exited {rc}; see collection.log')
    data = json.loads(summary.read_text())
    if data.get('report_status')!='COMPLETE':
        raise InputError('Complete report receipt missing')


def report_fields(data):
    missing = list(data.get('required_checks_not_executed',[]))
    complete = data.get('objective_completion')=='COMPLETE' and data.get('report_status')=='COMPLETE'
    if not complete and not missing:
        missing.append('Required check coverage is incomplete. See the per-pair report.')
    return {'report_generated':True,'required_checks_completed':complete,'missing_checks':missing,
            'verdicts':data['verdicts'],'coverage':{s:data['statistics'][s]['export_coverage'] for s in SIDES},
            'incompatible':data['finding_counts'].get('INCOMPATIBLE',0),'review':data.get('review',{}),
            'resource_gate':data.get('resource_gate',data.get('resource',{}).get('gate','NOT_CONFIGURED')),
            'ci_gate_status':data.get('ci_gate_status','UNKNOWN'),
            'kernel_modules':data.get('kernel_modules',{}),'resource':data.get('resource',{}).get('totals',{}).get('runtime',{}),
            'provenance':data['provenance'],'scope':data['scope'],'report_status':data.get('report_status','INCOMPLETE')}


def run_pair(pair, output, engine_config, engine):
    row = {'profile':pair['profile'],'plan_status':pair['status'],'report_generated':False,
           'required_checks_completed':False,'missing_checks':[],'stages':{}}
    if pair['status']=='BLOCKED':
        return row | {'status':'FAILED','failure_stage':'plan','reason':'; '.join(pair['reasons']),
                      'reason_code':'TOOL_UNAVAILABLE' if any('TOOL_UNAVAILABLE' in r for r in pair['reasons']) else 'PLAN_BLOCKED'}
    step = None
    side = ''
    try:
        roots, keys = [], []
        changed = False
        for side in SIDES:
            step = Stages(output/side)
            row['stages'][side] = step.events
            root,key = prepare_side(step,pair['inputs'][side],load_config(engine_config))
            roots.append(root)
            keys.append(key)
            changed |= step.changed
        side = 'comparison'
        step = Stages(output/'comparison')
        row['stages'][side] = step.events
        step.changed = changed
        snapshots = {s:e['snapshot'] for s,e in pair['inputs'].items() if 'snapshot' in e}
        inputs = keys+[engine,hash_file(engine_config) if engine_config else None]
        if snapshots:
            inputs.append(snapshots)
        def build_report(out):
            if snapshots:
                collect_report(roots,out,engine_config,snapshot_sources=snapshots)
            else:
                collect_report(roots,out,engine_config)
        generation,_ = step.run('inventory',inputs,pair['report_bytes'],build_report)
        report = generation/'report'
        row.update(report_fields(json.loads((report/'run-summary.json').read_text())))
        row['report'] = str(report.relative_to(output.parent)/'index.html')
    except Exception as exc:
        row.update(failure_stage=side+'/'+(step.current or 'preflight') if step else 'preflight',reason=str(exc))
        record_failure(output,row,exc)

    return row


def batch(plan,output,engine_config=None):
    if plan.get('schema')!='tizen-release-plan/1':
        raise InputError('Unsupported release plan')
    output = output.resolve()
    for pair in plan['pairs']:
        for spec in pair['inputs'].values():
            if output in Path(spec['source']).resolve().parents:
                raise InputError('Batch output overlaps release inputs')
    output.mkdir(exist_ok=True,parents=True)
    marker = output/'.compat-batch'
    from .workflow_receipts import active_metadata
    reserved=active_metadata(output)
    if marker.is_symlink() or (not marker.exists() and any(p.name not in reserved for p in output.iterdir())):
        raise InputError('Use a dedicated batch directory')
    with marker.open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        from .progress import Progress
        observer=Progress(output,(output/'.workflow-lock').read_text() if (output/'.workflow-lock').is_file() else None)
        observer.stage('BATCH_PAIRS',len(plan['pairs']),unit='pairs')
        rows = []
        engine_error = None
        try:engine=engine_identity()
        except Exception as exc:engine_error=exc
        try:
            for pair in plan['pairs']:
                # Source paths and profile strings never become output path components.
                work = output/('pair-'+digest(pair['profile'].encode())[:24])
                try:
                    if engine_error:raise engine_error
                    if work.is_symlink():
                        raise InputError('Invalid pair output directory')
                    rows.append(run_pair(pair,work,engine_config,engine))
                except Exception as exc:
                    row = dict(profile=pair['profile'],report_generated=False,required_checks_completed=False,
                               stages={},failure_stage='pair',reason=str(exc))
                    record_failure(output,row,exc)
                    rows.append(row)
                observer.advance('BATCH_PAIRS')
        finally:
            # An interrupted batch must not appear complete merely because prior pairs succeeded.
            completed={r['profile'] for r in rows}
            rows.extend(dict(profile=p['profile'],status='NOT_EXECUTED',report_generated=False,
                        required_checks_completed=False,stages={},failure_stage='batch',reason='Batch interrupted')
                        for p in plan['pairs'] if p['profile'] not in completed)
            totals = {'pairs':len(rows),'reports':sum(r['report_generated'] for r in rows),
                      'required_complete':sum(r['required_checks_completed'] for r in rows),
                      'incompatible':sum(r.get('incompatible',0) for r in rows),
                      'stage_actions':dict(Counter(e['action'] for r in rows for events in r['stages'].values() for e in events))}
            result = {'schema':'tizen-release-batch/1','totals':totals,'pairs':rows,
                      'blocked_pairs':[r['profile'] for r in rows if not r['report_generated']]}
            save(output/'batch-summary.json',result)
            page = ['<!doctype html><meta charset="utf-8"><title>Batch report</title><h1>Batch report</h1>',
                    '<pre>'+html_text(totals)+'</pre>']
            for row in rows:
                page.append('<h2>'+html.escape(row['profile'])+'</h2>')
                if row.get('report'):
                    page.append('<a href="'+html.escape(row['report'],quote=True)+'">Open comparison</a>')
                for label, answer in verdict_rows(row.get('verdicts', {})):
                    page.append('<p><strong>'+html.escape(label)+':</strong> '+html.escape(answer)+'</p>')
                details = {k:v for k,v in row.items() if k != 'verdicts'}
                page.append('<pre>'+html_text(details)+'</pre>')
            (output/'batch-index.html').write_text('\n'.join(page))
        return result


def record_failure(output,row,exc):
    row.update(status='FAILED',exception_type=type(exc).__name__,reason_code=
               'TOOL_UNAVAILABLE' if 'TOOL_UNAVAILABLE' in str(exc) else 'PAIR_FAILED')
    output.mkdir(parents=True,exist_ok=True)
    log=output/('failure-'+digest(row['profile'].encode())[:24]+'.log')
    with log.open('a') as stream:
        traceback.print_exception(type(exc),exc,exc.__traceback__,file=stream)
    row['failure_log']=log.name


def exit_code(result):
    if not result or result.get('failed'):
        return 3
    if 'release_batch' in result:
        return exit_code(result['release_batch'])
    rows=result.get('pairs',[])
    if not rows or result.get('blocked_pairs') or any(r.get('status')=='FAILED' or
            not r.get('report_generated') or not r.get('required_checks_completed') or
            r.get('report_status')!='COMPLETE' for r in rows):
        return 3
    return 1 if any(r.get('incompatible',0) or r.get('ci_gate_status')=='FAIL' for r in rows) else 0
