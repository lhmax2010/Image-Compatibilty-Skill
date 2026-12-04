"""Serial release comparisons with verified stage reuse and a bounded batch index."""
from collections import Counter
import fcntl
import html
import json
from pathlib import Path
import subprocess
import sys
import tarfile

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
    missing = [name for name,answer in data['verdicts'].items() if answer['status']=='NOT_EXECUTED']
    missing.extend(data.get('required_checks_not_executed',[]))
    for gap in data.get('errors',[]):
        if gap.get('reason'):
            missing.append(gap['reason'])
    complete = not missing and data.get('objective_completion')=='COMPLETE'
    if not complete and not missing:
        missing.append('Required check coverage is incomplete. See the per-pair report.')
    return {'report_generated':True,'required_checks_completed':complete,'missing_checks':missing,
            'verdicts':data['verdicts'],'coverage':{s:data['statistics'][s]['export_coverage'] for s in SIDES},
            'incompatible':data['finding_counts'].get('INCOMPATIBLE',0),'review':data.get('review',{}),
            'kernel_modules':data.get('kernel_modules',{}),'resource':data.get('resource',{}).get('totals',{}).get('runtime',{}),
            'provenance':data['provenance'],'scope':data['scope']}


def run_pair(pair, output, engine_config, engine):
    row = {'profile':pair['profile'],'plan_status':pair['status'],'report_generated':False,
           'required_checks_completed':False,'missing_checks':[],'stages':{}}
    if pair['status']=='BLOCKED':
        return row | {'failure_stage':'plan','reason':'; '.join(pair['reasons'])}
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
    except (ValueError,OSError,RuntimeError,KeyError,subprocess.SubprocessError,EOFError,tarfile.TarError) as exc:
        row.update(failure_stage=side+'/'+(step.current or 'preflight') if step else 'preflight',reason=str(exc))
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
    if marker.is_symlink() or (not marker.exists() and any(output.iterdir())):
        raise InputError('Use a dedicated batch directory')
    with marker.open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        rows = []
        engine = engine_identity()
        for pair in plan['pairs']:
            # Source paths and profile strings never become output path components.
            work = output/('pair-'+digest(pair['profile'].encode())[:24])
            if work.is_symlink():
                raise InputError('Invalid pair output directory')
            rows.append(run_pair(pair,work,engine_config,engine))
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
