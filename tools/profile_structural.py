"""Opt-in, count-only measurement of the existing collectors; no verdict logic.

Input paths are retained only as in-memory lookup keys. Snapshots contain numeric
object ordinals, fixed stage names, counts and seconds. Read bytes mean logical
Python read results, not physical disk I/O. External tool input passes are
reported separately: an invocation is not evidence that every byte was read.
"""
from collections import Counter,defaultdict
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
import builtins,copy,functools,io,os,resource,sys,threading,time,tarfile,subprocess
from pathlib import Path

STAGES=('archive_locate','payload_read','tool_execution','parse','evidence_write','other')


class ReadProxy:
    def __init__(self,stream,profile,key):self.stream,self.profile,self.key=stream,profile,key
    def __getattr__(self,name):return getattr(self.stream,name)
    def __enter__(self):self.stream.__enter__();return self
    def __exit__(self,*args):return self.stream.__exit__(*args)
    def __iter__(self):return self
    def __next__(self):
        value=self.readline()
        if not value:raise StopIteration
        return value
    def read(self,*args):return self._read('read',*args)
    def readline(self,*args):return self._read('readline',*args)
    def readinto(self,*args):return self._read('readinto',*args)
    def readlines(self,*args):return self._read('readlines',*args)
    def _read(self,name,*args):
        with self.profile.span('payload_read',self.key):value=getattr(self.stream,name)(*args)
        count=value if name=='readinto' else sum(map(len,value)) if name=='readlines' else len(value)
        self.profile.read(self.key,count or 0)
        return value


