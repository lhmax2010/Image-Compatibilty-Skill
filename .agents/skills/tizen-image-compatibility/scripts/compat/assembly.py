"""Partition-scoped preparation; no guessed mount points or privileged mounts."""
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
from collections import Counter

from .core import canonical, digest, hash_file, write_json
from .flash import PreparationError, copy_partition, decompress_xz, gpt_partitions
from .preparation import (MANIFEST, METADATA, SCHEMA, file_format, identity,
                          looks_like_root, prepared_input)
from .trusted_extractor import admit_program, extract, inventory, validate, merge_metadata_loss


def mount_path(value):
    if (not isinstance(value,str) or not value.startswith('/') or value.startswith('//')
            or str(PurePosixPath(value))!=value or '..' in PurePosixPath(value).parts
            or any(ord(c)<32 for c in value)):
        raise PreparationError('PARTITION_LAYOUT_INVALID','Mount points must be canonical virtual absolute paths')
    return value


def validate_layout(config):
    layout_sha=config.get('partition_layout_sha256')
    if layout_sha not in (None,'') and (not isinstance(layout_sha,str) or not re.fullmatch('[a-f0-9]{64}',layout_sha)):
        raise PreparationError('PARTITION_LAYOUT_INVALID','Invalid layout file digest')
    layout=config.get('partition_layout',{})
    if not isinstance(layout,dict):raise PreparationError('PARTITION_LAYOUT_INVALID','Layout must be a map')
    for name,mount in layout.items():
        if not isinstance(name,str) or not name or name in ('.','..') or '/' in name or '\\' in name:
            raise PreparationError('PARTITION_LAYOUT_INVALID','Partition keys must be unique file names')
        mount_path(mount)
    if len(set(layout.values()))!=len(layout):
        raise PreparationError('PARTITION_LAYOUT_INVALID','Two partitions cannot claim the same mount point')
    system=config.get('system_partition','')
    if not isinstance(system,str) or '/' in system or system in ('.','..'):
        raise PreparationError('PARTITION_LAYOUT_INVALID','Invalid system partition selector')
    optional=config.get('optional_partitions',[])
    if (not isinstance(optional,list) or len(optional)>128 or len(set(str(x) for x in optional))!=len(optional)
            or any(not isinstance(x,str) or not x or x in ('.','..',system) or '/' in x or '\\' in x for x in optional)):
        raise PreparationError('PARTITION_LAYOUT_INVALID','Optional partitions must be distinct non-system file names')


def has_partition_input(source):
    for directory,dirs,names in os.walk(source,followlinks=False):
        depth=len(Path(directory).relative_to(source).parts)
        dirs[:]=[d for d in dirs if depth<1 and not (Path(directory)/d).is_symlink()]
        for name in names:
            path=Path(directory)/name
            if not path.is_symlink() and path.is_file() and file_format(path) in ('gpt','xz','erofs','vdfs','squashfs','ext'):return True
    return False


def plan_identity(source,tools):
    spec=tools.config['preparation'].get('trusted_extractor',{})
    validate(spec);validate_layout(tools.config['preparation'])
    binaries={}
    if spec.get('enabled'):
        for kind,item in spec['formats'].items():
            binaries[kind]={'extractor':admit_program(Path(spec['root']),item['program'])}
            if listing:=item.get('listing'):
                binaries[kind]['listing']=admit_program(Path(spec['root']),listing['program'])
    # A bootstrap tree hash binds dynamic loaders/libraries as well as its programs.
    bootstrap=identity(Path(spec['root']),tools.config) if spec.get('enabled') else None
    return {'source':identity(source,tools.config),'bootstrap':bootstrap,'binaries':binaries,
            'configuration_sha256':digest(canonical({'preparation':tools.config['preparation'],
                'limits':{k:tools.config['analysis'][k] for k in ('max_extract_bytes','max_extract_files','extract_timeout_seconds','max_text_bytes')}}).encode()),
            'implementation_sha256':digest(''.join(hash_file(Path(__file__).parent/name) for name in
                ('assembly.py','trusted_extractor.py','preparation.py','flash.py','ext_extract.py','release_stages.py',
                 *(('xattr_filter.py','extractor_capability.py') if any(item.get('xattr_restore')=='suppress' for item in spec.get('formats',{}).values()) else ()))).encode())}


