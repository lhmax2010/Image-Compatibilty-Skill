"""Code positions only: no traceback source lines, locals or exception text."""
import json,os,stat,sysconfig
from pathlib import Path

SCRIPTS=Path(__file__).resolve().parent.parent
STDLIB=Path(sysconfig.get_path('stdlib')).resolve()

def console(exc):
    """Keep public codes/categories, without printing input-dependent messages."""
    from .run_summary import blocked_summary
    error=blocked_summary(None,'FAILED',exc)['errors'][0]
    value=error['reason_code']
    if error.get('artifact_kind'):value+=': '+error['artifact_kind']
    if type(exc).__name__=='InputError' and str(exc).startswith('Invalid manifest'):
        value+=': Invalid manifest'
    return value+' ('+type(exc).__name__+')'

def frames(exc):
    rows=[];tb=exc.__traceback__
    while tb is not None:
        code=tb.tb_frame.f_code;path=Path(code.co_filename).resolve()
        if path.is_relative_to(SCRIPTS):name=path.relative_to(SCRIPTS).as_posix()
        elif path.is_relative_to(STDLIB):name=path.name
        else:name='<external>'
        rows.append({'path':name,'line':tb.tb_lineno,'function':code.co_name[:128]})
        tb=tb.tb_next
    return rows[-32:]

def log(output,error,stage=None):
    """Append a bounded event to an owned regular log; never follow a link."""
    event={k:error[k] for k in ('reason_code','exception_class','frames') if k in error}
    if stage is not None:event['stage']=stage
    data=(json.dumps({'analysis_exception':event},ensure_ascii=True,separators=(',',':'))+'\n').encode()
    output=Path(output)
    if not output.is_dir() or output.is_symlink():return False
    try:
        fd=os.open(output/'run.log',os.O_WRONLY|os.O_APPEND|os.O_CREAT|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
        with os.fdopen(fd,'ab') as stream:
            info=os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_uid!=os.getuid():return False
            stream.write(data)
    except OSError:return False
    return True
