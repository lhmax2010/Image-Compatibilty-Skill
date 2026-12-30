"""ELF extraction using binutils; raw readelf output remains authoritative."""
from __future__ import annotations

from collections import Counter, defaultdict
import re
from pathlib import Path
from typing import Any
from .core import Tools
from .profile import instrumentation

HEADER_KEYS = {'Class': 'class', 'Data': 'endianness', 'OS/ABI': 'osabi',
               'ABI Version': 'abi_version', 'Type': 'type', 'Machine': 'machine', 'Flags': 'flags'}
ELF_INVENTORY_REVISION = 15
DYNAMIC_SYMBOL_ROW = re.compile(r'^[ \t]*(\d+):[ \t]+([0-9a-fA-F]+)[ \t]+(0[xX][0-9a-fA-F]+|\d+)[ \t]+(\S+)[ \t]+(<(?:OS|processor) specific>:[ \t]*\d+|\S+)'
                                r'[ \t]+(\S+)[ \t]+(\S+)(?:[ \t](.*))?$')
DYNSYM_TYPES = frozenset(('NOTYPE', 'OBJECT', 'FUNC', 'SECTION', 'FILE', 'COMMON', 'TLS', 'IFUNC', 'GNU_IFUNC'))
DYNSYM_VISIBILITIES = frozenset(('DEFAULT', 'INTERNAL', 'HIDDEN', 'PROTECTED'))
SECTION_ROWS = re.compile(r'^ *\[ *(\d+)\] +(?:(\S+) +)?(\S+) +([0-9a-f]+) +([0-9a-f]+) +([0-9a-f]+) +'
                          r'[0-9a-f]+ +(?:([A-Za-z]+) +)?\d+ +\d+ +\d+ *$', re.M)
PROGRAM_ROWS = re.compile(r'^ +(\S+) +(0x[0-9a-f]+) +(0x[0-9a-f]+) +0x[0-9a-f]+ +(0x[0-9a-f]+) +'
                          r'(0x[0-9a-f]+) +([RWE ]*) +(?:0x[0-9a-f]+|0) *$', re.M)


def normalize_binding(binding):
    match=re.fullmatch(r'<(?:OS|processor) specific>:[ \t]*(\d+)',binding)
    return ('GNU_UNIQUE' if int(match[1])==10 else 'BINDING_'+str(int(match[1]))) if match else binding


def same_binding(left,right):
    return left==right or left in ('UNIQUE','GNU_UNIQUE') and right in ('UNIQUE','GNU_UNIQUE')


def normalized_dynamic_row(match):
    row=list(match.groups());row[4]=normalize_binding(row[4]);return tuple(row)


def section_category(name, kind, flags):
    if kind == 'NOBITS' and 'A' in flags:
        return 'bss'
    if name.startswith(('.debug_','.zdebug_')):
        return 'debug'
    if name.startswith('.eh_frame') or name in ('.ARM.exidx','.ARM.extab','.gcc_except_table'):
        return 'eh'
    if (name in ('.dynsym','.dynstr','.hash','.gnu.hash','.dynamic','.interp')
            or name.startswith('.gnu.version') or re.fullmatch(r'\.rel(?:a|r)?\.(?:dyn|plt)',name)):
        return 'dynlink'
    if name in ('.symtab','.strtab'):
        return 'symtab'
    if name.startswith('.rodata'):
        return 'rodata'
    if name.startswith(('.got','.init_array','.fini_array','.data.rel.ro')) or (kind=='PROGBITS' and 'W' in flags):
        return 'data'
    return 'text' if kind == 'PROGBITS' and 'X' in flags else 'other'


def elf_resource_bytes(text, size, complete):
    from .resources import CATEGORIES
    result = {'file_bytes':size,'load_file_bytes':None,'load_mem_bytes':None,
              'section_bytes':None,'section_total_bytes':None}
    if not complete:
        return result
    sections, programs = SECTION_ROWS.findall(text), PROGRAM_ROWS.findall(text)
    if len(sections)==dynsym_section_count(text) and re.search(r'^\s*Number of section headers:',text,re.M) and all(
            int(row[0])==index for index,row in enumerate(sections)):
        amounts = dict.fromkeys(CATEGORIES,0)
        for _,name,kind,_,_,length,flags in sections:
            if kind != 'NULL':
                amounts[section_category(name,kind,flags)] += int(length,16)
        result.update(section_bytes=amounts,section_total_bytes=sum(amounts.values()))
    count = re.search(r'^\s*Number of program headers:\s*(\d+)(?:\s+\((\d+)\))?[^\S\n]*$',text,re.M)
    if count and len(programs)==int(count[2] or count[1]):
        loads = [(int(file,16),int(mem,16)) for kind,_,_,file,mem,_ in programs if kind=='LOAD']
        if all(mem>=file for file,mem in loads):
            result.update(load_file_bytes=sum(file for file,_ in loads),load_mem_bytes=sum(mem for _,mem in loads))
    return result


def elf_runtime_role(text: str, size: int, stderr: str = '') -> str:
    """Use file-backed sections and load segments, never the filename."""
    section_count = re.search(r'^\s*Number of section headers:\s*(\d+)\s*$', text, re.M)
    program_count = re.search(r'^\s*Number of program headers:\s*(\d+)\s*$', text, re.M)
    if not (section_count and program_count and re.search(r'^\s*Type:\s+(?:DYN|EXEC)\b', text, re.M)):
        return 'UNKNOWN'
    section_rows = SECTION_ROWS.findall(text)
    program_rows = PROGRAM_ROWS.findall(text)
    if (len(section_rows) != int(section_count[1]) or len(program_rows) != int(program_count[1])
            or any(int(row[0]) != index for index, row in enumerate(section_rows))):
        return 'UNKNOWN'
    sections = [(name, kind, int(addr, 16), int(offset, 16), int(length, 16), flags)
                for _, name, kind, addr, offset, length, flags in section_rows]
    loads = [(int(offset, 16), int(addr, 16), int(length, 16), flags)
             for kind, offset, addr, length, _, flags in program_rows if kind == 'LOAD']
    if not loads:
        return 'UNKNOWN'
    dwarf = any(name in ('.debug_info', '.zdebug_info') and kind == 'PROGBITS' and 'A' not in flags and length
                and offset + length <= size for name, kind, _, offset, length, flags in sections)
    alloc = [(kind, addr, offset, length, flags) for _, kind, addr, offset, length, flags in sections
             if 'A' in flags and length]
    missing_debug_interp = (stderr.strip() == 'readelf: Error: Unable to find program interpreter name'
                            and any(name == '.interp' and kind == 'NOBITS' for name, kind, *_ in sections))
    if ((not stderr.strip() or missing_debug_interp) and dwarf and any('E' in flags for _, _, _, flags in loads)
            and any(kind == 'NOBITS' and 'X' in flags for kind, _, _, _, flags in alloc)
            and all(kind in ('NOBITS', 'NOTE') for kind, *_ in alloc)):
        return 'DEBUG_ONLY'
    if stderr.strip():
        return 'UNKNOWN'
    for kind, addr, offset, length, flags in alloc:
        if kind not in ('PROGBITS', 'DYNAMIC') or ('X' not in flags and kind != 'DYNAMIC'):
            continue
        if offset + length <= size and any(
                base <= offset and offset + length <= base + extent and addr - va == offset - base
                and ('X' not in flags or 'E' in permissions) for base, va, extent, permissions in loads):
            return 'RUNTIME_WITH_DEBUG' if dwarf else 'RUNTIME'
    return 'UNKNOWN'


