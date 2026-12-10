"""Separate cheap pair evidence from bounded candidate-first static byte decoding."""
import time,tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from .analysis_budget import phase,remaining,current_rss
from .core import hash_file


def priority_paths(findings):
    # Do not let ordinary matched/identical inventory drown out actual risks.
    result={}
    for row in findings:
        status=row.get('status');severity=row.get('severity')
        if status=='INCOMPATIBLE':score=0 if severity=='HIGH' else 1
        elif status=='UNKNOWN' and severity in ('HIGH','MEDIUM'):score=2 if severity=='HIGH' else 3
        elif row.get('review'):score=4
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
    with phase(tools,'PHASE2_CODEGEN'):
        tool=llvm_tool(tools)
        for manifest in manifests:manifest['analysis_codegen_tool']=dict(tool)
        workers=tools.config['codegen']['workers'] or tools.config['analysis']['workers']
        with ThreadPoolExecutor(max_workers=workers) as pool:
            # A barrier retains risk priority even with bounded concurrent pairs.
            for wanted in (True,False):
                batch=(p for p in jobs if any(o['path'] in priorities for o in p[1:])==wanted)
                for _ in pool.map(collect_pair,batch):pass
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
        for index,side in enumerate(('baseline','candidate')):
            manifests[index]['codegen_pair_counts']=dict(projection)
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
