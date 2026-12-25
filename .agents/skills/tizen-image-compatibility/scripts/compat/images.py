"""Read-only image access; archive links are resolved in the image namespace."""
from __future__ import annotations

import json
import errno
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import tarfile
from typing import Any, Iterator

from .core import InputError, InfrastructureError, ToolTimeout, Tools
from .flash import PROBE_BYTES, PreparationError, identify
from .preparation import MANIFEST, _stamp, has_regular_file, is_tar_container, looks_like_root, prepare, prepared_input, tar_payload


def unsupported_image_message(source):
    return (f'Unsupported image format: {source}. For EXT4 use an isolated guest or read-only userspace extractor; '
            'for OCI export a merged rootfs. Supply the extracted directory or a rootfs TAR. No privileged mount is performed.')


class Image:
    def __init__(self, source: Path, workspace: Path, tools: Tools, label: str, *, prepare_input=True, sdk=False):
        self.source = source.resolve()
        self.root = self.source
        self.format = 'directory'
        self.metadata: dict[str, dict[str, Any]] = {}
        self.errors: list[OSError] = []
        self.extraction_manifest: Path | None = None
        self.archive_validation={}
        if not self.source.exists():
            raise InputError(f'Image not found: {source}')
        if self.source.is_dir():
            if (self.source / 'oci-layout').exists():
                raise InputError('OCI layered layout is not a rootfs. Export/unpack it with an OCI-aware tool first (apply whiteouts), then pass the rootfs directory.')
            prepared = prepared_input(self.source, tools.config, sdk=sdk) if prepare_input else None
            if prepared:
                self.root, self.metadata, self.format, self.extraction_manifest = prepared
            elif (prepare_input and not sdk and tools.config['preparation'].get('trusted_extractor',{}).get('enabled')
                  and tools.config['preparation'].get('system_partition') and not looks_like_root(self.source)):
                from .assembly import has_partition_input
                if has_partition_input(self.source):self._prepare(workspace,tools,label,assemble=True)
        elif not self.source.is_file():
            raise InputError('Image input must be a directory or regular file')
        elif is_tar_container(self.source,tools.config,report=self.archive_validation):
            self.format = 'tar'
            self.root = workspace / label
            self.root.mkdir()
            self.archive_stamp = _stamp(self.source)
            if self.archive_validation.get('status')=='PARTIAL':
                self.errors.append(OSError(errno.EINVAL,self.archive_validation['reason_code']))
            self._extract_tar(tools)
            if prepare_input:
                try:
                    flash = tar_payload(self)
                except PreparationError:
                    flash = True  # Let preparation record the ambiguous payload and fail.
                if flash:
                    self._prepare(workspace, tools, label, staged=self,assemble=bool(
                        tools.config['preparation'].get('trusted_extractor',{}).get('enabled') and
                        tools.config['preparation'].get('system_partition')))
        else:
            with self.source.open('rb') as stream:
                prefix = stream.read(PROBE_BYTES)
            if prefix.startswith(b'hsqs'):
                trusted=tools.config['preparation'].get('trusted_extractor',{})
                if prepare_input and trusted.get('enabled') and 'squashfs' in trusted.get('formats',{}):
                    self._prepare(workspace,tools,label)
                    tools.aliases[str(self.root)]=f'<{label}-rootfs>'
                    return
                self.format = 'squashfs'
                binary = tools.path('unsquashfs')
                if not binary:
                    raise InputError('SquashFS requires unsquashfs. Extract to a separate rootfs directory and retry.')
                self._squash_preflight(binary,tools)
                self.root = workspace / label
                result = tools.run([binary, '-no-progress', '-no-xattrs', '-d', str(self.root), str(self.source)],
                                   timeout=tools.config['analysis']['extract_timeout_seconds'])
                if result.get('reason_code') == 'TOOL_TIMEOUT':
                    raise ToolTimeout(binary)
                if result['returncode']:
                    raise InfrastructureError(f'SquashFS extraction failed: {result["stderr"]}')
                from .trusted_extractor import readable_copy,inventory
                modes,errors=readable_copy(self.root,tools.config['analysis']['max_extract_bytes'],tools.config['analysis']['max_extract_files'])
                tree=inventory(self.root,tools.config['analysis']['max_extract_bytes'],tools.config['analysis']['max_extract_files'],metadata=True,original_modes=modes)
                self.metadata=tree['metadata']
                self.errors.extend(PermissionError(e['reason_code']) for e in errors+tree['entry_errors'])
                self._check_extracted_limits(tools)
            elif prepare_input and identify(prefix) in ('gpt', 'xz', 'vdfs', 'erofs'):
                self._prepare(workspace, tools, label,assemble=(identify(prefix)=='gpt' and bool(
                    tools.config['preparation'].get('trusted_extractor',{}).get('enabled') and tools.config['preparation'].get('system_partition'))))
            elif prefix.startswith(b'\xed\xab\xee\xdb') or self.source.suffix.lower() == '.rpm':
                self.format = 'rpm-collection'
            elif not prefix or not any(prefix):
                raise InputError('Empty input or zero-member TAR without a recognized image signature')
            else:
                raise InputError(unsupported_image_message(source))
        extracted_root = self.format in ('tar','squashfs') or (self.extraction_manifest and not sdk and self.format!='rpm-collection')
        if extracted_root and not has_regular_file(self.root):
            raise InputError('Extracted rootfs has no regular files')
        if self.format in ('directory','tar') and not looks_like_root(self.root) and any(
                p.is_file() and not p.is_symlink() for p in self.root.rglob('*.[rR][pP][mM]')):
            self.format = 'rpm-collection'
        tools.aliases[str(self.root)] = f'<{label}-rootfs>'

    def _squash_preflight(self,binary,tools):
        import re
        result=tools.run([binary,'-lls',str(self.source)],timeout=tools.config['analysis']['extract_timeout_seconds'])
        if result.get('reason_code')=='TOOL_TIMEOUT':raise ToolTimeout(binary)
        if result['returncode'] or result.get('stdout_truncated'):
            raise InputError('SQUASHFS_INVENTORY_INCOMPLETE')
        count=total=0
        for line in result['stdout'].splitlines():
            if not line.strip():continue
            match=re.fullmatch(r'([bcdlps-][rwxstST-]{9})\s+\S+\s+(\d+(?:,\s*\d+)?)\s+\d{4}-\d\d-\d\d\s+\d\d:\d\d\s+.+',line)
            if not match:raise InputError('SQUASHFS_INVENTORY_INCOMPLETE')
            count+=1
            if match[1].startswith('-'):total+=int(match[2])
            if total>tools.config['analysis']['max_extract_bytes'] or count>tools.config['analysis']['max_extract_files']:
                raise InputError('EXTRACT_LIMIT_EXCEEDED')
        if not count:raise InputError('SQUASHFS_INVENTORY_INCOMPLETE')

    def _check_extracted_limits(self,tools):
        total=count=0
        for directory,dirs,files in os.walk(self.root,followlinks=False):
            for name in dirs+files:
                info=(Path(directory)/name).lstat();count+=1
                if stat.S_ISREG(info.st_mode):total+=info.st_size
                if total>tools.config['analysis']['max_extract_bytes'] or count>tools.config['analysis']['max_extract_files']:
                    raise InputError('EXTRACT_LIMIT_EXCEEDED')

    def evidence_scope(self, declared=None):
        """Describe which source facts the current representation can retain."""
        fields = dict(paths='OBSERVABLE', file_contents='OBSERVABLE', uid_gid_mode='OBSERVABLE',
                      xattrs='OBSERVABLE', acl='OBSERVABLE', smack='OBSERVABLE',
                      file_capabilities='OBSERVABLE', hardlinks='OBSERVABLE',
                      ramdisk='UNKNOWN', special_files='OBSERVABLE')
        if self.format in ('tar', 'squashfs'):
            for key in ('xattrs', 'acl', 'smack', 'file_capabilities', 'hardlinks'):
                fields[key] = 'UNKNOWN'
            fields['uid_gid_mode'] = 'ARCHIVE_METADATA' if self.format == 'tar' else 'UNKNOWN'
            fields['special_files'] = 'ARCHIVE_METADATA' if self.format == 'tar' else 'UNKNOWN'
        if self.format == 'rpm-collection':
            fields = dict.fromkeys(fields, 'NOT_APPLICABLE')
        lost_security=False
        if self.extraction_manifest:
            prepared=json.loads(self.extraction_manifest.read_text())
            lost_security=any(prepared.get('metadata_loss',{}).get(k,0)>0 for k in ('security_xattrs_unset','system_xattrs_unset'))
            lost_security=lost_security or prepared.get('metadata_loss',{}).get('xattr_restore')=='SUPPRESSED_BY_SANDBOX'
            observed = prepared.get('coverage',{}).get('evidence_scope',{})
            for key in fields:
                if observed.get(key) in ('UNKNOWN','NOT_RESTORED'):
                    fields[key] = observed[key]
        for key, value in (declared or {}).items():
            fields[key] = 'INCLUDED_DECLARED' if value else 'NOT_RESTORED'
        if lost_security:
            for key in ('xattrs','acl','smack','file_capabilities'):fields[key]='NOT_RESTORED'
        return fields

    def _prepare(self, workspace, tools, label, *, staged=None, assemble=False):
        bundle = workspace / (label + '-prepared')
        trusted=tools.config['preparation'].get('trusted_extractor',{})
        if trusted.get('enabled'):
            bootstrap=Path(trusted['root']).resolve()
            if bundle.resolve().is_relative_to(bootstrap) or bootstrap.is_relative_to(bundle.resolve()):
                raise PreparationError('PREPARATION_OUTPUT_OVERLAP','Scratch must be independent of the bootstrap')
        bundle.mkdir()
        report_marker = tools.output / (label + '-extraction-manifest.json')
        try:
            if assemble:
                from .assembly import prepare_assembled
                if staged:
                    from .preparation import identity
                    from .core import write_json
                    if _stamp(self.source)!=staged.archive_stamp:
                        raise PreparationError('INPUT_CHANGED','TAR changed after its initial extraction')
                    original=identity(self.source,tools.config)
                    changed=False
                    try:prepare_assembled(staged.root,bundle,tools)
                    finally:
                        if (bundle/MANIFEST).is_file():
                            result=json.loads((bundle/MANIFEST).read_text())
                            result['source']={'path':str(self.source),**original}
                            result['layers'].insert(0,{'format':'tar','sha256':original['sha256'],'members_seen':len(staged.metadata)})
                            result.pop('resume_identity',None)  # Staging is ephemeral, never a resume identity.
                            if staged.archive_validation.get('status')=='PARTIAL':
                                result['input_validation']=staged.archive_validation
                                result['status']='PARTIAL';result['coverage']['complete']=False
                                result['failure']={'code':staged.archive_validation['reason_code'],'message':'Outer TAR completeness is unverified'}
                            try:changed=_stamp(self.source)!=staged.archive_stamp
                            except OSError:changed=True
                            if changed:
                                result['status']='FAILED';result['coverage']['complete']=False
                                result['failure']={'code':'INPUT_CHANGED','message':'Original TAR changed during assembly'}
                            write_json(bundle/MANIFEST,result)
                    if changed:raise PreparationError('INPUT_CHANGED','Original TAR changed during assembly')
                else:
                    prepare_assembled(self.source,bundle,tools)
            else:
                prepare(self.source, bundle, tools, staged=staged)
            self.root, self.metadata, self.format, _ = prepared_input(bundle, tools.config)
        finally:
            marker = bundle / MANIFEST
            if marker.is_file():
                shutil.copyfile(marker, report_marker)
                self.extraction_manifest = report_marker

    def _extract_tar(self, tools: Tools) -> None:
        total = count = 0
        links: list[tuple[Path, str, bool]] = []
        byte_limit = tools.config['analysis']['max_extract_bytes']
        file_limit = tools.config['analysis']['max_extract_files']
        reserve = 64 * 1024**2

        def check_write(size):
            if shutil.disk_usage(self.root).free < size + reserve:
                raise InfrastructureError('Insufficient scratch storage for TAR extraction')

        # Build only regular files/directories first. No archive-controlled parent symlinks.
        with tarfile.open(self.source, 'r|*') as archive:
            for member in iter(archive.next, None):
                # We resolve links using our metadata, so the stdlib need not retain every header.
                archive.members.clear()
                name = PurePosixPath(member.name)
                if name.is_absolute() or '..' in name.parts:
                    raise InputError(f'Unsafe TAR path: {member.name}')
                count += 1
                total += max(member.size, 0)
                if count > file_limit or total > byte_limit:
                    raise InputError('Archive exceeds configured extraction limit')
                if str(name) == '.':
                    continue
                path = self.root.joinpath(*name.parts)
                if path.exists():
                    if not (member.isdir() and path.is_dir()):
                        raise InputError(f'Duplicate archive entry: {name}')
                kind = ('directory' if member.isdir() else 'file' if member.isfile() else
                        'symlink' if member.issym() else 'file' if member.islnk() else
                        'char' if member.ischr() else 'block' if member.isblk() else 'fifo')
                self.metadata['/' + str(name)] = dict(path='/' + str(name), type=kind,
                    mode=oct(member.mode), uid=member.uid, gid=member.gid,
                    target=member.linkname if member.issym() else None,
                    device=[member.devmajor, member.devminor] if member.isdev() else None)
                path.parent.mkdir(parents=True, exist_ok=True)
                if member.isdir():
                    path.mkdir(exist_ok=True)
                elif member.isfile():
                    check_write(member.size)
                    source = archive.extractfile(member)
                    if source is None:
                        raise InputError(f'Unreadable archive entry: {name}')
                    with source, path.open('xb') as output:
                        shutil.copyfileobj(source, output, length=1024 * 1024)
                elif member.issym() or member.islnk():
                    links.append((path, member.linkname, member.islnk()))
                # Device nodes/FIFOs are recorded, never materialized/opened.
        for path, target, hard in links:
            if path.exists() or path.is_symlink():
                raise InputError(f'Archive link collides with entry: {path.name}')
            if hard:
                resolved = self.resolve('/' + target)
                if not resolved or not resolved.is_relative_to(self.root) or not resolved.is_file():
                    raise InputError(f'Unsupported or unsafe TAR hardlink: {target}')
                size = resolved.stat().st_size
                total += size
                if total > byte_limit:
                    raise InputError('Archive exceeds configured extraction limit after materializing TAR hardlinks')
                check_write(size)
                shutil.copyfile(resolved, path)
                if not hasattr(self,'_original_link_groups'):self._original_link_groups={}
                old='/' + resolved.relative_to(self.root).as_posix()
                virtual='/'+path.relative_to(self.root).as_posix()
                declared='/'+target.lstrip('/')
                if self.metadata.get(declared,{}).get('type')=='file':
                    self._original_link_groups[virtual]=self._original_link_groups.get(old,old)
                else:
                    if not hasattr(self,'_uncertain_original_links'):self._uncertain_original_links=set()
                    self._uncertain_original_links.add(virtual)
            else:
                # Absolute links are left intact; resolve() never follows host roots.
                path.symlink_to(target)

    def resolve(self, virtual: str) -> Path | None:
        parts = list(PurePosixPath('/' + virtual.lstrip('/')).parts[1:])
        done: list[str] = []
        links = 0
        while parts:
            part = parts.pop(0)
            if part in ('', '.'):
                continue
            if part == '..':
                if not done:
                    return None
                done.pop()
                continue
            candidate = self.root.joinpath(*done, part)
            if not candidate.is_relative_to(self.root):return None
            if candidate.is_symlink():
                links += 1
                if links > 40:
                    return None
                target = os.readlink(candidate)
                target_path=PurePosixPath(target)
                if target_path.is_absolute():
                    done = []
                    target_parts=target_path.parts[1:]  # Both '/' and '//' anchors are image-relative.
                else:target_parts=target_path.parts
                parts = list(target_parts) + parts
            else:
                done.append(part)
        path = self.root.joinpath(*done)
        return path if path.is_relative_to(self.root) and path.exists() else None

    def walk(self) -> Iterator[tuple[str, Path, dict[str, Any]]]:
        seen = set()
        excluded = {'proc', 'sys', 'run'}
        self.exclusions = {'reason_code':'VIRTUAL_FILESYSTEM_EXCLUDED',
            'paths':['/'+p for p in sorted(excluded) if (self.root/p).exists() or (self.root/p).is_symlink()]}
        self.exclusions['count']=len(self.exclusions['paths'])
        for directory, dirs, files in os.walk(self.root, followlinks=False, onerror=self.errors.append):
            dirs[:] = sorted(d for d in dirs if not (Path(directory) == self.root and d in excluded))
            for name in sorted(dirs + files):
                path = Path(directory) / name
                virtual = '/' + path.relative_to(self.root).as_posix()
                info = path.lstat()
                kind = ('symlink' if stat.S_ISLNK(info.st_mode) else 'directory' if stat.S_ISDIR(info.st_mode)
                        else 'file' if stat.S_ISREG(info.st_mode) else 'socket' if stat.S_ISSOCK(info.st_mode)
                        else 'char' if stat.S_ISCHR(info.st_mode) else 'block' if stat.S_ISBLK(info.st_mode) else 'fifo')
                metadata = self.metadata.get(virtual, dict(path=virtual, type=kind, mode=oct(stat.S_IMODE(info.st_mode)),
                    uid=info.st_uid, gid=info.st_gid, target=os.readlink(path) if kind == 'symlink' else None,
                    device=[os.major(info.st_rdev), os.minor(info.st_rdev)] if kind in ('char', 'block') else None))
                if metadata.get('type') != kind:
                    raise InputError(f'Image metadata type does not match physical file type: {virtual}')
                seen.add(virtual)
                self._last_entry_stat=(virtual,info)
                yield virtual, path, metadata
        for virtual in sorted(set(self.metadata) - seen):
            # TAR records special entries without materializing them. A missing ordinary
            # path cannot be read by trusting metadata in place of the physical walk.
            metadata = self.metadata[virtual]
            relative = PurePosixPath(virtual.lstrip('/'))
            if relative.parts and relative.parts[0] not in excluded and metadata.get('type') in ('char', 'block', 'fifo', 'socket'):
                yield virtual, self.root / relative, metadata