def elf_object_kind(obj):
    kind = (obj.get('type') or '').split(' ',1)[0]
    pie = any(flag.startswith('FLAGS_1:') and 'PIE' in flag.split(':',1)[1].split()
              for flag in obj.get('dynamic_flags') or ())
    if kind == 'EXEC' or pie or (kind == 'DYN' and obj.get('interpreter') and not obj.get('soname')):
        return 'executable'
    if kind == 'DYN':
        return 'shared_library'
    return 'other' if kind else 'unknown'


def runtime_metadata_complete(obj):
    """Legacy manifests retain the existing evidence gate."""
    return (obj.get('resolution_metadata_complete') is True
            and obj.get('elf_runtime_role', 'RUNTIME') in ('RUNTIME', 'RUNTIME_WITH_DEBUG'))


def arm_inventory(obj, text, relocation_text, relocation_complete):
    """Record observed ARM requirements without inferring hardware support."""
    attrs = obj['arm_attributes']
    stack = re.search(r'^\s*GNU_STACK\s+(?:0x[0-9a-fA-F]+\s+){5}([RWE ]+)\s+0x', text, re.M)
    relocations = Counter()
    advertised = 0
    for line in (relocation_text or '').splitlines():
        header = re.match(r"Relocation section '.+' at offset .* contains (\d+) entr(?:y|ies):", line)
        if header:
            advertised += int(header[1])
        row = re.match(r'^\s*[a-fA-F0-9]+\s+[a-fA-F0-9]+\s+(R_ARM_[\w]+)\b', line)
        if row:
            relocations[row[1]] += 1
    count_verified = advertised == sum(relocations.values()) and (
        advertised > 0 or re.search(r'^There are no relocations in this file\.', relocation_text or '', re.M))
    return {'attributes': 'OBSERVED' if attrs else 'UNKNOWN',
            'arm_isa': attrs.get('Tag_ARM_ISA_use'), 'thumb_isa': attrs.get('Tag_THUMB_ISA_use'),
            'cpu_profile': attrs.get('Tag_CPU_arch_profile'),
            'stack_alignment_needed': attrs.get('Tag_ABI_align_needed'),
            'stack_alignment_preserved': attrs.get('Tag_ABI_align_preserved'),
            'gnu_stack_flags': ''.join(stack[1].split()) if stack else None,
            'unwind_sections': obj['unwind_sections'], 'tls_segments': obj['tls'],
            'tls_symbols_observed': sum(s['type'] == 'TLS' for s in obj['imports'] + obj['exports']),
            'relocations': dict(sorted(relocations.items())),
            'tls_relocations': sorted(r for r in relocations if '_TLS_' in r),
            'relocation_status': 'NOT_EXECUTED' if relocation_text is None else
            'COMPLETE' if relocation_complete and count_verified else 'UNKNOWN',
            'hardware_assessment': 'UNVERIFIED'}


