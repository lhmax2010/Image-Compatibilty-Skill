"""Read-only grouping of existing results; not a goal or acceptance policy."""
from collections import Counter,defaultdict
from .report_triage import confirmed
from .assessment_reasons import needed,RUNTIME_ONLY_CODES

DISCLAIMER=('Runtime behavior not verified.','Only consumers observed in the images were checked; external contracts were not checked.')


def reason_rows(value,field,limit=5):
    """Sort populations separately; gap occurrences are never a verdict total."""
    rows=((code,row) for code,row in value.get('cannot_determine',{}).get('by_reason',{}).items()
          if code not in RUNTIME_ONLY_CODES and row.get(field,0)>0)
    return sorted(rows,key=lambda item:(-item[1][field],item[0]))[:limit]


def risk_examples(value):
    # Old saved summaries can have ID-only previews; never present them as names.
    rows=[row for row in value.get('proven_failures',{}).get('examples',())
          if row.get('library') and row.get('symbol')]
    return sorted(rows,key=lambda row:(-row.get('baseline_importer_count',0),row['library'],row['symbol'],row.get('finding_id','')))[:5]


def make(result,summary):
    def group():return {'unknown_findings':0,'required_check_gaps':0,'examples':[],'checks':set()}
    groups=defaultdict(group);runtime=defaultdict(group)
    reference=Counter(result.get('observations_by_reason',{}));excluded=Counter();unconsumed=Counter()
    confirmed_findings=list(confirmed(result.get('findings',())))
    for row in result.get('findings',()):
        code=row.get('reason_code') or 'UNSPECIFIED'
        if row['status']=='INCOMPATIBLE':
            if not row.get('removal_context',{}).get('observed_importers',{}).get('baseline',0):unconsumed[code]+=1
        elif row['status']=='UNKNOWN':
            if code in RUNTIME_ONLY_CODES:
                runtime[code]['unknown_findings']+=1
            elif row.get('analysis_origin')=='replacement_probes_v1' or row.get('severity') in ('INFO','LOW'):
                reference[code]+=1;excluded[row['dimension'],code]+=1
            else:
                info=groups[code];info['unknown_findings']+=1;info['checks'].add('coverage.'+row['dimension'])
                if len(info['examples'])<5:info['examples'].append(row['id'])
    for kind in ('execution','coverage'):
        for check,row in summary.get(kind,{}).get('partial_reasons',{}).items():
            for code,n in row.get('by_reason',{}).items():
                if code in RUNTIME_ONLY_CODES:
                    info=runtime[code];info['required_check_gaps']+=n;info['checks'].add(kind+'.'+check)
                    continue
                count=max(0,n-excluded[check,code]) if kind=='coverage' else n
                if count:
                    info=groups[code];info['required_check_gaps']+=count;info['checks'].add(kind+'.'+check)
    checked=[];passed=Counter()
    for dimension,coverage in result.get('coverage',{}).items():
        counts=Counter(unit['status'] for unit in coverage.get('units',())
                       if unit.get('verification')=='COMPLETE' and unit.get('status') in ('COMPATIBLE','IDENTICAL'))
        passed.update(counts)
        if counts:checked.append({'check':dimension,**{k:counts[k] for k in ('COMPATIBLE','IDENTICAL')}})
    examples=result.get('triage',{}).get('confirmed_examples')
    if examples is None:
        examples=[{'finding_id':row['id'],'reason_code':row.get('reason_code'),
                   'library':row['component'],'symbol':str((row.get('baseline') or {}).get('name') or row['interface'])
                   if isinstance(row.get('baseline'),dict) else row['interface'],
                   'baseline_importer_count':row['removal_context']['observed_importers']['baseline']}
                  for row in confirmed_findings]
    def materialize(rows):
        return {code:row|{'checks':sorted(row['checks']),'needed':needed(code,row['checks'])}
                for code,row in sorted(rows.items(),key=lambda item:(-max(item[1]['unknown_findings'],item[1]['required_check_gaps']),item[0]))}
    value={'scope':'PRESENTATION_OF_EXISTING_STATIC_RESULTS','presentation_revision':2,
        'proven_failures':{'count':sum(row['status']=='INCOMPATIBLE' for row in result.get('findings',())),
            'confirmed_risks':len(confirmed_findings),'examples':examples,
            'without_observed_consumers_by_reason':dict(sorted(unconsumed.items(),key=lambda item:(-item[1],item[0])))},
        'cannot_determine':{'unknown_findings':sum(v['unknown_findings'] for v in groups.values()),
            'required_check_gaps':sum(v['required_check_gaps'] for v in groups.values()),
            'count_note':'Internal gap occurrences overlap Finding counts; do not add them. Display reasons and named checks instead.',
            'by_reason':materialize(groups)},
        'runtime_only':{'by_reason':materialize(runtime),'excluded_reason_codes':sorted(RUNTIME_ONLY_CODES),
            'scope':'Presentation exclusion only; original execution/coverage and CI gates are unchanged.'},
        'checked_without_issues':{'count_unit':'complete coverage obligations',
            'COMPATIBLE':passed['COMPATIBLE'],'IDENTICAL':passed['IDENTICAL'],'checks':checked},
        'reference_observations':{'by_reason':dict(sorted(reference.items())),'count':sum(reference.values()),
            'scope':'Reference UNKNOWN Findings plus non-risk observation rows; not acceptance evidence.'},
        'disclaimers':list(DISCLAIMER)}
    value['proven_failures']['examples']=risk_examples(value)
    return value


