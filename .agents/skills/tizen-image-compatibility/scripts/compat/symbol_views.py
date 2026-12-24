"""Separated symbol views reuse existing inventories and verdicts, never regrade."""
from collections import defaultdict
import gzip,json
from .analysis_detail import read_detail
from .report_io import csv_reader
from .symtab import for_object,symbol_table
from .resources import paired_objects
from .artifacts import gzip_errors

FIELDS=('type','value','size','section','binding','visibility','definition_state')


def internal(root,obj):
    if not obj:return symbol_table([],status='NOT_EXECUTED',reason_codes=['OBJECT_UNPAIRED'])
    value=obj.get('symbol_inventory',{})
    if value.get('detail_file'):
        detail=read_detail(root,value['detail_file'])
        if 'tables' in detail:return detail['tables']['.symtab']
    value=obj.get('symtab',{})
    detail=read_detail(root,value['detail_file']) if value.get('detail_file') else value
    return symbol_table(detail.get('symbols',()),status=detail.get('status','NOT_EXECUTED'),
                        reason_codes=detail.get('reason_codes',['SYMTAB_NOT_OBSERVED']))


def internal_changes(component,left,right):
    if left['status']!='COMPLETE' or right['status']!='COMPLETE':
        yield {'component':component,'status':'UNKNOWN','reason_code':'INTERNAL_INVENTORY_NOT_COMPARABLE',
               'baseline_status':left['status'],'candidate_status':right['status'],
               'baseline_reasons':left['reason_codes'],'candidate_reasons':right['reason_codes']};return
    maps=[defaultdict(list),defaultdict(list)];anonymous=[]
    for table,values in zip((left,right),maps):
        missing=0
        for row in table['symbols']:
            if row['name']:values[row['name']].append(row)
            elif not row.get('null_symbol'):missing+=1
        anonymous.append(missing)
    if any(anonymous):yield {'component':component,'status':'UNKNOWN','reason_code':'UNNAMED_INTERNAL_ROWS_NOT_PAIRED',
                             'baseline_rows':anonymous[0],'candidate_rows':anonymous[1]}
    for name in sorted(maps[0].keys()|maps[1].keys()):
        old,new=maps[0].get(name,()),maps[1].get(name,())
        if len(old)>1 or len(new)>1:
            yield {'component':component,'symbol':name,'status':'UNKNOWN','reason_code':'INTERNAL_NAME_AMBIGUOUS',
                   'baseline_rows':len(old),'candidate_rows':len(new)};continue
        a,b=(old[0] if old else None),(new[0] if new else None)
        fields=[key for key in FIELDS if (a or {}).get(key)!=(b or {}).get(key)]
        if a and b and not fields:continue
        yield {'component':component,'symbol':name,'status':'OBSERVATION','reason_code':'INTERNAL_SYMBOL_DIFFERENCE',
               'change':'ADDED' if a is None else 'REMOVED' if b is None else 'CHANGED',
               'changed_fields':fields,'baseline':a,'candidate':b,'matching':'EXACT_NAME_OBSERVATION_ONLY_NOT_EQUIVALENCE'}


def table_counts(root,a,b,config):
    path=root/'structure-symbol-counts.csv.gz'
    if path.is_file():
        with gzip_errors(path),gzip.open(path,'rt',newline='') as stream:
            for row in csv_reader(stream):
                value=json.loads(row['record'])
                yield row['side'],row['object_path'],value['table'],{'status':row['collection_status'],**value}
    else:
        for side,m in (('baseline',a),('candidate',b)):
            for obj in m.get('elf_objects',()):
                limit=min(4*1024**2,config['analysis']['max_readelf_bytes'])
                for name,value in for_object(root,obj,limit=limit)['tables'].items():yield side,obj['path'],name,value


def type_rows(root,a,b,config):
    for side,path,name,table in table_counts(root,a,b,config):
        counts=table['counts'].get('by_type',{})
        for kind in sorted(set(counts)|{'FUNC','OBJECT','TLS'}):
            known=table['status'] in ('COMPLETE','ABSENT')
            yield {'side':side,'component':path,'table':name,'type':kind,'count':counts.get(kind,0 if known else None),
                   'status':'OBSERVATION' if known else 'UNKNOWN','reason_code':'SYMBOL_TYPE_COUNT',
                   'inventory_status':table['status'],'counts_scope':table.get('counts_scope','OBSERVED_ROWS_ONLY')}


