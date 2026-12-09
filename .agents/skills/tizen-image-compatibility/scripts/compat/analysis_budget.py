"""Cooperative added-stage ceilings; never discard original detector evidence."""
from collections import Counter
import os,resource,time


def current_rss():
    try:
        with open('/proc/self/statm') as stream:return int(stream.read().split()[1])*os.sysconf('SC_PAGE_SIZE')
    except (OSError,ValueError,IndexError):return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024


def remaining(tools,stage):
    now=time.monotonic()
    with tools.lock:
        if not hasattr(tools,'analysis_budget_started'):tools.analysis_budget_started={}
        start=tools.analysis_budget_started.setdefault(getattr(tools,'analysis_phase',None) or stage,now)
        if not hasattr(tools,'analysis_stage_limits'):tools.analysis_stage_limits={}
        tools.analysis_stage_limits[stage]=limit(tools,stage)
    return max(0,limit(tools,stage)-(now-start))


def gate(tools,stage):
    left=remaining(tools,stage)
    code='ANALYSIS_STAGE_TIMEOUT' if left<=0 else 'ANALYSIS_RSS_BUDGET_EXCEEDED' if current_rss()>tools.config['analysis'].get('max_rss_bytes',8_000_000_000) else None
    if code:
        with tools.lock:
            if not hasattr(tools,'analysis_budget_reasons'):tools.analysis_budget_reasons={}
            tools.analysis_budget_reasons.setdefault(stage,Counter())[code]+=1
    return code


def blocked(tools,stage):
    code=gate(tools,stage)
    if code:
        from .analysis_detail import _record
        _record(tools,stage,time.monotonic(),'PARTIAL')
        return {'status':'PARTIAL','reason_codes':[code],'counts':{}}
    return None


def budget_gap(obj):
    return any(code.startswith('ANALYSIS_') for key in ('structure','symtab','relocations','build_evidence','functions')
               for code in obj.get(key,{}).get('reason_codes',[]))


from contextlib import contextmanager


def limit(tools,stage):
    active=getattr(tools,'analysis_phase',None)
    if active=='PHASE1_CHEAP':return tools.config['analysis']['phase1_budget_seconds']
    if active=='PHASE2_CODEGEN':return tools.config['codegen']['budget_seconds']
    return tools.config['analysis'].get('stage_timeout_seconds',3600)


@contextmanager
def phase(tools,name):
    previous=getattr(tools,'analysis_phase',None);tools.analysis_phase=name
    start=time.monotonic();rss=current_rss()
    with tools.lock:
        if not hasattr(tools,'analysis_budget_started'):tools.analysis_budget_started={}
        tools.analysis_budget_started[name]=start
    try:yield
    finally:
        elapsed=time.monotonic()-start
        if not hasattr(tools,'phase_measurements'):tools.phase_measurements={}
        tools.phase_measurements[name]={'wall_seconds':round(elapsed,6),'budget_seconds':limit(tools,name),
            'process_rss_bytes_at_end':current_rss(),'process_rss_bytes_at_start':rss,
            'remaining_seconds':max(0,round(limit(tools,name)-elapsed,6))}
        tools.analysis_phase=previous
