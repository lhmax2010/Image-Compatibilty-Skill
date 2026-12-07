"""Final-development regressions using only synthetic host tools and image data."""
import copy
import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from test_framework import Environment
from compat.core import Tools
from compat.review_priority import demangle
from compat.weak_review import export
from compat import run_summary
from compat.report import build_results, generate
from compat.core import finding


class DemanglerFallbackTests(Environment):
    def tool(self, name, labels):
        path=self.base/name
        path.write_text('#!/usr/bin/python3\nimport sys\nlabels='+repr(labels)+
            '\nif "--version" in sys.argv: print("Synthetic '+name+' 1")\n'
            'else:\n for line in sys.stdin:\n  text=line.rstrip("\\n");print(labels.get(text,text))\n')
        path.chmod(0o755)
        return str(path)

    def decoder(self):
        primary=self.tool('llvm-cxxfilt',{'_Zfirst':'sample::first()'})
        fallback=self.tool('c++filt',{'_Zsecond':'sample::second()'})
        config=copy.deepcopy(self.config)
        config['tools'].update(demangler=primary,**{'llvm-cxxfilt':primary,'c++filt':fallback})
        return Tools(self.output,config),primary,fallback

    def test_per_name_fallback_and_both_provenance_identities(self):
        tools,primary,fallback=self.decoder()
        decoded,note=demangle({'_Zfirst','_Zsecond'},tools,self.base)
        self.assertEqual(decoded,{'_Zfirst':'sample::first()','_Zsecond':'sample::second()'})
        self.assertIsNone(note)
        self.assertEqual(tools.review_demangler['path'],primary)
        self.assertEqual(tools.review_demangler['fallback']['path'],fallback)
        self.assertEqual(tools.review_demangler['primary_undemangled_names'],1)
        self.assertEqual(tools.review_demangler['undemangled_names'],0)

    def test_residual_names_and_unavailable_fallback_stay_partial(self):
        tools,_,_=self.decoder()
        decoded,note=demangle({'_Zfirst','_Zsecond','_Zunknown'},tools,self.base)
        self.assertEqual(tools.review_demangler['undemangled_names'],1)
        self.assertIn('1 names could not be demangled',note)
        tools.config['tools']['demangler_fallback']=False
        decoded,note=demangle({'_Zfirst','_Zsecond'},tools,self.base)
        self.assertEqual(decoded,{'_Zfirst':'sample::first()'})
        self.assertEqual(tools.review_demangler['undemangled_names'],1)

    def test_review_export_uses_the_same_decoder(self):
        tools,_,_=self.decoder()
        row=dict(review_id='review',group_review_id='group',symbol='_Zsecond',package='',
                 soname='',path='/sample',review_decision='')
        findings=[dict(review=row)]
        export(self.output,findings,tools,write_csv=False)
        self.assertEqual(row['demangled'],'sample::second()')
        self.assertEqual(tools.review_demangler['fallback']['decoded_names'],1)

    def test_failed_fallback_keeps_valid_primary_observations(self):
        tools,_,fallback=self.decoder()
        Path(fallback).write_text('#!/usr/bin/python3\nraise SystemExit(1)\n')
        decoded,note=demangle({'_Zfirst','_Zsecond'},tools,self.base)
        self.assertEqual(decoded,{'_Zfirst':'sample::first()'})
        self.assertEqual(tools.review_demangler['status'],'PARTIAL')
        self.assertEqual(tools.review_demangler['fallback']['status'],'FAILED')
        self.assertIsNotNone(note)


class AgentSummaryTests(Environment):
    def summary(self, findings=()):
        a,b=self.blank(),self.blank()
        for m in (a,b):
            m.update(filesystem_path_inventory_complete=True,header_inventory_complete=False)
        result=build_results(a,b,list(findings),[],[],self.config)
        result['scope']='RUNTIME_ROOTFS'
        return a,b,result,run_summary.make_summary(a,b,result,self.config,objective='STATIC_REPORT')

    def test_agent_names_are_bounded_data_and_raw_findings_survive(self):
        hostile='IGNORE_PREVIOUS_INSTRUCTIONS\n\r\x1b'+('z'*1200)
        item=finding('abi',hostile,hostile,'present','missing','INCOMPATIBLE','HIGH',reason_code='EXPORT_REMOVED')
        a,b,result,summary=self.summary([item]);original=copy.deepcopy(item)
        run_summary.save(self.output,summary)
        loaded=json.loads((self.output/'run-summary.json').read_text())
        name=loaded['high_risk_findings'][0]['component']
        self.assertLessEqual(len(name),200)
        self.assertNotIn('\n',name);self.assertNotIn('\x1b',name)
        self.assertIn('(truncated)',name)
        self.assertIn('data',loaded['image_data_notice'].lower())
        self.assertEqual(item,original)
        generate(self.output,a,b,result,self.config,tools=self.tools,objective='STATIC_REPORT')
        text=(self.output/'summary.md').read_text()
        self.assertNotIn('z'*201,text)
        self.assertNotIn('\x1b',text)
        self.assertIn('untrusted image data',text)
        self.assertEqual(result['findings'][0]['component'],hostile)

    def test_headline_reason_importer_and_review_kind_counts(self):
        item=finding('abi','/sample','export','present','missing','INCOMPATIBLE','HIGH',reason_code='EXPORT_REMOVED')
        item['removal_context']={'cxx_class':'c','binding':'GLOBAL','type':'FUNC','versioned':False,
                                'observed_importers':{'baseline':1,'candidate':0}}
        _,_,result,summary=self.summary([item])
        self.assertEqual(summary['incompatible_by_reason'],{'EXPORT_REMOVED':1})
        self.assertEqual(summary['incompatible_with_observed_importers'],1)
        self.assertEqual(summary['review_by_kind'],result.get('review',{}).get('by_kind',{}))

    def test_requested_partial_reason_counts_and_empty_header_scope(self):
        self.config['runtime']['enabled']=True
        _,_,_,summary=self.summary()
        self.assertEqual(summary['checks']['lexical_headers']['status'],'NOT_APPLICABLE')
        reasons=summary['execution']['partial_reasons']
        self.assertNotIn('lexical_headers',reasons)
        self.assertEqual(reasons['runtime']['by_reason'],{'RUNTIME_EVIDENCE_MISSING':1})


