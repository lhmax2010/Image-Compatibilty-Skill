"""Bound extension headers before stdlib tarfile reads them into memory."""
from contextlib import ExitStack
import bz2
import gzip
import lzma
import tarfile
from .core import DEFAULTS, InputError


def precheck_stream(raw,config=None):
    limits=(config or DEFAULTS)['analysis']
    first=raw.read(6)
    # A tiny prefix reader avoids requiring seek on an HTTP or pipe stream.
    class Prefix:
        def __init__(self):self.prefix=first
        def read(self,n=-1):
            if n<0:raise InputError('Unbounded TAR precheck read refused')
            head,self.prefix=self.prefix[:n],self.prefix[n:]
            return head+raw.read(n-len(head)) if len(head)<n else head
    with ExitStack() as resources:
        stream=Prefix()
        if first.startswith(b'\x1f\x8b'):
            stream=resources.enter_context(gzip.GzipFile(fileobj=stream))
        elif first.startswith(b'\xfd7zXZ'):
            stream=resources.enter_context(lzma.LZMAFile(stream))
        elif first.startswith(b'BZh'):
            stream=resources.enter_context(bz2.BZ2File(stream))
        count=total=0
        while True:
            block=stream.read(512)
            if not block or block==b'\0'*512:return count>0
            if len(block)!=512:
                if count==0:return False
                raise InputError('Truncated TAR header')
            try:header=tarfile.TarInfo.frombuf(block,'utf-8','surrogateescape')
            except tarfile.HeaderError:
                if count==0:return False
                raise InputError('Invalid TAR header')
            size=header.size
            if size<0:raise InputError('Invalid TAR size')
            bound=(limits.get('max_tar_long_header_bytes',65536) if header.type in (b'L',b'K')
                   else limits.get('max_tar_pax_header_bytes',1048576) if header.type in (b'x',b'g') else None)
            if bound is not None and size>bound:raise InputError('TAR_HEADER_LIMIT_EXCEEDED')
            count+=1;total+=size
            if count>limits['max_extract_files'] or total>limits['max_extract_bytes']:
                raise InputError('EXTRACT_LIMIT_EXCEEDED')
            remaining=((size+511)//512)*512
            while remaining:
                data=stream.read(min(65536,remaining))
                if not data:raise InputError('Truncated TAR payload')
                remaining-=len(data)


def precheck(path,config=None):
    with path.open('rb') as raw:return precheck_stream(raw,config)