def parse_readelf(text: str, relocation_text=None) -> dict[str, Any]:
    obj: dict[str, Any] = {'exports': [], 'imports': [], 'needed': [], 'soname': None,
        'rpath': [], 'runpath': [], 'interpreter': None, 'versions': [], 'sections': [], 'tls': [],
        'version_definitions': [], 'version_requirements': [], 'arm_attributes': {}, 'dynamic_flags': [],
        'unknown_binding_symbols': [],'defined_version_imports':[]}
    in_dynamic = False
    defined_symbols=[]
    version_mode = None
    version_file = None
    for line in text.splitlines():
        if line.startswith("Symbol table '"):
            in_dynamic = line.startswith("Symbol table '.dynsym' ")
        elif not line.strip():
            in_dynamic = False
        if in_dynamic and (match := DYNAMIC_SYMBOL_ROW.match(line)):
            _,value,size,kind,binding,visibility,section,name = match.groups()
            if name and name.strip():
                version_index = re.fullmatch(r'(.*@\S+) \((\d+)\)',name)
                if version_index:
                    name = version_index[1]
                raw_binding=binding;binding=normalize_binding(binding)
                symbol = dict(name=name, value=int(value, 16), size=int(size, 16 if size.lower().startswith('0x') else 10), type=kind, binding=binding,
                              visibility=visibility, section=section, **symbol_identity(name))
                if raw_binding!=binding:symbol['binding_raw']=raw_binding
                symbol['version_index'] = int(version_index[2]) if version_index else None
                if section!='UND':defined_symbols.append(symbol)
                if binding.startswith('BINDING_'):
                    obj['unknown_binding_symbols'].append(symbol|{'binding_class':'UNKNOWN'})
                elif section == 'UND':
                    obj['imports'].append(symbol)
                elif binding in ('GLOBAL', 'WEAK', 'UNIQUE', 'GNU_UNIQUE') and visibility in ('DEFAULT', 'PROTECTED'):
                    obj['exports'].append(symbol)
            continue
        if line.startswith('Version definition section'):
            version_mode = 'definitions'
        elif line.startswith('Version needs section'):
            version_mode = 'requirements'
        elif line.startswith('Version symbols section'):
            version_mode = None
        if version_mode == 'definitions':
            match = re.search(r'Flags:\s*(.*?)\s+Index:\s*(\d+).*?Name:\s*(\S+)', line)
            if match:
                obj['version_definitions'].append(dict(name=match[3], index=int(match[2]), flags=match[1], parents=[]))
            parent = re.search(r'Parent \d+:\s*(\S+)', line)
            if parent and obj['version_definitions']:
                obj['version_definitions'][-1]['parents'].append(parent[1])
        if version_mode == 'requirements':
            file_match = re.search(r'File:\s*(\S+)', line)
            if file_match:
                version_file = file_match[1]
            match = re.search(r'Name:\s*(\S+)\s+Flags:\s*(.*?)\s+Version:\s*(\d+)', line)
            if match:
                obj['version_requirements'].append(dict(file=version_file, name=match[1], flags=match[2], index=int(match[3])))
        attr = re.match(r'\s*(Tag_\w+):\s*(.*)', line)
        if attr:
            obj['arm_attributes'][attr[1]] = attr[2]
        flag = re.search(r'\((FLAGS_1|FLAGS|FILTER|AUXILIARY|AUDIT|DEPAUDIT|SYMBOLIC)\)\s*(.*)', line)
        if flag:
            obj['dynamic_flags'].append(flag[1] + ':' + flag[2])
        for key, name in HEADER_KEYS.items():
            match = re.match(r'\s*' + re.escape(key) + r':\s*(.*)', line)
            if match:
                obj[name] = match[1].strip()
        match = re.search(r'\((NEEDED|SONAME|RPATH|RUNPATH)\).*?\[(.*?)\]', line)
        if match:
            key, value = match.groups()
            if key == 'SONAME':
                obj['soname'] = value
            elif key == 'NEEDED':
                obj['needed'].append(value)
            else:
                obj[key.lower()] = value.split(':')
        match = re.search(r'Requesting program interpreter:\s*(.*?)\]', line)
        if match:
            obj['interpreter'] = match[1]
        if re.match(r'\s*TLS\s', line):
            obj['tls'].append(line.strip())
        match = re.search(r'\[\s*\d+\]\s+(\.[\w.]+)\s', line)
        if match:
            obj['sections'].append(match[1])
        match = re.search(r'Name:\s*(\S+)', line)
        if match:
            obj['versions'].append(match[1])
        match = re.search(r'Build ID:\s*(\S+)', line)
        if match:
            obj['build_id'] = match[1]
    for key in ('exports', 'imports'):
        obj[key].sort(key=lambda x: (x['name'], x['type']))
    for key in ('versions', 'sections'):
        obj[key] = sorted(set(obj[key]))
    obj['cxx'] = {name: sorted(s['name'] for s in obj['exports'] if s['name'].startswith(prefix))
                  for name, prefix in [('mangled', '_Z'), ('rtti', '_ZTI'), ('vtables', '_ZTV')]}
    obj['unwind_sections'] = [s for s in obj['sections'] if s in ('.eh_frame', '.eh_frame_hdr', '.gcc_except_table', '.ARM.exidx', '.ARM.extab')]
    obj['debug_info'] = any(x in obj['sections'] for x in ('.debug_info', '.zdebug_info'))
    requirements = {(r['index'], r['name']): r for r in obj['version_requirements']}
    for symbol in obj['imports']:
        identity = symbol.get('version_index'), symbol['version']
        symbol['version_file'] = requirements.get(identity, {}).get('file')
    copies = set(re.findall(r'^\s*[0-9a-fA-F]+\s+[0-9a-fA-F]+\s+R_\w+_COPY\s+[0-9a-fA-F]+\s+(\S+)', relocation_text or '', re.M))
    obj['copy_relocations'] = []
    definition_indices = {v['index'] for v in obj['version_definitions']}
    definition_names = {v['name'] for v in obj['version_definitions']}
    imported_definitions=set()
    for symbol in defined_symbols:
        req = requirements.get((symbol['version_index'], symbol['version']))
        if symbol['version_index'] is None and symbol['version'] not in definition_names:
            matches=[r for r in obj['version_requirements'] if r['name']==symbol['version']]
            req=matches[0] if len(matches)==1 else None
        if not (req and req['file'] and symbol['section'].isdigit() and symbol['version_index'] not in definition_indices):
            continue
        symbol.update(version_file=req['file'],version_index=req['index'],defined_in_object=True,
                      version_source='REQUIREMENT')
        obj['defined_version_imports'].append(symbol);imported_definitions.add(id(symbol))
        if symbol['type']=='OBJECT' and (relocation_text is None or symbol['name'] in copies):
            symbol['copy_relocation']=True
            obj['copy_relocations'].append({'name':symbol['base_name'], 'version':symbol['version'], 'size':symbol['size'],
                                            'provider_soname':req['file']})
        else:obj['imports'].append(symbol)
    obj['exports'] = [symbol for symbol in obj['exports'] if id(symbol) not in imported_definitions]
    obj['imports'].sort(key=lambda s:(s['name'],s['type']))
    obj['cxx']={name:sorted(s['name'] for s in obj['exports'] if s['name'].startswith(prefix))
                for name,prefix in (('mangled','_Z'),('rtti','_ZTI'),('vtables','_ZTV'))}
    obj['arm_abi'] = arm_abi(obj)
    return obj


SH_INFO_LOCAL = re.compile(
    r"(?:[^:\s]*/)?(?:[\w.-]*readelf): Warning: local symbol \d+ found at index >= \.dynsym's sh_info value of \d+"
)
IMPORT_DUPLICATE_DIAGNOSTICS = frozenset(('IMPORT_DUPLICATE_ENTRIES','DYNSYM_SH_INFO_LOCAL'))
LOCAL_ANCHOR_DIAGNOSTIC = 'DYNSYM_LOCAL_ANCHOR_ROWS'
LOCAL_PLACEHOLDER_DIAGNOSTIC = 'DYNSYM_LOCAL_PLACEHOLDER_ROWS'
LOCAL_ROW_DIAGNOSTICS = frozenset((LOCAL_ANCHOR_DIAGNOSTIC, LOCAL_PLACEHOLDER_DIAGNOSTIC))
INFORMATIONAL_INVENTORY = IMPORT_DUPLICATE_DIAGNOSTICS | LOCAL_ROW_DIAGNOSTICS


def dynsym_section_count(stdout):
    match = re.search(r'^\s*Number of section headers:[ \t]+(?:0[ \t]+\((\d+)\)|(\d+))[ \t]*$', stdout, re.M)
    return int(match[1] or match[2]) if match else 0


def local_anchor_row(row, section_count):
    index, _, _, kind, binding, visibility, section, name = row
    return (binding == 'LOCAL' and kind in ('SECTION', 'NOTYPE') and int(index) > 0
            and visibility in DYNSYM_VISIBILITIES
            and not (name or '').strip() and re.fullmatch(r'[0-9]+', section) is not None
            and 0 < int(section) < section_count)


def local_placeholder_row(row):
    index, _, _, kind, binding, visibility, section, name = row
    return (section == 'UND' and binding == 'LOCAL' and int(index) > 0
            and kind in DYNSYM_TYPES and visibility in DYNSYM_VISIBILITIES and not (name or '').strip())


def sh_info_only(stderr):
    lines = [line.strip() for line in stderr.splitlines() if line.strip()]
    return bool(lines) and all(SH_INFO_LOCAL.fullmatch(line) for line in lines)


def import_only_duplicates(obj, names):
    if not names:
        return False
    return (not any(normalized_symbol_name(s['name']) in names for s in dynamic_exports(obj))
            and all(s.get('section') == 'UND' for s in obj.get('imports', ())
                    if normalized_symbol_name(s['name']) in names))



