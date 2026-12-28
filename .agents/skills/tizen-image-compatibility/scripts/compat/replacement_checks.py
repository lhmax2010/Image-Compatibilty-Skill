"""Additive replacement probes. Observations never establish Runtime compatibility."""
from collections import Counter
from contextlib import ExitStack
import csv
from dataclasses import dataclass,field
from .core import finding
from .report_io import cell
from .resources import paired_objects
from .structured_compare import observed_structure

ORIGIN='replacement_probes_v1'
@dataclass
class Pair:
    component:str
    old:dict|None
    new:dict|None
    root:object
    context:object=None
    side:str="comparison"
    _details:object=field(default=None,init=False)
    @property
    def details(self):
        if self._details is None:self._details=tuple(observed_structure(o,self.root) for o in (self.old,self.new))
        return self._details
    @property
    def complete(self):return bool(self.old and self.new and all(d and d.get('status')=='COMPLETE' for d in self.details))
    def emit(self,reason,before,after,*,dimension='elf',severity='MEDIUM',subject=''):
        row=finding(dimension,self.component,'Replacement probe / '+reason+(' / '+subject if subject else '')+(' / '+self.side if self.side!='comparison' else ''),before,after,'UNKNOWN',severity,
            method='conditional static replacement observation',evidence=sorted(set((self.old or {}).get('evidence',[])+(self.new or {}).get('evidence',[]))),
            reason_code=reason,impact='Static evidence only; actual loading, behavior and performance remain unverified.')
        row.update(analysis_origin=ORIGIN,replacement_probe=True,observation_side=self.side)
        return row

# Entries are added by feature-specific modules; missing data is never absence.
def specs():
    from .replacement_sections import SECTION_PROBE
    from .replacement_kind import KIND_PROBE
    from .replacement_hardening import HARDENING_PROBE
    from .replacement_unwind import UNWIND_PROBE
    from .replacement_cxx import CXX_PROBE
    from .replacement_unwinder import UNWINDER_PROBE
    from .replacement_modes import MODE_PROBE
    from .replacement_flags import FLAGS_PROBE
    return [SECTION_PROBE,KIND_PROBE,HARDENING_PROBE,UNWIND_PROBE,CXX_PROBE,UNWINDER_PROBE,MODE_PROBE,FLAGS_PROBE]


def global_specs():
    from .replacement_glibc import GLIBC_PROBE
    from .replacement_kernel import KERNEL_PROBE
    return [GLIBC_PROBE,KERNEL_PROBE]

DIMENSIONS={'section_presence':{'elf','performance','security'},'elf_kind':{'elf'},'hardening':{'security'},'arm_unwind':{'performance','elf'},
 'cxx_boundary':{'compiler_runtime'},'unwinder':{'compiler_runtime'},'time64_lfs':{'abi'},'build_flags':{'performance'},'glibc_components':{'linking'},'kernel_compiler':{'kernel'}}
def enabled(name,config):return bool(DIMENSIONS[name]&set(config['analysis']['modes']))
def completion(values):
    keys=set(values)
    for status in ('NOT_REQUESTED','NOT_EXECUTED','NOT_APPLICABLE'):
        if keys=={status}:return status
    return 'COMPLETE' if keys and keys<={'COMPLETE','OBSERVED','NOT_APPLICABLE'} else 'PARTIAL' if keys else 'NOT_EXECUTED'


def run(a,b,config,output,repository=None):
    from .replacement_closure import Context
    context=Context(a,b,config,repository)
    probes=specs();globals_=global_specs();summaries={};findings=[];files=[];states={};counters={};reasons={}
    with ExitStack() as stack:
        writers={}
        for name,filename,columns,probe in probes+globals_:
            stream=stack.enter_context((output/filename).open('w',newline='',encoding='utf8'))
            writer=csv.writer(stream);writer.writerow(columns);writers[name]=(writer,columns)
            states[name]=Counter();counters[name]=Counter();reasons[name]=Counter();files.append(filename)
        for component,old,new in paired_objects(a,b,repository):
            pair=Pair(component,old,new,output,context)
            for name,filename,columns,probe in probes:
                if name in ('cxx_boundary','unwinder','time64_lfs') and enabled(name,config):
                    rows=[];added=[]
                    for side,obj in (('baseline',old),('candidate',new)):
                        side_pair=Pair(component,None,obj,output,context,side)
                        observations,new_findings=probe(side_pair,counters[name])
                        for row in observations:row['side']=side
                        rows.extend(observations);added.extend(new_findings)
                else:rows,added=probe(pair,counters[name]) if enabled(name,config) else ([{'status':'NOT_REQUESTED','reason':'DIMENSION_NOT_REQUESTED'}],[])
                findings.extend(added);reasons[name].update(f['reason_code'] for f in added)
                for row in rows:
                    writers[name][0].writerow(cell(row.get(k)) for k in columns)
                    states[name][row.get('status','OBSERVED')]+=1
        for name,filename,columns,probe in globals_:
            rows,added=probe(a,b,config,output,repository) if enabled(name,config) else ([{'status':'NOT_REQUESTED','reason':'DIMENSION_NOT_REQUESTED'}],[]);findings.extend(added);reasons[name].update(f['reason_code'] for f in added)
            for row in rows:
                writers[name][0].writerow(cell(row.get(k)) for k in columns);states[name][row.get('status','OBSERVED')]+=1
        for name,filename,columns,probe in probes+globals_:
            values=states[name]
            summaries[name]={'status':completion(values),
                'rows':sum(values.values()),'by_status':dict(values),'file':filename,'new_findings_by_reason':dict(reasons[name])}
    from .replacement_sections import section_summary
    extra=section_summary(output,counters.get('section_presence',{}));files.append(extra)
    from .replacement_focus import focus
    return {'focus':focus({'checks':summaries},config['comparison'].get('changes',[])),'checks':summaries,'files':files,'new_findings_by_reason':dict(sorted(Counter(f['reason_code'] for f in findings).items())),
            'scope':'STATIC_OBSERVATIONS_NOT_RUNTIME_OR_CONFIRMED_RISK'},findings

def markdown(summary):
    rows=['## Replacement probes','','Static observations; not confirmed-risk or Runtime acceptance.','',
        '| Check | Status | Rows | Detail |','|---|---|---:|---|']
    rows += ['| '+name+' | '+row['status']+' | '+str(row['rows'])+' | ['+row['file']+']('+row['file']+') |' for name,row in summary.get('checks',{}).items()]
    return rows+['','']

def html(summary):
    from html import escape
    return '<section id="replacement-probes"><h2>Replacement probes</h2><p>Static observations; not confirmed-risk or Runtime acceptance.</p><ul>'+''.join(
        '<li>'+escape(name)+': '+escape(row['status'])+' — <a href="'+escape(row['file'],quote=True)+'">detail</a></li>' for name,row in summary.get('checks',{}).items())+'</ul></section>'
