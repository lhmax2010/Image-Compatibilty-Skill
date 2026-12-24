"""Exact synthetic owner exceptions remain independent of risk grading."""
import copy,datetime as dt,json
from test_framework import Environment
from compat.exception_review import observations,write
from compat.core import load_config


class ExceptionTests(Environment):
    def entry(self):
        return {'id':'fixture-exception','scope':{'rules':['EXPORT_REMOVED'],'objects':['/lib/fixture.so']},
            'reason':'Synthetic owner rationale','approver':'FIXTURE_OWNER','approval_record':'fixture-approval-record',
            'image_scope':{s:{'kind':'manifest','sha256':c*64} for s,c in (('baseline','a'),('candidate','b'))},
            'expires_utc':'2099-01-01T00:00:00Z','invalidation':'INPUT_IDENTITY_OR_EXPIRY'}

    def result(self):
        return {'status':'INCOMPATIBLE','provenance':{'inputs':self.entry()['image_scope']},'findings':[
            {'id':'TC-0123456789abcdef','status':'INCOMPATIBLE','reason_code':'EXPORT_REMOVED','component':'/lib/fixture.so'}]}

    def test_x02_05_exact_approval_preserves_original_finding_and_gate(self):
        source=self.result();before=copy.deepcopy(source);rows=list(observations([self.entry()],'f'*64,source))
        self.assertEqual(source,before);self.assertEqual(rows[0]['status'],'APPROVED_EXCEPTION')
        self.assertEqual(rows[0]['original_status'],'INCOMPATIBLE');self.assertEqual(rows[0]['finding_id'],source['findings'][0]['id'])

    def test_expired_mismatched_unmatched_and_missing_approval_are_reported(self):
        source=self.result();entry=self.entry()
        expired=entry|{'expires_utc':'2000-01-01T00:00:00Z'}
        self.assertEqual(list(observations([expired],'x',source))[0]['status'],'EXPIRED')
        wrong=copy.deepcopy(entry);wrong['image_scope']['baseline']['sha256']='c'*64
        self.assertEqual(list(observations([wrong],'x',source))[0]['reason_code'],'WAIVER_INPUT_IDENTITY_MISMATCH')
        self.assertEqual(list(observations([entry|{'scope':{'objects':['/missing']}}],'x',source))[0]['reason_code'],'WAIVER_NO_FINDING_MATCH')
        self.assertEqual(list(observations([entry|{'approval_record':''}],'x',source))[0]['status'],'REJECTED')
        self.assertEqual(list(observations([entry],'x',{'findings':source['findings']}))[0]['reason_code'],'WAIVER_INPUT_IDENTITY_UNAVAILABLE')

    def test_blanket_scope_duplicate_ids_and_unknown_invalidation_never_approve(self):
        for scope in ({},{'rules':['*']},{'objects':['/**']},{'rules':['ALL']},{'status':['INCOMPATIBLE']}):
            with self.subTest(scope=scope):self.assertEqual(list(observations([self.entry()|{'scope':scope}],'x',self.result()))[0]['status'],'REJECTED')
        self.assertTrue(all(r['reason_code']=='WAIVER_DUPLICATE_ID' for r in observations([self.entry(),self.entry()],'x',self.result())))
        self.assertEqual(list(observations([self.entry()|{'invalidation':'UNEVALUATED_CONDITION'}],'x',self.result()))[0]['status'],'REJECTED')

    def test_file_reader_config_relative_path_and_unavailable_or_oversized_file(self):
        p=self.base/'exceptions.json';p.write_text(json.dumps({'schema':'tizen-compat-exceptions/1','entries':[self.entry()]}))
        config=self.base/'config.json';config.write_text(json.dumps({'observation_review':{'waiver_file':'exceptions.json'}}))
        c=load_config(config);self.assertEqual(c['observation_review']['waiver_file'],str(p))
        result=self.result();before=copy.deepcopy(result)
        value=write(self.output,{}, {},result,c,self.tools.artifact_integrity)
        self.assertEqual(value['by_status'],{'APPROVED_EXCEPTION':1});self.assertEqual(result,before)
        p.write_bytes(b' '*(1024*1024+1));value=write(self.output,{}, {},result,c,None)
        self.assertEqual(value['by_status'],{'REJECTED':1})
        p.unlink();self.assertEqual(write(self.output,{}, {},result,c,None)['by_status'],{'REJECTED':1})
