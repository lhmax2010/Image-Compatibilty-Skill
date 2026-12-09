"""Large synthetic CSVs and failure receipts; no image program is executed."""
from test_support import subprocess_timeout
import csv
import io
import json
import os
import tempfile
import shutil
import subprocess
import unittest
from contextlib import redirect_stdout,redirect_stderr
from unittest.mock import patch

from test_framework import Environment,SKILL


class NativeValidationRecoveryTests(Environment):
    @unittest.skipUnless(shutil.which('mksquashfs') and shutil.which('unsquashfs'),'Mode-preservation round trip needs local SquashFS tools')
    def test_real_squashfs_unreadable_modes_remain_metadata_not_physical_barriers(self):
        from compat.images import Image
        root=self.base/'source';(root/'etc').mkdir(parents=True);(root/'private').mkdir()
        for name in ('etc/none','etc/write-only','private/entry'):(root/name).write_text('fixture')
        image=self.base/'fixture.squashfs'
        command=['mksquashfs',str(root),str(image),'-noappend','-processors','1','-all-root']
        for value in ('etc/none m 000 0 0','etc/write-only m 200 0 0','private m 000 0 0'):command.extend(['-p',value])
        result=subprocess.run(command,capture_output=True,text=True,timeout=subprocess_timeout(30));self.assertEqual(result.returncode,0,result.stderr)
        view=Image(image,self.workspace,self.tools,'squash')
        self.assertEqual((view.root/'etc/none').read_text(),'fixture')
        rows={v:m for v,p,m in view.walk()}
        self.assertEqual(rows['/etc/none']['mode'],'0o0');self.assertEqual(rows['/etc/write-only']['mode'],'0o200')
        self.assertEqual(rows['/private']['mode'],'0o0')
    def test_shared_reader_accepts_large_fields_and_keeps_a_finite_limit(self):
        from compat import report_io
        text='synthetic'*20000
        old=csv.field_size_limit(131072)
        try:
            self.assertEqual(list(report_io.csv_reader(io.StringIO('field\n'+text+'\n'))),[{'field':text}])
            self.assertEqual(list(report_io.csv_reader(io.StringIO(text+'\n'),dictionaries=False)),[[text]])
            self.assertEqual(csv.field_size_limit(),256*1024**2)
            with patch.object(report_io,'CSV_FIELD_LIMIT',1024):
                with self.assertRaises(csv.Error):list(report_io.csv_reader(io.StringIO(text+'\n'),dictionaries=False))
        finally:csv.field_size_limit(old)

    def test_all_tool_csv_readers_use_the_shared_factory(self):
        import ast
        import importlib
        from compat.report_io import csv_reader
        for name in ('vd_validate','compat.repository_browser','compat.weak_review','compat.report_store',
                     'compat.impact_source','compat.report_enhance','compat.runtime_summary'):
            self.assertIs(importlib.import_module(name).csv_reader,csv_reader)
        for path in (SKILL/'scripts').rglob('*.py'):
            if path.name=='report_io.py':continue
            tree=ast.parse(path.read_text())
            self.assertFalse(any(isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name) and n.value.id=='csv'
                and n.attr in ('DictReader','reader','field_size_limit') for n in ast.walk(tree)),str(path.relative_to(SKILL)))

    def test_review_and_runtime_summary_accept_large_csv_fields(self):
        from compat.weak_review import Review
        from compat.runtime_summary import static_summary
        text='synthetic'*20000;path=self.base/'review.csv'
        with path.open('w',newline='') as f:
            w=csv.writer(f);w.writerow(['review_id','review_decision','reviewer','review_note']);w.writerow(['fixture','ACCEPT','owner',text])
        old=csv.field_size_limit(131072)
        try:
            self.assertEqual(Review(path).decisions['fixture'][-1],text)
            root=self.reference()
            # Runtime's reader requires a dimension, independent of the reference reader.
            with (root/'findings.csv').open('w',newline='') as f:
                w=csv.writer(f);w.writerow(['dimension','status','component']);w.writerow(['abi','UNKNOWN',text])
            (root/'packages.csv').write_text('scope,abi\navailable,UNKNOWN\n')
            csv.field_size_limit(131072)
            self.assertEqual(static_summary({'directory':str(root),'scope':'synthetic'})['findings'],1)
        finally:csv.field_size_limit(old)

    def reference(self):
        root=self.base/'reference';root.mkdir()
        (root/'run-summary.json').write_text(json.dumps({'schema':'tizen-compat-summary/1'}))
        with (root/'findings.csv').open('w',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(['status','reason_code','component'])
            writer.writerow(['INCOMPATIBLE','EXPORT_REMOVED','synthetic'*20000])
        return root

    def test_large_legacy_reference_csv_is_streamed(self):
        from vd_validate import reference_counts
        root=self.reference();old=csv.field_size_limit(131072)
        try:counts,proof=reference_counts(root)
        finally:csv.field_size_limit(old)
        self.assertEqual(counts,{'EXPORT_REMOVED':1})
        self.assertIn('findings_sha256',proof)

    def test_unreadable_reference_is_optional(self):
        from vd_validate import optional_reference
        result=optional_reference(self.base/'missing',self.base/'work')
        self.assertEqual(result['reference_status'],'UNAVAILABLE')
        self.assertTrue(result['reason_code'])
        self.assertNotIn('counts',result)

    def arguments(self,work):
        values=['--workspace',str(self.workspace),'--work',str(work),'--tool',str(SKILL)]
        for name in ('gcc-bootstrap','llvm-bootstrap','gcc-images','llvm-images'):
            path=self.base/name;path.mkdir(exist_ok=True);values.extend(['--'+name,str(path)])
        return values

    def test_early_invalid_configuration_writes_exit_receipt(self):
        from vd_validate import main
        work=self.workspace/'.local-work/run';args=self.arguments(work)
        bad=self.base/'invalid.json';bad.write_text('{')
        stdout=io.StringIO()
        with patch.dict(os.environ),patch('tempfile.tempdir',tempfile.tempdir),redirect_stdout(stdout),redirect_stderr(io.StringIO()):
            code=main(args+['--preparation-config',str(bad)])
        self.assertEqual(code,3)
        receipt=json.loads((work/'validation-receipt.json').read_text())
        self.assertEqual(receipt['exit_code'],3)
        self.assertEqual(receipt['stage_reached'],'CONFIGURATION')
        self.assertEqual(receipt['reason_code'],'CONFIGURATION_INVALID')
        self.assertGreaterEqual(receipt['wall_seconds'],0)
        self.assertIn('validation_receipt ',stdout.getvalue())

    def test_input_failure_and_interrupt_keep_independent_receipts(self):
        from vd_validate import main
        work=self.workspace/'.local-work/retry';args=self.arguments(work)
        args[args.index('--gcc-images')+1]=str(self.base/'missing-input')
        with redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):self.assertEqual(main(args),3)
        first=json.loads((work/'validation-receipt.json').read_text())
        self.assertEqual(first['stage_reached'],'INPUT_VALIDATION');self.assertEqual(first['reason_code'],'INPUT_UNAVAILABLE')
        old=work/'receipts'/(first['attempt_id']+'.json');before=old.read_bytes()
        args[args.index('--gcc-images')+1]=str(self.base/'gcc-images')
        with patch('vd_validate.execute',side_effect=KeyboardInterrupt),redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):
            self.assertEqual(main(args),130)
        second=json.loads((work/'validation-receipt.json').read_text())
        self.assertEqual(second['reason_code'],'INTERRUPTED');self.assertEqual(second['stage_reached'],'EXECUTION')
        self.assertNotEqual(first['attempt_id'],second['attempt_id']);self.assertEqual(before,old.read_bytes())

    def test_each_validator_stage_logs_class_message_and_persists_receipt(self):
        from vd_validate import main
        import shutil
        stages=('CONFIGURATION','PLAN_IDENTITY','REFERENCE_READ','RESUME_VALIDATION','DOCTOR',
            'PREPARE_BASELINE','PREPARE_CANDIDATE','COMPARE_SYSTEM_ONLY','COMPARE_SYSTEM_PRODUCT_DATA','FINALIZE')
        for stage in stages:
            work=self.workspace/'.local-work'/stage;args=self.arguments(work);stderr=io.StringIO()
            def fail(parsed):
                parsed._stage=stage
                raise shutil.Error([('/outside/source','/outside/destination','Synthetic access denied')])
            with patch('vd_validate.execute',side_effect=fail),redirect_stdout(io.StringIO()),redirect_stderr(stderr):
                self.assertEqual(main(args),3)
            value=json.loads((work/'validation-receipt.json').read_text())
            self.assertEqual(value['stage_reached'],stage);self.assertEqual(value['failure']['exception_class'],'Error')
            self.assertEqual(value['failure']['stage'],stage);self.assertNotIn('/outside',value['failure']['message'])
            self.assertLessEqual(len(value['failure']['message']),300);self.assertIn('<redacted-path>',stderr.getvalue())
