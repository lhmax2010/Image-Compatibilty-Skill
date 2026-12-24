"""Bounded companion metadata, deliberately separate from legacy filesystem rows."""
from collections import Counter
from .analysis_detail import publish,read_detail


class Collector:
    def __init__(self,tools,image,scope):
        self.tools=tools;self.image=image;self.scope=scope;self.pending=[];self.pages=[];self.counts=Counter();self.reasons=set()
        self.last=None
        self.limit=tools.config['analysis']['max_extract_files']

    def add(self,path,metadata):
        self.last=None
        self.counts['seen']+=1
        if self.counts['seen']>self.limit:self.reasons.add('FILE_FACT_LIMIT');return
        if len(self.pending)>=1000:self.flush()
        virtual,info=getattr(self.image,'_last_entry_stat',(None,None))
        if virtual!=path:info=None
        kind=metadata.get('type');group=None;source='UNAVAILABLE'
        if kind=='file' and self.image.format=='tar' and path not in getattr(self.image,'_uncertain_original_links',()):
            group='tar:'+getattr(self.image,'_original_link_groups',{}).get(path,path);source='TAR_HEADERS'
        elif kind!='directory' and info is not None and self.image.format!='tar':
            group='inode:'+str(info.st_dev)+':'+str(info.st_ino);source='OBSERVED_REPRESENTATION'
        row={k:metadata.get(k) for k in ('path','type','mode','uid','gid','target')}
        row.update(path=path,record_type='METADATA',file_identity=group,identity_source=source,
            size=info.st_size if info is not None and kind=='file' else metadata.get('size'),
            link_count=info.st_nlink if info is not None else None,
            original_link_status='OBSERVED' if source=='TAR_HEADERS' or self.image.format=='directory' and not getattr(self.image,'extraction_manifest',None) else 'UNKNOWN',
            ownership_scope=self.scope.get('uid_gid_mode','UNKNOWN'))
        self.pending.append(row);self.last=row

    def header(self,path,magic):
        # Reuse the four bytes already read by the legacy collector; no extra I/O.
        if self.last is not None and self.last['path']==path:
            self.last['header_kind']='ELF' if magic==b'\x7fELF' else 'SCRIPT' if magic.startswith(b'#!') else 'OTHER'

    def flush(self):
        if not self.pending:return
        detail={'format':'FILE_FACTS','status':'COMPLETE','reason_codes':[],'records':self.pending,'counts':{'records':len(self.pending)}}
        self.pages.append(publish(self.tools,'structure',detail));self.counts['stored']+=len(detail.get('records',[]))
        self.reasons.update(detail.get('reason_codes',[]));self.pending=[];self.last=None

    def finish(self,complete):
        self.flush()
        if not complete:self.reasons.add('FILE_FACT_PATH_SCOPE_INCOMPLETE')
        return {'status':'PARTIAL' if self.reasons else 'COMPLETE','reason_codes':sorted(self.reasons),
            'detail_files':self.pages,'counts':dict(self.counts),'scope':'Collection-time representation; not product/runtime storage certification.'}


def rows(root,manifest):
    for ref in manifest.get('file_facts',{}).get('detail_files',()):
        for row in read_detail(root,ref).get('records',()):yield row