def gaps(root,a,b,config):
    for side,path,name,table in table_counts(root,a,b,config):
        if table['status'] not in ('COMPLETE','ABSENT'):
            yield {'side':side,'component':path,'table':name,'status':'UNKNOWN','reason_code':'SYMBOL_VIEW_COVERAGE_GAP',
                   'inventory_status':table['status'],'source_reasons':table.get('reason_codes',[])}
    for side,m in (('baseline',a),('candidate',b)):
        for obj in m.get('elf_objects',()):
            if not obj.get('export_inventory_complete') and obj.get('export_inventory_status')!='NOT_APPLICABLE':
                yield {'side':side,'component':obj['path'],'table':'EXPORT_CONTRACT','status':'UNKNOWN',
                       'reason_code':'EXPORT_VIEW_INCOMPLETE','source_reasons':obj.get('export_incomplete_reasons',[])}
            if not obj.get('complete'):
                yield {'side':side,'component':obj['path'],'table':'IMPORT_REQUIREMENTS','status':'UNKNOWN',
                       'reason_code':'IMPORT_VIEW_NOT_COMPLETE'}


def export_rows(result):
    for f in result.get('findings',()):
        if f.get('dimension')=='abi' and f.get('reason_code') not in ('DIMENSION_NOT_EXECUTED','DWARF_ABI_UNAVAILABLE'):
            yield {'component':f.get('component'),'finding_id':f['id'],'symbol_or_contract':f.get('interface'),
                'status':'OBSERVATION','reason_code':'EXISTING_EXPORT_ABI_CONTRACT','original_status':f['status'],
                'original_reason_code':f.get('reason_code'),'original_detail_reference':{'finding_id':f['id'],'fields':['baseline','candidate']},
                'source_view':'findings.csv','policy':'Existing public-ABI verdict, not a new comparison.'}


def import_rows(a,b):
    for side,m in (('baseline',a),('candidate',b)):
        for obj in m.get('elf_objects',()):
            for symbol in obj.get('imports',()):
                yield {'side':side,'component':obj['path'],'status':'NOT_VERIFIED','reason_code':'IMPORT_REQUIREMENT_INVENTORY',
                    'symbol':symbol,'version_file':symbol.get('version_file'),
                    'strength':'WEAK' if symbol.get('binding')=='WEAK' else 'STRONG' if symbol.get('binding') in ('GLOBAL','GNU_UNIQUE','UNIQUE') else 'UNKNOWN',
                    'needed_count':len(obj.get('needed',[])),'needed_reference':'Side manifest elf_objects[].needed',
                    'resolution':'NOT_REEVALUATED','resolution_view':'requirement-findings.csv',
                    'copy_satisfied_in_object':symbol.get('defined_in_object',False)}


def write(output,a,b,result,config,artifacts):
    from .observation_reports import emit
    def changes():
        for component,left,right in paired_objects(a,b,result.get('repository')):
            yield from internal_changes(component,internal(output,left),internal(output,right))
    sources=(('export-compatibility-observations.csv',export_rows(result)),('import-requirements.csv',import_rows(a,b)),
             ('internal-symbol-differences.csv',changes()),('symbol-type-statistics.csv',type_rows(output,a,b,config)),
             ('symbol-view-gaps.csv',gaps(output,a,b,config)))
    files={};counts={}
    for name,rows in sources:
        summary=emit(output,name,rows,config,artifacts);files.update(summary['files']);counts[name]=summary['rows']
    return {'status':'OBSERVATIONS_ONLY','rows':sum(counts.values()),'files':files,'view_counts':counts,
            'reused_sources':['structure-symbol-inventory.csv.gz','structure-symbol-counts.csv.gz','elf-symbol-summary.csv','symbol-differences.csv','requirement-findings.csv'],
            'policy':'No new ABI or loader verdict; incomplete and stripped internal tables cannot prove removals.'}
