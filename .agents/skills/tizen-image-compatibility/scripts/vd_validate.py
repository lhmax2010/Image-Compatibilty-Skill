#!/usr/bin/env python3
"""Offline, count-only native validation using explicitly trusted host extractors."""
import argparse
import csv
import json
import os
from pathlib import Path
import sys
from collections import Counter
from contextlib import contextmanager
from compat.report_io import csv_reader


class Arguments(argparse.ArgumentParser):
    def error(self,message):self.exit(2,'Invalid validation arguments; use --help.\n')


def options(argv, *, admit=None):
    parser=Arguments(prog='wp15_vd_validate',description=__doc__)
    for name in ('work','gcc-bootstrap','llvm-bootstrap','gcc-images','llvm-images','tool'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--workspace',type=Path,default=Path.cwd())
    parser.add_argument('--partition-layout',type=Path,help='JSON map of partition file names to verified virtual mounts')
    parser.add_argument('--preparation-config',type=Path,help='Optional JSON preparation overrides for reviewed format argument templates')
    parser.add_argument('--system-partition',default='pltf_t.img',help='System partition identity, checked against observed GPT/input records')
    parser.add_argument('--reference-system-report',type=Path,help='Optional independent earlier system-only report for count-only reason deltas')
    parser.add_argument('--optional-partition',action='append',help='Absent input allowed; default: prd_t.img. Provided failures still block.')
    args=parser.parse_args(argv)
    workspace=args.workspace.resolve();work=args.work.absolute();resolved=work.resolve()
    local=workspace/'.local-work'
    if (not workspace.is_dir() or local.is_symlink() or resolved==local or not resolved.is_relative_to(local)
            or work!=resolved or any(p.is_symlink() for p in work.parents if p.is_relative_to(workspace))):
        raise ValueError('WORKSPACE_BOUNDARY')
    for key in ('gcc_bootstrap','llvm_bootstrap','gcc_images','llvm_images','tool'):
        path=getattr(args,key).resolve()
        if path==work or path.is_relative_to(work) or work.is_relative_to(path):
            raise ValueError('INPUT_WORK_OVERLAP')
        setattr(args,key,path)
    args.work=work;args.workspace=workspace
    if admit:admit(args)
    for key in ('gcc_bootstrap','llvm_bootstrap','gcc_images','llvm_images','tool'):
        if not getattr(args,key).is_dir():raise ValueError('INPUT_UNAVAILABLE')
    for path in (args.partition_layout,args.preparation_config):
        if path and (not path.is_file() or path.is_symlink() or path.stat().st_size>256*1024):
            raise ValueError('CONFIGURATION_UNAVAILABLE')
    if args.tool!=Path(__file__).resolve().parent.parent:
        raise ValueError('TOOL_IDENTITY_MISMATCH')
    return args


@contextmanager
def admitted_work(args):
    """Own and lock output before any fallible input/configuration work."""
    import fcntl
    import stat
    from compat.core import atomic_output,canonical,digest
    work=args.work;marker=work/'.native-validation'
    identity={'schema':'tizen-native-validation-work/1','identity':digest(canonical([str(args.workspace),str(work)]).encode())}
    def regular(path):
        if path.exists() or path.is_symlink():
            st=path.lstat()
            if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_uid!=os.getuid():raise ValueError('WORK_SYMLINK')
    for leaf in (marker,work/'.kit-lock',work/'kit-state.json',work/'validation-receipt.json'):regular(leaf)
    owned=marker.is_file() and marker.stat().st_size<=4096 and json.loads(marker.read_text())==identity
    if work.exists() and any(work.iterdir()) and not owned and not (work/'kit-state.json').is_file():raise ValueError('WORK_OCCUPIED')
    for name in ('home','tmp','cache','logs','receipts','baseline-tools','candidate-tools','baseline-assembled','candidate-assembled',
                 'baseline-system','candidate-system','report-system','report-assembled'):
        if (work/name).is_symlink():raise ValueError('WORK_SYMLINK')
    for name in ('home','tmp','cache','logs','receipts','baseline-tools','candidate-tools'):
        directory=work/name
        if directory.exists():
            for p in directory.rglob('*'):
                if p.is_symlink() or p.is_file() and p.stat().st_nlink!=1:raise ValueError('WORK_SYMLINK')
    work.mkdir(parents=True,exist_ok=True,mode=0o700);work.chmod(0o700)
    fd=os.open(work/'.kit-lock',os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'r+') as lock:
        regular(work/'.kit-lock');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with atomic_output(marker,'w',encoding='utf-8') as stream:json.dump(identity,stream)
        (work/'receipts').mkdir(exist_ok=True,mode=0o700)
        yield


def receipt(args,code,reason,end_state,started):
    import time
    from compat.core import atomic_output
    value={'schema':'tizen-native-validation-receipt/1','attempt_id':args._attempt_id,
        'exit_code':code,'stage_reached':args._stage,'reason_code':reason,'end_state':end_state,
        'wall_seconds':round(time.monotonic()-started,3),'reference_status':getattr(args,'_reference_status','NOT_VERIFIED'),
        'failure':getattr(args,'_failure',None)}
    relative='receipts/'+args._attempt_id+'.json'
    for path in (args.work/relative,args.work/'validation-receipt.json'):
        with atomic_output(path,'w',encoding='utf-8') as stream:json.dump(value,stream,sort_keys=True);stream.write('\n')
    return relative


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
    for kind,basenames,args in (
        ('erofs',('fsck.erofs',),['--extract={output}','{input}']),
        ('vdfs',('unpack.vdfs4','unpack.vdfs'),['-o','{output}','{input}']),
        ('squashfs',('unsquashfs',),['-no-progress','-no-xattrs','-d','{output}','{input}'])):
        found=[p for prefix in ('usr/bin','usr/sbin','bin','sbin') for basename in basenames if (p:=root/prefix/basename).is_file()]
        if found:paths[kind]={'program':'/'+found[0].relative_to(root).as_posix(),'args':args,'preserves_mode':kind!='vdfs'}
        if kind=='vdfs' and found:paths[kind]['version_args']=[]
    if 'vdfs' in paths:
        found=[p for prefix in ('usr/bin','usr/sbin','bin','sbin') if (p:=root/prefix/'info.vdfs').is_file()]
        if found:paths['vdfs']['listing']={'program':'/'+found[0].relative_to(root).as_posix(),'args':['{input}'],'parser':'vdfs-info'}
    return paths


def reference_counts(root):
    """Read compact aggregates, or stream legacy CSV; never load results/manifests."""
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
            for row in csv_reader(stream):
                if row['status']=='INCOMPATIBLE':counts[row.get('reason_code') or 'UNSPECIFIED']+=1
        if hash_file(csv_path)!=before_csv:raise ValueError('REFERENCE_CHANGED')
        proof['findings_sha256']=before_csv
    if (any(not re.fullmatch('[A-Z][A-Z0-9_]*',k) or type(v) is not int or v<0 for k,v in counts.items())
            or hash_file(summary)!=before):raise ValueError('REFERENCE_INVALID')
    return dict(counts),proof


def optional_reference(root,work):
    if root is None:return {'reference_status':'NOT_REQUESTED','reason_code':'REFERENCE_REPORT_NOT_SUPPLIED'}
    try:
        resolved=root.resolve()
        if root.is_symlink() or not resolved.is_dir() or resolved.is_relative_to(work) or work.is_relative_to(resolved):
            raise ValueError('REFERENCE_UNAVAILABLE')
        counts,proof=reference_counts(resolved)
        return {'reference_status':'AVAILABLE','reason_code':'REFERENCE_READ','counts':counts,**proof}
    except Exception as exc:
        code=exc.args[0] if isinstance(exc,ValueError) and exc.args else ''
        if code not in ('REFERENCE_UNAVAILABLE','REFERENCE_UNREADABLE','REFERENCE_INVALID','REFERENCE_CHANGED'):
            code='REFERENCE_CSV_INVALID' if isinstance(exc,csv.Error) else 'REFERENCE_UNREADABLE'
        return {'reference_status':'UNAVAILABLE','reason_code':code,'exception_class':type(exc).__name__}


def listing_projection(value):
    """Only fixed counters/enums; never publish tool text, paths or identities."""
    if not isinstance(value,dict):value={}
    result={key:value.get(key) if type(value.get(key)) is int and value[key]>=0 else None
            for key in ('files','folders','image_inodes','bytes','observed_regular_files','observed_directories','observed_bytes')}
    enums={'status':{'COMPLETE','UNKNOWN','UNAVAILABLE'},'bytes_status':{'MEASURED','NOT_PROVIDED'},
           'count_basis':{'REGULAR_FILES','ENTRIES','UNDETERMINED'},
           'count_basis_matched':{'REGULAR_PATHS','NON_DIRECTORY_PATHS','NON_DIRECTORY_UNIQUE_INODES'},
           'folder_count_rule':{'ROOT_INCLUDED','ROOT_EXCLUDED','NOT_PROVIDED'}}
    for key,allowed in enums.items():result[key]=value.get(key) if isinstance(value.get(key),str) and value[key] in allowed else None
    result['inventory_match']=value.get('inventory_match') if type(value.get('inventory_match')) is bool else None
    observed=value.get('observed_counts',{})
    result['observed_counts']={k:observed[k] for k in ('REGULAR_PATHS','NON_DIRECTORY_PATHS','NON_DIRECTORY_UNIQUE_INODES')
        if isinstance(observed,dict) and type(observed.get(k)) is int and observed[k]>=0}
    return result


def partition_message(part):
    code=part.get('reason_code')
    return {'EXTRACTOR_ROOT_OVERLAP':'Bootstrap, image and work storage overlap.',
        'EXTRACTOR_ROOT_UNAVAILABLE':'Bootstrap root is unavailable.',
        'EXTRACTOR_ROOT_NO_TMP':'Bootstrap temporary mount point is unavailable.',
        'ASSEMBLY_ENTRY_FAILURE':'Some private entries could not be read or copied.',
        'EXTRACTOR_ENTRY_UNREADABLE':'Some extracted entries could not be made owner-readable.',
        'OPTIONAL_PARTITION_NOT_PROVIDED':'Optional partition input was not provided.'}.get(code,
            'Partition extraction failed; inspect private extractor evidence.' if part.get('status')=='FAILED' else None)


def execute(args):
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
    for name in ('home','tmp','cache','logs'):(work/name).mkdir(exist_ok=True,mode=0o700)
    os.environ.update(HOME=str(work/'home'),TMPDIR=str(work/'tmp'),XDG_CACHE_HOME=str(work/'cache'),PYTHONDONTWRITEBYTECODE='1')
    tempfile.tempdir=str(work/'tmp')
    from uuid import uuid4
    attempt_logs=work/'logs'/uuid4().hex;attempt_logs.mkdir(mode=0o700)
    args._stage='CONFIGURATION'
    layout_sha=hash_file(args.partition_layout) if args.partition_layout else None
    layout=json.loads(args.partition_layout.read_bytes()) if args.partition_layout else {}
    if args.partition_layout and hash_file(args.partition_layout)!=layout_sha:raise ValueError('CONFIGURATION_CHANGED')
    custom=json.loads(args.preparation_config.read_bytes()) if args.preparation_config else {}
    if not isinstance(custom,dict) or set(custom)-{'formats','analysis'}:raise ValueError('CONFIGURATION_INVALID')
    records={};configs={};pins={};engine_values={}
    args._stage='PLAN_IDENTITY'
    for side,root,images in (('baseline',args.gcc_bootstrap,args.gcc_images),('candidate',args.llvm_bootstrap,args.llvm_images)):
        config=load_config(None)
        config['analysis'].update(custom.get('analysis',{}));config['analysis'].update(workers=1,header_checks=False)
        config['runtime'].update(enabled=False,authorized=False)
        config['cross_compilation']['enabled']=False
        config['comparison'].update(baseline_name='baseline',candidate_name='candidate')
        config['preparation'].update(system_partition=args.system_partition,partition_layout=layout,partition_layout_sha256=layout_sha or '',
            optional_partitions=args.optional_partition or ['prd_t.img'],
            trusted_extractor={'enabled':True,'root':str(root),'formats':custom.get('formats',defaults(root))})
        from compat.core import validate_config
        validate_config(config)
        config_path=work/(side+'-engine.json');engine_values[side]=config
        configs[side]=config_path;pins[side]=plan_identity(images,Tools(work/(side+'-tools'),config))
    state=work/'kit-state.json'
    plan={'schema':'tizen-native-validation/1','inputs':pins,'tool_scripts':identity(args.tool/'scripts',load_config(None)),
          'tool_version_sha256':hash_file(args.tool/'VERSION'),
          'engine_sha256':{s:digest(canonical(c).encode()) for s,c in engine_values.items()}}
    args._stage='REFERENCE_READ'
    reference=optional_reference(args.reference_system_report,work)
    args._reference_status=reference['reference_status']
    write_json(attempt_logs/'reference-status.json',reference)
    print(json.dumps({k:v for k,v in reference.items() if k not in ('counts',)}),flush=True)
    args._stage='RESUME_VALIDATION'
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

    args._stage='DOCTOR'
    if command('doctor',[sys.executable,'-B',str(args.tool/'scripts/compat_workflow.py'),'doctor']):raise ValueError('DOCTOR_FAILED')
    for side,images in (('baseline',args.gcc_images),('candidate',args.llvm_images)):
        args._stage='PREPARE_'+side.upper()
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
            metadata_fields=('uid_gid_mode','xattrs','acl','smack')
            if (part.get('metadata_loss') or {}).get('xattr_restore')=='SUPPRESSED_BY_SANDBOX':metadata_fields+=('file_capabilities',)
            print(json.dumps({'side':side,'partition':ordinal,'format':part['format'],'files':part.get('files'),
                'bytes':part.get('bytes'),'mount':'rootfs:'+part['mount_point'] if part.get('mount_point') else None,
                'extraction_status':part['status'],'assembly_status':part['assembly_status'],
                'reason_code':part.get('reason_code'),
                'message':partition_message(part),'stage':part.get('extractor',{}).get('stage',part.get('failure_stage')),
                'extractor_diagnostics':part.get('extractor',{}).get('diagnostics',[]),
                'metadata_loss':part.get('metadata_loss'),
                'listing':listing_projection(part.get('extractor',{}).get('listing',{})),
                'metadata_availability':{k:part.get('evidence_scope',{}).get(k,'UNKNOWN') for k in metadata_fields},
                'entry_failure_counts':dict(Counter(e['reason_code'] for e in part.get('entry_errors',[]))),
                'layout_source':part.get('layout_source'),
                'layout_file_sha256':part.get('layout_file_sha256')}),flush=True)
        # A separate system-only prepared view reuses extracted bytes, not another extraction.
        system=next(p for p in record['partitions'] if p['mount_point']=='/')
        dest=work/(side+'-system')
        if not dest.exists() and system['status'] in ('EXTRACTED','EXTRACTED_WITH_METADATA_LOSS'):
            import shutil
            from compat.assembly import _copy_tree
            source=out/system['work']/'extraction/rootfs';dest.mkdir()
            copy_errors=_copy_tree(source,dest/'rootfs')
            shutil.copyfile(out/system['work']/'metadata.json',dest/METADATA)
            scoped={'schema':record['schema'],'status':'PARTIAL' if copy_errors else 'READY','source':record['source'],
                'entry_errors':copy_errors,
                'coverage':{'scope':'runtime-rootfs','complete':not copy_errors,'evidence_scope':system['evidence_scope'],
                    'scope_note':'Explicit system partition only; other product/data partitions excluded'},
                'output':{'root':'rootfs','image_format':'tar','identity':identity(dest/'rootfs',config),
                    'metadata_sha256':hash_file(dest/METADATA)}}
            from compat.assembly import layout_summary
            if system.get('metadata_loss'):scoped['metadata_loss']=system['metadata_loss']
            scoped['layout_provenance']=layout_summary([m for m in record.get('layout_provenance',{}).get('mounts',[]) if m['mount_point']=='/'])
            write_json(dest/MANIFEST,scoped)
        if (dest/MANIFEST).is_file() and json.loads((dest/MANIFEST).read_text()).get('status')=='READY':prepared_input(dest,config)
    results={};exits=[]
    for scope,suffix in (('SYSTEM_ONLY','system'),('SYSTEM_PRODUCT_DATA','assembled')):
        args._stage='COMPARE_'+scope
        if not all((path:=work/(side+'-'+suffix)/MANIFEST).is_file() and json.loads(path.read_text()).get('status')=='READY'
                   and (suffix!='assembled' or records[side]['status']=='READY')
                   for side in records):
            results[scope]={'status':'NOT_EXECUTED','reason_code':'ROOTFS_INCOMPLETE'};exits.append(3);args._reason='ROOTFS_INCOMPLETE'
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
            'guarded_findings':value.get('guarded_findings',{}),
            'objects_with_incomplete_inventory':value.get('objects_with_incomplete_inventory',{}),
            'requirements':{k:stats.get('requirements',{}).get(k,{}) for k in ('by_kind','by_reason')},
            'review_groups':value.get('review',{}).get('groups_required'),
            'resources':{'runtime_totals':value.get('resource',{}).get('totals',{}).get('runtime',{}),
                         'package_totals':value.get('resource',{}).get('package_totals',{})},
            'export_coverage':{s:stats.get(s,{}).get('export_coverage',{}) for s in records},
            'malformed_elf_files':{s:stats.get(s,{}).get('malformed_elf_files',0) for s in records},
            'requested_checks':{k:value.get('checks',{}).get(k,{}).get('status') for k in ('export_inventory','collectors','lexical_headers')},
            'layout_provenance':{s:{k:v for k,v in value.get('layout_provenance',{}).get(s,{}).items() if k!='mounts'} for s in records},
            'extraction_metadata':value.get('extraction_metadata',{}),
            'execution':value.get('execution',{}),'coverage':value.get('coverage',{}),'reference_status':reference['reference_status'],
            'reference_reason_code':reference['reason_code'],'exit_code':code,'summary_sha256':hash_file(summary)}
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
            if reference['reference_status']=='AVAILABLE':
                from compat.validation_reference import attribute
                transitions=attribute(args.reference_system_report.resolve(),output,work)
                before=reference['counts'];proof={k:v for k,v in reference.items() if k not in ('counts',)};after=public['incompatible_by_reason']
                public['incompatible_reason_delta']={'status':'OBSERVED_COUNTS',**proof,
                    'by_reason':{code:after.get(code,0)-before.get(code,0) for code in sorted(before.keys()|after.keys())},
                    'component_attribution':transitions['component_attribution'],'finding_transitions':transitions}
            else:public['incompatible_reason_delta']={'status':reference['reference_status'],'reason_code':reference['reason_code'],
                'component_attribution':'PARTIAL' if args.reference_system_report else 'NOT_REQUESTED'}
        public['requirements']['by_reason'].setdefault('ALSO_UNSATISFIED_IN_BASELINE',0)
        results[scope]=public;print(json.dumps(public,sort_keys=True),flush=True)
    args._stage='FINALIZE'
    write_json(work/'validation-summary.json',{'schema':'tizen-native-validation-results/1','reference_status':reference['reference_status'],
        'reference_reason_code':reference['reason_code'],'comparisons':results,'measurements':measurements})
    print('validation_summary_sha256 '+hash_file(work/'validation-summary.json'),flush=True)
    return 3 if 3 in exits else 1 if 1 in exits else 0


