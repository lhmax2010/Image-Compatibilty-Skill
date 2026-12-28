"""Fabricated ELF-shaped observations only; no native names or execution."""
from test_framework import Environment
from test_static_fixes import elf,symbol
from compat.analysis_detail import publish
from compat.replacement_checks import Pair

class ReplacementFixture(Environment):
    def object(self,path='/lib/fixture.so',sections=(),kind='SHARED_LIBRARY',programs=(),tags=None,**obj):
        data={'status':'COMPLETE','reason_codes':[],'header':{'class':'ELF32','machine':40,'type':'DYN','entry':0},
              'sections':list(sections),'program_headers':list(programs),'exec_kind':kind,'dynamic':{'tags':tags or {}}}
        record=elf(path,type='DYN',exports=[]);record.update(obj)
        record['structure']={'status':'COMPLETE','exec_kind':kind,'detail_file':publish(self.tools,'structure',data)}
        return record
    def pair(self,left,right):return Pair('/lib/fixture.so',left,right,self.output)
    def section(self,name,flags=2,kind='PROGBITS',size=16):return {'name':name,'type':kind,'flags':flags,'size':size,'file_bytes':size}