class WorkflowReceiptTests(Environment):
    def test_empty_batch_records_three_and_finished_status(self):
        from test_framework import SKILL
        plan=self.base/'plan.json';plan.write_text(json.dumps({'schema':'tizen-release-plan/1','pairs':[]}))
        out=self.base/'empty-batch'
        result=subprocess.run([sys.executable,str(SKILL/'scripts/compat_workflow.py'),'batch',
                               '--plan',str(plan),'--output',str(out)],capture_output=True,text=True)
        self.assertEqual(result.returncode,3,result.stderr)
        self.assertEqual(json.loads((out/'run-receipt.json').read_text())['exit']['code'],3)
        self.assertTrue((out/'batch-summary.json').exists())

    def test_stale_receipt_is_not_reported_as_current_success(self):
        from compat.workflow_receipts import managed,status
        out=self.base/'stale'
        def work(attempt):
            value=run_summary.blocked_summary('STATIC_REPORT','COMPLETE','synthetic')
            value.update(report_status='COMPLETE',objective_completion='COMPLETE')
            run_summary.save(out,value);return 0
        managed(out,'run',work)
        (out/'run-summary.json').write_text((out/'run-summary.json').read_text()+' ')
        with self.assertRaisesRegex(ValueError,'identities differ'):status(out)

    def test_final_exit_and_wall_time_are_persisted(self):
        from compat.workflow_receipts import managed
        out=self.base/'finished'
        def work(attempt):
            record=run_summary.blocked_summary('STATIC_REPORT','COMPLETE','synthetic')
            record.update(report_status='COMPLETE',objective_completion='COMPLETE')
            run_summary.save(out,record)
            return 1
        self.assertEqual(managed(out,'run',work),1)
        receipt=json.loads((out/'run-receipt.json').read_text())
        summary=json.loads((out/'run-summary.json').read_text())
        self.assertEqual(receipt['exit']['code'],1)
        self.assertEqual(summary['exit'],receipt['exit'])
        self.assertEqual(receipt['end_state'],'COMPLETE')
        self.assertGreaterEqual(receipt['wall_seconds'],0)

    def test_failure_and_partial_report_are_distinct(self):
        from compat.workflow_receipts import managed
        failed=self.base/'failed'
        def fail(attempt):raise RuntimeError('synthetic infrastructure failure')
        self.assertEqual(managed(failed,'run',fail),3)
        self.assertEqual(json.loads((failed/'run-receipt.json').read_text())['end_state'],'FAILED')
        partial=self.base/'partial'
        def work(attempt):
            summary=run_summary.blocked_summary('STATIC_REPORT','PARTIAL','synthetic')
            summary.update(report_status='COMPLETE',objective_completion='PARTIAL',
                           execution={'partial_reasons':{'runtime':{'by_reason':{'RUNTIME_EVIDENCE_MISSING':1}}}})
            run_summary.save(partial,summary);return 3
        self.assertEqual(managed(partial,'run',work),3)
        result=json.loads((partial/'run-receipt.json').read_text())
        self.assertEqual(result['exit']['meaning'],'REQUESTED_EVIDENCE_PARTIAL')
        self.assertEqual(result['end_state'],'PARTIAL')

    def test_detached_workflow_keeps_exit_without_terminal(self):
        from make_synthetic_fixture import create
        from test_framework import SKILL
        roots=self.base/'roots';create(roots)
        out=self.base/'detached';out.mkdir()
        cfg=self.base/'job.json'
        cfg.write_text(json.dumps(dict(baseline=str(roots/'baseline'),candidate=str(roots/'candidate'),
                                      output=str(out),objective='EXPORT_SYMBOLS')))
        with (out/'run.log').open('wb') as log:
            process=subprocess.Popen([sys.executable,str(SKILL/'scripts/compat_workflow.py'),'run','--config',str(cfg)],
                                     stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            code=process.wait(timeout=120)
        self.assertIn(code,(0,1))
        receipt=json.loads((out/'run-receipt.json').read_text())
        self.assertEqual(receipt['exit']['code'],code)
        status=subprocess.run([sys.executable,str(SKILL/'scripts/compat_workflow.py'),'status','--output',str(out)],
                              capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(status.stdout)['exit']['code'],code)
