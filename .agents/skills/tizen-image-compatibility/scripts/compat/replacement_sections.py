"""Section presence, including prelink metadata, not inferred loader outcomes."""
from collections import defaultdict
import re
from .report_io import csv_rows

PRELINK={'.gnu.liblist','.gnu.libstr','.gnu.conflict','.gnu.prelink_undo','.dynbss','.sdynbss'}
def category(section):
    name=section['name']
    if name in PRELINK or section.get('type')=='GNU_LIBLIST' or section.get('type_id')==0x6ffffff7:return 'PRELINK'
    if name.startswith(('.ARM.exidx','.ARM.extab','.eh_frame','.gcc_except_table')):return 'UNWIND'
    if name in ('.hash','.gnu.hash') or section.get('type') in ('HASH','GNU_HASH'):return 'HASH'
    if name.startswith(('.debug','.zdebug','.stab')):return 'DEBUG'
    if name.startswith(('.comment','.note','.gnu.attributes','.ARM.attributes','.llvm','.gnu.lto','.GCC.command.line')):return 'TOOLCHAIN_METADATA'
    if re.fullmatch('[A-Za-z_][A-Za-z0-9_]*',name) or name.startswith(('.gnu.linkonce','.relro_padding')):return 'LINKER_LAYOUT'
    if section.get('flags',0)&2:return 'LOAD_RUNTIME'
    return 'CUSTOM'

def normalized(name):
    for prefix in ('.text.','.data.','.rodata.','.bss.','.debug_','.zdebug_','.gnu.lto_','.gnu.linkonce.'):
        if name.startswith(prefix):return prefix+'*'
    return name

def sections(detail):
    out=defaultdict(list)
    for row in detail.get('sections',[]):
        if row.get('name'):out[row['name']].append(row)
    return out

def view(rows):
    return [{'name':s['name'],'type':s.get('type'),'flags':s.get('flags'),'bytes':s.get('size',s.get('file_bytes')),'file_bytes':s.get('file_bytes'),'category':category(s)} for s in rows]

def presence(pair,totals):
    base={'component':pair.component,'baseline_sha256':(pair.old or {}).get('sha256'),'candidate_sha256':(pair.new or {}).get('sha256')}
    if not pair.complete:return [base|{'status':'NOT_VERIFIED','reason':'PAIR_OR_COMPLETE_STRUCTURE_UNAVAILABLE'}],[]
    left,right=map(sections,pair.details);removed=left.keys()-right.keys();added=right.keys()-left.keys();findings=[]
    for names,mapping,side in ((removed,left,'removed'),(added,right,'added')):
        for name in sorted(names):
            for record in mapping[name]:
                key=(normalized(name),category(record),side)
                totals[key]+=1
                totals[key+('bytes',)]+=record.get('file_bytes',record.get('size',0)) or 0
    def emit(reason,names,severity='MEDIUM',dimension='elf'):
        if names:findings.append(pair.emit(reason,view([s for n in sorted(names) for s in left.get(n,[])]),view([s for n in sorted(names) for s in right.get(n,[])]),severity=severity,dimension=dimension))
    emit('BUILD_ID_REMOVED',removed&{'.note.gnu.build-id'})
    if '.hash' in removed:
        emit('DT_HASH_REMOVED',{'.hash'},'LOW' if '.gnu.hash' in right else 'MEDIUM')
    for names,reason,mapping in ((removed,'PRELINK_REMOVED',left),(added,'PRELINK_ADDED',right)):
        hits={n for n in names if any(category(s)=='PRELINK' for s in mapping[n])}
        if hits:
            # One observation per ELF. If both directions occur, retain the
            # existing removal record; the CSV still preserves both directions.
            emit(reason,hits,'INFO','performance')
            break
    emit('UNWIND_TABLE_REMOVED',removed&{'.ARM.exidx','.eh_frame'})
    imports={s.get('name','').split('@')[0] for s in (pair.old or {}).get('imports',[])}
    candidates={n for n in removed if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',n) and any(s.get('flags',0)&2 for s in left[n])}
    reloc=(pair.old or {}).get('relocations',{})
    if candidates and reloc.get('detail_file'):
        from .analysis_detail import read_detail
        detail=read_detail(pair.root,reloc['detail_file'])
        for record in detail.get('records',[]):
            symbol=record.get('symbol')
            if isinstance(symbol,dict):imports.add(symbol.get('name','').split('@')[0])
            elif isinstance(symbol,str):imports.add(symbol.split('@')[0])
            if isinstance(record.get('symbol_name'),str):imports.add(record['symbol_name'].split('@')[0])
    for name in sorted(removed):
        if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',name) and any(s.get('flags',0)&2 for s in left[name]) and imports&{'__start_'+name,'__stop_'+name}:
            findings.append(pair.emit('LINKER_SET_SECTION_REMOVED',view(left[name]),None,subject=name))
    return [base|{'status':'COMPLETE','baseline_only':view([s for n in sorted(removed) for s in left[n]]),
                  'candidate_only':view([s for n in sorted(added) for s in right[n]])}],findings

SECTION_PROBE=('section_presence','section-presence.csv',('component','baseline_sha256','candidate_sha256','status','reason','baseline_only','candidate_only'),presence)

def section_summary(output,totals):
    keys=sorted(k for k in totals if len(k)==3)
    csv_rows(output/'section-presence-summary.csv',('section','category','direction','occurrences','file_bytes'),
        ({'section':k[0],'category':k[1],'direction':k[2],'occurrences':totals[k],'file_bytes':totals.get(k+('bytes',),0)} for k in keys))
    return 'section-presence-summary.csv'