def _system_file(root,virtual,limit=1024*1024):
    """Configuration reads cannot follow an extracted link into the host namespace."""
    path=root/virtual
    if not path.is_file() or path.is_symlink():return None
    if any(p.is_symlink() for p in path.parents if p!=root and p.is_relative_to(root)):return None
    if path.stat().st_size>limit:raise PreparationError('MOUNT_CONFIG_LIMIT','Mount configuration is too large')
    return path.read_text(errors='replace')


def discovered_layout(root,names,*,with_sources=False):
    """Resolve only exact partition identities; opaque block-device names stay unknown."""
    mappings={};ambiguous=set();sources={}
    def add(device,mount,source,virtual):
        if device.startswith('PARTLABEL='):key=device[len('PARTLABEL='):]
        elif device.startswith('/dev/disk/by-partlabel/'):key=device.rsplit('/',1)[1]
        elif device in names:key=device
        else:return
        if key not in names:return
        mount=mount_path(mount)
        if key in mappings and mappings[key]!=mount:ambiguous.add(key)
        else:
            mappings[key]=mount
            sources.setdefault(key,{'source':source,'image_config_path':'/'+str(virtual),
                'layout_file_sha256':hash_file(root/virtual),'image_proven':True})
    fstab=_system_file(root,'etc/fstab')
    for line in (fstab or '').splitlines():
        fields=line.split('#',1)[0].split()
        if len(fields)>=3 and fields[2] not in ('swap','proc','sysfs','tmpfs'):
            # Octal escapes are decoded without shell interpretation.
            fields=[re.sub(r'\\([0-7]{3})',lambda m:chr(int(m[1],8)),x) for x in fields]
            add(fields[0],fields[1],'IMAGE_FSTAB','etc/fstab')
    for directory in ('etc/systemd/system','usr/lib/systemd/system','lib/systemd/system'):
        parent=root/directory
        if not parent.is_dir() or any(p.is_symlink() for p in [parent,*parent.parents] if p.is_relative_to(root)):continue
        for path in sorted(parent.glob('*.mount')):
            value=_system_file(root,path.relative_to(root))
            if value is None:continue
            section='';item={}
            for line in value.splitlines():
                line=line.strip()
                if line.startswith('[') and line.endswith(']'):section=line
                elif section=='[Mount]' and '=' in line and not line.startswith(('#',';')):
                    key,text=line.split('=',1);item[key.strip()]=text.strip()
            if item.get('What') and item.get('Where'):add(item['What'],item['Where'],'IMAGE_MOUNT_UNIT',path.relative_to(root))
    for key in ambiguous:mappings.pop(key,None)
    counts={mount:list(mappings.values()).count(mount) for mount in mappings.values()}
    mappings={key:mount for key,mount in mappings.items() if counts[mount]==1}
    return (mappings,{key:sources[key] for key in mappings}) if with_sources else mappings


def layout_summary(mounts):
    return {'mounts':mounts,'source_counts':dict(Counter(m['source'] for m in mounts)),
        'operator_declared_mounts':sum(m['source']=='OPERATOR_DECLARED' for m in mounts),
        'notice':'OPERATOR_DECLARED mounts were not proven from the image.'}


