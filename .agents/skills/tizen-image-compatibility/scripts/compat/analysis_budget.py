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
        start=tools.analysis_budget_started.setdefault(stage,now)
    return max(0,tools.config['analysis'].get('stage_timeout_seconds',3600)-(now-start))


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
