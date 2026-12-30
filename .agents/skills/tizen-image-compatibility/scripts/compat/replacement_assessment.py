"""Read-only grouping of existing results; not a goal or acceptance policy."""
from collections import Counter,defaultdict
from .report_triage import confirmed

DISCLAIMER=('Runtime behavior not verified.','Only consumers observed in the images were checked; external contracts were not checked.')

def needed(code):
    if 'REVIEW' in code or 'OWNER' in code:return 'Owner review and symbol-use evidence.'
    if 'HEADER' in code:return 'Matching headers and complete declaration evidence.'
    if 'DWARF' in code or 'DEBUG' in code:return 'Matching debuginfo and complete ABI evidence.'
    if 'LOADER' in code or 'PROVIDER' in code or 'CLOSURE' in code:return 'Complete provider inventory and target loader evidence.'
    if 'INVENTORY' in code or 'COLLECTION' in code:return 'Complete original inputs and collector evidence.'
    return 'Complete evidence for this reason; see the original check.'

def make(result,summary):
    groups=defaultdict(lambda:{'unknown_findings':0,'required_check_gaps':0,'examples':[]})
    reference=Counter(result.get('observations_by_reason',{}));excluded=Counter();failures=[]
    for row in result.get('findings',()):
        code=row.get('reason_code') or 'UNSPECIFIED'
        if row['status']=='INCOMPATIBLE':
            if len(failures)<5:failures.append({'id':row['id'],'reason':code})
        elif row['status']=='UNKNOWN':
            if row.get('analysis_origin')=='replacement_probes_v1' or row.get('severity') in ('INFO','LOW'):
                reference[code]+=1;excluded[row['dimension'],code]+=1
            else:
                group=groups[code];group['unknown_findings']+=1
                if len(group['examples'])<5:group['examples'].append(row['id'])
    for kind in ('execution','coverage'):
        for check,row in summary.get(kind,{}).get('partial_reasons',{}).items():
            for code,n in row.get('by_reason',{}).items():
                # Coverage reasons can include the same reference observations.
                count=max(0,n-excluded[check,code]) if kind=='coverage' else n
                if count:groups[code]['required_check_gaps']+=count
    checked=[];passed=Counter()
    for dimension,coverage in result.get('coverage',{}).items():
        counts=Counter(unit['status'] for unit in coverage.get('units',())
                       if unit.get('verification')=='COMPLETE' and unit.get('status') in ('COMPATIBLE','IDENTICAL'))
        passed.update(counts)
        if counts:checked.append({'check':dimension,**{k:counts[k] for k in ('COMPATIBLE','IDENTICAL')}})
    unknown=sum(v['unknown_findings'] for v in groups.values());gaps=sum(v['required_check_gaps'] for v in groups.values())
    return {'scope':'PRESENTATION_OF_EXISTING_STATIC_RESULTS','proven_failures':{
        'count':sum(r['status']=='INCOMPATIBLE' for r in result.get('findings',())),
        'confirmed_risks':sum(1 for _ in confirmed(result.get('findings',()))),'examples':failures},
        'cannot_determine':{'unknown_findings':unknown,'required_check_gaps':gaps,
            'count_note':'Gap occurrences and Finding counts overlap; do not add them.',
            'by_reason':{k:v|{'needed':needed(k)} for k,v in sorted(groups.items())}},
        'checked_without_issues':{'count_unit':'complete coverage obligations',
            'COMPATIBLE':passed['COMPATIBLE'],'IDENTICAL':passed['IDENTICAL'],'checks':checked},
        'reference_observations':{'by_reason':dict(sorted(reference.items())),'count':sum(reference.values()),
            'scope':'Reference UNKNOWN Findings plus non-risk observation rows; not acceptance evidence.'},
        'disclaimers':list(DISCLAIMER)}

def markdown(value):
    from .report_text import markdown_text as esc
    f=value['proven_failures'];u=value['cannot_determine'];p=value['checked_without_issues'];r=value['reference_observations']
    lines=['','## Replacement assessment (static)','',f"- **Proven failures:** {f['count']} INCOMPATIBLE; {f['confirmed_risks']} importer-evidenced confirmed risks."]
    lines += ['  - '+esc(row['id']+' / '+row['reason']) for row in f['examples']]
    lines += [f"- **Cannot determine:** {u['unknown_findings']} evidence-requiring UNKNOWN Findings; {u['required_check_gaps']} required-check gap occurrences (overlapping populations)."]
    for code,row in list(u['by_reason'].items())[:5]:
        lines += ['  - '+esc(code)+f": {row['unknown_findings']} Findings / {row['required_check_gaps']} gaps. "+esc(row['needed'])]
    lines += [f"- **Checked without issues:** {p['COMPATIBLE']} COMPATIBLE / {p['IDENTICAL']} IDENTICAL complete obligations."]
    lines += ['  - '+esc(row['check'])+f": COMPATIBLE {row['COMPATIBLE']}, IDENTICAL {row['IDENTICAL']}" for row in p['checks'][:5]]
    lines += ['',f"<details><summary>Reference observations ({r['count']})</summary>",'']
    lines += ['- '+esc(k)+': '+str(n) for k,n in r['by_reason'].items()]
    lines += ['','</details>','']+value['disclaimers']+['']
    return lines

def html(value):
    import html as markup
    # Build HTML directly; Markdown is never inserted unescaped.
    esc=lambda v:markup.escape(str(v));f=value['proven_failures'];u=value['cannot_determine'];p=value['checked_without_issues'];r=value['reference_observations']
    text='<section id="replacement-assessment"><h2>Replacement assessment (static)</h2>'
    for label,count,examples in (
        ('Proven failures',str(f['count'])+'; confirmed risks '+str(f['confirmed_risks']),[x['id']+' / '+x['reason'] for x in f['examples']]),
        ('Cannot determine',str(u['unknown_findings'])+' UNKNOWN Findings; '+str(u['required_check_gaps'])+' overlapping gap occurrences',
         [k+': '+str(v['unknown_findings'])+' Findings / '+str(v['required_check_gaps'])+' gaps; '+v['needed'] for k,v in list(u['by_reason'].items())[:5]]),
        ('Checked without issues',str(p['COMPATIBLE'])+' COMPATIBLE / '+str(p['IDENTICAL'])+' IDENTICAL complete obligations',
         [v['check']+': '+str(v['COMPATIBLE'])+' COMPATIBLE / '+str(v['IDENTICAL'])+' IDENTICAL' for v in p['checks'][:5]])):
        text+='<h3>'+label+'</h3><p>'+esc(count)+'</p><ul>'+''.join('<li>'+esc(x)+'</li>' for x in examples)+'</ul>'
    text+='<details><summary>Reference observations ('+str(r['count'])+')</summary><ul>'+''.join('<li>'+esc(k)+': '+str(n)+'</li>' for k,n in r['by_reason'].items())+'</ul></details>'
    return text+''.join('<p>'+esc(x)+'</p>' for x in value['disclaimers'])+'</section>'