def partitions(source,output,tools,record):
    """Copy GPT ranges only after both headers/tables and all boundaries are verified."""
    inputs=[]
    files=[]
    if source.is_dir():
        for directory,dirs,names in os.walk(source,followlinks=False):
            depth=len(Path(directory).relative_to(source).parts)
            dirs[:]=sorted(d for d in dirs if depth<1 and not (Path(directory)/d).is_symlink())
            files.extend(Path(directory)/name for name in sorted(names))
    else:files=[source]
    copied_bytes=0
    for original in files:
        if original.is_symlink() or not original.is_file():continue
        kind=file_format(original)
        if kind=='gpt':
            layer=gpt_partitions(original);layer['source_sha256']=hash_file(original);record['layers'].append(layer)
            for part in layer['partitions']:
                name=part['name']
                if not name or '/' in name or '\\' in name or name in ('.','..'):
                    raise PreparationError('PARTITION_NAME_UNSAFE','Unsafe GPT partition name')
                target=output/'partition-inputs'/str(len(inputs))
                target.parent.mkdir(exist_ok=True)
                copied_bytes+=part['length']
                if copied_bytes>tools.config['analysis']['max_extract_bytes'] or shutil.disk_usage(output).free<part['length']+64*1024**2:
                    raise PreparationError('PARTITION_LIMIT','Partition copies exceed aggregate or private-space budget')
                part['sha256']=copy_partition(original,target,part,tools.config['analysis']['max_extract_bytes'])
                inputs.append((name,target,part['payload_format'],{'gpt':part}))
        elif kind in ('xz','erofs','vdfs','squashfs','ext'):
            inputs.append((original.name,original,kind,{}))
        else:
            record.setdefault('ignored_inputs',[]).append({'name':original.name,'reason_code':'NO_RECOGNIZED_FILESYSTEM'})
    if len({name for name,*_ in inputs})!=len(inputs):
        raise PreparationError('PARTITION_IDENTITY_AMBIGUOUS','Duplicate partition names require separate input sets')
    if not inputs:raise PreparationError('NO_PARTITIONS','No byte-recognized partition inputs')
    return inputs


def _copy_tree(source,destination):
    # Copy nodes independently. Metadata carries original modes; assembly
    # directories stay owner-writable while constructing private overmounts.
    errors=[];pending=[(source,destination)]
    while pending:
        old,new=pending.pop()
        try:
            if new.is_symlink():raise PreparationError('ASSEMBLY_PATH_UNSAFE','Copy destination is a symlink')
            new.mkdir(mode=0o700,exist_ok=True)
            entries=sorted(old.iterdir())
        except OSError:
            errors.append({'path':'/'+old.relative_to(source).as_posix(),'reason_code':'ASSEMBLY_ENTRY_COPY_FAILED'});continue
        for child in entries:
            target=new/child.name
            try:
                mode=child.lstat().st_mode
                if stat.S_ISDIR(mode):pending.append((child,target))
                elif stat.S_ISLNK(mode):target.symlink_to(os.readlink(child))
                elif stat.S_ISREG(mode):shutil.copy2(child,target,follow_symlinks=False)
                else:raise PreparationError('EXTRACTOR_SPECIAL_FILE','Unsupported copy entry')
            except OSError:
                errors.append({'path':'/'+child.relative_to(source).as_posix(),'reason_code':'ASSEMBLY_ENTRY_COPY_FAILED'})
    return errors


def merge(root,tree,mount,metadata):
    """Mount in the image namespace. Never traverse links in an existing root."""
    mount_path(mount)
    if mount=='/':
        if root.exists():raise PreparationError('ASSEMBLY_ROOT_CONFLICT','Root already assembled')
        tree['merge_errors']=_copy_tree(tree['root'],root);metadata.update(tree['metadata']);return 0
    relative=PurePosixPath(mount.lstrip('/'));destination=root
    for component in relative.parts:
        destination=destination/component
        if destination.is_symlink() or destination.exists() and not destination.is_dir():
            raise PreparationError('ASSEMBLY_PATH_UNSAFE','A mount ancestor is not a real directory')
    hidden=sum(1 for key in metadata if key==mount or key.startswith(mount+'/'))
    if destination.exists():shutil.rmtree(destination)  # Only our derived copy, never partition/input trees.
    destination.parent.mkdir(parents=True,exist_ok=True)
    tree['merge_errors']=_copy_tree(tree['root'],destination)
    for key in list(metadata):
        if key==mount or key.startswith(mount+'/'):metadata.pop(key)
    for key,value in tree['metadata'].items():
        virtual=mount+key;metadata[virtual]={**value,'path':virtual}
    # A partition's root inode is not proved by an ordinary child-entry listing.
    for ancestor in [destination,*destination.parents]:
        if ancestor==root:break
        virtual='/'+ancestor.relative_to(root).as_posix()
        metadata.setdefault(virtual,{'path':virtual,'type':'directory','mode':oct(stat.S_IMODE(ancestor.stat().st_mode)),
            'uid':None,'gid':None,'metadata_available':{'mode':False,'uid':False,'gid':False}})
    return hidden