def main(argv=None):
    from contextlib import ExitStack
    import re
    import time
    from uuid import uuid4
    args=None;stack=ExitStack();started=time.monotonic();code=3;reason='VALIDATION_INCOMPLETE';end_state='FAILED'
    def admit(parsed):
        nonlocal args
        stack.enter_context(admitted_work(parsed));args=parsed
        args._attempt_id=uuid4().hex;args._stage='INPUT_VALIDATION'
        receipt(args,None,'RUNNING','RUNNING',started)
    try:
        args=options(argv,admit=admit)
        args._stage='EXECUTION'
        code=execute(args)
        reason=getattr(args,'_reason','ANALYSIS_PARTIAL' if code==3 else 'FINDINGS_GATE_FAILED' if code==1 else 'COMPLETED')
        end_state='PARTIAL' if code==3 else 'COMPLETE'
        if code==3:
            args._failure={'stage':args._stage,'exception_class':None,'reason_code':reason,'message':'Requested validation evidence is incomplete.'}
            print(json.dumps({'validation_failure':args._failure}),file=sys.stderr)
    except SystemExit as exc:
        code=exc.code if type(exc.code) is int else 2;reason='INVALID_ARGUMENTS'
        if code:print(json.dumps({'validation_failure':{'stage':'ARGUMENTS','reason_code':reason,
            'exception_class':'SystemExit','message':'Invalid validation arguments.'}}),file=sys.stderr)
    except KeyboardInterrupt:
        code=130;reason='INTERRUPTED';end_state='INTERRUPTED'
        detail={'stage':args._stage if args else 'ADMISSION','exception_class':'KeyboardInterrupt','reason_code':reason,'message':'Validation interrupted.'}
        if args:args._failure=detail
        print(json.dumps({'validation_failure':detail}),file=sys.stderr)
        print('validation_interrupted',file=sys.stderr)
    except Exception as exc:
        from compat.exception_locations import frames,log as log_exception
        logs=args.work/'logs' if args else None
        if logs and logs.is_dir() and not logs.is_symlink() and logs.resolve().is_relative_to(args.work):
            try:
                with (logs/('validation-error-'+uuid4().hex+'.log')).open('x') as stream:
                    stream.write(json.dumps({'exception_class':type(exc).__name__,'frames':frames(exc)})+'\n')
            except OSError:pass
        reason=getattr(exc,'code',exc.args[0] if exc.args else '')
        if isinstance(exc,json.JSONDecodeError) and args and args._stage=='CONFIGURATION':reason='CONFIGURATION_INVALID'
        if not isinstance(reason,str) or not re.fullmatch('[A-Z][A-Z0-9_]+',reason):reason='VALIDATION_INCOMPLETE'
        detail={'stage':args._stage if args else 'ADMISSION','exception_class':type(exc).__name__,
            'reason_code':reason,'message':'Exception message omitted (<redacted-path>); inspect code locations.', 'frames':frames(exc)}
        if args:
            args._failure=detail
            from compat.run_summary import blocked_summary,save
            summary=blocked_summary(None,'FAILED',exc);summary['errors']=[detail]
            save(args.work,summary);log_exception(args.work,detail,args._stage)
        print(json.dumps({'validation_failure':detail},sort_keys=True),file=sys.stderr)
        print('validation_blocked '+reason+' '+type(exc).__name__,file=sys.stderr)
    finally:
        if args:
            try:print('validation_receipt '+receipt(args,code,reason,end_state,started),flush=True)
            except OSError as exc:
                code=3;print(json.dumps({'validation_failure':{'stage':'RECEIPT','exception_class':type(exc).__name__,
                    'reason_code':'RECEIPT_WRITE_FAILED','message':'Receipt storage is not writable.'}}),file=sys.stderr)
                print('validation_receipt_unavailable RECEIPT_WRITE_FAILED',file=sys.stderr)
        stack.close()
    return code


if __name__=='__main__':raise SystemExit(main())