def mark_static_exports(obj, text):
    """Require complete segment/section evidence before excluding static exports."""
    if (not obj.get('complete') or obj.get('readelf_exit_code') != 0
            or not obj.get('type','').startswith('EXEC') or obj.get('interpreter') or obj.get('needed')
            or elf_runtime_role(text, obj['size']) not in ('RUNTIME', 'RUNTIME_WITH_DEBUG')
            or any(row[0] in ('DYNAMIC','INTERP') for row in PROGRAM_ROWS.findall(text))
            or any(row[2] in ('DYNAMIC','DYNSYM') or row[1] in ('.dynamic','.dynsym')
                   for row in SECTION_ROWS.findall(text))
            or 'Dynamic section at offset' in text or "Symbol table '.dynsym'" in text):
        return False
    obj.update(export_inventory_complete=False, export_inventory_status='NOT_APPLICABLE',
               export_inventory_role='STATIC_EXECUTABLE', export_inventory_reason_code='STATIC_EXECUTABLE',
               export_inventory_reason='Static executable has no dynamic export interface.')
    obj['export_inventory_diagnostics'] = [code for code in obj.get('export_inventory_diagnostics',[])
                                           if code != 'DYNSYM_ROWS_INCONSISTENT']
    return True


def static_exports_from_evidence(manifest, source):
    """Reclassify older manifests only when their original readelf evidence proves it."""
    from .report_io import evidence_path, open_payload
    for obj in manifest['elf_objects']:
        if (obj.get('export_inventory_reason_code') != 'DYNSYM_ROWS_INCONSISTENT'
                or not obj.get('type','').startswith('EXEC')):
            continue
        for index, ref in enumerate(obj.get('export_inventory_evidence',[])):
            if index % 2:
                continue
            path = evidence_path(source,ref)
            if path.is_file():
                with open_payload(path) as stream:
                    text = stream.read().decode('utf-8')
                if mark_static_exports(obj,text):
                    break


def diagnostic_classes(stderr):
    classes = set()
    for line in stderr.splitlines():
        if not line.strip():
            continue
        if SH_INFO_LOCAL.fullmatch(line.strip()):
            classes.add('DYNSYM_SH_INFO_LOCAL')
        elif re.search(r'program interpreter', line, re.I):
            classes.add('INTERPRETER_DIAGNOSTIC')
        elif re.search(r'version (index|information|symbol|definition|need)', line, re.I):
            classes.add('VERSION_METADATA_DIAGNOSTIC')
        elif re.search(r'(?:dynamic|symbol) table', line, re.I):
            classes.add('SYMBOL_TABLE_DIAGNOSTIC')
        elif re.search(r'section (header|name|size|offset)', line, re.I):
            classes.add('SECTION_METADATA_DIAGNOSTIC')
        else:
            classes.add('OTHER_READELF_DIAGNOSTIC')
    return sorted(classes)


def raw_header(path):
    with path.open('rb') as stream:
        raw = stream.read(64)
    facts = dict(file_size=path.stat().st_size)
    if raw[:4] != b'\x7fELF' or len(raw)<16 or raw[4] not in (1,2) or raw[5] not in (1,2):
        return facts
    wide = raw[4] == 2
    if len(raw) < (64 if wide else 52):
        return facts
    endian = 'little' if raw[5]==1 else 'big'
    facts['class'] = 'ELF64' if wide else 'ELF32'
    for key,offset in [('type',16),('machine',18),('e_phnum',56 if wide else 44),
                       ('e_shnum',60 if wide else 48),('e_shstrndx',62 if wide else 50),
                       ('e_ehsize',52 if wide else 40),('e_phentsize',54 if wide else 42),
                       ('e_shentsize',58 if wide else 46)]:
        facts[key] = int.from_bytes(raw[offset:offset+2],endian)
    for key,offset in [('e_phoff',32 if wide else 28),('e_shoff',40 if wide else 32)]:
        facts[key]=int.from_bytes(raw[offset:offset+(8 if wide else 4)],endian)
    return facts


def malformed_geometry(path):
    facts=raw_header(path);issues=[]
    if facts.get('class') not in ('ELF32','ELF64'):return facts,issues
    wide=facts['class']=='ELF64'
    if facts['e_ehsize']!=(64 if wide else 52):issues.append('ELF_HEADER_SIZE_INVALID')
    for kind,count,width in (('ph',facts['e_phnum'],56 if wide else 32),('sh',facts['e_shnum'],64 if wide else 40)):
        if count==0 or kind=='ph' and count==0xffff:continue  # Extended counts need separate section-zero evidence.
        observed=facts['e_'+kind+'entsize'];offset=facts['e_'+kind+'off']
        if observed!=width:issues.append(('PROGRAM' if kind=='ph' else 'SECTION')+'_ENTRY_SIZE_INVALID')
        if offset+count*observed>facts['file_size']:
            issues.append(('PROGRAM' if kind=='ph' else 'SECTION')+'_TABLE_PAST_EOF')
    return facts,issues


def classified_malformed(obj):
    return (obj.get('elf_runtime_role')=='MALFORMED_ELF' and obj.get('classification_complete') is True
            and obj.get('export_inventory_status')=='NOT_APPLICABLE'
            and obj.get('export_inventory_reason_code')=='MALFORMED_ELF')


def collection_observed(obj):
    return obj.get('complete') is True or classified_malformed(obj)


