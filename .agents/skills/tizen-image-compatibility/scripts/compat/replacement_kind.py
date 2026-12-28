"""Executable/shared-object transitions require complete structure on both sides."""
EXEC={'STATIC_EXECUTABLE','NON_PIE_EXECUTABLE','PIE_EXECUTABLE'}
KNOWN=EXEC|{'SHARED_LIBRARY'}
def kind(pair,totals):
    row={'component':pair.component,'status':'NOT_VERIFIED','reason':'KIND_EVIDENCE_UNAVAILABLE'}
    if not pair.complete:return [row],[]
    a,b=pair.details;left,right=a.get('exec_kind','UNCERTAIN'),b.get('exec_kind','UNCERTAIN')
    interp=[any(p['type']=='INTERP' for p in d.get('program_headers',[])) for d in (a,b)]
    row.update(baseline_kind=left,candidate_kind=right,baseline_interp=interp[0],candidate_interp=interp[1])
    if left not in KNOWN or right not in KNOWN:return [row],[]
    changed=(left in EXEC)!=(right in EXEC) or (left=='PIE_EXECUTABLE')!=(right=='PIE_EXECUTABLE') or interp==[True,False]
    row.update(status='COMPLETE',reason='ELF_KIND_CHANGED' if changed else 'NO_OBSERVED_CHANGE')
    return [row],[pair.emit('ELF_KIND_CHANGED',{'kind':left,'pt_interp':interp[0]},{'kind':right,'pt_interp':interp[1]},severity='HIGH' if left in EXEC and right=='SHARED_LIBRARY' else 'MEDIUM')] if changed else []
KIND_PROBE=('elf_kind','elf-kind-changes.csv',('component','status','reason','baseline_kind','candidate_kind','baseline_interp','candidate_interp'),kind)
