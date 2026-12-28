"""Bounded function ranges and streamed ISA observations, without execution."""
from bisect import bisect_right
from collections import Counter,defaultdict
import hashlib
import re


def function_inventory(geometry,primary,*,debug=None,dynamic=(),build_id=None):
    header=geometry['header'];machine=header['machine'];reasons=set()
    sections={str(s['index']):s for s in geometry.get('sections',[]) if s['flags']&4 and s['type']!='NOBITS'}
    if not sections:
        sections={str(p['index'])+':LOAD':{'addr':p['vaddr'],'size':p['filesz']} for p in geometry.get('program_headers',[])
                  if p['type']=='LOAD' and p['flags']&1}
    source='SYMTAB';symbols=primary.get('symbols',[]) if primary.get('status')=='COMPLETE' else []
    if not symbols and debug and debug.get('status')=='COMPLETE' and build_id and debug.get('build_id')==build_id:
        symbols=debug.get('symbols',[]);source='MATCHED_DEBUG_SYMTAB'
    if not symbols:symbols=dynamic;source='DYNSYM'
    mappings=defaultdict(dict)
    if primary.get('status')=='COMPLETE':
        for row in primary.get('mapping_symbols',[]):
            section=str(row.get('section'));address=row.get('value');mode=row.get('mode')
            if section in sections and type(address) is int and mode in ('ARM','THUMB','AARCH64','DATA'):
                previous=mappings[section].get(address)
                mappings[section][address]=mode if previous in (None,mode) else 'UNKNOWN'
    positions_by_section={key:sorted(value) for key,value in mappings.items()}
    functions=[];events=defaultdict(lambda:defaultdict(list));seen=set()
    for row in symbols:
        if row.get('type') not in ('FUNC','IFUNC','GNU_IFUNC') or not row.get('defined',row.get('section')!='UND'):continue
        value,size=row.get('value'),row.get('size');section=str(row.get('section'))
        if type(value) is not int or type(size) is not int or min(value,size)<0:
            reasons.add('FUNCTION_SYMBOL_GEOMETRY_INVALID');continue
        start=value&~1 if machine==40 else value;end=start+size
        if section not in sections:
            matches=[key for key,s in sections.items() if s['addr']<=start and end<=s['addr']+s['size']]
            section=matches[0] if len(matches)==1 else None
        if section is None or section not in sections or not (sections[section]['addr']<=start and end<=sections[section]['addr']+sections[section]['size']):
            reasons.add('FUNCTION_RANGE_OUTSIDE_EXEC_SECTION');continue
        key=row.get('name',''),section,start,size
        if key in seen:continue
        seen.add(key)
        fallback=('THUMB' if value&1 else 'ARM' if header.get('flags',0)>>24>=4 else 'UNKNOWN') if machine==40 else {
            183:'AARCH64',62:'X86_64',3:'X86'}.get(machine,'UNKNOWN')
        marks=mappings[section];positions=positions_by_section.get(section,[]);index=bisect_right(positions,start)-1
        mode=marks[positions[index]] if index>=0 else fallback
        record={'name':row.get('name',''),'section':section,'value':value,'start':start,'end':end,'size':size,
                'mode':mode,'source':source,'type':row['type']}
        functions.append(record)
        if size:
            events[section][start].append((1,fallback));events[section][end].append((-1,fallback))
        else:reasons.add('FUNCTION_SIZE_UNAVAILABLE')
    ranges=[];total=attributed=data_bytes=unknown=0
    for section,s in sections.items():
        start,stop=s['addr'],s['addr']+s['size'];total+=s['size'];active=Counter()
        marks={pos:mode for pos,mode in mappings[section].items() if start<=pos<stop}
        cuts=sorted({start,stop}|set(events[section])|set(marks));mapping=None
        for index,left in enumerate(cuts[:-1]):
            for amount,mode in events[section].get(left,[]):active[mode]+=amount
            if left in marks:mapping=marks[left]
            right=cuts[index+1];length=right-left
            if mapping=='DATA':data_bytes+=length;continue
            modes={mode for mode,n in active.items() if n>0}
            if not modes:continue
            attributed+=length
            mode=mapping if mapping is not None else next(iter(modes)) if len(modes)==1 else 'UNKNOWN'
            if mode=='UNKNOWN':unknown+=length;continue
            if ranges and ranges[-1]['section']==section and ranges[-1]['mode']==mode and ranges[-1]['end']==left:
                ranges[-1]['end']=right
            else:ranges.append({'section':section,'start':left,'end':right,'mode':mode})
    if unknown:reasons.add('UNDECODED_MODE_UNKNOWN')
    return {'status':'PARTIAL' if reasons else 'COMPLETE','reason_codes':sorted(reasons),
            'functions':functions,'ranges':ranges,'counts':{'functions':len(functions),'exec_bytes':total,
                'attributed_bytes':attributed,'mapping_data_bytes':data_bytes,'unattributed_bytes':max(0,total-attributed-data_bytes),
                'undecoded_mode_unknown_bytes':unknown,'by_source':dict(Counter(r['source'] for r in functions))}}


