"""Separate cheap pair evidence from bounded candidate-first static byte decoding."""
import time,tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from .analysis_budget import phase,remaining,current_rss
from .core import hash_file


def priority_paths(findings):
    return {row[key] for row in findings for key in ('component','consumer_path','provider_path') if isinstance(row.get(key),str)}


def run_codegen_phase(manifests,roots,tools,mode,*,priorities=()):
    from .codegen import collect_functions,matched_debug
    from .analysis_detail import checkpoint,finish_image
    if mode=='quick' or not tools.config['codegen']['enabled']:return
    with phase(tools,'PHASE2_CODEGEN'):
        for index,side in ((1,'candidate'),(0,'baseline')):
            manifest=manifests[index];image=roots[index];start=checkpoint(tools);memo={}
            ordered=sorted(manifest['elf_objects'],key=lambda o:(o['path'] not in priorities,o.get('size') or 0,o['path']))
            groups={}
            for obj in ordered:groups.setdefault(obj.get('sha256') or obj['path'],[]).append(obj)
            jobs=list(groups.values())
            def collect_group(group):
                obj=group[0]
                if remaining(tools,'codegen')<=0:
                    value={'status':'NOT_EXECUTED' if side=='baseline' else 'PARTIAL',
                        'reason_codes':['BASELINE_CODEGEN_DEFERRED' if side=='baseline' else 'ANALYSIS_STAGE_TIMEOUT'],'counts':{}}
                elif getattr(image,'format',None)=='rpm-collection':
                    collect_payload_function(obj,manifest,image,tools,mode);value=obj['functions']
                else:
                    path=image.resolve(obj['path'])
                    if path is None or not path.is_file():
                        value={'status':'PARTIAL','reason_codes':['CODEGEN_INPUT_UNAVAILABLE'],'counts':{}}
                    elif obj.get('sha256') and hash_file(path)!=obj['sha256']:
                        value={'status':'PARTIAL','reason_codes':['CODEGEN_INPUT_CHANGED'],'counts':{}}
                    else:
                        debug=matched_debug(obj,image,tools,side) if hasattr(image,'root') else None
                        value=collect_functions(path,obj,tools,debug=debug)
                for member in group:member['functions']=dict(value)
            workers=tools.config['codegen']['workers'] or tools.config['analysis']['workers']
            with ThreadPoolExecutor(max_workers=workers) as pool:
                # A barrier ensures all finding/plan targets precede ordinary inventory.
                for wanted in (True,False):
                    batch=(g for g in jobs if (g[0]['path'] in priorities)==wanted)
                    for _ in pool.map(collect_group,batch):pass
            # Append phase-two measurements instead of replacing cheap-stage evidence.
            previous=getattr(tools,'image_measurements',{}).get(side,{})
            finish_image(tools,side,start)
            tools.image_measurements[side]=previous|getattr(tools,'image_measurements',{}).get(side,{})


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
