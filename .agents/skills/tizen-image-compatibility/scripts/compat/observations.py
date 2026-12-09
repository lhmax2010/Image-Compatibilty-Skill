"""Closed risk selection; ordinary new-layer differences are lossless sidecars."""
from collections import Counter
from .core import canonical,digest

ORIGINS={'structured_analysis_v1_4','rootfs_content_v1_4','build_evidence_v1_4','codegen_v1_4','verification_plan_v1_4'}
RISKS={'TEXTREL_ADDED','EXECSTACK_ADDED','RELRO_REMOVED','RELRO_REDUCED','PT_LOAD_ALIGNMENT_DECREASED',
       'RELR_ADDED_LOADER_CAPABILITY_UNKNOWN','IRELATIVE_ADDED','TLS_MODEL_CHANGED','COPY_RELOCATION_SIZE_CHANGED',
       'COPY_RELOC_SIZE_CHANGED','DYNAMIC_FLAGS_RISK','ARM_ATTRIBUTE_CHANGED','HELPER_ABI_CHANGED',
       'LTO_IR_IN_SHIPPED_ARCHIVE','UNSUPPORTED_ISA_CANDIDATE','TOOLCHAIN_LABEL_MISMATCH',
       'PT_LOAD_PAGE_SIZE_UNSUPPORTED','LOADER_RELOCATION_UNSUPPORTED','ARM_ABI_REPRESENTATION_CHANGED'}


def owned_files(manifest):
    paths={o.get('path') for o in manifest.get('elf_objects',[])}
    for package in manifest.get('packages',[]):
        for entry in package.get('files',[]):
            value=entry.get('path') if isinstance(entry,dict) else entry
            if isinstance(value,str):paths.add(value)
    return paths


def partition(rows,a,b):
    risks=[];observed=[];seen={};owned=owned_files(a)
    for row in rows:
        reason=row.get('reason_code');new=row.get('analysis_origin') in ORIGINS
        qualified_removed=(reason=='ROOTFS_ENTRY_REMOVED' and row.get('component') in owned
            and (not isinstance(row.get('baseline'),dict) or row['baseline'].get('type')!='directory'))
        if new and qualified_removed:
            from .risk_precision import removed_replacement
            replacement=removed_replacement(row,a,b)
            if replacement:
                row=row|{'risk_details':replacement};qualified_removed=False
            else:row=row|{'risk_details':{'subreason':'REMOVED_WITHOUT_SAME_SONAME_REPLACEMENT'}}
        if not new or reason in RISKS or qualified_removed:risks.append(row);continue
        value=row|{'status':'OBSERVED_DIFFERENCE','former_finding_status':row.get('status')}
        value['observation_id']='OBS-'+digest(canonical(value).encode())[:32]
        if value['observation_id'] in seen:
            if value!=seen[value['observation_id']]:raise ValueError('Observation identity collision')
            continue
        seen[value['observation_id']]=value;observed.append(value)
    return risks,observed


def persist(rows,tools,*,csv=True):
    from .analysis_detail import publish
    from .report_io import csv_rows
    from .artifacts import record_report_artifact
    pages=[]
    for start in range(0,len(rows),500):
        detail={'format':'STATIC_OBSERVATIONS','status':'COMPLETE','reason_codes':[],'records':rows[start:start+500]}
        page=publish(tools,'structure',detail)
        if detail.get('status')!='COMPLETE':raise ValueError('OBSERVATION_DETAIL_INCOMPLETE')
        pages.append(page)
    if csv:
        columns=('observation_id','id','component','interface','status','reason_code','analysis_origin','baseline','candidate','analysis_details','risk_details')
        path=tools.output/'observations.csv';csv_rows(path,columns,rows)
        tools.artifact_integrity[path.name]=record_report_artifact(path)
    return {'count':len(rows),'by_reason':dict(Counter(r['reason_code'] for r in rows)),'detail_files':pages}
