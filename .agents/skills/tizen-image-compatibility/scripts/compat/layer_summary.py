"""Bounded, count-only review of the small operator handoff, never raw reports."""
import json
import math
from pathlib import Path
from .core import InputError

LAYERS=('structure','symtab','relocations','relocation_totals','runtime_symbol_observations','object_formats',
        'functions','rootfs_content','loader_profile','build_evidence','verification_plans')
KEYS=set(('baseline candidate counts observed by_type by_class by_format by_status by_reason status_counts '
    'objects symbols total containers gcc_lto_elf_objects relr_encoded_entries relr_decoded_relocations '
    'wall_seconds worker_seconds process_peak_rss_bytes unique_contents files bytes matched unmatched '
    'D A P F A_over_D P_over_P_plus_F P_over_D '
    'COMPLETE PARTIAL NOT_EXECUTED NOT_REQUESTED NOT_APPLICABLE PARSE_ERROR ABSENT_STRIPPED '
    'IDENTICAL COMPATIBLE INCOMPATIBLE UNKNOWN FAILED SUCCESS AR LLVM_BITCODE GCC_LTO_IR ELF OTHER '
    'TLS COPY IRELATIVE PLT_GOT RELATIVE FUNC IFUNC OBJECT LOCAL GLOBAL WEAK GNU_UNIQUE '
    'structure symtab relocations functions rootfs_content build_evidence loader_profile '
    'hashed_files hashed_bytes regular_files unmeasured_files stored_records records '
    'decoded_bytes decode_failed_bytes undecoded_bytes exec_bytes attributed_bytes unattributed_bytes '
    'mapping_data_bytes undecoded_mode_unknown_bytes instructions stdout_bytes by_source '
    'SYMTAB DYNSYM MATCHED_DEBUG_SYMTAB function_layer matching MATCHED UNMATCHED ONE_TO_MANY MANY_TO_ONE '
    'AMBIGUOUS isa_candidates compiler_families linker_families objects_with_observations '
    'GCC CLANG LLD BFD cache config entry_count unverified_provider_records conflicts').split())
PREFIXES=('ELF_','STRUCTURE_','RELR_','RELOCATION_','SYMTAB_','OBJECT_','AR_','ARCHIVE_','TOOL_',
          'THIN_','FUNCTION_','CODEGEN_','UNDECODED_','UNSUPPORTED_','INPUT_','LOADER_','BUILD_','ROOTFS_',
          'R_ARM_','R_AARCH64_','R_X86_64_','R_386_','aeabi_','cxx11_abi_')


def numeric(value,depth=0):
    if type(value) in (int,float) and math.isfinite(value):return value
    if not isinstance(value,dict) or depth>12:return None
    result={}
    for key,item in value.items():
        if not isinstance(key,str) or len(key)>96:continue
        if key not in KEYS and not key.startswith(PREFIXES):continue
        if any(c not in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_' for c in key):continue
        observation=numeric(item,depth+1)
        if observation is not None:result[key]=observation
    return result


def summarize(value):
    result={key:numeric(value.get(key,{})) for key in ('finding_counts','measurements')}
    for key in LAYERS:
        result[key]=numeric(value[key]) if key in value else {'status':'NOT_EXECUTED'}
    return result


def read_summary(output,*,limit=8*1024**2):
    file=Path(output)/'run-summary.json'
    if file.is_symlink():raise InputError('LAYER_SUMMARY_UNSAFE_INPUT')
    with file.open('rb') as stream:data=stream.read(limit+1)
    if len(data)>limit:raise InputError('LAYER_SUMMARY_BUDGET_EXCEEDED')
    value=json.loads(data)
    if not isinstance(value,dict):raise InputError('LAYER_SUMMARY_INVALID')
    return summarize(value)
