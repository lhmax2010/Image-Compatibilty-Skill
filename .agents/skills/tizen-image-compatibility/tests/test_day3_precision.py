"""Byte-shaped protection and replacement controls, with synthetic identities only."""
import struct,copy
from test_framework import Environment
from compat.elf_struct import read_structure


def relro_bytes(*,eligible=True,protect=False,partial=False):
    data=bytearray(1024);data[:16]=b'\x7fELF'+bytes([1,1,1,0])+bytes(8)
    struct.pack_into('<HHIIIIIHHHHHH',data,16,3,40,1,0,52,512,0,52,32,2 if protect else 1,40,3,2)
    struct.pack_into('<IIIIIIII',data,52,1,0,4096,4096,1024,1024,6,4096)
    if protect:struct.pack_into('<IIIIIIII',data,84,0x6474e552,256,4352,4352,64,64,4,1)
    names=b'\0.got\0.shstrtab\0' if eligible else b'\0.data\0.shstrtab\0'
    data[384:384+len(names)]=names
    struct.pack_into('<IIIIIIIIII',data,552,1,1,3,4352,256,16,0,0,4,0)
    struct.pack_into('<IIIIIIIIII',data,592,6 if eligible else 7,3,0,0,384,len(names),0,0,1,0)
    if partial:return bytes(data[:600])
    return bytes(data)


class PrecisionTests(Environment):
    def geometry(self,**kw):
        p=self.base/'geometry';p.write_bytes(relro_bytes(**kw));return read_structure(p)

    def test_relro_real_unprotected_and_no_eligible_bytes(self):
        from compat.risk_precision import relro_classification
        old=self.geometry(protect=True)
        for kw,reason in (({},'RELRO_ELIGIBLE_CONTENT_UNPROTECTED'),({'eligible':False},'NO_RELRO_ELIGIBLE_CONTENT'),
                         ({'partial':True},'EVIDENCE_INCOMPLETE')):
            self.assertEqual(relro_classification(old,self.geometry(**kw))['subreason'],reason)

    def test_relro_resized_coverage_and_unrelated_identity(self):
        from compat.risk_precision import relro_classification
        left=self.geometry(protect=True);right=copy.deepcopy(left);right['program_headers'][1]['memsz']=16
        self.assertEqual(relro_classification(left,right)['subreason'],'RELRO_MERGED_OR_RESIZED')
        self.assertEqual(relro_classification(left,right,{'soname':'fixture-a'},{'soname':'fixture-b'})['subreason'],'OBJECT_PAIR_IDENTITY_UNPROVEN')
        right['program_headers'][1]['memsz']=8
        self.assertEqual(relro_classification(left,right)['subreason'],'RELRO_ELIGIBLE_CONTENT_UNPROTECTED')

    def test_sectionless_missing_evidence_is_not_proved_safe(self):
        from compat.risk_precision import relro_classification
        left=self.geometry(protect=True);right=self.geometry();right['sections']=[]
        self.assertEqual(relro_classification(left,right)['subreason'],'EVIDENCE_INCOMPLETE')

    def test_moved_elf_same_soname_is_observation_genuine_removal_remains(self):
        from compat.observations import partition
        def row(p):return {'id':p,'component':p,'baseline':{'type':'file','sha256':'a'*64},'status':'UNKNOWN',
                           'reason_code':'ROOTFS_ENTRY_REMOVED','analysis_origin':'rootfs_content_v1_4'}
        a={'elf_objects':[{'path':'/old','soname':'fixture','machine':'ARM','class':'ELF32'}]}
        b={'elf_objects':[{'path':'/new','soname':'fixture','machine':'ARM','class':'ELF32','sha256':'b'*64}]}
        risks,obs=partition([row('/old')],a,b)
        self.assertEqual(risks,[]);self.assertEqual(obs[0]['risk_details']['subreason'],'MOVED_OR_RENAMED')
        self.assertEqual(len(partition([row('/old')],a,{'elf_objects':[]})[0]),1)
        b['elf_objects'][0]['machine']='AArch64'
        self.assertEqual(len(partition([row('/old')],a,b)[0]),1)

    def test_dynamic_flag_and_tls_direction_counts(self):
        from compat.risk_precision import flag_directions,tls_models
        self.assertEqual(flag_directions(['NODELETE'],['NOW']),{'NODELETE_REMOVED':1,'NOW_ADDED':1})
        self.assertEqual(tls_models(['R_ARM_TLS_IE32']),['IE'])
        self.assertEqual(tls_models(['R_ARM_TLS_GD32']),['GD'])

    def test_compare_reclassifies_only_new_relro_records(self):
        from compat.structured_compare import compare_structured
        from compat.analysis_detail import publish
        from compat.observations import partition
        objs=[]
        for detail in (self.geometry(protect=True),self.geometry(eligible=False)):
            objs.append({'path':'/fixture','structure':{'detail_file':publish(self.tools,'structure',detail)},'soname':'fixture'})
        a,b=({'elf_objects':[obj]} for obj in objs)
        rows=compare_structured(a,b,self.config,self.output)
        selected=[r for r in rows if r.get('risk_details',{}).get('subreason')=='NO_RELRO_ELIGIBLE_CONTENT']
        self.assertEqual(len(selected),1)
        risks,obs=partition(rows,a,b);self.assertFalse(any(r['reason_code']=='RELRO_REMOVED' for r in risks))
        self.assertTrue(any(r in obs for r in selected) or any(r['id']==selected[0]['id'] for r in obs))