LINE=re.compile(r'^\s*([a-fA-F0-9]+):\s+((?:(?:[a-fA-F0-9]{8}|[a-fA-F0-9]{4}|[a-fA-F0-9]{2})\b ?)+)(?:\t| {2,})(\S+)(?:\s+(.*))?$')


def instruction_features(mnemonic,operands):
    name=mnemonic.lower().split('.')[0];features=[]
    if re.fullmatch(r'(?:sdiv|udiv)(?:eq|ne|gt|ge|lt|le|hi|ls|cs|cc|mi|pl|vs|vc)?',name):features.append('idiv')
    if name.startswith(('aese','aesd','aesmc','aesimc','sha1','sha256')):features.append('crypto')
    if name.startswith('crc32'):features.append('crc')
    if name.startswith(('vfma','vfms','vfnma','vfnms')):features.append('vfpv4')
    if (re.search(r'\bq\d+\b',operands) or re.search(r'\.[iusp]\d+',mnemonic)
            or re.match(r'^v(?:ld[1-4]|st[1-4]|ext|dup|tbl|tbx|zip|uzp|trn)',name)):features.append('neon')
    return features


class DisassemblySink:
    """Capture only hashes, counts and bounded candidate rows, not disassembly."""
    def __init__(self,ranges,profile,*,line_limit=65536,candidate_limit=10000,function_observer=None):
        self.ranges=sorted(ranges,key=lambda row:row['start']);self.starts=[r['start'] for r in self.ranges]
        self.profile=profile;self.line_limit=line_limit;self.candidate_limit=candidate_limit
        self.function_observer=function_observer if function_observer is not None and function_observer.remaining else None
        self.pending=b'';self.discard=False;self.size=0;self.sha=hashlib.sha256()
        self.counts=Counter();self.candidates=[];self.feature_observations=[];self.reason_codes=set();self.last={}

    def tell(self):return self.size

    def write(self,block):
        self.size+=len(block);self.sha.update(block)
        for index,part in enumerate(block.split(b'\n')):
            if index:
                if not self.discard:self.line(self.pending.decode('utf-8','replace').rstrip('\r'))
                self.pending=b'';self.discard=False
            if self.discard:continue
            if len(self.pending)+len(part)>self.line_limit:
                self.pending=b'';self.discard=True;self.reason_codes.add('CODEGEN_LINE_BUDGET_EXCEEDED')
            else:self.pending+=part
        return len(block)

    def finish(self):
        if self.pending and not self.discard:self.line(self.pending.decode('utf-8','replace').rstrip('\r'))
        self.pending=b''

    def line(self,line):
        row=LINE.match(line)
        if not row:
            # Some versions print only one separator space. ARM instructions
            # are at most four bytes, so stop before a hex-shaped mnemonic.
            loose=re.match(r'^\s*([a-fA-F0-9]+):\s+(.*)$',line)
            if loose:
                address=int(loose[1],16);position=bisect_right(self.starts,address)-1
                mode=self.ranges[position].get('mode') if position>=0 else None
                parts=loose[2].split();raw=[];width=0
                for token in parts:
                    if not re.fullmatch(r'[a-fA-F0-9]{2}|[a-fA-F0-9]{4}|[a-fA-F0-9]{8}',token):break
                    if mode in ('ARM','THUMB','AARCH64') and width+len(token)//2>4:break
                    if mode in ('X86','X86_64') and len(token)!=2:break
                    raw.append(token);width+=len(token)//2
                if raw and len(parts)>len(raw):
                    row=(None,loose[1],' '.join(raw),parts[len(raw)],' '.join(parts[len(raw)+1:]))
        if not row:
            if re.match(r'^\s*[a-fA-F0-9]+:',line):self.reason_codes.add('CODEGEN_ROW_UNPARSED')
            return
        address=int(row[1],16);index=bisect_right(self.starts,address)-1
        if index<0:return
        interval=self.ranges[index]
        if not interval['start']<=address<interval['end']:return
        width=sum(len(word)//2 for word in row[2].split())
        if width>interval['end']-address:
            self.reason_codes.add('CODEGEN_INSTRUCTION_CROSSES_RANGE');return
        if address<self.last.get(index,interval['start']):
            self.reason_codes.add('CODEGEN_ADDRESS_OVERLAP');return
        self.last[index]=address+width
        mnemonic,operands=row[3],row[4] or ''
        unknown=mnemonic.startswith(('<unknown>','.word','.short','.byte','.inst'))
        self.counts['decode_failed_bytes' if unknown else 'decoded_bytes']+=width
        self.counts['instructions']+=1
        features=[] if unknown else instruction_features(mnemonic,operands)
        if self.function_observer is not None:
            self.function_observer.feed(interval.get('section'),address,width,mnemonic,operands,not unknown,features)
            if not self.function_observer.remaining:self.function_observer=None
        if unknown:self.reason_codes.add('CODEGEN_DECODE_FAILED');return
        for feature in features:
            if len(self.feature_observations)<self.candidate_limit:
                self.feature_observations.append({'address':address,'feature':feature,'mnemonic':mnemonic})
            else:self.reason_codes.add('CODEGEN_FEATURE_LIMIT')
            if self.profile.get(feature) is not False:continue
            if len(self.candidates)>=self.candidate_limit:
                self.reason_codes.add('CODEGEN_CANDIDATE_LIMIT');return
            self.candidates.append({'address':address,'feature':feature,'mnemonic':mnemonic,
                'guard_status':'NOT_VERIFIED','reason_code':'UNSUPPORTED_ISA_CANDIDATE'})


def stream_disassembly(tools,argv,sink,*,timeout,limit):
    """Reuse bounded host-tool capture/reaping while discarding full stdout."""
    import os,tempfile
    from .core import capture_reason
    env=os.environ.copy();env.update(LC_ALL='C',TZ='UTC',DEBUGINFOD_URLS='',DEBUGINFOD_CACHE_PATH=str(tools.raw/'.debug-cache'))
    for key in ('CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','LIBRARY_PATH','LD_PRELOAD','LD_LIBRARY_PATH'):
        env.pop(key,None)
    with tempfile.TemporaryFile(dir=tools.raw) as stderr:
        try:
            code,error,cleanup=tools.capture_bounded(argv,env,sink,stderr,timeout,limit)
        except OSError as exc:
            code,error,cleanup=-1,type(exc).__name__,'NOT_VERIFIED'
        sink.finish();stderr.seek(0);sha=hashlib.sha256()
        for block in iter(lambda:stderr.read(1024*1024),b''):sha.update(block)
        stderr.seek(0);ref=tools.store_evidence(stderr,sha.hexdigest())
        result={'argv':[tools.normalize(value) for value in argv],'returncode':code,'error':error,
            'reason_code':capture_reason(error),'local_process_group_status':cleanup,
            'stdout_bytes':sink.tell(),'stdout_sha256':sink.sha.hexdigest(),
            'stderr_bytes':stderr.seek(0,2),'stderr_evidence':ref,
            'stdout_policy':'Streamed interpretation and digest; full disassembly is not retained.'}
    with tools.lock:tools.records.append(result)
    return result


def _discovery_paths():
    """Only standard host decoder locations; never inspect image PATH entries."""
    import os,glob
    from pathlib import Path
    candidates=set()
    for folder in os.get_exec_path():
        try:
            for entry in Path(folder).iterdir():
                if re.fullmatch(r'llvm-objdump-[0-9]+',entry.name) and entry.is_file() and os.access(entry,os.X_OK):
                    candidates.add(str(entry))
        except OSError:continue
    candidates.update(glob.glob('/usr/lib/llvm-*/bin/llvm-objdump'))
    return sorted(candidates)


def _checked_decoder(tools,path):
    import platform
    from pathlib import Path
    from .core import hash_file
    result={'status':'NOT_EXECUTED','reason_codes':['TOOL_UNAVAILABLE']}
    if not path:return result
    try:
        with open(path,'rb') as stream:header=stream.read(20)
        host={'x86_64':62,'aarch64':183,'armv7l':40,'i686':3}.get(platform.machine())
        machine=int.from_bytes(header[18:20],'little' if len(header)>5 and header[5]==1 else 'big')
        if header[:4]!=b'\x7fELF' or host is None or machine!=host:
            result['reason_codes']=['CODEGEN_TOOL_NOT_HOST_ELF']
            return result
        sha=hash_file(Path(path))
        reply=tools.run([path,'--version'],max_capture_bytes=16384)
        match=re.search(r'\bLLVM version (\d+)(?:\.\d+)*',reply['stdout'])
        if (reply['returncode']==0 and not reply.get('error') and match and int(match[1])>=14
                and not reply.get('stdout_truncated') and not reply.get('stderr_truncated') and hash_file(Path(path))==sha):
            return {'status':'COMPLETE','path':path,'sha256':sha,'version':match[0],'reason_codes':[]}
        result['reason_codes']=['CODEGEN_TOOL_VERSION_UNVERIFIED']
    except OSError:result['reason_codes']=['CODEGEN_TOOL_UNREADABLE']
    return result


def llvm_tool(tools):
    """Check host ELF before any invocation; explicit failures never fall back."""
    import shutil,threading
    from pathlib import Path
    with tools.lock:
        if not hasattr(tools,'codegen_tool_lock'):tools.codegen_tool_lock=threading.Lock()
    with tools.codegen_tool_lock:
        if hasattr(tools,'codegen_tool'):return tools.codegen_tool
        explicit='llvm-objdump' in tools.config['tools']
        name=tools.config['tools'].get('llvm-objdump','llvm-objdump')
        path=shutil.which(name) if name else None
        result=_checked_decoder(tools,path)
        # The original projection is byte-for-byte unchanged on the valid-first
        # path. Discovery is an additional path only after a default failure.
        if result['status']!='COMPLETE' and not explicit:
            rejected=Counter(result['reason_codes']);valid=[];seen=set()
            if path:
                try:seen.add(str(Path(path).resolve()))
                except OSError:seen.add(path)
            for candidate in _discovery_paths():
                try:key=str(Path(candidate).resolve())
                except OSError:key=candidate
                if key in seen:continue
                seen.add(key);checked=_checked_decoder(tools,candidate)
                if checked['status']=='COMPLETE':
                    version=tuple(int(x) for x in checked['version'].split()[-1].split('.'))
                    valid.append((version,candidate,checked))
                else:rejected.update(checked['reason_codes'])
            if valid:result=max(valid,key=lambda x:(x[0],x[1]))[2]
            result=result|{'rejected_candidates_by_reason':dict(sorted(rejected.items()))}
        result['source']='EXPLICIT' if explicit else 'DISCOVERED' if result.get('path')!=path else 'DEFAULT'
        result.setdefault('rejected_candidates_by_reason',{} if result['status']=='COMPLETE' else dict(Counter(result['reason_codes'])))
        tools.codegen_tool=result
        tools.versions['llvm-objdump']=dict(result)
        return result


def collect_functions(path,obj,tools,*,debug=None):
    import threading
    from .analysis_budget import blocked
    if value:=blocked(tools,'codegen'):return value
    with tools.lock:
        if not hasattr(tools,'codegen_semaphore'):
            workers=tools.config['codegen']['workers'] or tools.config['analysis']['workers']
            tools.codegen_semaphore=threading.BoundedSemaphore(workers)
    with tools.codegen_semaphore:return _collect_functions(path,obj,tools,debug=debug)


def _collect_functions(path,obj,tools,*,debug=None):
    """Interpret static bytes with bounded host tools, never execute input code."""
    import time
    from .analysis_detail import read_detail,publish,_record
    settings=tools.config['codegen'];start=time.monotonic()
    if not settings['enabled']:
        return {'status':'NOT_REQUESTED','reason_codes':['CODEGEN_DISABLED'],'counts':{}}
    tool=llvm_tool(tools)
    if tool['status']!='COMPLETE':
        return {'status':'NOT_EXECUTED','reason_codes':tool['reason_codes'],'counts':{},'tool':tool}
    if not obj.get('structure',{}).get('detail_file'):
        return {'status':'PARTIAL','reason_codes':['FUNCTION_GEOMETRY_UNAVAILABLE'],'counts':{},'tool':tool}
    geometry=read_detail(tools.output,obj['structure']['detail_file'])
    if geometry.get('status')!='COMPLETE' or not geometry.get('header'):
        return {'status':'PARTIAL','reason_codes':['FUNCTION_GEOMETRY_UNAVAILABLE'],'counts':{},'tool':tool}
    primary=read_detail(tools.output,obj['symtab']['detail_file']) if obj.get('symtab',{}).get('detail_file') else {}
    value=function_inventory(geometry,primary,debug=debug,dynamic=obj.get('exports',[]),build_id=obj.get('build_id'))
    if value['counts']['by_source'].get('DYNSYM') and obj.get('export_inventory_complete') is not True:
        value['reason_codes']=sorted(set(value['reason_codes'])|{'FUNCTION_SYMBOL_INVENTORY_INCOMPLETE'})
    if debug and value['functions'] and value['functions'][0]['source']=='MATCHED_DEBUG_SYMTAB':
        value['debug_source']={key:debug[key] for key in ('build_id','source_sha256','logical_path','location','evidence') if key in debug}
    reasons=set(value['reason_codes']);counter=Counter();runs=[];observations=[]
    if value['counts']['unattributed_bytes']:reasons.add('UNATTRIBUTED_BYTES')
    if value['counts']['exec_bytes']>settings['max_text_bytes_per_object']:
        reasons.add('CODEGEN_BUDGET_EXCEEDED');ranges=[]
    else:ranges=value['ranges']
    from .function_observations import Observer
    function_observer=Observer(value['functions'])
    sections={str(s['index']):s['name'] for s in geometry.get('sections',[])}
    for index,interval in enumerate(ranges):
        from .analysis_budget import gate,remaining as stage_remaining
        if code:=gate(tools,'codegen'):
            reasons.add(code);break
        remaining=min(settings['timeout_seconds']-(time.monotonic()-start),stage_remaining(tools,'codegen'))
        budget=settings['max_text_bytes_per_object']-counter['stdout_bytes']
        if remaining<=0 or budget<=0 or index>=4096:
            reasons.add('CODEGEN_BUDGET_EXCEEDED');break
        # Decode a broad superset first. A decoder restricted to the target's
        # minimum ISA can hide exactly the unsupported instructions we seek.
        # This choice never becomes evidence of target CPU/HWCAP support.
        triple={'ARM':'armv8a-none-linux-gnueabi','THUMB':'thumbv8a-none-linux-gnueabi',
                'AARCH64':'aarch64-none-linux-gnu','X86_64':'x86_64-none-linux-gnu','X86':'i386-none-linux-gnu'}.get(interval['mode'])
        if triple is None:reasons.add('UNDECODED_MODE_UNKNOWN');continue
        argv=[tool['path'],'-d','--triple='+triple,'--start-address='+str(interval['start']),
              '--stop-address='+str(interval['end'])]
        if interval['mode'] in ('ARM','THUMB'):argv+=['--mcpu=cortex-a53','--mattr=+crypto,+crc']
        elif interval['mode']=='AARCH64':argv+=['--mattr=+crypto,+crc']
        if interval['section'] in sections:argv.append('--section='+sections[interval['section']])
        argv.append(str(path));sink=DisassemblySink([interval],{},function_observer=function_observer)
        reply=stream_disassembly(tools,argv,sink,timeout=remaining,limit=budget)
        counter.update(sink.counts);counter['stdout_bytes']+=reply['stdout_bytes']
        reasons.update(sink.reason_codes)
        if reply['returncode']!=0 or reply.get('error'):reasons.add(reply.get('reason_code') or 'CODEGEN_TOOL_FAILED')
        if reply.get('stderr_bytes'):reasons.add('CODEGEN_TOOL_DIAGNOSTIC')
        if reply['local_process_group_status']!='VERIFIED':reasons.add('CODEGEN_READER_CLEANUP_UNVERIFIED')
        runs.append(reply|{'argv':["<llvm-objdump>",*reply['argv'][1:-1],'<object>']})
        remaining_features=max(0,10000-len(observations))
        observations.extend(sink.feature_observations[:remaining_features])
        if len(sink.feature_observations)>remaining_features:reasons.add('CODEGEN_FEATURE_LIMIT')
        if reply['returncode']!=0 or reply.get('error'):break
    counts=value['counts']|dict(counter)
    for metric in ('decoded_bytes','decode_failed_bytes','instructions'):counts.setdefault(metric,0)
    counts['undecoded_bytes']=max(0,counts['attributed_bytes']-counts['decoded_bytes']-counts['decode_failed_bytes'])
    if counts['undecoded_bytes']:reasons.add('CODEGEN_BYTES_UNDECODED')
    detail=value|{'format':'FUNCTION_INVENTORY','status':'PARTIAL' if reasons else 'COMPLETE',
        'reason_codes':sorted(reasons),'counts':counts,'tool':tool,'runs':runs,
        'feature_observations':observations,'machine':geometry['header']['machine'],
        'decoder_profile_scope':'DECODING_ONLY_NOT_TARGET_CAPABILITY',
        'evidence':sorted({r['stderr_evidence'] for r in runs}|set((debug or {}).get('evidence',[])))}
    detail.update(function_observer.finish(decoder_complete=bool(runs) and all(r['returncode']==0 and not r.get('error') and not r.get('stderr_bytes') for r in runs),total_instructions=counts['instructions']))
    ref=publish(tools,'functions',detail)
    summary={key:detail[key] for key in ('status','reason_codes','counts')}
    summary.update(detail_file=ref,tool=tool)
    _record(tools,'functions',start,summary['status'])
    return summary


def target_profile(manifest,config):
    declared=config['target']['isa'];features={key:value for key,value in declared.items()
        if key in ('idiv','neon','vfpv4','crypto','crc') and type(value) is bool}
    observations=[]
    for obj in manifest.get('elf_objects',[]):
        if obj.get('soname')=='libc.so.6' or obj.get('loader') or obj.get('elf_runtime_role')=='DYNAMIC_LOADER':
            observations.append({'path':obj['path'],'attributes':obj.get('arm_attributes',{}),
                                 'evidence_status':'MINIMUM_REQUIREMENT_OBSERVATION'})
    return {'source':'CONFIGURED' if declared else 'UNKNOWN','features':features,'declared':declared,
            'image_minimum_observations':observations[:32],
            'interpretation':'Image attributes describe object requirements, not actual CPU/HWCAP or absence of optional ISA.'}


def function_pairs(a,b,output,repository=None):
    from .analysis_detail import read_detail
    from .resources import paired_objects
    from .symtab import clone_base
    for component,left,right in paired_objects(a,b,repository):
        maps=[];statistics=[]
        for obj in (left,right):
            grouped=defaultdict(list);ref=(obj or {}).get('functions',{}).get('detail_file')
            detail=read_detail(output,ref) if ref else {}
            for row in detail.get('functions',[]):
                if row.get('name'):grouped[clone_base(row['name'])].append(row)
            maps.append(grouped)
            statistics.append({name:row for row in detail.get('function_statistics',[]) for name in row['names']})
        for key in sorted(maps[0].keys()|maps[1].keys()):
            before,after=(table.get(key,[]) for table in maps)
            match=('UNMATCHED' if not before or not after else 'MATCHED' if len(before)==len(after)==1 else
                   'ONE_TO_MANY' if len(before)==1 else 'MANY_TO_ONE' if len(after)==1 else 'AMBIGUOUS')
            yield {'component':component,'function_key':key,'match':match,'baseline':before,'candidate':after,
                   'size_delta':after[0]['size']-before[0]['size'] if match=='MATCHED' else None,
                   'baseline_detail':(left or {}).get('functions',{}).get('detail_file'),
                   'candidate_detail':(right or {}).get('functions',{}).get('detail_file'),
                   'baseline_statistics':statistics[0].get(before[0]['name']) if len(before)==1 else None,
                   'candidate_statistics':statistics[1].get(after[0]['name']) if len(after)==1 else None}


def compare_codegen(a,b,config,output,repository=None):
    from .analysis_detail import read_detail
    from .core import finding
    profile=target_profile(b,config);summary={'target_profile':profile};findings=[];ownership={}
    if repository:
        for pair in repository['elf_pairs']:
            owners=sorted({pair.get(side+'_package_id') for side in ('baseline','candidate') if pair.get(side+'_package_id')})
            for side in ('baseline','candidate'):
                if pair.get(side+'_object'):ownership[side,pair[side+'_object']]=(pair['component'],owners)
    for side,manifest in (('baseline',a),('candidate',b)):
        counts=Counter();states=Counter();reasons=Counter();sources=Counter();fixtures=0;features=Counter();extensions=Counter();instruction_classes=Counter();clone_tags=Counter()
        for obj in manifest.get('elf_objects',[]):
            observation=obj.get('functions',{});states[observation.get('status','NOT_EXECUTED')]+=1
            fixtures+=observation.get('source')=='REVIEWED_SYNTHETIC_DECODER_FIXTURE'
            counts.update({key:n for key,n in observation.get('counts',{}).items() if type(n) is int})
            sources.update(observation.get('counts',{}).get('by_source',{}))
            reasons.update(observation.get('reason_codes',[]))
            if not observation.get('detail_file'):continue
            detail=read_detail(output,observation['detail_file'])
            extensions['measured_functions']+=len(detail.get('function_statistics',[]))
            extensions['deferred_functions']+=detail.get('deferred_functions',0)
            extensions['deferred_instructions']+=detail.get('deferred_instructions',0)
            extensions['same_address_alias_groups']+=len(detail.get('same_address_alias_groups',[]))
            for stat in detail.get('function_statistics',[]):
                instruction_classes.update(stat['instruction_classes'])
                for labels in stat['clone_tags'].values():clone_tags.update(labels)
            if detail.get('machine') not in (40,183):continue
            for item in detail.get('feature_observations',[]):
                features[item['feature']]+=1
                if profile['features'].get(item['feature']) is not False:continue
                component,owners=ownership.get((side,obj['path']),(obj['path'],[]))
                row=finding('elf',component,'ISA feature '+item['feature']+' at '+str(item['address']),
                    {'target_feature_allowed':False,'observation_side':side},item,'UNKNOWN','HIGH',
                    ('reviewed synthetic decoder fixture and configured target ISA; no target execution'
                     if detail.get('source')=='REVIEWED_SYNTHETIC_DECODER_FIXTURE' else
                     'bounded explicit-mode host disassembly and configured target ISA'),
                    reason_code='UNSUPPORTED_ISA_CANDIDATE',
                    impact='Instruction may be guarded or unreachable; authorized target verification is required.')
                row.update(analysis_origin='codegen_v1_4',guard_status='NOT_VERIFIED',observation_side=side,
                           analysis_details=[{'detail_file':observation['detail_file'],'source_sha256':obj.get('sha256')}])
                if repository:row['package_ids']=owners
                findings.append(row)
        summary[side]={'instruction_observations':dict(extensions)|{'instruction_classes':dict(instruction_classes),'clone_tags':dict(clone_tags)},'by_status':dict(states),'counts':dict(counts)|{'by_source':dict(sources)},
                       'by_reason':dict(reasons),'synthetic_fixture_objects':fixtures,'observed_features':dict(features)}
    summary['isa_candidates']=len(findings)
    summary['pair_scheduling']=b.get('codegen_pair_counts',a.get('codegen_pair_counts',{}))
    summary['scheduling']=b.get('codegen_scheduling',a.get('codegen_scheduling',{'status':'NOT_EXECUTED','reason_code':'MANIFEST_REUSE_OR_LEGACY_NO_SCHEDULING_MEASUREMENT'}))
    summary['tool']=next((m['analysis_codegen_tool'] for m in (b,a) if m.get('analysis_codegen_tool')),
        next((obj['functions']['tool'] for m in (b,a) for obj in m.get('elf_objects',[])
              if obj.get('functions',{}).get('tool')),{'status':'NOT_EXECUTED'}))
    from .function_observations import risk
    matches=Counter();extension_risks=[];risk_deferred=0
    for pair in function_pairs(a,b,output,repository):
        matches[pair['match']]+=1
        if item:=risk(pair['function_key'],pair.get('baseline_statistics') or {},pair.get('candidate_statistics') or {}):
            if len(extension_risks)<10000:extension_risks.append(item|{'component':pair['component']})
            else:risk_deferred+=1
        for feature,count in (pair.get('candidate_statistics') or {}).get('features',{}).items():
            if profile['features'].get(feature) is False:
                if len(extension_risks)<10000:extension_risks.append(dict(component=pair['component'],function=pair['function_key'],feature=feature,instructions=count,status='UNKNOWN',severity='LOW',reason_code='FUNCTION_ISA_PROFILE_CANDIDATE',limitation='Static instruction occurrence; reachability and target behavior are not verified.'))
                else:risk_deferred+=1
    summary['function_observations']={'risk_candidates':extension_risks,'deferred_risk_records':risk_deferred,'scope':'UNKNOWN_LOW_OBSERVATIONS_ONLY','budget_seconds_unchanged':config['codegen']['budget_seconds']}
    observed=[obj.get('functions',{}) for obj in a.get('elf_objects',[])]
    known=all(type(row.get('counts',{}).get('functions')) is int for row in observed)
    measured=summary['baseline']['counts'].get('functions',0);defined=measured if known else None;attempted=matches['MATCHED']
    summary['matching']=dict(matches)
    summary['function_layer']={'D':defined,'A':attempted,'P':0,'F':0,
        'A_over_D':attempted/defined if defined else None,'P_over_P_plus_F':None,
        'P_over_D':0 if defined else None,
        'observed_definitions':measured,'unmeasured_objects':sum(type(row.get('counts',{}).get('functions')) is not int for row in observed),
        'status':'NOT_APPLICABLE' if not observed else 'PARTIAL' if known or attempted else 'NOT_EXECUTED',
        'interpretation':'D is observed inventory definitions, null if an inventory is absent. A is exact one-to-one static matching. No runtime function contract is verified.'}
    return summary,findings


def matched_debug(obj,image,tools,label):
    """Strict read-only lookup; do not construct Image objects or alter aliases."""
    from pathlib import Path
    from types import SimpleNamespace
    from .images import Image
    from .analysis_detail import read_detail
    from .core import hash_file
    from .symtab import collect_symtab
    build=obj.get('build_id','')
    if not re.fullmatch(r'[a-fA-F0-9]{8,128}',build):return None
    tool=tools.path('readelf')
    if not tool:return None
    reference=obj.get('structure',{}).get('detail_file')
    if not reference:return None  # Cooperative cheap-stage refusal has no geometry artifact.
    geometry=read_detail(tools.output,reference)
    if geometry.get('status')!='COMPLETE' or not geometry.get('header'):return None
    header=geometry['header']
    roots=[('image',image)]+[('configured-debug',SimpleNamespace(root=Path(p))) for p in
                            tools.config['debuginfo']['roots'].get(label,[]) if Path(p).is_dir()]
    suffix='/.build-id/'+build[:2]+'/'+build[2:]+'.debug'
    for location,root in roots:
        for virtual in ('/usr/lib/debug'+suffix,suffix,'/usr/lib/debug'+obj['path']+'.debug'):
            path=Image.resolve(root,virtual)
            if path is None:continue
            try:
                with path.open('rb') as stream:raw=stream.read(20)
                if len(raw)!=20 or raw[:4]!=b'\x7fELF' or raw[4] not in (1,2) or raw[5] not in (1,2):continue
                order='little' if raw[5]==1 else 'big'
                if ('ELF'+str(32 if raw[4]==1 else 64)!=header.get('class') or
                        int.from_bytes(raw[18:20],order)!=header.get('machine')):continue
                sha=hash_file(path)
                reply=tools.run([tool,'-W','-n','-S',str(path)],max_capture_bytes=tools.config['analysis']['max_readelf_bytes'])
                if reply['returncode'] or reply.get('error') or reply.get('stdout_truncated') or reply.get('stderr_truncated') or reply['stderr']:continue
                ids=re.findall(r'Build ID:\s*([a-fA-F0-9]+)',reply['stdout'])
                if ids!=[build] or not re.search(r'\.debug_info\b',reply['stdout']):continue
                record=collect_symtab(path,tools)
                detail=read_detail(tools.output,record['detail_file'])
                if detail.get('status')!='COMPLETE' or hash_file(path)!=sha:continue
                return detail|{'build_id':build,'source_sha256':sha,'logical_path':virtual,'location':location,
                               'evidence':[reply['stdout_evidence'],reply['stderr_evidence']]}
            except (OSError,ValueError):continue
    return None


def augment_debug(image,manifest,tools,label):
    if not tools.config['codegen']['enabled']:return
    memo={}
    for obj in manifest['elf_objects']:
        summary=obj.get('functions',{})
        if not summary.get('detail_file') or summary.get('counts',{}).get('by_source',{}).get('SYMTAB'):continue
        debug=matched_debug(obj,image,tools,label)
        if debug is None:continue
        key=obj.get('sha256'),debug['source_sha256']
        if key not in memo:
            path=image.resolve(obj['path'])
            if path is None:continue
            memo[key]=collect_functions(path,obj,tools,debug=debug)
        obj['functions']=memo[key]