def markdown(value):
    from .report_text import markdown_text as esc
    f=value['proven_failures'];u=value['cannot_determine'];p=value['checked_without_issues'];r=value['reference_observations']
    lines=['','## Replacement assessment (static)','',f"- **Proven failures:** {f['count']} INCOMPATIBLE; {f['confirmed_risks']} importer-evidenced confirmed risks."]
    # Escape/bound each name separately so a long symbol cannot hide its count.
    lines += ['  - '+esc(row['library'])+' / '+esc(row['symbol'])+f" ({row['baseline_importer_count']} affected in-image consumers)" for row in risk_examples(value)]
    unconsumed=f.get('without_observed_consumers_by_reason',{})
    if unconsumed:lines += ['  - Without observed in-image consumers (counts only): '+ '; '.join(esc(k)+' '+str(n) for k,n in unconsumed.items())+'.']
    lines += ['- **Cannot determine:**','','  Unfinished static checks (largest reasons first):','']
    for code,row in reason_rows(value,'required_check_gaps'):
        lines += ['  - '+esc(code)+' — checks: '+esc(', '.join(row.get('checks',[]) or ['not recorded']))+'. '+esc(needed(code,row.get('checks',())))]
    lines += ['',f"  Evidence-requiring UNKNOWN Findings: {u['unknown_findings']} (largest reasons first).",'']
    for code,row in reason_rows(value,'unknown_findings'):
        lines += ['  - '+esc(code)+': '+str(row['unknown_findings'])+' — '+esc(needed(code,row.get('checks',())))]
    lines += ['',f"- **Checked without issues:** {p['COMPATIBLE']} COMPATIBLE / {p['IDENTICAL']} IDENTICAL complete obligations."]
    lines += ['  - '+esc(row['check'])+f": COMPATIBLE {row['COMPATIBLE']}, IDENTICAL {row['IDENTICAL']}" for row in p['checks'][:5]]
    lines += ['',f"<details><summary>Reference observations ({r['count']})</summary>",'']
    lines += ['- '+esc(k)+': '+str(n) for k,n in r['by_reason'].items()]
    lines += ['','</details>','','Names may be shortened; full confirmed-risk details: [confirmed-risk.csv](confirmed-risk.csv).','']+value['disclaimers']+['']
    return lines


def html(value):
    import html as markup
    from .agent_view import text as bounded_text
    esc=lambda v:markup.escape(str(v));f=value['proven_failures'];u=value['cannot_determine'];p=value['checked_without_issues'];r=value['reference_observations']
    ul=lambda rows:'<ul>'+''.join('<li>'+esc(row)+'</li>' for row in rows)+'</ul>' if rows else ''
    body='<section id="replacement-assessment"><h2>Replacement assessment (static)</h2><h3>Proven failures</h3>'
    body+='<p>'+str(f['count'])+' INCOMPATIBLE; '+str(f['confirmed_risks'])+' importer-evidenced confirmed risks.</p>'
    body+=ul([bounded_text(row['library'])+' / '+bounded_text(row['symbol'])+f" ({row['baseline_importer_count']} affected in-image consumers)" for row in risk_examples(value)])
    unconsumed=f.get('without_observed_consumers_by_reason',{})
    if unconsumed:body+='<p>Without observed in-image consumers (counts only): '+esc('; '.join(k+' '+str(n) for k,n in unconsumed.items()))+'.</p>'
    body+='<h3>Cannot determine</h3><p>Unfinished static checks (largest reasons first):</p>'
    body+=ul([code+' — checks: '+', '.join(row.get('checks',[]) or ['not recorded'])+'. '+needed(code,row.get('checks',())) for code,row in reason_rows(value,'required_check_gaps')])
    body+='<p>Evidence-requiring UNKNOWN Findings: '+str(u['unknown_findings'])+' (largest reasons first).</p>'
    body+=ul([code+': '+str(row['unknown_findings'])+' — '+needed(code,row.get('checks',())) for code,row in reason_rows(value,'unknown_findings')])
    body+='<h3>Checked without issues</h3><p>'+str(p['COMPATIBLE'])+' COMPATIBLE / '+str(p['IDENTICAL'])+' IDENTICAL complete obligations.</p>'
    body+=ul([v['check']+': '+str(v['COMPATIBLE'])+' COMPATIBLE / '+str(v['IDENTICAL'])+' IDENTICAL' for v in p['checks'][:5]])
    body+='<details><summary>Reference observations ('+str(r['count'])+')</summary>'+ul([k+': '+str(n) for k,n in r['by_reason'].items()])+'</details>'
    body+='<p>Names may be shortened; <a href="confirmed-risk.csv">full confirmed-risk details</a>.</p>'
    return body+''.join('<p>'+esc(x)+'</p>' for x in value['disclaimers'])+'</section>'