def collect_elf(path: Path, virtual: str, tools: Tools, mode: str, *, bounded=False, structural_layers=None) -> dict[str, Any]:
    obj: dict[str, Any] = {'path': virtual, 'size': path.stat().st_size, 'complete': False, 'resolution_metadata_complete': False,
                           'local_anchor_rows': 0, 'local_placeholder_rows': 0,
                           'export_inventory_complete': False, 'export_inventory_status': 'UNKNOWN', 'elf_runtime_role': 'UNKNOWN'}
    tool = tools.path('readelf')
    if tool:
        flags = ['-W', '-h', '-l', '-d', '--dyn-syms', '-V', '-S', '-A', '-n']
        cap = tools.config['analysis']['max_readelf_bytes']
        result = tools.run([tool, *flags, str(path)], max_capture_bytes=cap, full_output=True)
        initial = result
        attempts=[(flags,result)]
        def clean(reply,code):
            return (reply['returncode']==code and not reply['stderr'] and not reply.get('error')
                    and not reply.get('stdout_truncated') and not reply.get('stderr_truncated'))
        if clean(result,1):
            # Retry interfaces without optional architecture data, then optional notes.
            # A warning/truncation/error is never eligible for recovery.
            for omitted in (('-A',),('-A','-n')):
                retry_flags=[flag for flag in flags if flag not in omitted]
                interfaces=tools.run([tool,*retry_flags,str(path)],max_capture_bytes=cap,full_output=True)
                attempts.append((retry_flags,interfaces))
                if clean(interfaces,0):
                    result=interfaces;obj['arch_attributes_status']='NOT_VERIFIED'
                    if '-n' in omitted:obj['notes_status']='NOT_VERIFIED'
                    break
                if not clean(interfaces,1):break
        observed_stderr='\n'.join(reply['stderr'] for _,reply in attempts if reply['stderr'])
        observed_error=next((reply.get('error') for _,reply in attempts if reply.get('error')),'')
        observed_reason=next((reply.get('reason_code') for _,reply in attempts if reply.get('reason_code')),None)
        obj['readelf_attempts']=[{'flags':used,'exit_code':reply['returncode'],
            'error':reply.get('error'),'reason_code':reply.get('reason_code'),
            'evidence':[reply['stdout_evidence'],reply['stderr_evidence']]} for used,reply in attempts]
        obj['readelf_exit_code'] = result['returncode']
        relocations = None
        has_copy_candidate = any(row[3]=='OBJECT' and row[6].isdigit() and '@' in (row[7] or '')
            for line in result['stdout'].splitlines() if (match:=DYNAMIC_SYMBOL_ROW.match(line))
            for row in (normalized_dynamic_row(match),))
        if mode != 'quick' and (has_copy_candidate or re.search(r'^\s*Machine:\s*ARM\s*$', result['stdout'], re.M)):
            relocations = tools.run([tool, '-W', '-r', str(path)], max_capture_bytes=cap, full_output=True)
        relocation_complete = bool(relocations and not relocations['returncode'] and not relocations.get('error')
            and not relocations['stdout_truncated'] and not relocations.get('stderr_truncated') and not relocations['stderr'].strip())
        obj.update(parse_readelf(result['stdout'], relocations['stdout'] if relocation_complete else
                                 '' if relocations else None))
        if obj.get('type','').startswith('REL') and result['returncode'] == 0 and not result['stdout_truncated']:
            from .kernel_modules import read_metadata
            word = {'ELF32':4,'ELF64':8}.get(obj.get('class'))
            endian = next((s for s in ('little','big') if s in obj.get('endianness','')),None)
            obj['module_metadata'] = read_metadata(path,SECTION_ROWS.findall(result['stdout']),word,endian)
        obj['instrumentation'] = instrumentation(obj)
        obj['evidence'] = [result['stdout_evidence'], result['stderr_evidence']]
        for _,reply in attempts:
            if reply is not result:obj['evidence'].extend([reply['stdout_evidence'],reply['stderr_evidence']])
        obj['complete'] = result['returncode'] == 0 and not result.get('error') and not result['stdout_truncated'] and 'machine' in obj
        if obj['complete'] and not result.get('error') and not result.get('stderr_truncated'):
            obj['elf_runtime_role'] = elf_runtime_role(result['stdout'], obj['size'], result['stderr'])
        header_complete = obj['complete']
        if observed_stderr.strip() and obj['elf_runtime_role'] != 'DEBUG_ONLY':
            obj['complete'] = False
        # ELF-header success is independent of complete negative export evidence.
        symbols = re.search(r"Symbol table '\.dynsym' contains (\d+) entries:\n(.*?)(?:\n\n|\Z)", result['stdout'], re.S)
        rows = [normalized_dynamic_row(match) for line in symbols[2].splitlines() if (match := DYNAMIC_SYMBOL_ROW.match(line))] if symbols else []
        section_count = dynsym_section_count(result['stdout'])
        anchors = {i for i, row in enumerate(rows) if local_anchor_row(row, section_count)}
        placeholders = {i for i, row in enumerate(rows) if local_placeholder_row(row)}
        obj['local_anchor_rows'] = len(anchors)
        obj['local_placeholder_rows'] = len(placeholders)
        # These local rows occupy physical table slots. Reconcile their position and the
        # advertised count even though the interface name check exempts them.
        rows_valid = bool(symbols and result['stdout'].count("Symbol table '.dynsym' contains") == 1
            and int(symbols[1]) >= 1 and len(rows) == int(symbols[1])
            and all(int(index) == i and kind in DYNSYM_TYPES
                    and (binding in ('LOCAL', 'GLOBAL', 'WEAK', 'UNIQUE', 'GNU_UNIQUE') or re.fullmatch(r'BINDING_\d+',binding))
                    and visibility in DYNSYM_VISIBILITIES
                    and (i == 0 or i in anchors or i in placeholders or ((name or '').strip() and '[...]' not in name))
                    for i, (index,_,_,kind,binding,visibility,_,name) in enumerate(rows))
            and rows[0][3:7] == ('NOTYPE', 'LOCAL', 'DEFAULT', 'UND') and not (rows[0][7] or '').strip())
        # Advertised version records and every observed versioned symbol must reconcile.
        version_valid = True
        for title, key in [('definition', 'version_definitions'), ('needs', 'version_requirements')]:
            section = re.search(r'Version ' + title + r' section .*? contains (\d+) entr(?:y|ies):\n(.*?)(?:\n\n|\Z)', result['stdout'], re.S)
            if section:
                count = len(obj[key]) if title == 'definition' else len(re.findall(r'File:\s*\S+', section[2]))
                version_valid &= count == int(section[1])
                if title == 'needs':
                    version_valid &= sum(int(n) for n in re.findall(r'Cnt:\s*(\d+)', section[2])) == len(obj[key])
        definitions = {v['name'] for v in obj['version_definitions']}
        requirements = {v['name'] for v in obj['version_requirements']}
        version_valid &= all(not s['version'] or s['version'] in definitions for s in obj['exports'])
        version_valid &= all(not s['version'] or (s['version'] in requirements and
                             (s['version_index'] is None or s['version_file']))
                             for s in obj['imports'])
        obj['export_inventory_complete'] = bool(obj['complete'] and not result.get('error') and not result.get('stderr_truncated')
            and not result['stderr'].strip() and rows_valid and version_valid
            and not obj['unknown_binding_symbols']
            and all(obj.get(k) for k in ('class', 'endianness', 'type')))
        obj['export_inventory_status'] = ('COMPLETE' if obj['export_inventory_complete'] else
            'NOT_APPLICABLE' if not symbols and obj.get('type', '').startswith('REL') and obj['complete'] else 'UNKNOWN')
        obj['export_inventory_reason'] = ('All advertised dynsym rows and observed symbol versions reconciled.' if obj['export_inventory_complete'] else
            'No dynamic symbol table on ET_REL.' if obj['export_inventory_status'] == 'NOT_APPLICABLE' else
            'Tool failure/warning, truncated output, missing or unsupported dynsym/version records; absence unproven.')
        obj['export_inventory_evidence'] = obj['evidence']
        if rows_valid and version_valid:
            nodes = version_nodes(obj)
            visible = [s for s in obj['exports'] if not is_version_node_marker(s,nodes)]
            visible_rows = {id(symbol) for symbol in visible}
            obj['version_node_markers'] = [s for s in obj['exports'] if id(s) not in visible_rows]
            obj['exports'] = visible
        duplicates = duplicate_dynsym_names(obj)
        headers_valid = all(obj.get(k) for k in ('machine', 'class', 'endianness', 'type'))
        relocation_clean = not relocations or (not relocations['returncode'] and not relocations.get('error')
                            and not relocations.get('stdout_truncated') and not relocations.get('stderr_truncated')
                            and (not relocations['stderr'].strip() or sh_info_only(relocations['stderr'])))
        warning_text = result['stderr'] + ('\n' + relocations['stderr'] if relocations else '')
        informational = (header_complete and headers_valid and rows_valid and version_valid
                         and not result.get('stderr_truncated') and sh_info_only(warning_text)
                         and relocation_clean and import_only_duplicates(obj, duplicates))
        diagnostics = []
        if duplicates:
            obj['duplicate_dynsym_identities'] = sorted(duplicates)
            if informational:
                obj.update(complete=True, export_inventory_complete=True, export_inventory_status='COMPLETE',
                           elf_runtime_role=elf_runtime_role(result['stdout'],obj['size']),
                           export_inventory_reason='Complete export inventory with informational import duplicates.')
                diagnostics.extend(sorted(IMPORT_DUPLICATE_DIAGNOSTICS))
                if relocations and not relocation_complete:
                    relocation_complete = True
                    relocated = parse_readelf(result['stdout'],relocations['stdout'])
                    obj['copy_relocations'] = relocated['copy_relocations']
            else:
                obj.update(export_inventory_complete=False, export_inventory_status='UNKNOWN',
                           export_inventory_reason='Duplicate decorated dynamic symbol identities; candidate selection is ambiguous.',
                           export_inventory_reason_code='DUPLICATE_DYNSYM_IDENTITY')
                diagnostics.append('DUPLICATE_DYNSYM_IDENTITY')
        elif observed_reason:
            obj['export_inventory_reason_code'] = observed_reason
        if observed_reason:
            diagnostics.append(observed_reason)
        diagnostic = bool(observed_stderr.strip() or any(reply.get('stderr_truncated') for _,reply in attempts))
        if informational:
            obj['readelf_diagnostic_classes'] = ['DYNSYM_SH_INFO_LOCAL']
        elif diagnostic:
            diagnostics.append('READELF_DIAGNOSTIC')
            obj['readelf_diagnostic_classes'] = diagnostic_classes(observed_stderr) or ['OTHER_READELF_DIAGNOSTIC']
        if not rows_valid:
            diagnostics.append('DYNSYM_ROWS_INCONSISTENT')
        if not version_valid:
            diagnostics.append('VERSION_RECORDS_INCONSISTENT')
        if obj['unknown_binding_symbols']:
            diagnostics.append('UNKNOWN_SYMBOL_BINDING')
        if not all(obj.get(k) for k in ('machine', 'class', 'endianness', 'type')):
            diagnostics.append('HEADER_FIELDS_MISSING')
        if not obj['complete']:
            diagnostics.append('OBJECT_INCOMPLETE')
        if anchors:
            diagnostics.append(LOCAL_ANCHOR_DIAGNOSTIC)
        if placeholders:
            diagnostics.append(LOCAL_PLACEHOLDER_DIAGNOSTIC)
        obj['export_inventory_diagnostics'] = diagnostics
        if obj['export_inventory_status'] == 'UNKNOWN':
            obj['export_inventory_reason_code'] = diagnostics[0] if diagnostics else 'OBJECT_INCOMPLETE'
        if obj['elf_runtime_role'] == 'DEBUG_ONLY':
            obj.update(export_inventory_complete=False, export_inventory_status='NOT_APPLICABLE',
                       export_inventory_reason='Split debug ELF has no applicable runtime exports.')
        if not result['stderr'].strip() and not result.get('stderr_truncated'):
            mark_static_exports(obj, result['stdout'])
        obj['resolution_metadata_complete'] = bool(obj['export_inventory_complete']
            and all(obj.get(k) for k in ('class', 'endianness', 'type'))
            and 'Dynamic section at offset' in result['stdout'])
        obj['resolution_metadata_evidence'] = obj['evidence'] if obj['resolution_metadata_complete'] else []
        if obj.get('machine') == 'ARM':
            obj['arm_inventory'] = arm_inventory(obj, result['stdout'], relocations['stdout'] if relocations else None,
                                                 relocation_complete)
        if relocations:
            obj['evidence'] += [relocations['stdout_evidence'], relocations['stderr_evidence']]
        if not obj['complete']:
            obj['error'] = observed_error or observed_stderr or 'Incomplete ELF parse'
        if (not obj['complete'] and result['returncode'] in (0,1) and not result.get('error')
                and not result.get('stdout_truncated') and not result.get('stderr_truncated')
                and re.search(r'unknown',obj.get('type',''),re.I)
                and re.search(r'section headers.*(?:end|EOF|past)|too many program headers|e_shentsize',observed_stderr,re.I)):
            header,problems=malformed_geometry(path)
            if problems:
                obj.update(elf_runtime_role='MALFORMED_ELF',classification_complete=True,
                    export_inventory_complete=False,export_inventory_status='NOT_APPLICABLE',
                    export_inventory_role='MALFORMED_ELF',export_inventory_reason_code='MALFORMED_ELF',
                    export_inventory_reason='Unknown ELF type with independently proved invalid header geometry; no export applicability.',
                    resolution_metadata_complete=False,resolution_metadata_evidence=[],
                    malformed_elf={'header':header,'reason_codes':problems})
                obj['export_inventory_diagnostics']=['MALFORMED_ELF',*obj['export_inventory_diagnostics']]
    else:
        obj.update(error='readelf unavailable; ELF header fallback only, symbols unsupported',
                   export_inventory_reason_code='OBJECT_INCOMPLETE',
                   export_inventory_diagnostics=['OBJECT_INCOMPLETE'])
        with path.open('rb') as stream:
            header = stream.read(20)
        if len(header) >= 20:
            endian = 'little' if header[5] == 1 else 'big'
            obj.update({'class': {1: 'ELF32', 2: 'ELF64'}.get(header[4], 'unknown'),
                        'endianness': endian, 'machine_id': int.from_bytes(header[18:20], endian),
                        'osabi_id': header[7], 'abi_version': str(header[8])})
        nm = tools.path('nm')
        if nm:
            result = tools.run([nm, '-D', '-P', str(path)], **({'max_capture_bytes':16*1024**2} if bounded else {}))
            obj['evidence'] = [result['stdout_evidence'], result['stderr_evidence']]
            obj['nm_symbols_raw'] = result['stdout']
    obj['resource_bytes'] = elf_resource_bytes(result['stdout'] if tool else '',obj['size'],
                                              bool(tool and obj['complete'] and not result.get('stderr_truncated')))
    from .analysis_budget import blocked
    if structural_layers is None and (value:=blocked(tools,'additional_analysis')):
        for key in ('structure','symtab','relocations','build_evidence','functions'):obj[key]=dict(value)
        if mode=='quick' or not tools.config['codegen']['enabled']:
            obj['functions']={'status':'NOT_REQUESTED','reason_codes':['CODEGEN_QUICK_MODE' if mode=='quick' else 'CODEGEN_DISABLED'],'counts':{}}
        return obj
    if structural_layers is None:
        obj.update(collect_structural_layers(path,tools,obj=obj,readelf_text=result['stdout'] if tool else '',
                                            relocation_reply=relocations if tool else None))
    else:
        obj.update(structural_layers)
        # Keep the prior independent readelf/binary header-count check. A
        # mismatch retains the full binary detail and cannot gain completeness.
        structure=obj['structure']
        if structure.get('detail_file') and tool:
            mismatch=any(match and int(match[2] or match[1])!=structure.get(key)
                for kind,key in (('section','section_count'),('program','program_header_count'))
                for match in [re.search(r'^\s*Number of '+kind+r' headers:\s*(\d+)(?:\s+\((\d+)\))?',result['stdout'],re.M)])
            if mismatch:
                from .analysis_detail import read_detail,publish
                detail=read_detail(tools.output,structure['detail_file'])
                detail.update(status='PARTIAL',reason_codes=sorted(set(detail['reason_codes'])|{'STRUCTURE_PARSE_MISMATCH'}))
                obj['structure']=structure|{'status':detail['status'],'reason_codes':detail['reason_codes'],
                    'detail_file':publish(tools,'structure',detail)}
    from .symtab import collect_symbol_inventory
    obj['symbol_inventory']=collect_symbol_inventory(obj,result['stdout'] if tool else '',tools,
        capture_complete=bool(tool and (obj.get('complete') or obj.get('export_inventory_complete'))))
    if getattr(tools,'defer_codegen',False) and mode!='quick' and tools.config['codegen']['enabled']:
        obj['functions']={'status':'NOT_EXECUTED','reason_codes':['CODEGEN_PHASE_PENDING'],'counts':{}}
    elif mode!='quick':
        from .codegen import collect_functions
        obj['functions']=collect_functions(path,obj,tools)
    else:
        obj['functions']={'status':'NOT_REQUESTED','reason_codes':['CODEGEN_QUICK_MODE'],'counts':{}}
    return obj


