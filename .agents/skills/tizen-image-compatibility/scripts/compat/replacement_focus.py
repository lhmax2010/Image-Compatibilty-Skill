"""Operator-declared replacement scope does not prove behavior or causality."""
from html import escape
CHANGES=('libc','cxx_runtime','compiler','linker','opt_level','kernel_compiler')
RELATED={'libc':('section_presence','elf_kind','hardening','time64_lfs','glibc_components'),
 'cxx_runtime':('cxx_boundary','unwinder','arm_unwind','build_flags'),
 'compiler':('section_presence','elf_kind','hardening','arm_unwind','build_flags'),
 'linker':('section_presence','elf_kind','hardening','unwinder'),
 'opt_level':('build_flags','hardening','arm_unwind'),'kernel_compiler':('kernel_compiler',)}

def focus(summary,changes):
    selected={key for change in changes for key in RELATED[change]};checks=summary.get('checks',{})
    return {'changes':list(changes),'checks':{key:checks.get(key,{'status':'NOT_EXECUTED','reason':'PROBE_NOT_AVAILABLE'}) for key in sorted(selected)},
        'unverified':[{'check':key,'status':'NOT_VERIFIED','reason':checks.get(key,{}).get('reason','PROBE_EVIDENCE_INCOMPLETE')} for key in sorted(selected) if checks.get(key,{}).get('status')!='COMPLETE']+
        [{'check':change+': target behavior','status':'NOT_VERIFIED','reason':'TARGET_EXECUTION_NOT_PERFORMED'} for change in changes],
        'scope':'OPERATOR_DECLARED_REPLACEMENT_NOT_CAUSALITY_OR_RUNTIME_CERTIFICATION'}

def markdown(summary):
    data=summary.get('focus',{})
    if not data.get('changes'):return []
    from .report_text import markdown_text
    rows=['## Declared replacements: '+', '.join(data['changes']),'','Related static probe results (not compatibility certification):','']
    rows+=['- '+key+': '+row['status']+'; observations: '+markdown_text(row.get('new_findings_by_reason',{})) for key,row in data['checks'].items()]
    rows+=['','Unverified checks:']+['- '+row['check']+': NOT_VERIFIED — '+row['reason'] for row in data['unverified']]
    return rows+['','']

def html(summary):
    lines=markdown(summary)
    return '<section id="replacement-focus"><h2>Declared replacements</h2>'+''.join('<p>'+escape(line)+'</p>' for line in lines if line)+'</section>' if lines else ''
