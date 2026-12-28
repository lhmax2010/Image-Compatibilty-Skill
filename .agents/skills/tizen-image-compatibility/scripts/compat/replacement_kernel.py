"""Observed kernel configuration is not the running kernel's identity."""
import re
from .replacement_checks import Pair
KEYS=('CONFIG_CC_IS_CLANG','CONFIG_LTO_CLANG','CONFIG_CFI_CLANG')
def config_observation(manifest):
    rows={row['path']:row for group in ('kernel','configurations') for row in manifest.get(group,[]) if row.get('path')=='/boot/config' or row.get('path','').startswith('/boot/config-')}
    if len(rows)!=1:return {'status':'NOT_EXECUTED' if not rows else 'NOT_VERIFIED','reason':'KERNEL_CONFIG_UNAVAILABLE' if not rows else 'KERNEL_CONFIG_AMBIGUOUS','flags':{}}
    values={};record=next(iter(rows.values()))
    for key in KEYS:
        matches=re.findall(r'^'+key+r'=(y|n)\s*$|^# '+key+r' is not set\s*$',record.get('normalized',''),re.M)
        flags=[entry or 'n' for entry in matches]
        # The pattern has one capture; explicit "not set" is an empty capture.
        values[key]=flags[0] if len(flags)==1 else None
    return {'status':'COMPLETE' if all(v is not None for v in values.values()) else 'PARTIAL','flags':values,'source':record['path']}

def kernel(a,b,config,output,repository):
    left,right=map(config_observation,(a,b));rows=[];findings=[]
    for key in KEYS:
        x,y=left['flags'].get(key),right['flags'].get(key)
        rows.append({'component':'kernel config','kind':'FLAG','key':key,'baseline':x,'candidate':y,'changed':x!=y if x is not None and y is not None else None,
            'status':'OBSERVED' if x is not None and y is not None else 'NOT_VERIFIED','reason':'KERNEL_CONFIG_UNAVAILABLE_OR_INCOMPLETE' if x is None or y is None else ''})
    for obj in b.get('elf_objects',[]):
        if not obj['path'].endswith('.ko'):continue
        families={v['family'] for v in obj.get('build_evidence',{}).get('observed',[]) if v.get('role')=='compiler' and v.get('source')=='ELF_COMMENT' and v.get('family') in ('GCC','CLANG')}
        risk=right['flags'].get('CONFIG_CFI_CLANG')=='y' and families=={'GCC'}
        rows.append({'component':obj['path'],'kind':'MODULE','candidate':sorted(families),'status':'OBSERVED' if len(families)==1 and right['flags'].get('CONFIG_CFI_CLANG') is not None else 'NOT_VERIFIED','reason':'KERNEL_MODULE_CFI_RISK' if risk else 'MODULE_OR_KERNEL_COMPILER_UNVERIFIED' if len(families)!=1 else ''})
        if risk:findings.append(Pair(obj['path'],None,obj,output).emit('KERNEL_MODULE_CFI_RISK',None,{'config_cfi_clang':'y','module_compiler':'GCC','evidence_source':'ELF_COMMENT','kernel_identity':'IMAGE_CONFIG_NOT_BOOTED'},dimension='kernel',severity='HIGH'))
    return rows,findings
KERNEL_PROBE=('kernel_compiler','kernel-compiler-changes.csv',('component','kind','key','baseline','candidate','changed','status','reason'),kernel)