def prepare_assembled(source,output,tools,*,inspect_only=False):
    source,output=Path(source).resolve(),Path(output).resolve()
    if source==output or source.is_relative_to(output) or output.is_relative_to(source):
        raise PreparationError('PREPARATION_OUTPUT_OVERLAP','Assembly needs an independent new output')
    trusted=tools.config['preparation'].get('trusted_extractor',{})
    if trusted.get('enabled'):
        bootstrap=Path(trusted['root']).resolve()
        if output.is_relative_to(bootstrap) or bootstrap.is_relative_to(output):
            raise PreparationError('PREPARATION_OUTPUT_OVERLAP','Assembly must not write into or contain its trusted bootstrap')
    if (output/MANIFEST).exists():raise PreparationError('PREPARATION_OUTPUT_EXISTS','Choose a fresh assembly output')
    record={'schema':SCHEMA,'status':'PREPARING','source':{'path':str(source)},'layers':[],'partitions':[],
            'coverage':{'scope':'runtime-rootfs','complete':False,'excluded_partitions':[]}}
    output.mkdir(parents=True,exist_ok=True);write_json(output/MANIFEST,record)
    try:
        pin=plan_identity(source,tools);record['source'].update(pin['source']);record['resume_identity']=pin
        inputs=partitions(source,output,tools,record);names={name for name,*_ in inputs}
        prep=tools.config['preparation'];explicit=prep.get('partition_layout',{})
        optional=set(prep.get('optional_partitions',[]))
        if set(explicit)-names-optional:raise PreparationError('PARTITION_LAYOUT_INVALID','Layout names an absent required partition')
        roots=[name for name,mount in explicit.items() if mount=='/']
        system=prep.get('system_partition') or (roots[0] if len(roots)==1 else '')
        if system not in names:raise PreparationError('SYSTEM_PARTITION_UNRESOLVED','Select the system partition explicitly')
        if roots and roots!=[system]:raise PreparationError('PARTITION_LAYOUT_INVALID','System and root selectors disagree')
        if system in optional:raise PreparationError('PARTITION_LAYOUT_INVALID','System partition cannot be optional')
        selection_basis='SYSTEM_PARTITION_CONFIG' if prep.get('system_partition') else 'PARTITION_LAYOUT_ROOT'
        record['system_root_selection']={'partition':system,'mount_point':'/','basis':selection_basis}
        trees={}
        for name,path,kind,extra in inputs:
            item={'name':name,'format':kind,'status':'NOT_EXECUTED','mount_point':None,'input_sha256':hash_file(path),**extra}
            record['partitions'].append(item)
            part_work=output/'partitions'/str(len(record['partitions'])-1);part_work.mkdir(parents=True)
            item['work']=part_work.relative_to(output).as_posix()
            try:
                if kind=='xz':
                    target=part_work/'decoded.img'
                    item['compression']=decompress_xz(path,target,tools.config['analysis']['max_extract_bytes'],prep['xz_memory_mib']*1024**2)
                    path=target;kind=file_format(path);item['format']=kind
                if kind=='erofs':
                    from .erofs import superblock
                    item['superblock']=superblock(path)  # Raw flags retained; trusted program, not stale table, decides support.
                if inspect_only:
                    item['status']='INSPECTED';continue
                if kind not in ('erofs','vdfs','squashfs'):
                    raise PreparationError('FLASH_FILESYSTEM_UNSUPPORTED','No admitted format for the recognized partition payload')
                tree=extract(path,kind,part_work/'extraction',tools,record=item)
                item.update(status=tree.get('extraction_status','EXTRACTED') if tree.get('complete',True) else 'PARTIAL',files=tree['files'],bytes=tree['bytes'],
                    regular_files=tree['regular_files'],
                    evidence_scope=tree['evidence_scope'],entry_errors=tree.get('entry_errors',[]))
                if tree.get('metadata_loss'):item['metadata_loss']=tree['metadata_loss']
                if not tree.get('complete',True):item['reason_code']='EXTRACTOR_ENTRY_UNREADABLE'
                write_json(part_work/'metadata.json',tree['metadata']);trees[name]=tree
                if tree.get('complete',True):item['output_identity']=identity(tree['root'],tools.config)
                item['metadata_sha256']=hash_file(part_work/'metadata.json')
                if (sum(t['files'] for t in trees.values())>tools.config['analysis']['max_extract_files'] or
                        sum(t['bytes'] for t in trees.values())>tools.config['analysis']['max_extract_bytes']):
                    trees.pop(name)
                    raise PreparationError('EXTRACT_LIMIT_EXCEEDED','Partition outputs exceed aggregate extraction limits')
            except (OSError,ValueError) as exc:
                item.update(status='FAILED',reason_code=getattr(exc,'code','EXTRACTION_FAILED'),
                            failure_stage=item.get('extractor',{}).get('stage','ADMISSION'))
        if inspect_only:record['status']='INSPECTED';return record
        layout,sources=discovered_layout(trees[system]['root'],names,with_sources=True) if system in trees else ({},{})
        # Root selection is not an operator-declared mount unless the layout
        # explicitly includes that partition. Preserve explicit mapping identity.
        sources[system]={'source':'SYSTEM_ROOT_SELECTED','layout_file_sha256':None,'image_proven':False}
        for name in explicit:
            sources[name]={'source':'OPERATOR_DECLARED','layout_file_sha256':prep.get('partition_layout_sha256'),
                'mapping_sha256':digest(canonical(explicit).encode()),'image_proven':False}
        sources[system]['selection_basis']=selection_basis
        layout[system]='/';layout.update({name:mount for name,mount in explicit.items() if name in names})
        if len(set(layout.values()))!=len(layout):raise PreparationError('PARTITION_LAYOUT_INVALID','Mount destinations conflict')
        record['layout_provenance']=layout_summary([{'partition':name,'mount_point':mount,**sources[name]} for name,mount in sorted(layout.items())])
        root=output/'rootfs';metadata={};incomplete=[];included=[]
        for item in sorted(record['partitions'],key=lambda i:(len(PurePosixPath(layout.get(i['name'],'/')).parts),i['name'])):
            name=item['name'];mount=layout.get(name);item['mount_point']=mount
            if name in sources:
                item['layout_source']=sources[name]['source'];item['layout_file_sha256']=sources[name]['layout_file_sha256']
                if sources[name].get('selection_basis'):item['layout_selection_basis']=sources[name]['selection_basis']
            # These roles are excluded without explicit operator consent, even if auto-discovered.
            excluded=name in ('systemrw.img','factory_peq.img') and name not in explicit
            if excluded:
                item['assembly_status']='EXCLUDED';reason='EXPLICIT_LAYOUT_REQUIRED'
            elif mount is None:
                item['assembly_status']='UNMAPPED';reason='MOUNT_POINT_UNPROVEN';incomplete.append(name)
            elif name not in trees:
                item['assembly_status']='FAILED';reason=item.get('reason_code','EXTRACTION_FAILED');incomplete.append(name)
            elif root.exists() or mount=='/':
                try:item['hidden_under_mount_entries']=merge(root,trees[name],mount,metadata)
                except OSError:trees[name]['merge_errors']=[{'path':mount,'reason_code':'ASSEMBLY_ENTRY_COPY_FAILED'}]
                item['entry_errors']=item.get('entry_errors',[])+trees[name].get('merge_errors',[])
                if item['entry_errors']:
                    item['assembly_status']='PARTIAL';item['reason_code']='ASSEMBLY_ENTRY_FAILURE';incomplete.append(name)
                    record['coverage']['excluded_partitions'].append({'name':name,'reason_code':'ASSEMBLY_ENTRY_FAILURE'})
                else:item['assembly_status']='INCLUDED';included.append(name)
                inventory(root,tools.config['analysis']['max_extract_bytes'],tools.config['analysis']['max_extract_files'])
                continue
            else:
                item['assembly_status']='FAILED';reason='SYSTEM_PARTITION_FAILED';incomplete.append(name)
            record['coverage']['excluded_partitions'].append({'name':name,'reason_code':reason})
        complete=bool(root.is_dir() and looks_like_root(root) and not incomplete)
        scope=dict(paths='OBSERVABLE',file_contents='OBSERVABLE',uid_gid_mode='NOT_RESTORED',
            xattrs='UNKNOWN',acl='UNKNOWN',smack='UNKNOWN',file_capabilities='UNKNOWN',hardlinks='UNKNOWN',ramdisk='UNKNOWN',special_files='NOT_RESTORED')
        if metadata and all(all(row.get('metadata_available',{}).get(k,False) for k in ('uid','gid','mode')) for row in metadata.values()):
            scope['uid_gid_mode']='ARCHIVE_METADATA'
        losses=[item['metadata_loss'] for item in record['partitions'] if item.get('metadata_loss') and item.get('assembly_status')=='INCLUDED']
        if losses:
            record['metadata_loss']=merge_metadata_loss(losses)
            scope.update(xattrs='NOT_RESTORED',acl='NOT_RESTORED',smack='NOT_RESTORED',file_capabilities='NOT_RESTORED')
        record['coverage'].update(complete=complete,evidence_scope=scope,included_partitions=included,
                                  scope_note='Only the explicitly mapped partition set; excluded inputs are not product-wide proof')
        record['entry_failure_counts']=dict(Counter(e['reason_code'] for item in record['partitions'] for e in item.get('entry_errors',[])))
        absent=sorted(optional-names)
        record['coverage']['optional_partitions_not_provided']=absent
        record['partitions'].extend({'name':name,'format':'UNKNOWN','status':'NOT_PROVIDED',
            'assembly_status':'NOT_PROVIDED','mount_point':explicit.get(name),'reason_code':'OPTIONAL_PARTITION_NOT_PROVIDED'}
            for name in absent)
        write_json(output/METADATA,metadata)
        if root.is_dir():record['output']={'root':'rootfs','image_format':'tar','identity':identity(root,tools.config),'metadata_sha256':hash_file(output/METADATA)}
        record['status']='READY' if complete else 'PARTIAL'
        if not complete:record['failure']={'code':'ROOTFS_INCOMPLETE','message':'Failed or unmapped required partitions remain; no absence conclusions are allowed'}
        if plan_identity(source,tools)!=pin:raise PreparationError('INPUT_CHANGED','Image, bootstrap or configuration changed during preparation')
        return record
    except KeyboardInterrupt:
        record['status']='INTERRUPTED';record['coverage']['complete']=False
        record['failure']={'code':'INTERRUPTED','message':'Preparation interrupted; retained outputs are not eligible'}
        raise
    except (OSError,ValueError) as exc:
        record['status']='FAILED';record['coverage']['complete']=False
        record['failure']={'code':getattr(exc,'code','PREPARATION_FAILED'),'message':'Assembly failed; see partition evidence'}
        raise
    finally:write_json(output/MANIFEST,record)