class Measurement:
    def __init__(self,pair_limit=None):
        self.local=threading.local();self.lock=threading.RLock();self.roots=[];self.rows={}
        self.metrics=defaultdict(lambda:Counter(calls=0,seconds=0.,cpu_seconds=0.))
        self.period='STARTUP';self.pair_limit=pair_limit;self.pairs=[];self.layers=[]
        self.archives=Counter();self.formats=Counter();self.restore=[];self.prepass={};self.phase1={};self.interface_jobs=[];self.planned_unique=[set(),set()];self.planned_pairs=0
        self.submetrics=defaultdict(lambda:Counter(calls=0,seconds=0.));self.detail_reads={};self.detail_writes={}
    def key(self,path):
        if isinstance(path,int):
            try:path=os.readlink('/proc/self/fd/'+str(path))
            except OSError:return None
        try:text=os.fspath(path)
        except TypeError:return None
        if not isinstance(text,str):return None
        for root,side in self.roots:
            if text.startswith(str(root)+'/'):
                key=(side,text)
                with self.lock:
                    self.rows.setdefault(key,{'side':side,'object_index':None,'elf':False,'size':0,'read_sessions':Counter(),
                        'read_calls':Counter(),'logical_read_bytes':Counter(),'hash_passes':Counter(),'tool_input_passes':Counter(),
                        'tool_kinds':Counter(),'spans':[],'tool_events':[],'hash_events':[],'hash_results':set()})
                return key
        return None
    def root(self,root,side):
        pair=Path(root),side
        if pair not in self.roots:self.roots.append(pair)
    def read(self,key,count):
        if key is not None:
            with self.lock:
                self.rows[key]['read_calls'][self.period]+=1;self.rows[key]['logical_read_bytes'][self.period]+=count
    @contextmanager
    def span(self,stage,key=None):
        stack=getattr(self.local,'stack',None)
        if stack is None:self.local.stack=stack=[]
        frame=[time.perf_counter(),time.thread_time(),0.,0.,stage,self.period,key]
        stack.append(frame)
        try:yield
        finally:
            wall=time.perf_counter()-frame[0];cpu=time.thread_time()-frame[1];stack.pop()
            if stack:stack[-1][2]+=wall;stack[-1][3]+=cpu
            exclusive=max(0.,wall-frame[2]);exclusive_cpu=max(0.,cpu-frame[3])
            with self.lock:
                metric=self.metrics[(frame[5],stage)];metric['calls']+=1;metric['seconds']+=exclusive;metric['cpu_seconds']+=exclusive_cpu
    def sub(self,name,seconds):
        with self.lock:self.submetrics[(self.period,name)]['calls']+=1;self.submetrics[(self.period,name)]['seconds']+=seconds
    def active_key(self):
        return next((f[6] for f in reversed(getattr(self.local,'stack',[])) if f[6] is not None),None)
    def wrap_stream(self,stream,path,mode='r'):
        if isinstance(stream,ReadProxy) or not ('r' in mode or '+' in mode):return stream
        key=self.key(path)
        if key is None:return stream
        with self.lock:self.rows[key]['read_sessions'][self.period]+=1
        return ReadProxy(stream,self,key)
    def aliases(self,old,new):
        # Patch only project module aliases, never standard-library global names.
        for name,module in list(sys.modules.items()):
            if name.startswith('compat.') or name in ('tizen_compat','compat_workflow'):
                for attr,value in list(vars(module).items()):
                    if value is old:self.replace(module,attr,new)
    def replace(self,obj,name,new):
        old=vars(obj)[name] if name in vars(obj) else getattr(obj,name);setattr(obj,name,new);self.restore.append((obj,name,old))
    def timed(self,fn,stage,sub=None):
        @functools.wraps(fn)
        def call(*args,**kwargs):
            start=time.perf_counter()
            with self.span(stage,self.active_key()):result=fn(*args,**kwargs)
            if sub:self.sub(sub,time.perf_counter()-start)
            return result
        self.aliases(fn,call)
    def install(self):
        from compat import core,elf,analysis_pipeline as pipeline,analysis_detail as detail,elf_struct,symtab,relocations,build_evidence,artifacts,images,rpm_payload,preparation
        original_io=io.open;original_open=builtins.open
        def io_open(path,*args,**kwargs):
            stream=original_io(path,*args,**kwargs);return self.wrap_stream(stream,path,args[0] if args else kwargs.get('mode','r'))
        def builtin_open(path,*args,**kwargs):
            stream=original_open(path,*args,**kwargs);return self.wrap_stream(stream,path,args[0] if args else kwargs.get('mode','r'))
        self.replace(io,'open',io_open);self.replace(builtins,'open',builtin_open)
        old_extract=images.Image._extract_tar
        def extract(image,tools):
            side='baseline' if image.root.name.startswith('baseline') else 'candidate' if image.root.name.startswith('candidate') else 'other'
            self.root(image.root,side);self.archives[(side,self.period)]+=1
            previous=getattr(self.local,'archive_root',None);self.local.archive_root=image.root
            try:
                with self.span('payload_read'):return old_extract(image,tools)
            finally:self.local.archive_root=previous
        self.replace(images.Image,'_extract_tar',extract)
        old_member=tarfile.TarFile.extractfile
        def member(archive,entry):
            stream=old_member(archive,entry);root=getattr(self.local,'archive_root',None)
            if stream is None or root is None:return stream
            return self.wrap_stream(stream,root/(entry.name if hasattr(entry,'name') else entry),'rb')
        self.replace(tarfile.TarFile,'extractfile',member)
        old_atomic=core.atomic_output
        @contextmanager
        def atomic(*args,**kwargs):
            with self.span('evidence_write',self.active_key()):
                with old_atomic(*args,**kwargs) as stream:yield stream
        self.aliases(old_atomic,atomic)
        old_rpm=rpm_payload.extraction
        @functools.wraps(old_rpm)
        def rpm(*args,**kwargs):
            self.archives[('rpm_payload',self.period)]+=1
            return old_rpm(*args,**kwargs)
        self.aliases(old_rpm,rpm)
        self.timed(preparation.is_tar_container,'archive_locate','tar_recognition')
        old_hash=core.hash_file
        @functools.wraps(old_hash)
        def hashed(path,*args,**kwargs):
            key=self.key(path)
            if key is not None:
                with self.lock:self.rows[key]['hash_passes'][self.period]+=1
            start=time.perf_counter()
            with self.span('payload_read',key):value=old_hash(path,*args,**kwargs)
            if key is not None:
                with self.lock:
                    row=self.rows[key];repeat=value in row['hash_results'];row['hash_results'].add(value);row['hash_events'].append({'period':self.period,'seconds':time.perf_counter()-start,'same_digest_seen_before':repeat})
            return value
        self.aliases(old_hash,hashed)
        old_pre=pipeline.precollect_structural_pair
        @functools.wraps(old_pre)
        def pre(roots,tools,mode):
            for side,image in zip(('baseline','candidate'),roots):self.root(image.root,side);self.formats[(side,image.format)]+=1
            self.period='STRUCTURAL';start=time.perf_counter();self.pre_started=start;self.cpu_start=(resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN))
            try:return old_pre(roots,tools,mode)
            finally:
                self.prepass={'wall_seconds':time.perf_counter()-start,'budget_seconds':tools.config['analysis']['phase1_budget_seconds'],
                    'planned_logical_objects':{side:len(rows) for side,rows in getattr(tools,'structural_precollection',{}).items()},
                    'status_counts':getattr(tools,'structural_pair_counts',{})}
                self.period='INTERFACE'
        self.aliases(old_pre,pre)
        old_pool=pipeline.ThreadPoolExecutor
        profile=self
        class Pool(old_pool):
            def map(pool,fn,*iterables,**kwargs):
                if fn.__qualname__.endswith('precollect_structural_pair.<locals>.collect_pair') :
                    import itertools
                    profile.planned_pairs=len(iterables[0])
                    for job in iterables[0]:
                        for index,entry in enumerate(job[2:]):
                            if entry is not None:profile.planned_unique[index].add(entry[2])
                    if profile.pair_limit is not None:iterables=tuple(itertools.islice(it,profile.pair_limit) for it in iterables)
                return super().map(fn,*iterables,**kwargs)
            def submit(pool,fn,*args,**kwargs):
                if fn.__qualname__.endswith('collect.<locals>.collect_group'):
                    record={'job_index':len(profile.interface_jobs),'queue_wait_seconds':None,'work_seconds':None};profile.interface_jobs.append(record);queued=time.perf_counter()
                    def interface_task():
                        start=time.perf_counter();record['queue_wait_seconds']=start-queued
                        try:return fn(*args,**kwargs)
                        finally:record['work_seconds']=time.perf_counter()-start
                    return super().submit(interface_task)
                if not fn.__qualname__.endswith('precollect_structural_pair.<locals>.collect_pair'):return super().submit(fn,*args,**kwargs)
                job=args[0];ordinal=len(profile.pairs);record={'pair_index':ordinal,'queue_wait_seconds':None,'work_seconds':None};profile.pairs.append(record)
                for side,entry in zip(('baseline','candidate'),job[2:]):
                    if entry is None:continue
                    key=profile.key(entry[0]);profile.rows[key].update(elf=True,object_index=ordinal,size=entry[1][2])
                queued=time.perf_counter()
                def task():
                    start=time.perf_counter();record['queue_wait_seconds']=start-queued;record['start_seconds']=start-profile.pre_started
                    try:return fn(*args,**kwargs)
                    finally:record['work_seconds']=time.perf_counter()-start;record['end_seconds']=time.perf_counter()-profile.pre_started
                return super().submit(task)
        self.replace(pipeline,'ThreadPoolExecutor',Pool)
        for name in ('collect_structural_layers','collect_elf'):
            old=getattr(elf,name)
            def install_object(old=old,name=name):
                @functools.wraps(old)
                def obj(path,*args,**kwargs):
                    key=self.key(path);start=time.perf_counter();cpu=time.thread_time()
                    with self.span('parse',key):result=old(path,*args,**kwargs)
                    if key is not None:
                        with self.lock:self.rows[key]['spans'].append({'period':self.period,'kind':name,'seconds':time.perf_counter()-start,'cpu_seconds':time.thread_time()-cpu,'start_seconds':start-getattr(self,'pre_started',start),'end_seconds':time.perf_counter()-getattr(self,'pre_started',start),'budget_censored':bool(name=='collect_structural_layers' and any(code.startswith('ANALYSIS_') for value in result.values() if isinstance(value,dict) for code in value.get('reason_codes',[])))})
                    return result
                self.aliases(old,obj)
            install_object()
        for module,name,stage in [(detail,'collect_structure','parse'),(symtab,'collect_symtab','parse'),(relocations,'collect_relocations','parse'),(build_evidence,'collect_object','parse')]:
            self.timed(getattr(module,name),stage,'layer_'+name)
        for module,name in [(elf_struct,'read_structure'),(symtab,'parse_symtab'),(relocations,'parse_relocations'),(build_evidence,'parse_comment'),(build_evidence,'parse_producers'),(detail,'read_detail')]:
            self.timed(getattr(module,name),'parse',name)
        for name,target,store in [('read_detail',detail,self.detail_reads),('publish',detail,self.detail_writes)]:
            old=getattr(target,name)
            def install_detail(old=old,name=name,store=store):
                @functools.wraps(old)
                def measured(*args,**kwargs):
                    begin=time.perf_counter();value=old(*args,**kwargs)
                    identity=(str(args[0]),str(args[1])) if name=='read_detail' else str(value)
                    with self.lock:
                        row=store.setdefault(identity,{'calls':0,'repeat_seconds':0.,'first_seconds':0.})
                        row['repeat_seconds' if row['calls'] else 'first_seconds']+=time.perf_counter()-begin;row['calls']+=1
                    return value
                self.aliases(old,measured)
            install_detail()
        self.timed(detail.cache_details,'evidence_write','cache_details')
        self.timed(detail.publish,'evidence_write','publish_detail')
        self.timed(artifacts.write_gzip,'evidence_write','write_gzip')
        self.timed(artifacts.verify_gzip,'evidence_write','crc_sha_readback')
        old_run=core.Tools.run
        @functools.wraps(old_run)
        def run(tools,argv,*args,**kwargs):
            keys=[self.key(arg) for arg in argv if isinstance(arg,str)]
            key=next((k for k in reversed(keys) if k is not None),self.active_key())
            if key is not None:
                kind='PRODUCER' if '--debug-dump=info' in argv else 'RELOCATIONS' if '-r' in argv else 'SYMTAB' if '-s' in argv else 'INTERFACE' if '--dyn-syms' in argv else 'OTHER'
                with self.lock:self.rows[key]['tool_input_passes'][self.period]+=1;self.rows[key]['tool_kinds'][(self.period,kind)]+=1
            start=time.perf_counter()
            with self.span('parse',key):value=old_run(tools,argv,*args,**kwargs)
            if key is not None:
                # Exact invocation identity is an in-memory key only.
                signature=tuple(argv)
                events=self.rows[key]['tool_events'];first=next((e for e in events if e['_signature']==signature),None)
                with self.lock:events.append({'period':self.period,'kind':kind,'seconds':time.perf_counter()-start,'same_invocation_seen_before':first is not None,'clean_result':not(value['returncode'] or value.get('error') or value.get('stdout_truncated') or value.get('stderr_truncated') or value.get('stderr','').strip()),'_signature':signature})
            return value
        self.replace(core.Tools,'run',run)
        # Static methods stay static. Their return values and reaping contract are
        # unchanged; we measure spawn/drain/cleanup, never bypass them.
        for name in ('capture_bounded','drain_bounded','stop_bounded_group'):
            old=getattr(core.Tools,name)
            def install_static(old=old,name=name):
                @functools.wraps(old)
                def invoke(*args,**kwargs):
                    start=time.perf_counter()
                    with self.span('tool_execution',self.active_key()):value=old(*args,**kwargs)
                    self.sub('tool_'+name,time.perf_counter()-start);return value
                self.replace(core.Tools,name,staticmethod(invoke))
            install_static()
        old_store=core.Tools.store_evidence
        def stored(tools,*args,**kwargs):
            with self.span('evidence_write',self.active_key()):return old_store(tools,*args,**kwargs)
        self.replace(core.Tools,'store_evidence',stored)
        old_spawn=subprocess.Popen.__init__
        def spawn(proc,*args,**kwargs):
            start=time.perf_counter()
            try:return old_spawn(proc,*args,**kwargs)
            finally:self.sub('tool_spawn',time.perf_counter()-start)
        self.replace(subprocess.Popen,'__init__',spawn)
        old_sync=os.fsync
        def sync(fd):
            start=time.perf_counter()
            try:return old_sync(fd)
            finally:self.sub('fsync',time.perf_counter()-start)
        self.replace(os,'fsync',sync)
        return self
    def close(self):
        for obj,name,old in reversed(self.restore):setattr(obj,name,old)
        self.restore.clear()
    @staticmethod
    def distribution(values):
        values=sorted(values)
        if not values:return {'count':0,'sum':0.,'p50':None,'p95':None,'max':None}
        import math
        return {'count':len(values),'sum':sum(values),'p50':values[max(0,math.ceil(len(values)*.5)-1)],'p95':values[max(0,math.ceil(len(values)*.95)-1)],'max':values[-1]}
    def snapshot(self):
        objects=[]
        with self.lock:
            for row in self.rows.values():
                if not row['elf']:continue
                item={k:v for k,v in row.items() if k not in ('elf','tool_kinds','tool_events','hash_results')}
                item['distinct_hash_results']=len(row['hash_results'])
                item['tool_events']=[{k:v for k,v in event.items() if k!='_signature'} for event in row['tool_events']]
                item['tool_kinds']=[{'period':p,'kind':k,'count':n} for (p,k),n in sorted(row['tool_kinds'].items())]
                item['read_sessions']=dict(row['read_sessions']);item['read_calls']=dict(row['read_calls']);item['logical_read_bytes']=dict(row['logical_read_bytes']);item['hash_passes']=dict(row['hash_passes']);item['tool_input_passes']=dict(row['tool_input_passes']);objects.append(copy.deepcopy(item))
            metrics={period:{stage:dict(self.metrics[(period,stage)]) for stage in STAGES} for period in ('STARTUP','STRUCTURAL','INTERFACE')}
            subs={period:{name:dict(v) for (p,name),v in self.submetrics.items() if p==period} for period in ('STARTUP','STRUCTURAL','INTERFACE')}
        for period,stages in metrics.items():
            total=sum(v['seconds'] for v in stages.values())
            for v in stages.values():v['percent_active_cost']=100*v['seconds']/total if total else 0.
        return {'schema':'structural-measurement/1','prepass':self.prepass,'phase1':self.phase1,'stages_exclusive':metrics,'submetrics_inclusive_not_additive':subs,
            'archives':[{'side':side,'period':p,'extractions':n} for (side,p),n in sorted(self.archives.items())],
            'input_formats':[{'side':side,'format':fmt,'count':n} for (side,fmt),n in sorted(self.formats.items())],
            'derived_detail_repeats':{name:{'unique_units':len(store),'calls':sum(r['calls'] for r in store.values()),'repeat_seconds':sum(r['repeat_seconds'] for r in store.values())} for name,store in [('reads',self.detail_reads),('serialization',self.detail_writes)]},
            'objects':sorted(objects,key=lambda x:(x['side'],x['object_index'])),
            'object_structural_duration':self.distribution([s['seconds'] for row in objects for s in row['spans'] if s['kind']=='collect_structural_layers']),
            'pair_queue_wait_not_active_cost':self.distribution([r['queue_wait_seconds'] for r in self.pairs if r['queue_wait_seconds'] is not None]),
            'interface_queue_wait_not_active_cost':self.distribution([r['queue_wait_seconds'] for r in self.interface_jobs if r['queue_wait_seconds'] is not None]),'interface_jobs':self.interface_jobs,'planned_pairs':self.planned_pairs,'planned_unique_objects':dict(zip(('baseline','candidate'),map(len,self.planned_unique))),
            'pairs':self.pairs,'read_accounting':'Logical Python bytes and open sessions; external tool input passes are separate, not physical disk bytes or proven whole-file reads.',
            'measurements_are_not_compatibility_verdicts':True}