def collect_structural_layers(path,tools,*,obj=None,readelf_text='',relocation_reply=None):
    """Byte-derived layers collected before the independent interface work."""
    from .analysis_detail import collect_structure,read_detail
    from .symtab import collect_symtab
    from .relocations import collect_relocations
    from .build_evidence import collect_object
    structure=collect_structure(path,tools,readelf_text)
    if obj is None:
        sections=[]
        if structure.get('detail_file'):
            sections=read_detail(tools.output,structure['detail_file']).get('sections',[])
        obj={'debug_info':any(s.get('name') in ('.debug_info','.zdebug_info') for s in sections)}
    context=obj|{'structure':structure}
    return {'structure':structure,'symtab':collect_symtab(path,tools,structure),
            'relocations':collect_relocations(path,tools,structure,reply=relocation_reply),
            'build_evidence':collect_object(path,tools,context)}


def content_digest(obj):
    value = obj.get('sha256')
    return value if isinstance(value, str) and re.fullmatch(r'[a-f0-9]{64}', value) else None


def byte_identical(left, right):
    sha = content_digest(left)
    return bool(sha and sha == content_digest(right))


def version_nodes(obj):
    """The BASE record identifies the ELF itself, not a provided symbol version."""
    return {normalize_version(v['name']): v for v in obj.get('version_definitions', [])
            if v.get('index') != 1 and 'BASE' not in (v.get('flags') or '').upper().split()}


