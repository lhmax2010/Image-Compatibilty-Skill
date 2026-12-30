"""Report projections only; observed imports do not prove runtime binding."""
from .observation import Importers, identity


def confirmed(findings):
    return (f for f in findings if f.get('status')=='INCOMPATIBLE' and
            f.get('removal_context',{}).get('observed_importers',{}).get('baseline',0)>0)


def confirmed_rows(findings,a,b):
    index=Importers(a['elf_objects'],b['elf_objects']).sides['baseline']
    for f in confirmed(findings):
        symbol=f.get('baseline')
        symbol=symbol if isinstance(symbol,dict) else {'name':str(symbol or f['interface'])}
        key=identity(symbol);paths=set(index.get(key,()))
        if key[1] is not None and '@@' in symbol.get('name',''):paths.update(index.get((key[0],None),()))
        paths.discard(f['component'])
        yield {'finding_id':f['id'],'reason_code':f.get('reason_code'),'symbol':symbol.get('name',f['interface']),
               'library':f['component'],'baseline_importer_count':f['removal_context']['observed_importers']['baseline'],
               'example_importers':sorted(paths)[:5]}


def confirmed_symbol_groups(findings,a=None,b=None):
    """Presentation only: full importer-set unions, never CSV example lists."""
    from collections import Counter
    index=Importers(a['elf_objects'],b['elf_objects']).sides['baseline'] if a is not None and b is not None else None
    groups={};providers=set()
    for f in confirmed(findings):
        symbol=f.get('baseline')
        symbol=symbol if isinstance(symbol,dict) else {'name':str(symbol or f['interface'])}
        name=symbol.get('name',f['interface'])
        group=groups.setdefault(name,{'providers':set(),'consumers':set(),'counts':set(),'complete':index is not None,'reasons':Counter()})
        group['providers'].add(f['component']);providers.add(f['component'])
        count=f['removal_context']['observed_importers']['baseline'];group['counts'].add(count)
        group['reasons'][f.get('reason_code','UNSPECIFIED')]+=1
        if index is not None:
            key=identity(symbol);paths=set(index.get(key,()))
            if key[1] is not None and '@@' in name:paths.update(index.get((key[0],None),()))
            paths.discard(f['component']);group['consumers'].update(paths)
            if len(paths)!=count:group['complete']=False
    rows=[]
    for name,g in groups.items():
        count=len(g['consumers']) if g['complete'] else next(iter(g['counts'])) if index is None and len(g['providers'])==1 and len(g['counts'])==1 else None
        rows.append({'symbol':name,'provider_files':len(g['providers']),'baseline_importer_count':count,
            'consumer_count_basis':'UNION_OF_OBSERVED_BASELINE_IMPORTER_PATHS' if g['complete'] else 'SINGLE_PROVIDER_STORED_COUNT' if count is not None else 'NOT_RECORDED',
            'reasons':dict(sorted(g['reasons'].items()))})
    rows.sort(key=lambda row:(-(row['baseline_importer_count'] if row['baseline_importer_count'] is not None else -1),-row['provider_files'],row['symbol']))
    return {'symbols':len(rows),'provider_files':len(providers),'grouping':'EXACT_SYMBOL_TEXT_INCLUDING_VERSION',
        'count_scope':'Files and observed consumer paths are distinct within each symbol; not additive across symbols.', 'examples':rows[:5]}


TRIAGE_COLUMNS=('library','package','confirmed_risks','affected_importers','review_groups','main_reasons','importer_coverage','alternative_provider','alternative_risks','alternative_importer_associations','provider_scope')


