"""Bounded offline HTML pages; full finding payloads stay in original outputs."""
import html
import json
from itertools import islice

from .agent_view import text
from .core import write_json


PAGE_SIZE=100
INDEX_LIMIT=2*1024**2
FIELDS=('id','status','severity','dimension','component','interface','reason_code')
PACKAGE_FIELDS=('id','scope','name','arch','overall','verification','match_status')


def oversized(value):
    pending=[value];nodes=0;estimated=0
    while pending:
        item=pending.pop();nodes+=1
        if nodes>100000 or estimated>8*1024**2:return True
        if isinstance(item,str):
            if len(item)>4096:return True
            estimated+=len(item)
        elif isinstance(item,dict):
            if len(item)>1000:return True
            pending.extend(item.values())
        elif isinstance(item,(list,tuple)):
            if len(item)>1000:return True
            pending.extend(item)
    return False


def required(results):
    return (len(results['findings'])>1000 or len(results.get('package_results',[]))>100
            or oversized(results['findings']) or oversized(results.get('package_results',[])))


def cell(value):
    if isinstance(value,dict):value='; '.join(str(k)+': '+str(v) for k,v in islice(value.items(),8))
    if isinstance(value,(tuple,list)):value='; '.join(str(v) for v in value[:8])
    return html.escape(text('Not recorded' if value is None else value,400))


def table(rows,fields):
    if not rows:return ''
    return '<table><thead><tr>'+''.join('<th>'+cell(k)+'</th>' for k in fields)+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join('<td>'+cell(row.get(k))+'</td>' for k in fields)+'</tr>' for row in rows)+'</tbody></table>'


def document(title,body):
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            '<title>'+cell(title)+'</title><style>body{font:16px system-ui;margin:2rem;max-width:100rem}'
            'table{border-collapse:collapse;width:100%}td,th{border:1px solid #bbb;padding:.4rem;'
            'text-align:left;vertical-align:top;overflow-wrap:anywhere}nav a{margin-right:1rem}</style>'
            '<h1>'+cell(title)+'</h1>'+body+'</html>')


def pages(output,kind,rows,fields):
    folder=output/'report-pages'
    if folder.is_symlink():raise ValueError('Report pages cannot be a symlink directory')
    folder.mkdir(exist_ok=True)
    iterator=iter(rows);count=page=0
    while True:
        chunk=list(islice(iterator,PAGE_SIZE))
        if not chunk:break
        page+=1;count+=len(chunk)
        # Raw full values stay in the original JSON/CSV. These are bounded
        # navigation rows, not replacements for findings or verification data.
        preview=[{k:text(row.get(k,'Not recorded'),400) for k in fields} for row in chunk]
        write_json(folder/f'{kind}-{page:08d}.json',{'page':page,'rows':preview,'display_only':True},compact=True)
        nav='<nav><a href="../index.html">Overview</a>'
        if page>1:nav+=f'<a href="{kind}-{page-1:08d}.html">Previous</a>'
        # A final page is rewritten below to remove the prospective next link.
        next_link=f'<a href="{kind}-{page+1:08d}.html">Next</a>'
        content=(nav+next_link+'</nav><p>Page '+str(page)+'. Cells are bounded display previews; '
                 'complete values and evidence remain in the original machine report.</p>'+table(preview,fields))
        file=folder/f'{kind}-{page:08d}.html'
        file.write_text(document(kind,content),encoding='utf-8')
        if file.stat().st_size>INDEX_LIMIT:raise ValueError('REPORT_PAGE_BUDGET_EXCEEDED')
    if page:
        final=folder/f'{kind}-{page:08d}.html'
        final.write_text(final.read_text().replace(next_link,''),encoding='utf-8')
    return {'total':count,'pages':page,'page_size':PAGE_SIZE,
            'first_html':f'report-pages/{kind}-00000001.html' if page else None,
            'first_json':f'report-pages/{kind}-00000001.json' if page else None}


def write(output,results):
    catalog={}
    catalog['findings']=pages(output,'findings',results['findings'],FIELDS)
    for name,key in (('missing','missing_interfaces'),('normalized','normalized_differences')):
        selected=set(results.get(key,[]))
        catalog[name]=pages(output,name,(f for f in results['findings'] if f['id'] in selected),FIELDS)
    catalog['packages']=pages(output,'packages',results.get('package_results',[]),PACKAGE_FIELDS)
    write_json(output/'report-pages/catalog.json',{'schema':'tizen-report-pages/1','display_only':True,**catalog})
    return catalog