def export_inventory_incomplete(obj):
    """Positive completeness evidence is required; inapplicable is not a gap."""
    return (obj.get('elf_runtime_role')!='DEBUG_ONLY' and obj.get('export_inventory_status')!='NOT_APPLICABLE'
            and (obj.get('export_inventory_complete') is not True
                 or obj.get('export_inventory_status') not in (None,'COMPLETE')))


def dynamic_exports(obj):
    """Exclude demonstrated GNU ld node markers, including on legacy manifest replay."""
    nodes = version_nodes(obj) if obj.get('export_inventory_complete') is True and 'version_node_markers' not in obj else {}
    for sym in obj.get('exports', []):
        if not is_version_node_marker(sym,nodes):
            yield sym


def is_version_node_marker(symbol, nodes):
    name = symbol['name']
    name = normalized_symbol_name(name)
    base = name.split('@@',1)[0]
    index = nodes.get(base,{}).get('index')
    return (type(index) is int and index > 1 and name in (base, f'{base}@@{base}')
            and symbol.get('section')=='ABS' and symbol.get('type')=='OBJECT'
            and symbol.get('size')==symbol.get('value')==0 and symbol.get('binding')=='GLOBAL'
            and symbol.get('visibility')=='DEFAULT')


def symbol_multimap(symbols, *, by_provider=False):
    grouped = defaultdict(list)
    for symbol in symbols:
        name = normalized_symbol_name(symbol['name'])
        key = (name,symbol.get('version_file')) if by_provider else name
        grouped[key].append(symbol)
    return dict(grouped)


def duplicate_dynsym_names(obj, *, include_informational=False):
    counts = Counter(normalized_symbol_name(s['name']) for s in dynamic_exports(obj))
    counts.update(normalized_symbol_name(s['name']) for s in obj.get('imports',[]))
    names = {name for name,count in counts.items() if count > 1}
    if (not include_informational and obj.get('export_inventory_complete') is True and obj.get('complete')
            and set(obj.get('export_inventory_diagnostics', ())) - LOCAL_ROW_DIAGNOSTICS == IMPORT_DUPLICATE_DIAGNOSTICS
            and obj.get('readelf_diagnostic_classes') == ['DYNSYM_SH_INFO_LOCAL']
            and import_only_duplicates(obj,names)):
        return set()
    return names


def normalize_version(value):
    return re.sub(r'(?<=\S) \(\d+\)$', '', value) if value and ' (' in value else value


def normalized_symbol_name(name):
    return normalize_version(name) if '@' in name else name


def symbol_identity(name: str) -> dict[str, Any]:
    name = normalized_symbol_name(name)
    base, separator, version = name.partition('@@' if '@@' in name else '@')
    return {'base_name': base, 'version': version or None, 'default_version': separator == '@@'}


