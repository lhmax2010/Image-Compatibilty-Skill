"""VDFS content-only extraction: sealed, extraction-scoped classic BPF."""
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import re
import struct
import sys

from .core import digest, hash_file
from .flash import PreparationError

# Linux UAPI: audit.h; x86 syscall_64.tbl and asm-generic/unistd.h (v6.13).
# The new setxattrat number is reserved here even on older kernels: it must
# never escape the content-only contract when a newer extractor uses it.
PROFILES={
    62:{'audit_arch':0xc000003e,'syscalls':{'setxattr':188,'lsetxattr':189,'fsetxattr':190,'setxattrat':463}},
    183:{'audit_arch':0xc00000b7,'syscalls':{'setxattr':5,'lsetxattr':6,'fsetxattr':7,'setxattrat':463}},
}
KILL=0x80000000
ALLOW=0x7fff0000
ERRNO_ZERO=0x00050000


def build_filter(machine,elf_class):
    profile=PROFILES.get(machine)
    if profile is None or elf_class!=2 or sys.byteorder!='little':
        raise PreparationError('EXTRACTOR_SECCOMP_UNAVAILABLE','No reviewed seccomp map for the admitted ELF machine/class')
    # seccomp_data: nr at 0; audit architecture at 4. Check the architecture
    # before syscall numbers, and kill the x32 namespace rather than allowing
    # its different ABI to bypass the native xattr rules.
    rows=[(0x20,0,0,4),(0x15,1,0,profile['audit_arch']),(0x06,0,0,KILL),
          (0x20,0,0,0),(0x45,0,1,0x40000000),(0x06,0,0,KILL)]
    for nr in profile['syscalls'].values():rows.extend(((0x15,0,1,nr),(0x06,0,0,ERRNO_ZERO)))
    rows.append((0x06,0,0,ALLOW))
    return b''.join(struct.pack('=HBBI',*row) for row in rows)


def admit_filter(program,tools):
    data=build_filter(program['e_machine'],program['elf_class'])
    binary=tools.path('bwrap')
    if not binary or not hasattr(os,'memfd_create'):
        raise PreparationError('EXTRACTOR_SECCOMP_UNAVAILABLE','Bubblewrap seccomp and a sealed memory FD are required')
    probe=tools.run([binary,'--help'])
    if (probe.get('returncode') or probe.get('error') or probe.get('stdout_truncated') or probe.get('stderr_truncated')
            or probe.get('local_process_group_status')!='VERIFIED'
            or not re.search(r'^\s*--seccomp\s+FD\b',probe.get('stdout','')+'\n'+probe.get('stderr',''),re.M)):
        raise PreparationError('EXTRACTOR_SECCOMP_UNAVAILABLE','Bubblewrap did not advertise a bounded, verified --seccomp FD interface')
    return data,{'status':'COMPLETE','sha256':digest(data),'bytes':len(data),
        'e_machine':program['e_machine'],'audit_arch':PROFILES[program['e_machine']]['audit_arch'],
        'syscalls':dict(PROFILES[program['e_machine']]['syscalls']),'action':'SECCOMP_RET_ERRNO_0',
        'bwrap_sha256':hash_file(Path(binary)),
        'probe_evidence':[probe.get('stdout_evidence'),probe.get('stderr_evidence')]}


@contextmanager
def filter_fd(data):
    fd=None
    try:
        fd=os.memfd_create('compat-vdfs-xattrs',os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
        with os.fdopen(os.dup(fd),'wb') as stream:stream.write(data)
        os.lseek(fd,0,os.SEEK_SET)
        fcntl.fcntl(fd,fcntl.F_ADD_SEALS,fcntl.F_SEAL_WRITE|fcntl.F_SEAL_GROW|fcntl.F_SEAL_SHRINK|fcntl.F_SEAL_SEAL)
    except (AttributeError,OSError,ValueError) as exc:
        if fd is not None:os.close(fd)
        raise PreparationError('EXTRACTOR_SECCOMP_UNAVAILABLE','Unable to create a sealed filter FD') from exc
    try:yield fd
    finally:os.close(fd)
