#!/usr/bin/env python3
"""Offline, count-only native validation using explicitly trusted host extractors."""
import argparse
import json
import os
from pathlib import Path
import sys
from contextlib import contextmanager


class Arguments(argparse.ArgumentParser):
    def error(self,message):self.exit(2,'Invalid validation arguments; use --help.\n')


def options(argv):
    parser=Arguments(prog='wp15_vd_validate',description=__doc__)
    for name in ('work','gcc-bootstrap','llvm-bootstrap','gcc-images','llvm-images','tool'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--workspace',type=Path,default=Path.cwd())
    parser.add_argument('--partition-layout',type=Path,help='JSON map of partition file names to verified virtual mounts')
    parser.add_argument('--preparation-config',type=Path,help='Optional JSON preparation overrides for reviewed format argument templates')
    parser.add_argument('--system-partition',default='pltf_t.img',help='System partition identity, checked against observed GPT/input records')
    parser.add_argument('--reference-system-report',type=Path,help='Optional independent earlier system-only report for count-only reason deltas')
    args=parser.parse_args(argv)
    workspace=args.workspace.resolve();work=args.work.absolute();resolved=work.resolve()
    local=workspace/'.local-work'
    if (not workspace.is_dir() or local.is_symlink() or resolved==local or not resolved.is_relative_to(local)
            or work!=resolved or any(p.is_symlink() for p in work.parents if p.is_relative_to(workspace))):
        raise ValueError('WORKSPACE_BOUNDARY')
    for key in ('gcc_bootstrap','llvm_bootstrap','gcc_images','llvm_images','tool'):
        path=getattr(args,key).resolve()
        if not path.is_dir() or path==work or path.is_relative_to(work) or work.is_relative_to(path):
            raise ValueError('INPUT_WORK_OVERLAP')
        setattr(args,key,path)
    for path in (args.partition_layout,args.preparation_config):
        if path and (not path.is_file() or path.is_symlink() or path.stat().st_size>256*1024):
            raise ValueError('CONFIGURATION_UNAVAILABLE')
    if args.reference_system_report:
        ref=args.reference_system_report.resolve()
        if not ref.is_dir() or work.is_relative_to(ref) or ref.is_relative_to(work):raise ValueError('REFERENCE_UNAVAILABLE')
        args.reference_system_report=ref
    if args.tool!=Path(__file__).resolve().parent.parent:
        raise ValueError('TOOL_IDENTITY_MISMATCH')
    args.work=work;args.workspace=workspace
    return args


def tree_rss(pid):
    """Sample live descendants only; do not mislabel child ru_maxrss as tree memory."""
    rows={};total=0
    for path in Path('/proc').glob('[0-9]*/stat'):
        try:
            tail=path.read_bytes().rsplit(b') ',1)[1].split();rows[int(path.parent.name)]=(int(tail[1]),int(tail[21])*os.sysconf('SC_PAGE_SIZE'))
        except (OSError,ValueError,IndexError):pass
    frontier=[pid];seen=set()
    while frontier:
        current=frontier.pop()
        if current in seen:continue
        seen.add(current);total+=rows.get(current,(0,0))[1]
        frontier.extend(child for child,(parent,_) in rows.items() if parent==current and child!=current)
    return total


@contextmanager
def sample_memory():
    import threading
    peak=[tree_rss(os.getpid())];stop=threading.Event()
    def watch():
        while not stop.wait(.2):peak[0]=max(peak[0],tree_rss(os.getpid()))
    thread=threading.Thread(target=watch,daemon=True);thread.start()
    try:yield peak
    finally:stop.set();thread.join()


def defaults(root):
    paths={}
    for kind,basename,args in (
        ('erofs','fsck.erofs',['--extract={output}','{input}']),
        ('vdfs','unpack.vdfs',['-o','{output}','-g','{input}']),
        ('squashfs','unsquashfs',['-no-progress','-no-xattrs','-d','{output}','{input}'])):
        found=[p for prefix in ('usr/bin','usr/sbin','bin','sbin') if (p:=root/prefix/basename).is_file()]
        if found:paths[kind]={'program':'/'+found[0].relative_to(root).as_posix(),'args':args,'preserves_mode':True}
    if 'vdfs' in paths:
        found=[p for prefix in ('usr/bin','usr/sbin','bin','sbin') if (p:=root/prefix/'info.vdfs').is_file()]
        if found:paths['vdfs']['listing']={'program':'/'+found[0].relative_to(root).as_posix(),'args':['{input}'],'parser':'vdfs-info'}
    return paths


def reference_counts(root):
    """Read compact aggregates, or stream legacy CSV; never load results/manifests."""
    import csv
    import re
    from collections import Counter
    from compat.core import hash_file
    summary=root/'run-summary.json'
    if summary.is_symlink() or not summary.is_file() or summary.stat().st_size>128*1024**2:
        raise ValueError('REFERENCE_UNREADABLE')
    before=hash_file(summary);value=json.loads(summary.read_text())
    if value.get('schema')!='tizen-compat-summary/1':raise ValueError('REFERENCE_INVALID')
    counts=value.get('incompatible_by_reason');proof={'summary_sha256':before,'scope':'OPERATOR_SELECTED_REFERENCE'}
    if not isinstance(counts,dict):
        counts=Counter();csv_path=root/'findings.csv'
        if csv_path.is_symlink() or not csv_path.is_file():raise ValueError('REFERENCE_UNREADABLE')
        before_csv=hash_file(csv_path)
        with csv_path.open(newline='') as stream:
            for row in csv.DictReader(stream):
                if row['status']=='INCOMPATIBLE':counts[row.get('reason_code') or 'UNSPECIFIED']+=1
        if hash_file(csv_path)!=before_csv:raise ValueError('REFERENCE_CHANGED')
        proof['findings_sha256']=before_csv
    if (any(not re.fullmatch('[A-Z][A-Z0-9_]*',k) or type(v) is not int or v<0 for k,v in counts.items())
            or hash_file(summary)!=before):raise ValueError('REFERENCE_INVALID')
    return dict(counts),proof


def execute(args):
    import fcntl
    import tempfile
    import time
    import traceback
    from compat.core import Tools,hash_file,load_config,atomic_output,digest,canonical
    from compat.assembly import prepare_assembled,resume,plan_identity
    from compat.preparation import MANIFEST,METADATA,identity,prepared_input
    from compat.trusted_extractor import inventory

    def write_json(path,value):
        with atomic_output(path,'w',encoding='utf-8') as stream:
            json.dump(value,stream,indent=2,sort_keys=True);stream.write('\n')

    work=args.work
    # Refuse an unrelated occupied directory before creating logs or caches.
    if work.exists() and any(work.iterdir()) and not (work/'kit-state.json').is_file():raise ValueError('WORK_OCCUPIED')
    reserved=('home','tmp','cache','logs','baseline-tools','candidate-tools','baseline-assembled','candidate-assembled',
              'baseline-system','candidate-system','report-system','report-assembled','kit-state.json','.kit-lock')
    if any((work/name).is_symlink() for name in reserved):raise ValueError('WORK_SYMLINK')
    for name in ('home','tmp','cache','logs','baseline-tools','candidate-tools'):
        directory=work/name
        if directory.exists():
            for p in directory.rglob('*'):
                if p.is_symlink() or p.is_file() and p.stat().st_nlink!=1:raise ValueError('WORK_SYMLINK')
    work.mkdir(parents=True,exist_ok=True,mode=0o700);work.chmod(0o700)
    for name in ('home','tmp','cache','logs'):(work/name).mkdir(exist_ok=True,mode=0o700)
    os.environ.update(HOME=str(work/'home'),TMPDIR=str(work/'tmp'),XDG_CACHE_HOME=str(work/'cache'),PYTHONDONTWRITEBYTECODE='1')
    tempfile.tempdir=str(work/'tmp')
    from uuid import uuid4
    attempt_logs=work/'logs'/uuid4().hex;attempt_logs.mkdir(mode=0o700)
    fd=os.open(work/'.kit-lock',os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'r+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        layout=json.loads(args.partition_layout.read_bytes()) if args.partition_layout else {}
        custom=json.loads(args.preparation_config.read_bytes()) if args.preparation_config else {}
        if not isinstance(custom,dict) or set(custom)-{'formats','analysis'}:raise ValueError('CONFIGURATION_INVALID')
        records={};configs={};pins={};engine_values={}
        for side,root,images in (('baseline',args.gcc_bootstrap,args.gcc_images),('candidate',args.llvm_bootstrap,args.llvm_images)):
            config=load_config(None)
            config['analysis'].update(custom.get('analysis',{}));config['analysis'].update(workers=1,header_checks=False)
            config['runtime'].update(enabled=False,authorized=False)
            config['cross_compilation']['enabled']=False
            config['comparison'].update(baseline_name='baseline',candidate_name='candidate')
            config['preparation'].update(system_partition=args.system_partition,partition_layout=layout,
                trusted_extractor={'enabled':True,'root':str(root),'formats':custom.get('formats',defaults(root))})
            from compat.core import validate_config
            validate_config(config)
            config_path=work/(side+'-engine.json');engine_values[side]=config
            configs[side]=config_path;pins[side]=plan_identity(images,Tools(work/(side+'-tools'),config))
        state=work/'kit-state.json'
        plan={'schema':'tizen-native-validation/1','inputs':pins,'tool_scripts':identity(args.tool/'scripts',load_config(None)),
              'tool_version_sha256':hash_file(args.tool/'VERSION'),
              'engine_sha256':{s:digest(canonical(c).encode()) for s,c in engine_values.items()}}
        reference=None
        if args.reference_system_report:
            reference=reference_counts(args.reference_system_report)
            plan['reference_system_report']=reference[1]
        if state.exists():
            if state.is_symlink() or json.loads(state.read_text())!=plan:raise ValueError('RESUME_IDENTITY_MISMATCH')
        else:write_json(state,plan)
        for side,config in engine_values.items():
            path=configs[side]
            if path.exists():
                if path.is_symlink() or json.loads(path.read_text())!=config:raise ValueError('RESUME_CONFIGURATION_MISMATCH')
            else:write_json(path,config)

        measurement_file=work/'measurements.json'
        if measurement_file.is_symlink() or measurement_file.exists() and measurement_file.stat().st_size>1024**2:
            raise ValueError('MEASUREMENT_RECORD_INVALID')
        measurements=json.loads(measurement_file.read_text()) if measurement_file.is_file() else []
        if not isinstance(measurements,list):raise ValueError('MEASUREMENT_RECORD_INVALID')
        def command(name,argv):
            import shutil
            bwrap=shutil.which('bwrap')
            if not bwrap:raise ValueError('SANDBOX_UNAVAILABLE')
            argv=[bwrap,'--unshare-all','--die-with-parent','--cap-drop','ALL','--ro-bind','/','/',
                '--dev','/dev','--proc','/proc','--bind',str(work),str(work),'--chdir',str(work),'--',*argv]
            start=time.monotonic();peak=[0]
            # capture_bounded enforces the wall/log limit and reaps the local process group.
            # Its guard has no child PID API; observe children of this kit process and label sampling.
            def guard():peak[0]=max(peak[0],tree_rss(os.getpid()));return True
            log=attempt_logs/(name+'.log')
            with log.open('wb') as out,tempfile.TemporaryFile(dir=work/'tmp') as err:
                code,error,cleanup=Tools.capture_bounded(argv,os.environ.copy(),out,err,24*3600,16*1024**2,work,keep_running=guard)
                err.seek(0)
                with (attempt_logs/(name+'.stderr.log')).open('wb') as saved:shutil.copyfileobj(err,saved)
            row={'stage':name,'exit_code':3 if error or cleanup!='VERIFIED' else code,
                'wall_seconds':round(time.monotonic()-start,3),'sampled_process_tree_peak_rss_bytes':peak[0],
                'memory_measurement':'kit_and_descendants_sampled','local_cleanup':cleanup,'error':error}
            measurements.append(row);write_json(work/'measurements.json',measurements)
            print(json.dumps(row),flush=True)
            if error=='interrupted':raise KeyboardInterrupt
            return row['exit_code']

        if command('doctor',[sys.executable,'-B',str(args.tool/'scripts/compat_workflow.py'),'doctor']):raise ValueError('DOCTOR_FAILED')
        for side,images in (('baseline',args.gcc_images),('candidate',args.llvm_images)):
            config=load_config(configs[side]);out=work/(side+'-assembled');tools=Tools(work/(side+'-tools'),config)
            if (out/MANIFEST).is_file():record=resume(images,out,tools);reused=True
            else:
                start=time.monotonic()
                try:
                    with sample_memory() as peak:record=prepare_assembled(images,out,tools)
                finally:tools.flush()
                measurements.append({'stage':side+'-preparation','wall_seconds':round(time.monotonic()-start,3),
                    'sampled_process_tree_peak_rss_bytes':peak[0],'memory_measurement':'kit_and_descendants_sampled'})
                reused=False
            records[side]=record
            print(json.dumps({'side':side,'preparation_status':record['status'],'reused':reused}),flush=True)
            for ordinal,part in enumerate(record['partitions']):
                print(json.dumps({'side':side,'partition':ordinal,'format':part['format'],'files':part.get('files'),
                    'bytes':part.get('bytes'),'mount':'rootfs:'+part['mount_point'] if part.get('mount_point') else None,
                    'extraction_status':part['status'],'assembly_status':part['assembly_status'],
                    'reason_code':part.get('reason_code')}),flush=True)
            # A separate system-only prepared view reuses extracted bytes, not another extraction.
            system=next(p for p in record['partitions'] if p['mount_point']=='/')
            dest=work/(side+'-system')
            if not dest.exists() and system['status']=='EXTRACTED':
                import shutil
                source=out/system['work']/'extraction/rootfs';dest.mkdir()
                shutil.copytree(source,dest/'rootfs',symlinks=True)
                shutil.copyfile(out/system['work']/'metadata.json',dest/METADATA)
                scoped={'schema':record['schema'],'status':'READY','source':record['source'],
                    'coverage':{'scope':'runtime-rootfs','complete':True,'evidence_scope':system['evidence_scope'],
                        'scope_note':'Explicit system partition only; other product/data partitions excluded'},
                    'output':{'root':'rootfs','image_format':'tar','identity':identity(dest/'rootfs',config),
                        'metadata_sha256':hash_file(dest/METADATA)}}
                write_json(dest/MANIFEST,scoped)
            if dest.exists():prepared_input(dest,config)
        results={};exits=[]
        for scope,suffix in (('SYSTEM_ONLY','system'),('SYSTEM_PRODUCT_DATA','assembled')):
            if not all((work/(side+'-'+suffix)/MANIFEST).is_file() and (suffix!='assembled' or records[side]['status']=='READY')
                       for side in records):
                results[scope]={'status':'NOT_EXECUTED','reason_code':'ROOTFS_INCOMPLETE'};exits.append(3)
                print(json.dumps({'scope':scope,**results[scope]}),flush=True);continue
            output=work/('report-'+suffix);summary=output/'run-summary.json'
            job={'baseline':str(work/('baseline-'+suffix)),'candidate':str(work/('candidate-'+suffix)),
                'output':str(output),'engine_config':str(configs['baseline']),'mode':'static','objective':'STATIC_REPORT'}
            job_path=work/('job-'+suffix+'.json');write_json(job_path,job)
            if summary.exists():
                from compat.workflow_receipts import status
                receipt=status(output)
                if receipt.get('end_state') not in ('COMPLETE','PARTIAL'):raise ValueError('REPORT_NOT_REUSABLE')
                code=receipt['exit']['code']
            else:code=command('compare-'+suffix,[sys.executable,'-B',str(args.tool/'scripts/compat_workflow.py'),'run','--config',str(job_path)])
            exits.append(code)
            if not summary.is_file():raise ValueError('REPORT_SUMMARY_MISSING')
            if summary.is_symlink() or summary.stat().st_size>128*1024**2:raise ValueError('SUMMARY_LIMIT')
            value=json.loads(summary.read_text());stats=value.get('statistics',{})
            # No image names/paths/IDs: fixed counters, reviewed reason codes and virtual mounts only.
            public={'scope':scope,'report_status':value.get('report_status'),'objective_completion':value.get('objective_completion'),
                'elf_counts':{s:stats.get(s,{}).get('elf_observed') for s in records},
                'incompatible_by_reason':value.get('incompatible_by_reason',{}),
                'requirements':{k:stats.get('requirements',{}).get(k,{}) for k in ('by_kind','by_reason')},
                'review_groups':value.get('review',{}).get('groups_required'),
                'resources':{'runtime_totals':value.get('resource',{}).get('totals',{}).get('runtime',{}),
                             'package_totals':value.get('resource',{}).get('package_totals',{})},
                'export_coverage':{s:stats.get(s,{}).get('export_coverage',{}) for s in records},
                'malformed_elf_files':{s:stats.get(s,{}).get('malformed_elf_files',0) for s in records},
                'requested_checks':{k:value.get('checks',{}).get(k,{}).get('status') for k in ('export_inventory','collectors','lexical_headers')},
                'execution':value.get('execution',{}),'exit_code':code,'summary_sha256':hash_file(summary)}
            public['wall_seconds']=value.get('wall_seconds')
            metric=next((m for m in reversed(measurements) if isinstance(m,dict) and m.get('stage')=='compare-'+suffix),{})
            peak=metric.get('sampled_process_tree_peak_rss_bytes')
            public['sampled_process_tree_peak_rss_bytes']=peak if type(peak) is int else None
            public['unique_content_export_coverage_percent']={}
            for side in records:
                measured=public['export_coverage'][side].get('unique_content',{})
                public['unique_content_export_coverage_percent'][side]=(round(100*measured['complete']/measured['applicable'],2)
                    if measured.get('applicable') else None)
            if scope=='SYSTEM_ONLY':
                if reference:
                    before,proof=reference;after=public['incompatible_by_reason']
                    public['incompatible_reason_delta']={'status':'OBSERVED_COUNTS',**proof,
                        'by_reason':{code:after.get(code,0)-before.get(code,0) for code in sorted(before.keys()|after.keys())},
                        'component_attribution':'NOT_VERIFIED'}
                else:public['incompatible_reason_delta']={'status':'NOT_REQUESTED','reason_code':'REFERENCE_REPORT_NOT_SUPPLIED'}
            public['requirements']['by_reason'].setdefault('ALSO_UNSATISFIED_IN_BASELINE',0)
            results[scope]=public;print(json.dumps(public,sort_keys=True),flush=True)
        write_json(work/'validation-summary.json',{'schema':'tizen-native-validation-results/1','comparisons':results,'measurements':measurements})
        print('validation_summary_sha256 '+hash_file(work/'validation-summary.json'),flush=True)
        return 3 if 3 in exits else 1 if 1 in exits else 0


def main(argv=None):
    args=None
    try:
        args=options(argv)
        return execute(args)
    except KeyboardInterrupt:
        print('validation_interrupted',file=sys.stderr)
        return 130
    except Exception as exc:
        # Raw exception content may include native identities. Keep it private after admission.
        logs=args.work/'logs' if args else None
        if logs and logs.is_dir() and not logs.is_symlink() and logs.resolve().is_relative_to(args.work):
            import traceback
            import uuid
            with (logs/('validation-error-'+uuid.uuid4().hex+'.log')).open('x') as stream:
                stream.write(traceback.format_exc()[:128*1024])
        import re
        code=getattr(exc,'code',exc.args[0] if exc.args else '')
        if not isinstance(code,str) or not re.fullmatch('[A-Z][A-Z0-9_]+',code):code='VALIDATION_INCOMPLETE'
        print('validation_blocked '+code+' '+type(exc).__name__,file=sys.stderr)
        return 3


if __name__=='__main__':raise SystemExit(main())
