"""Separate cheap pair evidence from bounded candidate-first static byte decoding."""
import time,tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from .analysis_budget import phase,remaining,current_rss
from .core import hash_file


STRUCTURAL_LAYERS=('structure','relocations','symtab','build_evidence')
PAIR_SHARED_STOP_REASONS=frozenset(('ANALYSIS_STAGE_TIMEOUT','ANALYSIS_RSS_BUDGET_EXCEEDED'))


def source_stamp(path):
    info=path.stat()
    return info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns


def precollect_structural_pair(roots,tools,mode):
    """Spend the existing cheap-phase allowance before interface collection.

    Admission and deadline disposition are pair-scoped. A partly observed pair
    retains its evidence, but neither member receives completeness credit when
    the shared deadline expires. No historical result or cross-image cache is
    used. Repository payloads keep their existing per-archive collection scope.
    """
    from .core import expected_collectors
    if ('readelf' not in expected_collectors(tools.config)
            or any(image.format=='rpm-collection' for image in roots)):return
    from collections import Counter
    from .elf import collect_structural_layers
    from .analysis_budget import gate
    import copy,threading
    from .analysis_detail import stage_measurements
    side_tools=[copy.copy(tools) for _ in roots]
    for observer in side_tools:
        observer.analysis_measurements={}
        observer.analysis_budget_reasons={}
        observer.analysis_stage_limits={}
    jobs=[];tables=[];memo=[{},{}];locks=[{},{}];guard=threading.Lock()
    tools.structural_precollection={side:{} for side in ('baseline','candidate')}
    for image in roots:
        # This preliminary walk must not duplicate the ordinary inventory's
        # traversal errors or modify its exclusion bookkeeping.
        scanner=copy.copy(image);scanner.errors=[]
        table={}
        for virtual,path,metadata in scanner.walk():
            if metadata['type']=='symlink':
                target=image.resolve(virtual)
                if not (target and target.is_file() and ('/include/' in virtual or virtual.startswith('/etc/')
                        or '/systemd/' in virtual or '/dbus-1/interfaces/' in virtual and Path(virtual).suffix=='.xml')):continue
                path=target
            elif metadata['type']!='file':continue
            try:
                with path.open('rb') as stream:magic=stream.read(4)
                if magic!=b'\x7fELF':continue
                before=source_stamp(path);sha=hash_file(path)
                table[virtual]=(path,before,sha)
            except OSError:continue  # The ordinary inventory records unreadable entries.
        tables.append(table)
    for virtual in sorted(tables[0].keys()|tables[1].keys()):
        left,right=(t.get(virtual) for t in tables)
        changed=left is not None and right is not None and left[2]!=right[2]
        jobs.append((0 if changed else 1 if left and right else 2,virtual,left,right))
    jobs.sort(key=lambda row:row[:2])
    from .progress import stage,advance
    stage(tools,'STRUCTURAL_PRECOLLECTION',len(jobs),tools.config['analysis']['phase1_budget_seconds'],'object_pairs')
    def incomplete(layers,code):
        return {key:copy.deepcopy(layers.get(key,{}))|{'status':'PARTIAL',
            'reason_codes':sorted(set(layers.get(key,{}).get('reason_codes',[]))|{code})}
                for key in STRUCTURAL_LAYERS}
    def observe(index,entry):
        path,before,sha=entry
        with guard:lock=locks[index].setdefault(sha,threading.Lock())
        with lock:
            if sha not in memo[index]:memo[index][sha]=collect_structural_layers(path,side_tools[index])
            layers=copy.deepcopy(memo[index][sha])
        if source_stamp(path)!=before:layers=incomplete(layers,'STRUCTURE_INPUT_CHANGED')
        return layers
    def collect_pair(job):
        _,virtual,*entries=job;values=[{},{}];code=gate(tools,'structural_pair')
        if not code:
            for index,entry in enumerate(entries):
                if entry is not None:
                    code=gate(tools,'structural_pair')
                    if code:break
                    values[index]=observe(index,entry)
            code=gate(tools,'structural_pair') or next((reason for value in values for record in value.values()
                for reason in record.get('reason_codes',[]) if reason in PAIR_SHARED_STOP_REASONS),None)
        for index,entry in enumerate(entries):
            if entry is None:continue
            layers=incomplete(values[index],code) if code else values[index]
            tools.structural_precollection[('baseline','candidate')[index]][virtual]={
                'sha256':entry[2],'stamp':entry[1],'layers':layers}
    with ThreadPoolExecutor(max_workers=tools.config['analysis']['workers']) as pool:
        for _ in pool.map(collect_pair,jobs):advance(tools,'STRUCTURAL_PRECOLLECTION')
    if not hasattr(tools,'image_measurements'):tools.image_measurements={}
    for index,side in enumerate(('baseline','candidate')):
        tools.image_measurements[side]=stage_measurements(side_tools[index])
    tools.structural_pair_counts={side:dict(Counter(record['layers']['structure']['status']
        for record in rows.values())) for side,rows in tools.structural_precollection.items()}


