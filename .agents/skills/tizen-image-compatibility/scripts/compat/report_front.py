"""Bounded presentation only; never changes Finding or gate semantics."""
import html,json,re
from itertools import islice
from .agent_view import text
from .report_text import markdown_text
from .report_triage import confirmed,triage_markdown,triage_html
from .run_summary import gap_rows

def brief(value,limit=96):
    return text(value,limit)

def export_coverage(summary):
    rows=[]
    for side in ('baseline','candidate'):
        stats=summary.get('statistics',{}).get(side,{})
        total=stats.get('export_objects_applicable');complete=stats.get('export_inventories_complete')
        status=stats.get('export_analysis_status') or ('NOT_APPLICABLE' if total==0 else
            'COMPLETE' if total is not None and total==complete else 'PARTIAL' if total else 'NOT_VERIFIED')
        rows.append(side+' '+str(status)+' ('+str(complete if complete is not None else 'not recorded')+'/'+str(total if total is not None else 'not recorded')+')')
    return '; '.join(rows)

def runtime_observations(results):
    s=results.get('run_summary',{})
    requested=s.get('checks',{}).get('runtime',{}).get('status','NOT_REQUESTED')
    if s.get('source_evidence')=='MANIFEST_REUSE':return 0,'NOT_REQUESTED; retained evidence is not rerun'
    count=sum(row.get('execution_status') in ('SUCCESS','FAILURE') for row in results.get('tests',[]))
    return count,'OBSERVED' if count else 'NOT_REQUESTED' if requested=='NOT_REQUESTED' else 'NOT_EXECUTED'

def state_rows(results):
    s=results.get('run_summary',{});tests,runtime=runtime_observations(results)
    return [('Compatibility',s.get('compatibility_status',results.get('status','UNKNOWN'))),
            ('Execution',s.get('execution_status',results.get('execution',{}).get('status','NOT_VERIFIED'))),
            ('Overall analysis coverage',s.get('coverage_status','NOT_VERIFIED')),
            ('Objective',str(s.get('requested_objective') or 'NOT_REQUESTED')+' / '+s.get('objective_completion','NOT_VERIFIED')),
            ('CI gate',s.get('ci_gate_status',results.get('quality_gate',{}).get('status','NOT_VERIFIED'))),
            ('Export inventory coverage (observed applicable objects)',export_coverage(s)),
            ('Runtime tests executed',str(tests)+' ('+runtime+')')]

def preview(results):
    findings=results.get('findings',[])
    selected=list(islice(confirmed(findings),5))
    if not selected:selected=[f for f in findings if f['status']=='INCOMPATIBLE'][:5]
    return selected

def evidence(f,output):
    for ref in f.get('evidence',[]):
        if not isinstance(ref,str) or not re.fullmatch(r'(?:evidence|structure|evidence-shards)/[A-Za-z0-9_.-]+',ref):continue
        for name in (ref,ref+'.gz'):
            p=output/name
            if p.is_file() and not p.is_symlink():return name
    return 'object-evidence.json.gz' if (output/'object-evidence.json.gz').is_file() else 'findings.csv'

def gaps(summary):
    values=gap_rows(summary)
    for key,value in summary.get('checks',{}).items():
        if value.get('status') in ('NOT_EXECUTED','PARTIAL','NOT_VERIFIED'):
            values.append((value['status'],key,value.get('reason','EVIDENCE_UNAVAILABLE'),1))
    return values[:12]

def markdown(results,output):
    s=results.get('run_summary',{});findings=results.get('findings',[])
    count=sum(f['status']=='INCOMPATIBLE' for f in findings);observed=sum(1 for _ in confirmed(findings))
    lines=['# Analysis conclusions','']+['- **'+k+':** '+markdown_text(v) for k,v in state_rows(results)]
    from .replacement_assessment import make,markdown as assessment_markdown
    lines+=assessment_markdown(s.get('replacement_assessment') or make(results,s))
    lines+=['','## Confirmed incompatibilities','',str(count)+' INCOMPATIBLE Findings; '+str(observed)+' with observed baseline importers. Static evidence does not prove Runtime binding.',
            '[All incompatible Findings](findings-incompatible.csv) · [Importer-evidenced risks](confirmed-risk.csv)','']
    for f in preview(results):lines+=['- '+markdown_text(brief(f['component']))+' / '+markdown_text(brief(f.get('reason_code','UNKNOWN')))+' — [evidence]('+evidence(f,output)+')']
    lines+=['']+triage_markdown(results.get('triage',{}).get('top',[]))
    lines+=['## Unexecuted checks and evidence gaps','']
    gs=gaps(s)
    lines += ['- '+markdown_text(brief(kind+' / '+check+' / '+code,220))+': '+str(n) for kind,check,code,n in gs] or ['No reported gaps in the supplied summary; this is not product certification.']
    lines+=['','Full scope and reason counts: [run-summary.json](run-summary.json).','','## Next steps','',markdown_text(s.get('next_step') or 'Review the original evidence and unverified scope before making a replacement decision.'),'','## Detailed analysis','']
    for field,label in (('elf_pairing_file','Auditable ELF pairing'),('embedded_runtime_file','Embedded runtime definition observations')):
        if results.get(field):lines += ['['+label+']('+results[field]+')','']
    return lines