def copy_relocation_check(record):
    """Use the same version-qualified check for RC1 and base-name records."""
    name = symbol_identity(record['name'])['base_name']
    return f"copy relocation:{name}@{normalize_version(record['version'])}"


def arm_abi(obj: dict[str, Any]) -> dict[str, Any]:
    if obj.get('machine') != 'ARM':
        return {}
    flags = obj.get('flags', '')
    match = re.match(r'0x([0-9a-fA-F]+)', flags)
    bits = int(match[1], 16) if match else 0
    attrs = obj.get('arm_attributes', {})
    vfp = attrs.get('Tag_ABI_VFP_args')
    # Missing attributes do not prove the base PCS; hand assembly often omits them.
    float_abi = 'hard' if bits & 0x400 else 'soft' if bits & 0x200 else None
    attr_float = 'hard' if vfp == 'VFP registers' else 'soft' if vfp == 'Base AAPCS' else None
    conflict = bits & 0x600 == 0x600 or bool(float_abi and attr_float and float_abi != attr_float)
    return {'eabi': (bits >> 24) or None, 'float': float_abi or attr_float,
            'vfp_args': vfp, 'cpu_arch': attrs.get('Tag_CPU_arch'), 'conflict': conflict, 'pcs': 'vfp' if (float_abi or attr_float) == 'hard' else 'base' if (float_abi or attr_float) == 'soft' else None,
            'fp_arch': attrs.get('Tag_FP_arch')}


def abi_key(obj):
    """Shared runtime ABI identity. None components never prove a match.

    ARM EABI and floating-point PCS are separate from CPU/FP instructions.
    Conflicting metadata is unusable, even when both objects conflict alike.
    Non-ARM keys retain their original three components.
    """
    key = tuple(obj.get(k) for k in ('class', 'machine', 'endianness'))
    if obj.get('machine') == 'ARM':
        arm = obj.get('arm_abi') or arm_abi(obj)
        return key + (arm.get('eabi'), None if arm.get('conflict') else arm.get('float'))
    return key


def target_abi_matches(left: dict[str, Any], right: dict[str, Any]) -> bool:
    a, b = abi_key(left), abi_key(right)
    return all(a) and all(b) and a == b


def abi_relation(left, right):
    """Tri-state metadata comparison; missing fields never imply agreement."""
    missing = []; conflicts = []
    for key in ('class', 'endianness', 'machine'):
        if not left.get(key) or not right.get(key): missing.append(key)
        elif left[key] != right[key]: conflicts.append(key)
    if left.get('machine') == right.get('machine') == 'ARM':
        a, b = left.get('arm_abi') or arm_abi(left), right.get('arm_abi') or arm_abi(right)
        if a.get('conflict') or b.get('conflict'): conflicts.append('conflicting ARM attributes')
        for key in ('eabi', 'float'):
            if not a.get(key) or not b.get(key): missing.append(key)
            elif a[key] != b[key]: conflicts.append(key)
    return {'status': 'INCOMPATIBLE' if conflicts else 'UNKNOWN' if missing else 'COMPATIBLE',
            'missing': missing, 'conflicts': conflicts}


def verify_compile_target(elf, manifest, config, label):
    """Configured SDK ABI is primary; selected loader/libc objects support it.
    Other rootfs objects are diagnosed independently, never universal prerequisites.
    """
    configured = config['cross_compilation']['target_abis'].get(label)
    objects = manifest.get('elf_objects', [])
    selected_paths = config['cross_compilation']['runtime_objects'].get(label)
    if selected_paths is None:
        selected_paths = sorted({o['interpreter'] for o in objects if o.get('interpreter')} |
                                {o['path'] for o in objects if o.get('soname') in ('libc.so.6', 'libc.so')})
    selected = [o for o in objects if o['path'] in selected_paths and o.get('complete') and o.get('type', '').startswith(('DYN', 'EXEC'))]
    if configured:
        primary = {k: configured[k] for k in ('machine', 'class', 'endianness')}
        primary['arm_abi'] = {k: configured.get(k) for k in ('eabi', 'float', 'cpu_arch')}
        source = 'configured SDK ABI: ' + configured['provenance']
    elif selected:
        primary = selected[0]; source = 'selected target runtime'
    else:
        # Non-ARM synthetic/native images have no optional PCS metadata requirement.
        native = [o for o in objects if o.get('complete') and o.get('machine') != 'ARM' and o.get('type', '').startswith(('DYN', 'EXEC'))]
        primary = native[0] if native else {}; source = 'native image metadata' if native else 'no authoritative target evidence'
    result = abi_relation(elf, primary)
    if not elf.get('type', '').startswith('REL'):
        result['conflicts'].append('compile target must be ET_REL'); result['status'] = 'INCOMPATIBLE'
    isa = {'status': 'NOT_APPLICABLE'}
    if elf.get('machine') == 'ARM':
        want = (primary.get('arm_abi') or arm_abi(primary)).get('cpu_arch')
        got = (elf.get('arm_abi') or arm_abi(elf)).get('cpu_arch')
        isa = {'status': 'COMPATIBLE' if want and got and want == got else 'UNKNOWN',
               'probe_cpu_arch': got, 'reference_cpu_arch': want,
               'reason': 'CPU attribute agreement only; not hardware/extension validation' if want and got and want == got
                         else 'ISA requirements differ or are missing; reference object/SDK is not a hardware capability inventory'}
        if not want or not got:
            result['missing'].append('cpu_arch')
            if result['status'] != 'INCOMPATIBLE': result['status'] = 'UNKNOWN'
        elif want != got:
            result['missing'].append('ISA compatibility / target hardware evidence')
            if result['status'] != 'INCOMPATIBLE': result['status'] = 'UNKNOWN'
    supporting = [{'path': p, 'status': 'UNKNOWN', 'missing': ['authoritative runtime object unavailable'], 'conflicts': []} for p in selected_paths if p not in {o['path'] for o in selected}]
    for o in selected:
        r = abi_relation(elf, o); supporting.append({'path': o['path'], **r})
        if r['status'] == 'INCOMPATIBLE':
            result['status'] = 'INCOMPATIBLE'; result['conflicts'].append(o['path'])
    mixed = [{'path': o['path'], **abi_relation(primary, o)} for o in objects if o.get('complete') and not o.get('type', '').startswith('REL')]
    abi_status = abi_relation(elf, primary)['status']
    if any(r['status'] == 'INCOMPATIBLE' for r in supporting): abi_status = 'INCOMPATIBLE'
    return {**result, 'abi_status': abi_status, 'isa_assessment': isa,
            'hardware_assessment': {'status': 'UNKNOWN', 'reason': 'No target hardware capability validation performed'},
            'source': source, 'selected_objects': supporting,
            'other_objects': [r for r in mixed if r['status'] != 'COMPATIBLE']}