def library_rows(findings,a,b,packages=()):
    """Existing observation projection; no Finding is mutated or reclassified."""
    from collections import Counter,defaultdict
    owners=defaultdict(set)
    for package in packages:
        for key in ('owned_interfaces','candidate_interfaces'):
            for obj in (package.get(key) or {}).get('elf',[]):owners[obj['path']].add(package['id'])
    from .triage_providers import Alternatives,SCOPE
    eligible=list(confirmed(findings));alternatives=Alternatives(a,b,eligible)
    rows={};index=Importers(a['elf_objects'],b['elf_objects']).sides['baseline']
    def row(path):
        return rows.setdefault(path,{'library':path,'package':','.join(sorted(owners[path])) or 'UNKNOWN',
            'confirmed_risks':0,'_importers':set(),'_groups':set(),'_reasons':Counter(),'importer_coverage':'COMPLETE','_alternative_risks':0,'alternative_importer_associations':0,'provider_scope':SCOPE})
    for f in eligible:
        r=row(f['component']);r['confirmed_risks']+=1;r['_reasons'][f.get('reason_code','UNKNOWN')]+=1
        symbol=f.get('baseline');symbol=symbol if isinstance(symbol,dict) else {'name':str(symbol or f['interface'])}
        key=identity(symbol);paths=set(index.get(key,()))
        if key[1] is not None and '@@' in symbol.get('name',''):paths.update(index.get((key[0],None),()))
        paths.discard(f['component']);r['_importers'].update(paths)
        hits=alternatives.lookup(f,paths);r['alternative_importer_associations']+=hits
        if paths and hits==len(paths) and len(paths)==f['removal_context']['observed_importers']['baseline']:r['_alternative_risks']+=1
        if len(paths)<f['removal_context']['observed_importers']['baseline']:r['importer_coverage']='PARTIAL'
    for f in findings:
        review=f.get('review')
        if not review or review.get('review_decision'):continue
        path=review.get('path') or f['component'];r=row(path)
        ident=review.get('group_review_id')
        if ident:r['_groups'].add(ident)
        if r['package']=='UNKNOWN' and review.get('package'):r['package']=review['package']
    result=[]
    for r in rows.values():
        r['alternative_risks']=r.pop('_alternative_risks')
        r['alternative_provider']='POSSIBLE' if r['confirmed_risks'] and r['alternative_risks']==r['confirmed_risks'] else 'PARTIAL' if r['alternative_importer_associations'] else 'NOT_OBSERVED_OR_UNVERIFIED' if r['confirmed_risks'] else 'NOT_APPLICABLE'
        r['affected_importers']=len(r.pop('_importers'));r['review_groups']=len(r.pop('_groups'))
        r['main_reasons']='; '.join(k+':'+str(v) for k,v in sorted(r.pop('_reasons').items(),key=lambda kv:(-kv[1],kv[0])))
        result.append(r)
    return sorted(result,key=lambda r:(0 if r['confirmed_risks'] and r['alternative_provider']!='POSSIBLE' else 1 if r['confirmed_risks'] else 2,-r['affected_importers'],-r['confirmed_risks'],r['package'],r['library']))


def triage_markdown(rows):
    from .report_text import markdown_text
    columns=('Library','Package','Confirmed risks','Distinct importers','Review groups','Main reasons','Importer coverage','Alternative provider','Risks with possible alternative','Alternative importer associations','Provider scope')
    if not rows:return ['## Most affected libraries (top 20)','','No risk or pending-review rows.','']
    lines=['## Most affected libraries (top 20)','','<details><summary>Risk and pending-review details (collapsed by default)</summary>','',
           '| '+' | '.join(columns)+' |','| '+' | '.join('---' for _ in columns)+' |']
    lines+=['| '+' | '.join(markdown_text(r[k]).replace('|','&#124;').replace('\n',' ') for k in TRIAGE_COLUMNS)+' |' for r in rows[:20]]
    return lines+['','</details>','','Full library triage: [triage.csv](triage.csv). Alternative-provider rows are positive possibilities in an available-set name graph, not verified loader binding; original findings and risk counts remain unchanged.','']


def triage_html(rows):
    import html
    columns=('Library','Package','Confirmed risks','Distinct importers','Review groups','Main reasons','Importer coverage','Alternative provider','Risks with possible alternative','Alternative importer associations','Provider scope')
    if not rows:return '<section id="library-triage"><h2>Most affected libraries (top 20)</h2><p>No risk or pending-review rows.</p></section>'
    return ('<section id="library-triage"><h2>Most affected libraries (top 20)</h2><details><summary>Risk and pending-review details (collapsed by default)</summary>'
        '<table><thead><tr>'+''.join('<th>'+x+'</th>' for x in columns)+'</tr></thead><tbody>'+
        ''.join('<tr>'+''.join('<td>'+html.escape(str(r[k]))+'</td>' for k in TRIAGE_COLUMNS)+'</tr>' for r in rows[:20])+
        '</tbody></table></details><p><a href="triage.csv">Full triage CSV</a>; possible providers and observed imports are not Runtime binding proof.</p></section>')
