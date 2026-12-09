"""Bounded per-function hints; neither compiler attribution nor protection proof."""
from bisect import bisect_right
from collections import Counter,defaultdict
import re


def tags(name):
    patterns={'.constprop':'CLONE','.isra':'INTERPROCEDURAL_CLONE','.part':'PARTIAL_OUTLINE_HINT','.cold':'COLD_OUTLINE_HINT','.lto_priv':'LTO_PRIVATE'}
    found={label for suffix,label in patterns.items() if re.search(re.escape(suffix)+r'(?:\.[0-9]+)?(?:\.|$)',name)}
    if 'INTERPROCEDURAL_CLONE' in found:found.add('CLONE')
    return sorted(found)


def instruction_class(name,operands):
    n=name.lower().split('.')[0]
    if n in ('bl','blx','call','callq'):return 'CALL'
    if n in ('ret','retq') or (n=='bx' and operands.strip()=='lr'):return 'RETURN'
    if n.startswith(('ldr','ldm','ldp','vld')):return 'LOAD'
    if n.startswith(('str','stm','stp','vst')):return 'STORE'
    if n.startswith(('b.','cbz','cbnz','tbz','tbnz')) or n=='b' or n.startswith(('jmp','jz','jnz')):return 'BRANCH'
    if n.startswith(('sdiv','udiv')):return 'DIVISION'
    if n.startswith(('aes','sha','crc32')):return 'CRYPTO_OR_CRC'
    if n.startswith(('v','f')):return 'FLOAT_OR_VECTOR'
    return 'OTHER'


class Observer:
    def __init__(self,functions,limit=10000,instruction_limit=10000):
        if type(limit) is not int or not 1<=limit<=10000:raise ValueError('Invalid function observation bound')
        if type(instruction_limit) is not int or not 1<=instruction_limit<=10000:raise ValueError('Invalid instruction observation bound')
        self.remaining=instruction_limit;self.observed_instructions=0;self.instruction_limit=instruction_limit
        grouped={};self.deferred=0
        for number,f in enumerate(functions):
            if number>=limit:self.deferred+=1;continue
            key=(str(f['section']),f['start'],f['end'])
            if key not in grouped and len(grouped)>=limit:self.deferred+=1;continue
            if key not in grouped:grouped[key]=dict(section=key[0],start=key[1],end=key[2],names=[],instruction_classes=Counter(),features=Counter(),decoded_bytes=0,failed_bytes=0,reference=False,ambiguous=False)
            grouped[key]['names'].append(f.get('name',''))
        self.sections=defaultdict(list)
        for row in grouped.values():self.sections[row['section']].append(row)
        self.starts={}
        for section,rows in self.sections.items():
            rows.sort(key=lambda r:(r['start'],r['end']));self.starts[section]=[r['start'] for r in rows]
            furthest=None
            for row in rows:
                if furthest and row['start']<furthest['end']:
                    row['ambiguous']=True;furthest['ambiguous']=True
                if furthest is None or row['end']>furthest['end']:furthest=row

    def feed(self,section,address,width,mnemonic,operands,decoded,features):
        if self.remaining<=0:return
        self.remaining-=1;self.observed_instructions+=1
        rows=self.sections.get(str(section),[]);index=bisect_right(self.starts.get(str(section),[]),address)-1
        if index<0:return
        r=rows[index]
        if r['ambiguous'] or not r['start']<=address<address+width<=r['end']:return
        if not decoded:r['failed_bytes']+=width;return
        r['decoded_bytes']+=width;r['instruction_classes'][instruction_class(mnemonic,operands)]+=1;r['features'].update(features)
        if re.search(r'(?<![A-Za-z0-9_])__stack_chk_fail(?:_local)?(?:@[^ >+]+)?(?=[ >+]|$)',operands):r['reference']=True

    def finish(self,decoder_complete,total_instructions=None):
        stats=[];aliases=[]
        for rows in self.sections.values():
            by_address=defaultdict(set)
            for r in rows:
                names=sorted(set(r['names']));by_address[r['start']].update(names)
                complete=decoder_complete and not r['ambiguous'] and r['end']>r['start'] and r['decoded_bytes']==r['end']-r['start'] and not r['failed_bytes']
                stats.append({k:r[k] for k in ('section','start','end','decoded_bytes','failed_bytes')}|dict(names=names,instruction_classes=dict(r['instruction_classes']),features=dict(r['features']),
                    clone_tags={name:tags(name) for name in names},status='COMPLETE' if complete else 'PARTIAL',
                    stack_protector_reference=True if r['reference'] else False if complete else None,
                    reason_code='FUNCTION_RANGE_OVERLAP' if r['ambiguous'] else 'OBSERVED' if complete else 'FUNCTION_OBSERVATION_INCOMPLETE'))
            for address,names in by_address.items():
                if len(names)>1:aliases.append(dict(section=rows[0]['section'],address=address,names=sorted(names),evidence_level='ICF_CANDIDATE_NOT_PROVEN',limitation='Same-address aliases can predate identical-code folding; no optimizer cause is proved.'))
        return dict(function_statistics=stats,same_address_alias_groups=aliases,deferred_functions=self.deferred,max_functions=10000,
                    instruction_limit=self.instruction_limit,observed_instructions=self.observed_instructions,deferred_instructions=max(0,(total_instructions or self.observed_instructions)-self.observed_instructions),
                    scope='STATIC_INSTRUCTION_OBSERVATIONS_ONLY',classification='LEXICAL_MNEMONIC_HEURISTIC_WITH_OTHER_BUCKET')


def risk(name,before,after):
    if (before.get('status')==after.get('status')=='COMPLETE' and before.get('stack_protector_reference') is True
            and after.get('stack_protector_reference') is False):
        return dict(function=name,reason_code='STACK_PROTECTOR_REFERENCE_NOT_OBSERVED',status='UNKNOWN',severity='LOW',
                    limitation='An observed reference changed; this does not prove missing protection, reachability, exploitability or compiler cause.')
    return None