def html_front(results,output):
    esc=lambda v:html.escape(str(v));s=results.get('run_summary',{});findings=results.get('findings',[])
    count=sum(f['status']=='INCOMPATIBLE' for f in findings);observed=sum(1 for _ in confirmed(findings))
    body='<section id="analysis-conclusions"><h2>Analysis conclusions</h2><ul>'+''.join('<li><strong>'+esc(k)+':</strong> '+esc(v)+'</li>' for k,v in state_rows(results))+'</ul></section>'
    from .replacement_assessment import make,html as assessment_html
    body+=assessment_html(s.get('replacement_assessment') or make(results,s))
    body+='<section id="confirmed-incompatibilities"><h2>Confirmed incompatibilities</h2><p>'+str(count)+' INCOMPATIBLE Findings; '+str(observed)+' with observed baseline importers. Static evidence does not prove Runtime binding.</p><p><a href="findings-incompatible.csv">All incompatible Findings</a> · <a href="confirmed-risk.csv">Importer-evidenced risks</a></p><ul>'
    for f in preview(results):body+='<li>'+esc(brief(f['component']))+' / '+esc(brief(f.get('reason_code','UNKNOWN')))+' — <a href="'+esc(evidence(f,output))+'">evidence</a></li>'
    body+='</ul></section>'+triage_html(results.get('triage',{}).get('top',[]))
    gs=gaps(s);body+='<section id="evidence-gaps"><h2>Unexecuted checks and evidence gaps</h2><ul>'
    body+=''.join('<li>'+esc(brief(kind+' / '+check+' / '+code,220))+': '+str(n)+'</li>' for kind,check,code,n in gs)
    body+='</ul><p><a href="run-summary.json">Full scope and reason counts</a></p></section>'
    body+='<section id="next-steps"><h2>Next steps</h2><p>'+esc(s.get('next_step') or 'Review original evidence and unverified scope before replacement.')+'</p></section>'
    for field,label in (('elf_pairing_file','Auditable ELF pairing'),('embedded_runtime_file','Embedded runtime definition observations')):
        if results.get(field):body+='<p><a href="'+esc(results[field])+'">'+label+'</a></p>'
    return body

def table_visible(rows):
    if not rows:return False
    values=[v for row in rows for v in row[1:]]
    return not (values and all(v in (None,'',0,0.0,'0','0.0') for v in values))

def clean_markdown(lines):
    out=[];i=0
    while i<len(lines):
        if i+1<len(lines) and lines[i].startswith('|') and re.fullmatch(r'[| :\-]+',lines[i+1]):
            j=i+2
            while j<len(lines) and lines[j].startswith('|'):j+=1
            rows=[[c.strip() for c in line.strip('|').split('|')] for line in lines[i+2:j]]
            if table_visible(rows):out.extend(lines[i:j])
            i=j
        else:out.append(lines[i].rstrip());i+=1
    return '\n'.join(out).rstrip()+'\n'

