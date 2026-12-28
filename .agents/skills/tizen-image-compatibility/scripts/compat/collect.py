"""Deterministic static manifests; collection never executes image binaries."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import copy
import io
import json
import os
from pathlib import Path
import re
import stat
import xml.etree.ElementTree as ET
from typing import Any

from .report_io import evidence_path, open_payload
from .core import (DEFAULT_CAPTURE_BYTES, VERSION, SCHEMA, REPORT_SCHEMA, Tools, atomic_output, canonical, digest, expected_collectors,
                   hash_file, limitation)
from .elf import ELF_INVENTORY_REVISION, collect_elf, raw_header
from .images import Image
from .packages import collect_package_inventory
from .source import normalize_text, parse_header

RUNTIMES = re.compile(r'lib(c\+\+|stdc\+\+|gcc|clang_rt|unwind|omp|gomp|atomic|asan|tsan|ubsan|c\.|m\.|pthread|dl\.)')
HARDWARE = re.compile(r'(lib(EGL|GLES|GL\.|vulkan|drm|wayland|asound|avcodec|avformat|swscale|v4l|va\.)|gstreamer|camera|/dri/|/vulkan/|/alsa/)')
NETWORK = re.compile(r'(lib(ssl|crypto|gnutls|nss|curl|nghttp2)|/ssl/|/NetworkManager/|/connman/|/resolv\.conf$|/hosts$|/bluetooth/|/systemd/network/|/include/(net|netinet|arpa)/)')
SECURITY = re.compile(r'(selinux|smack|apparmor|seccomp|/security/|/polkit|/sudoers|/passwd$|/group$|/dbus-1/system.d/)')
CACHE_REVISION = 6
MAX_CACHE_OBJECT_BYTES = 128 * 1024 * 1024


def consume_groups(groups):
    """Transfer each job to its worker without retaining completed content groups."""
    while groups:
        yield groups.popitem()


def read_cache_file(path, limit):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            raise ValueError('Invalid cache file')
        data = stream.read(limit + 1)
        if len(data) > limit:
            raise ValueError('Cache file exceeds size limit')
        return data


def parse_keys(text: str) -> dict[str, list[str]]:
    section = ''
    result: dict[str, list[str]] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(('#', ';')):
            continue
        if line.startswith('[') and line.endswith(']'):
            section = line[1:-1]
        elif '=' in line:
            key, value = line.split('=', 1)
            result.setdefault(section + '.' + key.strip() if section else key.strip(), []).append(value.strip())
    return result


def parse_dbus(text: str) -> list[dict[str, Any]]:
    # Real introspection files may reference the standard external DTD. ElementTree
    # never fetches it. Declared entities and internal subsets are unnecessary here.
    if re.search(r'<!ENTITY\b|<!DOCTYPE[^>]*\[', text, re.IGNORECASE):
        raise ET.ParseError('D-Bus XML entity declarations are unsupported')
    root = ET.fromstring(text)
    if root.tag != 'node':
        raise ET.ParseError('D-Bus introspection requires a root node')
    result = []
    def visit(node: ET.Element, parent: str) -> None:
        name = node.get('name', '')
        path = name if name.startswith('/') else parent.rstrip('/') + '/' + name
        for interface in node.findall('interface'):
            for member in interface:
                if member.tag not in ('method', 'signal', 'property'):
                    continue
                result.append({'name': path + ':' + interface.get('name', '') + ':' + member.tag + ':' + member.get('name', ''),
                    'attributes': dict(sorted(member.attrib.items())),
                    'args': [{'type': arg.get('type', ''), 'direction': arg.get('direction', 'out' if member.tag == 'signal' else 'in')}
                             for arg in member if arg.tag == 'arg']})
        for child in node.findall('node'):
            visit(child, path)
    visit(root, '')
    if len({member['name'] for member in result}) != len(result):
        raise ET.ParseError('Ambiguous duplicate D-Bus members')
    return sorted(result, key=lambda x: x['name'])


def collect(image: Image, name: str, label: str, mode: str, tools: Tools,
            workspace: Path, cache: Path | None = None) -> dict[str, Any]:
    from .analysis_detail import checkpoint,finish_image
    from .progress import stage,advance
    progress_name='COLLECT_'+label.upper()
    stage(tools,progress_name,budget=tools.config['analysis']['phase1_budget_seconds'])
    measurement_start=checkpoint(tools)
    structural_measurements=getattr(tools,'image_measurements',{}).get(label,{})
    m: dict[str, Any] = {'schema_version': SCHEMA, 'report_schema':REPORT_SCHEMA,'collector_version': VERSION,
        'image': {'name': name, 'source': str(image.source), 'format': image.format,
                  'toolchain': tools.config['comparison'][label + '_toolchain'], 'architecture': [], 'os_version': '', 'kernel_version': ''},
        'tools': tools.versions, 'collection_mode': mode,
        'elf_objects': [], 'object_formats':[],'public_headers': [], 'packages': [], 'filesystem': [],
        'configurations': [], 'services': [], 'commands': [], 'ipc': [],
        'security_interfaces': [], 'kernel': [], 'hardware': [], 'network': [],
        'development': [], 'runtime_libraries': [], 'capabilities': [], 'test_results': [], 'limitations': [],
        'ipc_documents': {}}
    if getattr(image,'archive_validation',{}).get('status')=='PARTIAL':
        m['image']['input_validation']=dict(image.archive_validation)
    if getattr(image, 'extraction_manifest', None):
        m['image']['extraction_manifest'] = label + '-extraction-manifest.json'
        prepared=json.loads(image.extraction_manifest.read_text())
        from .trusted_extractor import listing_rollup
        m['image']['extraction_listing_counts']=listing_rollup(prepared)
        if prepared.get('layout_provenance'):m['image']['layout_provenance']=prepared['layout_provenance']
        if prepared.get('input_validation'):m['image']['input_validation']=prepared['input_validation']
        if prepared.get('metadata_loss'):m['image']['extraction_metadata_loss']=prepared['metadata_loss']
        m['image']['extraction_status_counts']=dict(Counter(p.get('status','UNKNOWN') for p in prepared.get('partitions',[])))
        if not prepared.get('partitions') and prepared.get('extraction_status'):
            m['image']['extraction_status_counts']={prepared['extraction_status']:1}
    active = set(tools.config['analysis']['modes'])
    collectors = expected_collectors(tools.config)
    input_scope = image.evidence_scope(tools.config['analysis'].get('input_scope', {}).get(label))
    m['image']['input_evidence_scope'] = input_scope
    if m['image'].get('extraction_metadata_loss'):
        fields=('smack','xattrs','acl')
        if m['image']['extraction_metadata_loss'].get('xattr_restore')=='SUPPRESSED_BY_SANDBOX':fields+=('file_capabilities',)
        lost=[k for k in fields if input_scope.get(k)=='NOT_RESTORED']
        if lost:
            m['image']['security_metadata_status']={'status':'UNKNOWN',
                'reason_code':'EXTRACTION_SECURITY_METADATA_NOT_RESTORED','fields':lost}
            m['limitations'].append(limitation('security',
                'EXTRACTION_SECURITY_METADATA_NOT_RESTORED: security labels, xattrs and ACLs are unavailable after extraction.'))
    if image.format == 'rpm-collection':
        from .rpm_payload import collect_repository
        result=collect_repository(image, m, tools, workspace, mode, collectors)
        finish_image(tools,label,measurement_start)
        return result
    m['image']['scope'] = 'RUNTIME_ROOTFS'
    elf_jobs = []
    header_failures = []
    max_bytes = tools.config['analysis']['max_text_bytes']
    if cache:
        try:
            cache.mkdir(parents=True, exist_ok=True, mode=0o700)
            info = cache.lstat()
            if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o022:
                raise ValueError('Use a cache directory owned by the current account without group or other write permission')
        except (OSError, ValueError) as error:
            m['limitations'].append(limitation('elf', 'Cache unavailable, collecting directly: ' + str(error)))
            cache = None
    m['limitations'] += [limitation('abi', 'Function/data type layouts, calling convention, padding and member offsets require usable debug info and libabigail; symbol equality alone is not ABI proof.'),
        limitation('api', 'Lexical declarations do not resolve conditional compilation, overloads or typedef-equivalent signatures. Use SDK compile probes for semantic confirmation.'),
        limitation('linking', 'Loader cache, namespaces, interposition, dlopen paths, weak-symbol behavior and full versioned symbol resolution require target execution.'),
        limitation('kernel', 'Offline files cannot prove syscall, ioctl, /proc, /sys or kernel feature behavior.'),
        limitation('security', 'Offline metadata cannot prove effective ACL/LSM/capability enforcement or access permissions.'),
        limitation('services', 'Unit files do not prove successful boot or service activation.'),
        limitation('commands', 'Command presence does not prove options, stdout/stderr or exit-code semantics.'),
        limitation('network', 'Network configuration/certificate inventory does not prove DNS/DHCP/TLS/IPv6 behavior.'),
        limitation('runtime', 'Runtime semantics require an explicitly authorized isolated environment.')]
    m['limitations'] += [limitation('ipc', 'Offline D-Bus XML does not prove bus accessibility, Unix socket/RPC semantics or activation.'),
        limitation('headers', 'Header compilation needs explicit compilers and matching SDK sysroots; lexical API collection is not a compile pass.'),
        limitation('compiler_runtime', 'Runtime-library inventory and ELF exports do not prove C++ ABI, builtin, sanitizer, atomic or OpenMP behavior.'),
        limitation('performance', 'Boot/load time, memory/CPU usage, throughput and stability benchmarks are not built in. Optional binary-size budget only.'),
        limitation('runtime', 'Built-in probes cover a representative subset. UTF-8 locales, futex/epoll, hardware and target-specific Tizen APIs need configured probes.')]
    if image.format in ('tar', 'squashfs'):
        m['limitations'].append(limitation('security', 'Archive extraction cannot recover all xattrs, ACLs and original ownership (TAR uid/gid/mode are retained separately).'))
    from .file_facts import Collector as FileFacts
    file_facts=FileFacts(tools,image,input_scope)
    for virtual, path, metadata in image.walk():
        file_facts.add(virtual,metadata)
        if not tools.config['analysis']['ignore_timestamps'] and path.exists():
            metadata['mtime_ns'] = path.lstat().st_mtime_ns
        m['filesystem'].append(metadata)
        kind = metadata['type']
        is_ipc = '/dbus-1/interfaces/' in virtual and Path(virtual).suffix == '.xml' and kind in ('file', 'symlink')
        if is_ipc:
            m['ipc_documents'][virtual] = 'UNKNOWN'
        if kind in ('file', 'symlink') and re.match(r'^/(usr/)?s?bin/[^/]+$', virtual):
            if kind == 'symlink' or int(metadata['mode'], 8) & 0o111:
                m['commands'].append({'path': virtual, 'target': metadata.get('target')})
        if kind == 'symlink':
            metadata['resolved'] = '/' + image.resolve(virtual).relative_to(image.root).as_posix() if image.resolve(virtual) else None
            # File aliases expose their own public header/config installation paths.
            target = image.resolve(virtual)
            if target and target.is_file() and ('/include/' in virtual or virtual.startswith('/etc/') or '/systemd/' in virtual or is_ipc):
                path, kind = target, 'file'
            else:
                if '/include/' in virtual and Path(virtual).suffix in ('.h', '.hpp', '.hh', '.hxx'):
                    header_failures.append(virtual)
                    m['limitations'].append(limitation('api', 'Header symlink unresolved or unreadable', virtual))
                continue
        if kind != 'file' or not path.is_file():
            continue
        magic=None
        try:
            with path.open('rb') as stream:
                magic = stream.read(4)
            file_facts.header(virtual,magic)
            if magic == b'\x7fELF':
                elf_jobs.append((path, virtual))
            else:
                from .object_formats import SIGNATURES,collect_object_format
                if magic in SIGNATURES and 'readelf' in collectors:
                    m['object_formats'].append(collect_object_format(path,virtual,tools))
            if HARDWARE.search(virtual):
                m['hardware'].append({'path': virtual})
            if NETWORK.search(virtual):
                m['network'].append({'path': virtual})
            is_header = Path(virtual).suffix in ('.h', '.hpp', '.hh', '.hxx') and '/include/' in virtual
            is_service = '/systemd/' in virtual and path.suffix in ('.service', '.socket', '.target', '.timer', '.mount', '.conf')
            is_development = path.suffix == '.pc' or path.name.endswith(('Config.cmake', '-config.cmake'))
            is_kernel = virtual.startswith('/boot/config') or '/include/linux/' in virtual or '/include/asm' in virtual
            is_config = virtual.startswith('/etc/') or is_service or is_development or is_kernel or '/dbus-1/' in virtual or '/tmpfiles.d/' in virtual or '/udev/' in virtual
            if kind == 'file' and ('security' in active or ('linking' in active and magic == b'\x7fELF')):
                xattrs = {}
                metadata['security_metadata_complete'] = False
                try:
                    for attr in sorted(os.listxattr(path, follow_symlinks=False)):
                        if attr.startswith(('security.', 'system.posix_acl')):
                            xattrs[attr] = os.getxattr(path, attr, follow_symlinks=False).hex()
                    metadata['security_metadata_complete'] = all(input_scope[k] == 'OBSERVABLE' for k in
                        ('uid_gid_mode', 'xattrs', 'acl', 'smack', 'file_capabilities'))
                    metadata['has_file_capabilities'] = 'security.capability' in xattrs
                except OSError as exc:
                    m['limitations'].append(limitation('security', f'xattr unreadable: {exc.strerror}', virtual))
                if 'security' in active and (xattrs or int(metadata['mode'], 8) & 0o6000):
                    m['security_interfaces'].append({'path': virtual, 'mode': metadata['mode'], 'xattrs': xattrs})
            is_replacement_text='/gconv/' in virtual and (virtual.endswith('/gconv-modules') or '/gconv-modules.d/' in virtual and virtual.endswith('.conf'))
            if not (is_header or is_config or is_replacement_text or SECURITY.search(virtual)):
                continue
            if path.stat().st_size > max_bytes:
                if is_replacement_text and not is_config:
                    m.setdefault('replacement_inputs',[]).append({'path':virtual,'status':'NOT_VERIFIED','reason':'TEXT_BUDGET_EXCEEDED'});continue
                if is_header:
                    header_failures.append(virtual)
                m['limitations'].append(limitation('api' if is_header else 'filesystem', 'Text exceeds max_text_bytes', virtual))
                continue
            try:raw = path.read_bytes()
            except OSError as exc:
                if is_replacement_text and not is_config and not is_header and not SECURITY.search(virtual):
                    m.setdefault('replacement_inputs',[]).append({'path':virtual,'status':'NOT_VERIFIED','reason':'TEXT_READ_UNAVAILABLE','exception_class':type(exc).__name__});continue
                raise
            if b'\x00' in raw:
                if is_header:
                    header_failures.append(virtual)
                    m['limitations'].append(limitation('api', 'Header contains NUL; not parsed', virtual))
                if SECURITY.search(virtual):
                    m['security_interfaces'].append({'path': virtual, 'policy_hash': digest(raw)})
                continue
            text = raw.decode('utf-8', 'replace')
            if is_header:
                try:
                    raw.decode('utf-8', 'strict')
                except UnicodeDecodeError:
                    header_failures.append(virtual)
                    m['limitations'].append(limitation('api', 'Header decode failed; replacement text is observation only', virtual))
            normalized = normalize_text(text, tools.config['analysis']['normalize_build_paths'])
            evidence = tools.store_evidence(io.BytesIO(raw), digest(raw))
            if is_replacement_text:
                m.setdefault('replacement_inputs',[]).append({'path':virtual,'status':'COMPLETE','normalized':normalized,'evidence':[evidence]})
            if is_header:
                m['public_headers'].append({'origin': 'runtime_image', 'path': virtual, 'sha256': digest(raw), 'evidence': [evidence], **parse_header(normalized)})
            if is_config:
                entry = {'path': virtual, 'normalized': normalized, 'keys': parse_keys(normalized), 'evidence': [evidence]}
                m['configurations'].append(entry)
                if is_service:
                    m['services'].append(entry)
                if is_development:
                    m['development'].append(entry)
                if is_kernel:
                    m['kernel'].append(entry)
                if SECURITY.search(virtual):
                    m['security_interfaces'].append(entry)
                if is_ipc:
                    try:
                        m['ipc'] += [{'path': virtual, **x, 'evidence': [evidence]} for x in parse_dbus(raw.decode('utf-8'))]
                        m['ipc_documents'][virtual] = 'COMPLETE'
                    except (ET.ParseError, RecursionError, UnicodeError) as exc:
                        m['limitations'].append(limitation('ipc', f'Invalid D-Bus XML: {exc}', virtual))
        except OSError as exc:
            m['limitations'].append(limitation('filesystem', f'Unreadable: {exc.strerror}', virtual))
            if magic is None:
                m.setdefault('elf_inventory_gaps',[]).append({'path':virtual,'reason_code':'ELF_HEADER_UNREADABLE'})
    for error in image.errors:
        m['limitations'].append(limitation('filesystem', f'Directory traversal failed: {error.strerror}', '*'))
        m.setdefault('elf_inventory_gaps',[]).append({'path':'/','reason_code':'ELF_PATH_INVENTORY_INCOMPLETE'})
    def stamp(path):
        metadata = path.stat()
        return (metadata.st_ino, metadata.st_dev, metadata.st_size, metadata.st_mtime_ns, metadata.st_ctime_ns)

    def collect_content(path, virtual, before, content_sha256):
        cap = tools.config['analysis']['max_readelf_bytes']
        from .codegen import llvm_tool
        # Decoder content/version is part of function-evidence cache identity.
        # Admission can run before a cache hit; cached collectors themselves do not.
        decoder=llvm_tool(tools) if mode!='quick' and tools.config['codegen']['enabled'] and not getattr(tools,'defer_codegen',False) else None
        key = digest(canonical([VERSION, CACHE_REVISION, ELF_INVENTORY_REVISION, cap, mode, virtual, content_sha256,getattr(tools,'defer_codegen',False),
                                tools.config.get('target',{}).get('page_size'),tools.config['analysis']['stage_timeout_seconds'],tools.config['analysis']['max_rss_bytes'],tools.config['analysis']['structure_timeout_seconds'],tools.config['analysis']['max_text_bytes'],
                                tools.config['codegen'],decoder,
                                tools.versions.get('readelf'), tools.versions.get('nm')]).encode())
        cache_file = cache / (key + '.json') if cache else None
        if cache_file:
            try:
                record = json.loads(read_cache_file(cache_file, MAX_CACHE_OBJECT_BYTES))
                stored = record.get('object') if isinstance(record, dict) and record.get('key') == key else None
                if not isinstance(stored, dict) or stored.get('path') != virtual or stored.get('complete') is not True:
                    raise ValueError('Invalid cache record')
                refs = stored.get('evidence')
                if not isinstance(refs, list) or not refs:
                    raise ValueError('Missing cache evidence')
                for ref in refs:
                    if not isinstance(ref, str) or not re.fullmatch(r'evidence/[a-f0-9]{64}\.txt', ref):
                        raise ValueError('Invalid cache evidence path')
                    blob = read_cache_file(cache / Path(ref).name, max(cap, DEFAULT_CAPTURE_BYTES))
                    if digest(blob) != Path(ref).stem:
                        raise ValueError('Cache evidence digest mismatch')
                    tools.store_evidence(io.BytesIO(blob), Path(ref).stem)
                if stamp(path) != before:
                    raise ValueError('ELF source changed during collection')
                from .analysis_detail import cache_details
                # Restore verified derived data without re-running collectors.
                cache_details(stored,cache,tools,restore=True)
                if stamp(path)!=before:raise ValueError('ELF source changed during cache restoration')
                return stored | {'sha256':content_sha256}
            except (OSError, ValueError):
                pass
        from .analysis_pipeline import precollected_layers
        prepared=precollected_layers(tools,label,virtual,path,content_sha256)
        obj = collect_elf(path, virtual, tools, mode, **({'structural_layers':prepared} if prepared is not None else {}))
        if stamp(path) == before:
            obj['sha256'] = content_sha256
        else:
            obj.update(complete=False, resolution_metadata_complete=False, export_inventory_complete=False,
                       export_inventory_status='UNKNOWN', export_inventory_reason_code='OBJECT_INCOMPLETE',
                       error='ELF source changed during collection')
        from .analysis_budget import budget_gap
        if cache_file and obj['complete'] and not budget_gap(obj):
            try:
                from .analysis_detail import cache_details
                cache_details(obj,cache,tools)
                for ref in obj.get('evidence', []):
                    with open_payload(evidence_path(tools.output, ref)) as source, atomic_output(cache / Path(ref).name) as output:
                        while block := source.read(1024 * 1024):
                            output.write(block)
                with atomic_output(cache_file, 'w', encoding='utf-8') as output:
                    json.dump({'key': key, 'object': obj}, output, ensure_ascii=False, sort_keys=True)
            except (OSError,ValueError):
                # Caching is optional. Keep accepted analysis when publication fails.
                pass
        return obj
    def collect_group(group):
        content, entries = group
        path, virtual, before = entries[0]
        facts = collect_content(path, virtual, before, content)
        result=[path_record(facts if index == 0 else copy.deepcopy(facts), *entry)
                for index, entry in enumerate(entries)]
        advance(tools,progress_name)
        return result

    def path_record(obj, path, virtual, before):
        obj['path'] = virtual
        from .analysis_pipeline import precollected_layers
        layers=precollected_layers(tools,label,virtual,path,obj.get('sha256'),consume=True)
        if layers is not None:
            # The interface parser's independent header-count disagreement is
            # content-scoped and must also survive same-content alias expansion.
            mismatch=obj.get('structure',{})
            if 'STRUCTURE_PARSE_MISMATCH' in mismatch.get('reason_codes',[]):layers['structure']=copy.deepcopy(mismatch)
            obj.update(layers)
        if stamp(path) != before:
            obj = obj | dict(complete=False,resolution_metadata_complete=False,export_inventory_complete=False,
                             export_inventory_status='UNKNOWN',export_inventory_reason_code='OBJECT_INCOMPLETE',
                             error='ELF source changed during collection',sha256=None)
        if not obj.get('complete'):
            from .elf import classified_malformed
            tools.records.append(dict(tool='readelf',side=label,path=virtual,reason_code='MALFORMED_ELF' if classified_malformed(obj) else 'OBJECT_INCOMPLETE',
                                      returncode=obj.get('readelf_exit_code'),header=raw_header(path)))
        return obj

    if 'readelf' in collectors:
        groups = {}
        for path, virtual in elf_jobs:
            before = stamp(path)
            groups.setdefault(hash_file(path), []).append((path, virtual, before))
        stage(tools,progress_name,len(groups),tools.config['analysis']['phase1_budget_seconds'],'content_groups')
        pool = ThreadPoolExecutor(max_workers=tools.config['analysis']['workers'])
        try:
            m['elf_objects'] = sorted((obj for rows in pool.map(collect_group, consume_groups(groups))
                                       for obj in rows), key=lambda x: x['path'])
        finally:
            pool.shutdown(wait=True, cancel_futures=True)
    source_files = {f['path']: f for f in m['filesystem']}
    for obj in m['elf_objects']:
        # Content caches never establish permissions/capabilities: observe the source again.
        source_metadata = source_files.get(obj['path'], {})
        obj['execution_metadata'] = {k: source_metadata[k] for k in ('mode', 'security_metadata_complete', 'has_file_capabilities') if k in source_metadata}
        if not obj['complete']:
            m['limitations'].append(limitation('elf', obj.get('error', 'Incomplete ELF'), obj['path']))
        if RUNTIMES.search(Path(obj['path']).name):
            m['runtime_libraries'].append({'path': obj['path'], 'soname': obj.get('soname')})
    m['image']['architecture'] = sorted({obj.get('machine', str(obj.get('machine_id', 'unknown'))) for obj in m['elf_objects']})
    if mode!='quick' and not getattr(tools,'defer_codegen',False):
        from .codegen import augment_debug
        augment_debug(image,m,tools,label)
    release = image.resolve('/etc/os-release')
    if release and release.is_file() and release.stat().st_size < max_bytes:
        m['image']['os_version'] = parse_keys(release.read_text(errors='replace'))
    m['image']['kernel_version'] = sorted({Path(x['path']).name.removeprefix('config-') for x in m['kernel'] if x['path'].startswith('/boot/config-')})
    if 'rpm' in collectors:
        m['packages'], m['available_packages'], m['package_inventory'], limits = collect_package_inventory(image, tools, workspace)
        m['source_package_fields_version'] = 1
        m['limitations'] += limits
    if not m['hardware']:
        m['capabilities'].append({'dimension': 'hardware', 'status': 'NOT_APPLICABLE', 'reason': 'No multimedia userspace interface detected; physical hardware presence is unknown.'})
    else:
        m['limitations'].append(limitation('hardware', 'Driver/codec inventory does not establish device behavior or hardware acceleration.'))
    from .build_evidence import collect_image
    m['build_evidence']=collect_image(image,m,tools)
    m['loader_environment'] = tools.config['loader']['environments'].get(label, {})
    m['loader_configuration'] = [x for x in m['configurations'] if x['path'] == '/etc/ld.so.conf' or x['path'].startswith('/etc/ld.so.conf.d/')]
    scope_complete = all(input_scope[key] != 'NOT_RESTORED' for key in ('paths', 'file_contents'))
    m['filesystem_exclusions'] = getattr(image,'exclusions',{'count':0,'paths':[],'reason_code':'VIRTUAL_FILESYSTEM_EXCLUDED'})
    m['filesystem_path_inventory_complete'] = (image.format != 'rpm-collection' and not image.errors
                                               and input_scope['paths'] != 'NOT_RESTORED')
    m['collection_complete'] = (m['filesystem_path_inventory_complete'] and scope_complete
                                and not any(x['dimension'] == 'filesystem' for x in m['limitations']))
    if 'linking' in active:
        from .loader_profile import collect_image as collect_loader_profile
        m['loader_profile'],m['image_loader_environment']=collect_loader_profile(image,m,tools)
        # Keep the original, operator-declared process environment untouched.
        # Image cache facts alone do not prove namespace/secure-execution scope.
    if 'filesystem' in active and tools.config['rootfs_content']['hash_all_files']:
        from .rootfs_content import inventory as content_inventory
        m['rootfs_content']=content_inventory(image.root,m['filesystem'],tools,
            path_inventory_complete=m['filesystem_path_inventory_complete'],
            content_scope_complete=input_scope['file_contents']!='NOT_RESTORED',
            max_bytes=min(tools.config['rootfs_content']['max_hash_bytes'],tools.config['analysis']['max_extract_bytes']),
            workers=tools.config['analysis']['workers'],
            timeout_seconds=tools.config['analysis']['extract_timeout_seconds'],
            size_provider=lambda path:(image.root/path.lstrip('/')).lstat().st_size)
    else:
        m['rootfs_content']={'status':'NOT_REQUESTED','reason_codes':['ROOTFS_HASH_NOT_REQUESTED'],
            'detail_files':[],'record_inventory_complete':False,'counts':{}}
    m['collector_execution'] = {}
    if 'readelf' in collectors:
        from .elf import collection_observed,classified_malformed
        failures = [o for o in m['elf_objects'] if not collection_observed(o)]
        done = len(m['elf_objects']) - len(failures)
        if tools.config['tools'].get('readelf') is False:
            receipt = {'status': 'NOT_EXECUTED', 'reason_code': 'DISABLED',
                       'reason': 'readelf explicitly disabled'}
        elif elf_jobs:
            receipt = {'status': 'COMPLETE' if not failures else 'PARTIAL' if done else 'FAILED',
                       'successful': done, 'attempted': len(m['elf_objects']),
                       'malformed_elf_files':sum(classified_malformed(o) for o in m['elf_objects']),
                       'errors': [{'path': obj['path'], 'reason': obj['error'], 'evidence': obj.get('evidence', [])}
                                  for obj in failures]}
        elif image.format == 'rpm-collection' or (scope_complete and not image.errors and not any(
                x['dimension'] == 'filesystem' and x['reason'].startswith('Unreadable:') for x in m['limitations'])):
            receipt = {'status': 'NOT_EXECUTED', 'reason_code': 'NO_ELF_OBJECTS', 'applicable': False,
                       'reason': 'No ELF objects in the scanned input scope'}
        else:
            receipt = {'status': 'UNKNOWN', 'reason_code': 'INCOMPLETE_INPUT',
                       'reason': 'No ELF objects observed in an incomplete input scope'}
        if m.get('elf_inventory_gaps') and tools.config['tools'].get('readelf') is not False:
            receipt.update(status='PARTIAL' if done else 'UNKNOWN',applicable=True,
                reason_code='ELF_INPUT_UNREADABLE',reason='Some file headers could not be inspected for ELF inventory.')
            receipt.setdefault('errors',[]).extend({'path':gap['path'],'reason':gap['reason_code'],
                'reason_code':gap['reason_code']} for gap in m['elf_inventory_gaps'])
        m['collector_execution']['readelf'] = receipt
    if 'rpm' in collectors:
        inventory = m['package_inventory']
        archive_failed = inventory['archive_status'] == 'PARTIAL'
        status = inventory.get('execution', 'NOT_EXECUTED')
        if archive_failed and status != 'FAILED':
            status = 'PARTIAL' if inventory['archive_count'] or status == 'COMPLETE' else 'FAILED'
        m['collector_execution']['rpm'] = {
            'status': status if status != 'NOT_EXECUTED' or not inventory['archive_count'] else 'COMPLETE',
            'reason': inventory['reason'] or ('RPM archive collection incomplete' if archive_failed else ''),
            'evidence': inventory.get('evidence', [])}
        receipt = m['collector_execution']['rpm']
        if tools.config['tools'].get('rpm') is False:
            receipt.update(status='NOT_EXECUTED', reason_code='DISABLED', reason='rpm explicitly disabled')
        elif inventory.get('reason_code'):
            receipt.update(reason_code=inventory['reason_code'])
            if inventory.get('tool'):receipt['tool']=inventory['tool']
        elif status == 'NOT_EXECUTED':
            if image.format == 'rpm-collection':
                if inventory['archive_count']:
                    receipt['reason'] = 'Collected RPM archives in the package scope'
                else:
                    receipt.update(applicable=False, reason_code='NO_RPM_ARCHIVES', reason='No RPM archive in the package scope')
            else:
                receipt['reason_code'] = 'RPM_DATABASE_NOT_FOUND'
                if inventory['archive_count']:
                    receipt['status'] = 'PARTIAL'
    m['file_facts']=file_facts.finish(m['filesystem_path_inventory_complete'])
    m['header_inventory_complete'] = m['collection_complete'] and not header_failures
    m['header_inventory_scope'] = 'Readable installed .h/.hpp/.hh/.hxx paths under include directories; not SDK or semantic completeness'
    # Compiler include search roots are not inferred from filenames; quoted includes
    # resolve relative to their entry. SDK-specific angle paths need recorded roots.
    m['header_include_roots'] = []
    for key, value in m.items():
        if isinstance(value, list):
            value.sort(key=canonical)
    finish_image(tools,label,measurement_start)
    tools.image_measurements[label]=structural_measurements|tools.image_measurements.get(label,{})
    return m