def precollected_layers(tools,label,virtual,path,sha,*,consume=False):
    import copy
    if not hasattr(tools,'structural_precollection'):return None
    rows=tools.structural_precollection.get(label,{})
    record=rows.pop(virtual,None) if consume else rows.get(virtual)
    try:unchanged=record is not None and record['sha256']==sha and record['stamp']==source_stamp(path)
    except OSError:unchanged=False
    if unchanged:
        return copy.deepcopy(record['layers'])
    code='STRUCTURE_INPUT_CHANGED' if record else 'STRUCTURE_PRECOLLECTION_UNAVAILABLE'
    return {key:{'status':'PARTIAL','reason_codes':[code],'counts':{}} for key in STRUCTURAL_LAYERS}


def priority_paths(findings):
    # Do not let ordinary matched/identical inventory drown out actual risks.
    result={}
    for row in findings:
        status=row.get('status');severity=row.get('severity')
        if status=='INCOMPATIBLE':
            score=0 if row.get('removal_context',{}).get('observed_importers',{}).get('baseline',0)>0 else 1
        elif row.get('review') and not row['review'].get('review_decision'):score=2
        elif status=='UNKNOWN' and severity in ('HIGH','MEDIUM'):score=3 if severity=='HIGH' else 4
        else:continue
        for key in ('component','consumer_path','provider_path'):
            if isinstance(row.get(key),str):result[row[key]]=min(result.get(row[key],score),score)
    return result


def run_codegen_phase(manifests,roots,tools,mode,*,priorities=(),repository=None):
    """Pair before scheduling; byte identity is never a Runtime verdict.

    Both members of a changed pair precede the next ordinary pair. All workers
    still share the one original phase deadline, RSS limit and decoder limits.
    """
    from collections import Counter
    import threading
    from .codegen import collect_functions,matched_debug,llvm_tool
    from .resources import paired_objects
    from .analysis_detail import checkpoint,finish_image
    if mode=='quick' or not tools.config['codegen']['enabled']:return
    pairs=list(paired_objects(*manifests,repository));memo={};locks={};guard=threading.Lock()
    starts=[checkpoint(tools) for _ in manifests]
    def skipped(code,status='NOT_EXECUTED'):
        return {'status':status,'reason_codes':[code],'counts':{}}
    jobs=[]
    for component,left,right in pairs:
        if left is not None and right is not None and left.get('sha256') and left['sha256']==right.get('sha256'):
            for obj in (left,right):
                obj['functions']=skipped('BYTE_IDENTICAL_CODEGEN_SKIPPED','SAME_CONTENT')|{'source_sha256':obj['sha256'],
                    'scope':'IDENTICAL_OBJECT_BYTES_ONLY_NOT_RUNTIME_OR_FUNCTION_INVENTORY'}
        elif left is not None and right is not None:
            jobs.append((component,left,right))
        else:
            (left if left is not None else right)['functions']=skipped('CODEGEN_OBJECT_UNPAIRED')
    def rank(obj):
        return priorities.get(obj['path'],5) if isinstance(priorities,dict) else 0 if obj['path'] in priorities else 5
    jobs.sort(key=lambda p:(min(rank(o) for o in p[1:]),
                            sum(o.get('size') or 0 for o in p[1:]),p[0]))
    def decode(index,obj):
        side=('baseline','candidate')[index];image=roots[index];manifest=manifests[index]
        # Memoize content only within one image; pin logical input before reuse.
        key=index,obj.get('rpm_archive_id'),obj.get('sha256') or obj['path']
        with guard:lock=locks.setdefault(key,threading.Lock())
        with lock:
            if key in memo and getattr(image,'format',None)!='rpm-collection':
                path=image.resolve(obj['path'])
                if path is None or not path.is_file():obj['functions']=skipped('CODEGEN_INPUT_UNAVAILABLE','PARTIAL');return
                if obj.get('sha256') and hash_file(path)!=obj['sha256']:
                    obj['functions']=skipped('CODEGEN_INPUT_CHANGED','PARTIAL');return
                obj['functions']=dict(memo[key]);return
            if remaining(tools,'codegen')<=0:
                obj['functions']=skipped('ANALYSIS_STAGE_TIMEOUT');return
            if getattr(image,'format',None)=='rpm-collection':
                collect_payload_function(obj,manifest,image,tools,mode)
            else:
                path=image.resolve(obj['path'])
                if path is None or not path.is_file():obj['functions']=skipped('CODEGEN_INPUT_UNAVAILABLE','PARTIAL')
                elif obj.get('sha256') and hash_file(path)!=obj['sha256']:
                    obj['functions']=skipped('CODEGEN_INPUT_CHANGED','PARTIAL')
                else:
                    debug=matched_debug(obj,image,tools,side) if hasattr(image,'root') else None
                    obj['functions']=collect_functions(path,obj,tools,debug=debug)
            memo[key]=dict(obj['functions'])
    def collect_pair(job):
        for index,obj in enumerate(job[1:]):decode(index,obj)
    from .progress import stage,advance
    with phase(tools,'PHASE2_CODEGEN'):
        stage(tools,'PHASE2_CODEGEN',len(jobs),tools.config['codegen']['budget_seconds'],'object_pairs')
        tool=llvm_tool(tools)
        for manifest in manifests:manifest['analysis_codegen_tool']=dict(tool)
        workers=tools.config['codegen']['workers'] or tools.config['analysis']['workers']
        with ThreadPoolExecutor(max_workers=workers) as pool:
            # A barrier retains risk priority even with bounded concurrent pairs.
            for wanted in sorted({min(rank(o) for o in p[1:]) for p in jobs}):
                batch=(p for p in jobs if min(rank(o) for o in p[1:])==wanted)
                for _ in pool.map(collect_pair,batch):advance(tools,'PHASE2_CODEGEN')
        counts=Counter();reasons=Counter()
        for _,left,right in pairs:
            if left is None or right is None:counts['unpaired']+=1;continue
            values=[o.get('functions',{}) for o in (left,right)]
            if all(v.get('status')=='SAME_CONTENT' for v in values):counts['same_content']+=1
            elif all(v.get('detail_file') for v in values):
                counts['compared']+=1
                if any(v.get('status')!='COMPLETE' for v in values):counts['partial_compared']+=1
            else:
                counts['deferred']+=1
                reasons.update({r for v in values for r in v.get('reason_codes',[])})
        projection={key:counts[key] for key in ('same_content','compared','partial_compared','deferred','unpaired')}
        projection['deferred_by_reason']=dict(sorted(reasons.items()))
        categories={name:Counter() for name in ('confirmed_risk','other_risk','review','uncertain','ordinary')}
        for _,left,right in jobs:
            value=min(rank(o) for o in (left,right))
            category=('confirmed_risk' if value==0 else 'other_risk' if value==1 else 'review' if value==2 else 'uncertain' if value in (3,4) else 'ordinary')
            values=[o.get('functions',{}) for o in (left,right)]
            categories[category]['pairs']+=1
            categories[category]['completed' if all(v.get('status')=='COMPLETE' for v in values) else 'partial' if all(v.get('detail_file') for v in values) else 'deferred']+=1
        scheduling={'status':'MEASURED_FRESH_COLLECTION','ranking':['confirmed_risk','other_risk','review','uncertain','ordinary'],
            'tie_break':['combined_object_bytes','component'], 'unit':'object_pairs',
            'budget_seconds':tools.config['codegen']['budget_seconds'],
            'categories':{key:{c:value[c] for c in ('pairs','completed','partial','deferred')} for key,value in categories.items()},
            'same_content_skipped':counts['same_content'],'unpaired':counts['unpaired']}

        for index,side in enumerate(('baseline','candidate')):
            manifests[index]['codegen_pair_counts']=dict(projection)
            manifests[index]['codegen_scheduling']=scheduling
            previous=getattr(tools,'image_measurements',{}).get(side,{})
            finish_image(tools,side,starts[index])
            tools.image_measurements[side]=previous|tools.image_measurements.get(side,{})