def compact_summary(summary,output):
    """Human-oriented JSON, bounded to about 3.5 KiB; --full is unchanged."""
    def wire(value,size=70):
        data=text(value,200).encode('utf8')
        return data.decode() if len(data)<=size else data[:max(0,size-3)].decode('utf8','ignore')+'...'
    value={k:wire(summary.get(k)) if summary.get(k) is not None else None for k in ('schema','report_status','requested_objective','objective_completion','compatibility_status','execution_status','coverage_status','ci_gate_status')}
    value['finding_counts']={k:summary.get('finding_counts',{}).get(k,0) for k in ('IDENTICAL','COMPATIBLE','INCOMPATIBLE','UNKNOWN','NOT_APPLICABLE')}
    value['statistics']={side:{k:v for k,v in summary.get('statistics',{}).get(side,{}).items()
        if k in ('exports','export_coverage_percent','export_objects_applicable','export_inventories_complete')}
        for side in ('baseline','candidate')}
    value['view']='COMPACT; --full has complete evidence and reason counts'
    value['errors']=[{k:wire(v,65) for k,v in row.items() if k in ('reason_code','reason','side')} for row in summary.get('errors',[])[:2]]
    value['high_risk_findings']=[{k:wire(row.get(k,''),30) for k in ('id','reason_code')} for row in summary.get('high_risk_findings',[])[:5]]
    value['next_step']=wire(summary.get('next_step','Read the full report.'),100)
    value['report']=wire(str(output/'index.html'),150)
    a=summary.get('replacement_assessment',{});u=a.get('cannot_determine',{});p=a.get('checked_without_issues',{});f=a.get('proven_failures',{});refs=a.get('reference_observations',{})
    from .replacement_assessment import DISCLAIMER,reason_rows,risk_examples
    from .assessment_reasons import needed,RUNTIME_ONLY_CODES
    examples=risk_examples(a)
    def risks(library_bytes,symbol_bytes):
        return [wire(row['library'],library_bytes)+' / '+wire(row['symbol'],symbol_bytes)+
                ' ('+str(row['baseline_importer_count'])+' affected in-image consumers)' for row in examples]
    static_rows=reason_rows(a,'required_check_gaps',3);unknown_rows=reason_rows(a,'unknown_findings',3)
    assessment={'proven_failures':{'count':f.get('count',0),'confirmed_risks':f.get('confirmed_risks',0),
            'examples':risks(48,96),'without_observed_consumers_by_reason':dict(list(f.get('without_observed_consumers_by_reason',{}).items())[:5])},
        'cannot_determine':{
            'unfinished_static_checks':[wire(code,60)+' / '+wire(', '.join(row.get('checks',[]) or ['not recorded']),40)+': '+wire(needed(code,row.get('checks',())),96) for code,row in static_rows],
            'unknown_findings':u.get('unknown_findings',0),
            'unknown_by_reason':[wire(code,60)+': '+str(row['unknown_findings'])+'; '+wire(needed(code,row.get('checks',())),96) for code,row in unknown_rows]},
        'checked_without_issues':{k:p.get(k,0) for k in ('COMPATIBLE','IDENTICAL')}|{'examples':[
            row['check']+': '+str(row['COMPATIBLE'])+' COMPATIBLE / '+str(row['IDENTICAL'])+' IDENTICAL' for row in p.get('checks',[])[:3]]},
        'reference_observations':{'count':refs.get('count',0),'full_reason_counts':'run-summary.json'},
        'full_risk_names':'confirmed-risk.csv','disclaimers':list(DISCLAIMER)}
    value['replacement_assessment']=assessment
    # Legacy failure summaries have no assessment; keep their actual blocker.
    if not a:
        value['major_gaps']=[{'status':kind,'check':wire(check,30),'reason':wire(code,50),'count':n}
                             for kind,check,code,n in gaps(summary)[:3] if code not in RUNTIME_ONLY_CODES]
    def encode():return json.dumps(value,ensure_ascii=False,separators=(',',':'))
    encoded=encode()
    if len(encoded.encode())>3584:
        value['high_risk_findings']=[{'id':row['id']} for row in value['high_risk_findings']]
        assessment['proven_failures']['examples']=risks(32,64)
        encoded=encode()
    if len(encoded.encode())>3584:
        assessment['cannot_determine']['unfinished_static_checks']=assessment['cannot_determine']['unfinished_static_checks'][:2]
        assessment['cannot_determine']['unknown_by_reason']=assessment['cannot_determine']['unknown_by_reason'][:2]
        assessment['checked_without_issues']['examples']=assessment['checked_without_issues']['examples'][:2]
        value['report']=wire(value['report'],100);value['next_step']=wire(value['next_step'],65)
        encoded=encode()
    if len(encoded.encode())>3584:raise ValueError('COMPACT_SUMMARY_BUDGET_EXCEEDED')
    return encoded
