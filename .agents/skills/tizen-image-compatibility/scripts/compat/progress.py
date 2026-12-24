"""Throttled observational progress; never changes an analysis deadline."""
import fcntl,json,os,re,stat,sys,threading,time
from pathlib import Path
from .core import atomic_output,InputError

class Progress:
    def __init__(self,output,attempt_id=None):
        self.output=Path(output);self.attempt_id=attempt_id;self.lock=threading.RLock();self.row={};self.last=0
    def stage(self,name,total=None,budget=None,unit='jobs'):
        if not re.fullmatch('[A-Z0-9_]+',name):raise ValueError('Invalid progress stage')
        with self.lock:
            self.row=dict(schema='tizen-run-progress/1',attempt_id=self.attempt_id,stage=name,completed=0,total=total,
                          budget_seconds=budget,unit=unit,started_monotonic=time.monotonic())
            self._save()
            log=self.output/'run.log'
            if log.exists() and (log.is_symlink() or not log.is_file() or log.stat().st_nlink!=1 or log.stat().st_uid!=os.getuid()):
                raise InputError('Unsafe run log')
            # A caller may have opened stdout with >run.log; use append semantics
            # for that same descriptor so later output cannot overwrite events.
            for stream in (sys.stdout,sys.stderr):
                try:
                    fd=stream.fileno();info=os.fstat(fd)
                    if log.exists() and (info.st_dev,info.st_ino)==(log.stat().st_dev,log.stat().st_ino):
                        fcntl.fcntl(fd,fcntl.F_SETFL,fcntl.fcntl(fd,fcntl.F_GETFL)|os.O_APPEND)
                except (OSError,ValueError,AttributeError):pass
            with log.open('a',encoding='utf8') as stream:
                stream.write('STAGE '+name+' completed=0 total='+str(total)+' budget_seconds='+str(budget)+'\n')
    def advance(self,name,amount=1):
        with self.lock:
            if self.row.get('stage')!=name:return
            self.row['completed']+=amount
            if self.row.get('total') is not None:self.row['completed']=min(self.row['completed'],self.row['total'])
            if time.monotonic()-self.last>=1 or self.row.get('completed')==self.row.get('total'):self._save()
    def _save(self):
        with atomic_output(self.output/'run-progress.json','w',encoding='utf8') as stream:json.dump(self.row,stream)
        self.last=time.monotonic()

def stage(tools,name,total=None,budget=None,unit='jobs'):
    progress=getattr(tools,'progress',None)
    if progress:progress.stage(name,total,budget,unit)

def advance(tools,name):
    progress=getattr(tools,'progress',None)
    if progress:progress.advance(name)