def collect_payload_function(obj,manifest,image,tools,mode):
    """Reopen one verified archive, retain one ELF only, never create a merged RootFS."""
    from .rpm_payload import extraction,stamp
    from .codegen import collect_functions
    row=next((r for r in manifest.get('repository',{}).get('archives',[]) if r['id']==obj.get('rpm_archive_id')),None)
    obj['functions']={'status':'PARTIAL','reason_codes':['CODEGEN_PAYLOAD_UNAVAILABLE'],'counts':{}}
    if row is None:return
    archive=image.root if image.root.is_file() else image.root/row['archive']
    if not image.root.is_file():
        try:archive.resolve().relative_to(image.root.resolve())
        except ValueError:return
    try:
        before=stamp(archive)
        if hash_file(archive)!=row['sha256']:raise ValueError('CODEGEN_INPUT_CHANGED')
        record={'sha256':row['sha256'],'evidence':[]}
        def observe(path,logical):
            if logical!=obj.get('package_path'):return None
            if hash_file(path)!=obj.get('sha256'):raise ValueError('CODEGEN_INPUT_CHANGED')
            obj['functions']=collect_functions(path,obj,tools)
            return dict(obj)
        with tempfile.TemporaryDirectory(prefix='.phase2-payload-',dir=tools.output) as scratch:
            extraction(archive,record,tools,Path(scratch),mode,True,observer=observe,
                       timeout_override=max(.001,remaining(tools,'codegen')))
        if stamp(archive)!=before or hash_file(archive)!=row['sha256']:raise ValueError('CODEGEN_INPUT_CHANGED')
        obj['functions']['payload_evidence']=record['evidence']
    except (OSError,ValueError):
        code='ANALYSIS_STAGE_TIMEOUT' if remaining(tools,'codegen')<=0 else 'CODEGEN_PAYLOAD_UNAVAILABLE'
        obj['functions']={'status':'PARTIAL','reason_codes':[code],'counts':{}}
