"""Three additional static synthetic scenarios; never execute emitted ELF bytes."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import struct
import sys


def added(out,skill,*,compile_file,report,pair,sources,check):
    sys.path.insert(0,str(skill/'scripts'))
    from compat.elf_struct import read_structure
    from compat.core import Tools,load_config,read_manifest
    from compat.analysis_detail import publish,read_detail,restore_details
    from compat.codegen import function_inventory,DisassemblySink
    from compat.report import save_manifests
    from compat.report_io import manifest_path
    from make_structured_fixture import arm_isa_fixture

    def config(name,extra):
        file=out/(name+'.json');file.write_text(json.dumps(extra));return ['--config',file]

    roots=sources(out/'structure-fixture');c=out/'structure-fixture.c'
    c.write_text('static int value; int *fixture_pointer=&value; int fixture(void){return *fixture_pointer;}\n')
    compile_file(c,roots[0]/'usr/lib/fixture.so','-shared','-fPIC','-Wl,-z,now')
    compile_file(c,roots[1]/'usr/lib/fixture.so','-shared','-fPIC','-Wl,-z,now','-Wl,-z,pack-relative-relocs')
    path=roots[1]/'usr/lib/fixture.so';data=bytearray(path.read_bytes());geometry=read_structure(path)
    if geometry['status']!='COMPLETE' or not geometry['relr'].get('encoded_entries'):
        raise ValueError('Structured demo needs host linker RELR fixture support')
    endian='<' if data[5]==1 else '>';wide=data[4]==2
    phoff=struct.unpack_from(endian+('Q' if wide else 'I'),data,32 if wide else 28)[0]
    width=struct.unpack_from(endian+'H',data,54 if wide else 42)[0]
    # Deliberate byte fixture: ELF alignment remains self-consistent at 512,
    # but address/offset differ modulo the declared 4096-byte target page.
    segment=[p for p in geometry['program_headers'] if p['type']=='LOAD'][-1]
    pos=phoff+width*segment['index']
    struct.pack_into(endian+('Q' if wide else 'I'),data,pos+(16 if wide else 8),segment['vaddr']+512)
    struct.pack_into(endian+('Q' if wide else 'I'),data,pos+(24 if wide else 12),segment['paddr']+512)
    struct.pack_into(endian+('Q' if wide else 'I'),data,pos+(48 if wide else 28),512)
    dynamic=next(p for p in geometry['program_headers'] if p['type']=='DYNAMIC');entry=16 if wide else 8
    found=False
    for offset in range(dynamic['offset'],dynamic['offset']+dynamic['filesz'],entry):
        tag,value=struct.unpack_from(endian+('qQ' if wide else 'iI'),data,offset)
        if tag==30:
            struct.pack_into(endian+('Q' if wide else 'I'),data,offset+entry//2,value|4);found=True;break
    if not found:raise ValueError('Structured demo needs a DT_FLAGS fixture')
    path.write_bytes(data)
    current=read_structure(path)
    if current['status']!='COMPLETE':raise ValueError('Deliberate target-page fixture must have complete ELF geometry')
    sr=report(out/'structured-report',pair(roots)+config('structured-config',{
        'target':{'page_size':4096,'glibc':'2.35'},'codegen':{'enabled':False}}),(1,))
    if sr['execution_status']!='COMPLETE':raise ValueError('Structured fixture collection must complete')
    counts=sr['incompatible_by_reason']
    # This key is also available in removed_exports on older compact summaries;
    # only this newly generated report is used for the demonstration.
    if not counts.get('PT_LOAD_PAGE_SIZE_UNSUPPORTED') or not counts.get('LOADER_RELOCATION_UNSUPPORTED'):
        raise ValueError('Expected page and RELR contract failures')
    from compat.report_io import csv_reader
    with (out/'structured-report/findings.csv').open(newline='') as stream:
        textrels=sum(row['reason_code']=='TEXTREL_ADDED' and row['status']=='UNKNOWN' for row in csv_reader(stream))
    if not textrels:raise ValueError('TEXTREL must remain an observed risk')
    check(10,'Synthetic target-page and RELR contracts fail; TEXTREL stays unknown',
          page_failures=counts['PT_LOAD_PAGE_SIZE_UNSUPPORTED'],relr_failures=counts['LOADER_RELOCATION_UNSUPPORTED'],
          textrel_unknown=textrels,target_executions=0)

    roots=sources(out/'toolchain-fixture')
    for root in roots:
        shutil.copyfile(out/'structure-fixture/baseline/usr/lib/fixture.so',root/'usr/lib/fixture.so')
        (root/'toolchain_info.txt').write_text('Compiler: GCC 14.2.0\n')
    sr=report(out/'toolchain-report',pair(roots)+config('toolchain-config',{
        'comparison':{'baseline_toolchain':'gcc','candidate_toolchain':'llvm'},'codegen':{'enabled':False}}),(0,))
    with (out/'toolchain-report/findings.csv').open(newline='') as stream:
        mismatches=sum(row['reason_code']=='TOOLCHAIN_LABEL_MISMATCH' and row['status']=='UNKNOWN' for row in csv_reader(stream))
    if not mismatches:raise ValueError('Declared and observed label disagreement must remain UNKNOWN')
    check(11,'Declared toolchain disagreement is an observation, not provenance proof',label_mismatch_unknown=mismatches,target_executions=0)

    roots=sources(out/'isa-fixture')
    for root in roots:(root/'usr/lib/fixture').write_bytes(arm_isa_fixture())
    options=config('isa-config',{'target':{'isa':{'idiv':False}},'codegen':{'enabled':False}})
    report(out/'isa-raw',pair(roots)+options,(0,))
    seed=out/'isa-recorded-evidence';seed.mkdir();configuration=load_config(out/'isa-config.json');tools=Tools(seed,configuration)
    shutil.copytree(out/'isa-raw/evidence',seed/'evidence',dirs_exist_ok=True)
    manifests=[]
    for side in ('baseline','candidate'):
        manifest=read_manifest(manifest_path(out/'isa-raw'/f'{side}-manifest.json'))
        restore_details(manifest,out/'isa-raw',tools)
        for obj in manifest['elf_objects']:
            geometry=read_detail(seed,obj['structure']['detail_file'])
            primary=read_detail(seed,obj['symtab']['detail_file'])
            inventory=function_inventory(geometry,primary,dynamic=obj['exports'])
            sink=DisassemblySink(inventory['ranges'],{})
            # Reviewed deterministic decoder text for the four generated bytes.
            # This is explicitly fixture evidence, not an actual tool invocation.
            sink.write(b'1080: e710f110  sdiv r0, r0, r1\n');sink.finish()
            detail=inventory|{'status':'PARTIAL','reason_codes':['SYNTHETIC_FIXTURE_ONLY'],
                'format':'FUNCTION_INVENTORY','source':'REVIEWED_SYNTHETIC_DECODER_FIXTURE','machine':40,
                'counts':inventory['counts']|dict(sink.counts)|{'decode_failed_bytes':0,'undecoded_bytes':0},
                'feature_observations':sink.feature_observations,'evidence':[],
                'fixture_sha256':sink.sha.hexdigest(),'runs':[]}
            ref=publish(tools,'functions',detail)
            obj['functions']={key:detail[key] for key in ('status','reason_codes','source','counts')}
            obj['functions']['detail_file']=ref
        manifests.append(manifest)
    save_manifests(seed,*manifests,artifacts=tools.artifact_integrity)
    args=['--baseline-manifest',manifest_path(seed/'baseline-manifest.json'),
          '--candidate-manifest',manifest_path(seed/'candidate-manifest.json'),*options]
    sr=report(out/'isa-report',args,(0,))
    plans=sr['verification_plans'];candidates=sr['functions']['isa_candidates']
    if not candidates or plans['counts']['by_state'].get('NOT_EXECUTED')!=plans['counts']['plans']:
        raise ValueError('Expected fixture-only ISA candidates and unexecuted plans')
    if plans['target_executions']!=0:raise ValueError('A static demonstration cannot execute a target')
    from make_exchange_fixture import create as exchange_fixture
    exchanged=exchange_fixture(out/'isa-report',out/'exchange-demo')
    if exchanged['evidence_source']!='SYNTHETIC' or exchanged['totals'].get('REPRODUCED')!=candidates:
        raise ValueError('Expected explicitly fake hash-only exchange observations')
    check(12,'Reviewed ISA decoder fixture creates UNKNOWN candidates and plan-only follow-up',
          isa_candidates=candidates,plans=plans['counts']['plans'],fake_reproduced=exchanged['totals']['REPRODUCED'],fixture_only=True,target_executions=0)