def index(output,results,catalog):
    from .run_summary import verdict_rows
    handoff=results.get('run_summary',{})
    from .report_triage import triage_html
    from .replacement_focus import html as focus_html
    body=focus_html(results.get('replacement_checks',{}))
    if results.get('replacement_checks'):
        from .replacement_checks import html as replacement_html
        body+=replacement_html(results['replacement_checks'])
    if results.get('evidence_storage'):body+='<p>Object evidence: <code>python report_evidence.py --report REPORT --list-objects</code>, then <code>--object-id ID --kind structure</code> or <code>--ref</code> from CSV. <a href="object-evidence.json.gz">Object ID catalog</a>. Legacy mode: <code>report.evidence_storage: files</code>.</p>'
    body+='<p>Static and runtime verification are separate. UNKNOWN is not a pass; '
    body+='these pages do not certify product runtime compatibility.</p>'
    body+='<h2>Executive summary</h2>'+table([{'field':'Scope','value':results.get('scope','UNKNOWN')},
        {'field':'Compatibility','value':results['status']},
        {'field':'Comparison validity','value':results.get('comparison_validity','Not recorded')},
        {'field':'Pending owner review','value':results.get('review',{}).get('pending',0)},
        {'field':'Finding count','value':results['summary']['findings']},
        {'field':'Objective completion','value':handoff.get('objective_completion','Not recorded')},
        {'field':'Execution','value':handoff.get('execution_status','Not recorded')}],('field','value'))
    body+=table([{'question':question,'assessment':answer} for question,answer in verdict_rows(handoff.get('verdicts',{}))],
                ('question','assessment'))
    for title,kind in (('Detailed differences','findings'),('Missing interfaces','missing'),
                       ('Normalized differences','normalized'),('Package compatibility','packages')):
        meta=catalog[kind]
        body+='<h2>'+title+'</h2><p>Total: '+str(meta['total'])+'; shown: 0; hidden: '+str(meta['total'])+'. '
        if meta['pages']:
            body+='<a href="'+meta['first_html']+'">Browse '+str(meta['pages'])+' pages</a> · '
            body+='<a href="'+meta['first_json']+'">First bounded JSON page</a>'
        body+='</p>'
    if results.get('build_evidence'):
        from .build_evidence import render_summary
        body+='<h2>Build evidence and comparability</h2>'+table(
            [{'observation':label,'value':value} for label,value in render_summary(results['build_evidence'])],('observation','value'))
    from .structured_report import image_fact_rows
    image_rows=image_fact_rows(results)
    if image_rows:
        body+='<h2>Image byte inventory and loader facts</h2>'+table(
            [{'observation':label,'value':value} for label,value in image_rows],('observation','value'))
    body+='<h2>Collector execution</h2><p>'+cell(results.get('execution',{}).get('status','Not recorded'))+'</p>'
    body+='<h2>Complete data</h2><ul>'
    for name in ('run-summary.json','summary.md','findings.csv','packages.csv','elf-symbol-summary.csv',
                 'symbol-differences.csv','report-pages/catalog.json'):
        if (output/name).is_file():body+='<li><a href="'+name+'">'+name+'</a></li>'
    from .artifacts import STRUCTURE_CSV,ANALYSIS_EXPORTS
    for name in (*STRUCTURE_CSV,*ANALYSIS_EXPORTS):
        if (output/name).is_file():body+='<li><a href="'+name+'">'+name+'</a></li>'
    body+='</ul><p>No full results JSON is automatically loaded. Display previews never remove original findings or evidence.</p>'
    display=results.get('comparison_labels',{'baseline':'baseline','candidate':'candidate'})
    from .report_front import html_front
    body=html_front(results,output)+body
    payload=document('Tizen image compatibility — '+display['baseline']+' → '+display['candidate'],body).encode()
    if len(payload)>INDEX_LIMIT:raise ValueError('REPORT_INDEX_BUDGET_EXCEEDED')
    (output/'index.html').write_bytes(payload)