def resume(source,output,tools):
    """Recheck all source/bootstrap/config and finished-output bytes before reusing."""
    record=json.loads((Path(output)/MANIFEST).read_text())
    if record.get('resume_identity')!=plan_identity(Path(source).resolve(),tools):
        raise PreparationError('PREPARATION_RESUME_MISMATCH','Input or extractor identity changed')
    prepared_input(Path(output),tools.config)
    for item in record.get('partitions',[]):
        if item.get('status') not in ('EXTRACTED','EXTRACTED_WITH_METADATA_LOSS'):continue
        relative=item.get('work','');part=PurePosixPath(relative)
        if part.is_absolute() or '..' in part.parts or not re.fullmatch(r'partitions/\d+',relative):
            raise PreparationError('PREPARED_OUTPUT_MISMATCH','Invalid partition work identity')
        work=Path(output)/relative
        if ((Path(output)/'partitions').is_symlink() or work.is_symlink() or (work/'metadata.json').is_symlink()
                or (work/'extraction').is_symlink() or (work/'extraction/rootfs').is_symlink()
                or identity(work/'extraction/rootfs',tools.config)!=item.get('output_identity')
                or hash_file(work/'metadata.json')!=item.get('metadata_sha256')):
            raise PreparationError('PREPARED_OUTPUT_MISMATCH','Retained extraction no longer matches its partition identity')
    return record
