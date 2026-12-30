#!/usr/bin/env python3
"""Configuration-driven offline workflow for users and AI agents."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import sys
import tarfile

from compat.core import InputError, load_config
from compat.flash import PROBE_BYTES, identify
from compat.preparation import looks_like_root
from compat.report_io import manifest_path
from compat.run_summary import OBJECTIVES, SCHEMA, blocked_summary, save
import tizen_compat


PATHS = ('baseline', 'candidate', 'baseline_manifest', 'candidate_manifest', 'output', 'engine_config',
         'cache', 'baseline_rpm_fallback', 'candidate_rpm_fallback', 'index_output')
KEYS = set(PATHS) | {'objective', 'rpm_mode', 'mode', 'same_build_confirmed','changes'}
TOOLS = ('readelf', 'rpm', 'rpm2cpio', 'fsck.erofs', 'mkfs.erofs', 'bwrap', 'tar', 'unsquashfs', 'debugfs', 'e2fsck')
MAX_JSON = 256 * 1024
MAX_SUMMARY_JSON = 128 * 1024 * 1024


def object_keys(pairs):
    data = dict(pairs)
    if len(pairs) != len(data):
        raise InputError('Duplicate configuration or summary key')
    return data


def read_json(path, limit=MAX_JSON):
    if not path.is_file():
        raise InputError(f'File is missing or not regular: {path}')
    with path.open('rb') as stream:
        data = stream.read(limit+1)
    if len(data) > limit:
        raise InputError(f'Workflow JSON exceeds the {limit} byte limit')
    value = json.loads(data, object_pairs_hook=object_keys)
    if not isinstance(value, dict):
        raise InputError('Expected a JSON object')
    return value


def options(path):
    path = path.absolute()
    data = read_json(path)
    if unknown := set(data)-KEYS:
        raise InputError('Unknown workflow fields: '+', '.join(sorted(unknown)))
    for name in PATHS:
        if name in data:
            value = data[name]
            if not isinstance(value, str) or not value.strip() or '\0' in value:
                raise InputError(f'{name} must be a non-empty local path')
            data[name] = value if name in ('baseline','candidate') and value.startswith(('http://','https://')) else path.parent/Path(value).expanduser()
    if 'output' not in data:
        raise InputError('Set output to a new directory')
    image = {'baseline','candidate'}
    manifests = {'baseline_manifest','candidate_manifest'}
    sources = set(data)&(image|manifests)
    if sources not in (image,manifests):
        raise InputError('Supply a baseline/candidate pair or a baseline_manifest/candidate_manifest pair')
    fallbacks = set(data)&{'baseline_rpm_fallback','candidate_rpm_fallback'}
    confirmation = data.get('same_build_confirmed',False)
    if type(confirmation) is not bool:
        raise InputError('same_build_confirmed must be a boolean')
    if (fallbacks and (len(fallbacks)!=2 or sources!=image or not confirmation)) or (confirmation and not fallbacks):
        raise InputError('Supply both RPM fallback paths and same_build_confirmed=true after verifying the build identities')
    from compat.replacement_focus import CHANGES
    changes=data.get('changes',[])
    if not isinstance(changes,list) or any(not isinstance(v,str) or v not in CHANGES for v in changes) or len(set(changes))!=len(changes):raise InputError('changes must list distinct replacement categories')
    data.setdefault('objective','EXPORT_SYMBOLS')
    data.setdefault('rpm_mode','payload')
    data.setdefault('mode','static')
    if data['objective'] not in OBJECTIVES or data['rpm_mode'] not in ('payload','metadata'):
        raise InputError('Invalid objective or rpm_mode. See workflow --help and the configuration guide.')
    if data['mode'] not in ('quick','static'):
        raise InputError('The offline workflow supports quick/static. Use the explicit SDK or authorized Runtime CLI for other stages.')
    if data['objective']=='EXPORT_SYMBOLS' and data['rpm_mode']=='metadata':
        raise InputError('EXPORT_SYMBOLS needs rpm_mode=payload. Use PACKAGE_INVENTORY for metadata-only runs.')
    destinations = [data[k].resolve() for k in ('output','cache','index_output') if k in data]
    for pos, dest in enumerate(destinations):
        if any(dest.is_relative_to(other) or other.is_relative_to(dest) for other in destinations[:pos]):
            raise InputError('Report, cache and optional index must use separate, non-overlapping directories')
        for key in sources|fallbacks|({'engine_config'}&set(data)):
            if not isinstance(data[key],Path):continue
            source = data[key].resolve()
            if dest==source or (source.is_dir() and dest.is_relative_to(source)):
                raise InputError('Report, cache and index must be outside every source input')
            if key.endswith('_manifest') and dest.is_relative_to(source.parent):
                raise InputError('A reused manifest needs output/cache/index outside its historical report directory')
    if engine:=data.get('engine_config'):
        config=load_config(engine)
        if config['preparation']['trusted_extractor']['enabled']:
            bootstrap=Path(config['preparation']['trusted_extractor']['root']).resolve()
            if any(p.is_relative_to(bootstrap) or bootstrap.is_relative_to(p) for p in destinations):
                raise InputError('Workflow destinations must be independent of the trusted bootstrap')
    return data


@contextmanager
def engine_directory(data):
    original = Path.cwd()
    try:
        if path := data.get('engine_config'):
            os.chdir(path.parent)
        yield
    finally:
        os.chdir(original)


def tool_state(config):
    return {name: bool(override and shutil.which(override)) for name in TOOLS
            if (override := config['tools'].get(name,name)) is not None}


def identify_input(path, manifest=False):
    if isinstance(path,str) and path.startswith(('http://','https://')):return 'REMOTE_RPM_REPOSITORY'
    if manifest:
        path = manifest_path(path)
    if not path.exists():
        return 'MISSING'
    if manifest:
        return 'MANIFEST' if path.is_file() else 'UNSUPPORTED'
    if path.is_file():
        with path.open('rb') as stream:
            prefix = stream.read(PROBE_BYTES)
        if prefix.startswith(b'\xed\xab\xee\xdb') or path.suffix.lower()=='.rpm':
            return 'RPM_ARCHIVE'
        if kind := identify(prefix):
            return kind.upper()
        if prefix.startswith((b'\x1f\x8b',b'BZh')) or prefix[257:262]==b'ustar':
            return 'TAR_CANDIDATE'
        try:tarfile.TarInfo.frombuf(prefix[:512],'utf-8','surrogateescape')
        except tarfile.HeaderError:pass
        else:return 'TAR_CANDIDATE'
        return 'FILE_PENDING_FORMAT_CHECK'
    if path.is_dir():
        if (path/'oci-layout').exists():return 'OCI_LAYOUT'
        if (path/'extraction-manifest.json').is_file():
            return 'PREPARED_INPUT_PENDING_VERIFICATION'
        if looks_like_root(path):
            return 'ROOTFS_DIRECTORY'
        visited = 0
        for _, dirs, files in os.walk(path,followlinks=False):
            visited += len(dirs)+len(files)+1
            if any(name.lower().endswith('.rpm') for name in files):
                return 'RPM_REPOSITORY'
            if visited>8192:
                break
        return 'DIRECTORY_PENDING_FORMAT_CHECK'
    return 'UNSUPPORTED'


def plan(data, tools):
    inputs = {name:identify_input(data[name],name.endswith('_manifest')) for name in PATHS
              if name in data and name not in ('cache','output','index_output','engine_config')}
    missing = [name for name,kind in inputs.items() if kind in ('MISSING','UNSUPPORTED')]
    from compat.images import unsupported_image_message
    failures=[]
    for name,kind in inputs.items():
        source=data[name];reason=None
        if kind=='MISSING':reason=f'Image not found: {source}'
        elif kind=='UNSUPPORTED':reason='Image input must be a directory or regular file'
        elif kind=='OCI_LAYOUT':reason='OCI layered layout is not a rootfs. Export/unpack it with an OCI-aware tool first (apply whiteouts), then pass the rootfs directory.'
        elif kind in ('EXT','FILE_PENDING_FORMAT_CHECK'):
            with source.open('rb') as stream:prefix=stream.read(PROBE_BYTES)
            reason=('Empty input or zero-member TAR without a recognized image signature' if not prefix or not any(prefix)
                    else unsupported_image_message(source))
        if reason:failures.append({'input':name,'reason_code':'ANALYSIS_INPUT_ERROR','reason':reason})

    rpm = any((kind.startswith('RPM_') or kind=='REMOTE_RPM_REPOSITORY') for kind in inputs.values())
    checks = ['readelf'] if data['objective']=='EXPORT_SYMBOLS' else []
    if rpm:
        checks += ['rpm']+(['rpm2cpio'] if data['rpm_mode']=='payload' else [])
    if any(kind=='EXT' for kind in inputs.values()):checks += ['bwrap','debugfs','e2fsck']
    output = data['output']
    parent = next(p for p in (output,*output.parents) if p.is_dir())
    return {'schema':'tizen-compat-plan/1','status':'BLOCKED' if failures else 'READY_TO_ATTEMPT',
            'requested_objective':data['objective'],'mode':data['mode'],'rpm_mode':data['rpm_mode'],
            'inputs':inputs,'missing_inputs':missing,'input_failures':failures,'tools':tools,'missing_expected_tools':[t for t in checks if not tools[t]],
            'tool_failures':[dict(tool=t,reason_code='TOOL_UNAVAILABLE') for t in checks if not tools.get(t)],
            'output':str(output),'available_output_bytes':shutil.disk_usage(parent).free,
            'offline':not any(kind=='REMOTE_RPM_REPOSITORY' for kind in inputs.values()),'target_execution':False,
            'optional_stages':{'enhanced_index':'REQUESTED' if data.get('index_output') else 'NOT_REQUESTED'}}


def run(data, workflow_id=None):
    with engine_directory(data):
        effective=dict(data)
        remote=[side for side in ('baseline','candidate') if isinstance(data.get(side),str)]
        if remote:
            from compat.repository_download import acquire_many
            from compat.core import write_json
            config=load_config(data.get('engine_config'))
            from compat.progress import Progress
            observer=Progress(data['output'],workflow_id) if workflow_id else None
            work=(data.get('cache') or data['output'].parent/(data['output'].name+'-inputs')).resolve()
            acquired=acquire_many({side:data[side] for side in remote},work,config,progress=observer)
            for side,(local,source) in acquired.items():
                effective[side]=local
                config['analysis']['source_snapshots'][side]=source
            generated=work/'repository-engine.json';write_json(generated,config)
            effective['engine_config']=generated
        names = [name for name in PATHS if name in effective and name!='index_output']
        argv = [value for name in names for value in ('--'+('config' if name=='engine_config' else name.replace('_','-')),str(effective[name]))]
        argv += ['--mode',data['mode'],'--rpm-mode',data['rpm_mode'],'--objective',data['objective']]
        if 'changes' in data:argv+=['--changes',','.join(data['changes'])]
        if workflow_id:argv+=['--workflow-id',workflow_id]
        code = tizen_compat.main(argv)
    output = data['output']
    receipt = output/'run-summary.json'
    if code not in (0,1):
        return code
    summary = read_json(receipt, MAX_SUMMARY_JSON)
    if index := data.get('index_output'):
        try:
            if (output/'rpm-repository.json').is_file():
                from compat.repository_browser import build
            else:
                from compat.report_enhance import build
            build(output,index)
            stage = {'status':'COMPLETE','output':str(index)}
        except Exception as exc:
            from compat.exception_locations import frames,log
            stage = {'status':'FAILED','reason':'Optional index failed; inspect code locations.',
                     'reason_code':'OPTIONAL_INDEX_FAILED','exception_class':type(exc).__name__,'frames':frames(exc)}
            log(output,stage,'optional_index')
        except KeyboardInterrupt:
            stage = {'status':'INTERRUPTED','reason':'Optional index interrupted by operator.'}
        summary['optional_stages'] = {'enhanced_index': stage}
        save(output,summary)
    # The legacy entrypoint preserves its CI policy. The workflow also gates the requested objective.
    return 3 if summary['objective_completion']!='COMPLETE' else code


def argument_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command',required=True)
    for name in ('doctor','plan','run'):
        command = sub.add_parser(name,help={'doctor':'Inspect local tool availability','plan':'Preview input admission and requested work','run':'Run a configured comparison'}[name],description={'doctor':'Inspect local tools without analysis.','plan':'Preview inputs and blockers without running comparison.','run':'Run the configured collection and comparison.'}[name],epilog='Example: compat_workflow.py '+name+(' --config job.json' if name!='doctor' else ''))
        command.add_argument('--config',type=Path,required=name=='run')
        if name=='plan':
            for option in ('sources','baseline','candidate','output','work','engine-config'):
                command.add_argument('--'+option,type=Path)
    for name in ('status','summary'):
        command=sub.add_parser(name,help='Read '+name+' from an existing report',description='Read '+name+' without rerunning analysis.',epilog='Example: compat_workflow.py '+name+' --output reports/job')
        command.add_argument('--output',type=Path,required=True)
        if name=='summary':command.add_argument('--full',action='store_true',help='Print the complete run-summary JSON')
    batch_cmd = sub.add_parser('batch',help='Execute or resume one release plan',description='Execute or resume a release batch with one index.',epilog='Example: compat_workflow.py batch --plan plans/plan.json --output reports/batch')
    batch_cmd.add_argument('--plan',type=Path)
    batch_cmd.add_argument('--output',type=Path)
    batch_cmd.add_argument('--work',type=Path)
    batch_cmd.add_argument('--max-download-bytes',type=int)
    batch_cmd.add_argument('--resume',action='store_true')
    batch_cmd.add_argument('--engine-config',type=Path)
    batch_cmd.add_argument('--max-parallel',type=int,choices=[1],default=1)
    plan_cmd = sub.choices['plan']
    for command in (plan_cmd,batch_cmd):
        command.add_argument('--baseline-snapshot')
        command.add_argument('--candidate-snapshot')
        command.add_argument('--profiles')
    plan_cmd.add_argument('--export-sources',type=Path)
    return parser


def dispatch(args,parser):
    try:
        if args.command in ('plan','batch') and (args.baseline_snapshot or args.candidate_snapshot):
            from compat.snapshot import plan as snapshot_plan, batch as snapshot_batch
            if not args.baseline_snapshot or not args.work:
                parser.error('Snapshot input requires --baseline-snapshot and --work')
            if (args.command=='plan' and (args.sources or args.baseline or args.candidate or args.config)
                    or args.command=='batch' and (args.plan or not args.candidate_snapshot)):
                parser.error('Choose snapshot inputs or the existing local/source plan inputs')
            if args.command=='batch' and args.max_download_bytes is not None and args.max_download_bytes<0:
                parser.error('--max-download-bytes must be nonnegative')
            import time
            work = args.work.resolve()
            output = args.output or work/('snapshot-plan' if args.command=='plan' else 'snapshot-batch')
            config = load_config(args.engine_config)
            if args.command=='batch' and output.exists() and (output/'.snapshot-batch').exists() and not args.resume:
                raise InputError('Use --resume for the existing snapshot batch')
            planned = output if args.command=='plan' else work/'snapshot-plans'/str(time.time_ns())
            value = snapshot_plan(args.baseline_snapshot,args.candidate_snapshot,planned,work,config,args.profiles,
                                  args.export_sources if args.command=='plan' else None)
            if args.command=='plan':
                print((planned/'plan.md').read_text())
                return 0
            result = snapshot_batch(value,output,config,args.engine_config,args.max_download_bytes)
            print(json.dumps({key:result[key] for key in ('state','downloads','failed','download_bytes')}))
            from compat.release_batch import exit_code
            from compat.workflow_receipts import batch_summary
            batch_summary(output,result)
            return exit_code(result)
        if args.command=='batch':
            if not args.plan or not args.output:
                parser.error('batch requires --plan and --output, or explicit snapshot inputs')
            from compat.release_batch import batch
            result = batch(read_json(args.plan,MAX_SUMMARY_JSON),args.output,args.engine_config)
            print(json.dumps(result['totals']))
            from compat.release_batch import exit_code
            from compat.workflow_receipts import batch_summary
            batch_summary(args.output,result)
            return exit_code(result)
        if args.command=='plan' and not args.config:
            from compat.release_plan import create
            if not args.output or bool(args.sources)==bool(args.baseline or args.candidate):
                parser.error('plan requires --output and either --sources or both release folders')
            if args.sources:
                sources,base = read_json(args.sources),args.sources.resolve().parent
            elif args.baseline and args.candidate:
                sources,base = {'baseline':[str(args.baseline)],'candidate':[str(args.candidate)]},Path.cwd()
            else:
                parser.error('Both release folders are required')
            value = create(sources,args.output,base,args.work,args.engine_config)
        elif args.command in ('status','summary'):
            value = read_json(args.output/'run-summary.json', MAX_SUMMARY_JSON)
            if value.get('schema')!=SCHEMA:
                raise InputError('Unsupported run summary schema')
            if args.command=='status':
                from compat.workflow_receipts import status
                value=status(args.output)
        elif args.config is None:
            value = {'schema':'tizen-compat-doctor/1','tools':tool_state(load_config(None)),'offline':True}
        else:
            data = options(args.config)
            with engine_directory(data):
                config = load_config(data.get('engine_config'))
                tools = tool_state(config)
            if args.command=='run':
                if not all(config['report'][name] for name in ('html','json','csv','markdown')):
                    raise InputError('The workflow requires all standard report outputs. Use the legacy CLI for selective outputs.')
                return run(data,getattr(args,'workflow_id',None))
            value = plan(data,tools)
            if args.command=='doctor':
                value['schema']='tizen-compat-doctor/1'
        if args.command=='summary' and not args.full:
            from compat.report_front import compact_summary
            print(compact_summary(value,args.output));return 0
        print(json.dumps(value,ensure_ascii=False,indent=2))
        return 2 if value.get('status')=='BLOCKED' else 0
    except (OSError,ValueError,KeyError,RuntimeError) as exc:
        if (args.command=='batch' and args.baseline_snapshot and isinstance(exc,InputError)
                and str(exc)=='Snapshot directory inventory contains no profiles'):
            from compat.release_batch import batch
            destination=args.output or args.work/'snapshot-batch'
            try:
                batch({'schema':'tizen-release-plan/1','pairs':[]},destination,args.engine_config)
            except Exception as receipt_error:
                print(json.dumps(blocked_summary(None,'FAILED',receipt_error),ensure_ascii=False),file=sys.stderr)
            print(json.dumps(blocked_summary(None,'FAILED',exc),ensure_ascii=False),file=sys.stderr)
            return 3
        failure=blocked_summary(locals().get('data',{}).get('objective'),'FAILED',exc)
        if args.command=='run' and getattr(args,'workflow_output',None) is not None:
            save(args.workflow_output,failure)
            from compat.exception_locations import log
            log(args.workflow_output,failure['errors'][0],args.command)
        print(json.dumps(failure,ensure_ascii=False),file=sys.stderr)
        return 2


def main(argv=None):
    parser=argument_parser();args=parser.parse_args(argv)
    try:
        output=None
        if args.command=='run':output=options(args.config)['output']
        elif args.command=='batch':
            output=args.output or (args.work/'snapshot-batch' if args.work else None)
            if (output is not None and args.baseline_snapshot and (output/'.snapshot-batch').exists() and not args.resume):
                raise InputError('Use --resume for the existing snapshot batch')
        if output is not None:
            from compat.workflow_receipts import managed
            def work(attempt):
                args.workflow_id=attempt
                args.workflow_output=output
                return dispatch(args,parser)
            return managed(output,args.command,work)
        return dispatch(args,parser)
    except (OSError,ValueError,KeyError,RuntimeError) as exc:
        print(json.dumps(blocked_summary(None,'FAILED',exc),ensure_ascii=False),file=sys.stderr)
        return 3 if args.command=='batch' else 2


if __name__=='__main__':
    raise SystemExit(main())
