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
    def __init__(self,ranges,profile,*,line_limit=65536,candidate_limit=10000):
        self.ranges=sorted(ranges,key=lambda row:row['start']);self.starts=[r['start'] for r in self.ranges]
        self.profile=profile;self.line_limit=line_limit;self.candidate_limit=candidate_limit
        self.pending=b'';self.discard=False;self.size=0;self.sha=hashlib.sha256()
        self.counts=Counter();self.candidates=[];self.reason_codes=set();self.last={}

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
        if unknown:self.reason_codes.add('CODEGEN_DECODE_FAILED');return
        for feature in instruction_features(mnemonic,operands):
            if self.profile.get(feature) is not False:continue
            if len(self.candidates)>=self.candidate_limit:
                self.reason_codes.add('CODEGEN_CANDIDATE_LIMIT');return
            self.candidates.append({'address':address,'feature':feature,'mnemonic':mnemonic,
                'guard_status':'NOT_VERIFIED','reason_code':'UNSUPPORTED_ISA_CANDIDATE'})


def stream_disassembly(tools,argv,sink,*,timeout,limit):
    """Reuse bounded host-tool capture/reaping while discarding full stdout."""
    import os,tempfile
    from .core import capture_reason
    env=os.environ.copy();env.update(LC_ALL='C',TZ='UTC')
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
