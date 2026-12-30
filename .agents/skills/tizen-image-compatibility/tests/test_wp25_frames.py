"""Traceback positions survive early failures without exception text or inputs."""
import contextlib,io,json,os
from pathlib import Path
from unittest.mock import patch
from test_framework import Environment,SKILL
from compat.exception_locations import frames,log
from compat.run_summary import blocked_summary

def injected():
    namespace={}
    exec(compile("def synthetic_failure(*args, **kwargs):\n raise TypeError('sensitive-fixture-name /secret/input')\n",
                 str(SKILL/'scripts/compat/synthetic_failure.py'),'exec'),namespace)
    return namespace['synthetic_failure']

class FrameTests(Environment):
    def test_public_code_is_visible_without_input_dependent_cause(self):
        from compat.exception_locations import console
        from compat.artifacts import ArtifactIntegrityError
        exc=ArtifactIntegrityError('baseline_manifest','sensitive-fixture-name /secret/input')
        value=console(exc)
        self.assertIn('ARTIFACT_INTEGRITY_FAILED: baseline_manifest',value)
        self.assertNotIn('sensitive-fixture-name',value);self.assertNotIn('/secret',value)

    def test_shared_unsupported_input_hint_does_not_include_source_identity(self):
        from compat.images import unsupported_image_message
        text=unsupported_image_message('/secret/sensitive-fixture-name')
        self.assertIn('Unsupported image format',text);self.assertNotIn('/secret',text)
        value=blocked_summary(None,'FAILED',__import__('compat.core',fromlist=['InputError']).InputError(text))
        self.assertEqual(value['errors'][0]['reason'],text)

    def test_type_error_frames_include_skill_location_and_no_message(self):
        try:injected()()
        except TypeError as exc:value=blocked_summary(None,'FAILED',exc)
        error=value['errors'][0];self.assertEqual(error['reason_code'],'ANALYSIS_EXCEPTION')
        self.assertEqual(error['exception_class'],'TypeError')
        self.assertIn({'path':'compat/synthetic_failure.py','line':2,'function':'synthetic_failure'},error['frames'])
        data=json.dumps(value);self.assertNotIn('sensitive-fixture-name',data);self.assertNotIn('/secret',data)
        self.assertNotIn(str(self.base),data)

    def test_stdlib_frames_only_use_basename_and_external_frames_masked(self):
        try:json.loads('not-json')
        except ValueError as exc:values=frames(exc)
        self.assertTrue(any(v['path']=='decoder.py' for v in values))
        self.assertTrue(all(not os.path.isabs(v['path']) for v in values))
        self.assertEqual(values[0]['path'],'<external>')

    def test_workflow_failure_summary_and_run_log_keep_same_code_positions(self):
        from compat.workflow_receipts import managed
        target=self.base/'failed'
        self.assertEqual(managed(target,'run',injected()),3)
        value=json.loads((target/'run-summary.json').read_text());error=value['errors'][0]
        self.assertEqual(error['reason_code'],'ANALYSIS_EXCEPTION');self.assertTrue(error['frames'])
        text=(target/'run.log').read_text();self.assertIn('compat/synthetic_failure.py',text)
        self.assertNotIn('sensitive-fixture-name',text);self.assertNotIn('/secret',text)
        self.assertEqual(json.loads((target/'run-receipt.json').read_text())['exit']['code'],3)

    def test_legacy_cli_catches_internal_type_error_and_preserves_frames(self):
        import tizen_compat
        a=self.base/'a';b=self.base/'b';a.mkdir();b.mkdir();out=self.base/'failure'
        with patch('tizen_compat.compare_static',side_effect=injected()),contextlib.redirect_stderr(io.StringIO()):
            code=tizen_compat.main(['--baseline',str(a),'--candidate',str(b),'--output',str(out),'--mode','static'])
        self.assertEqual(code,3);error=json.loads((out/'run-summary.json').read_text())['errors'][0]
        self.assertEqual(error['exception_class'],'TypeError');self.assertTrue(error['frames'])
        self.assertNotIn('/secret',(out/'run.log').read_text())

    def test_native_validator_receipt_summary_and_log_have_locations(self):
        import vd_validate
        from test_rc2_validation import NativeValidationRecoveryTests
        work=self.workspace/'.local-work/failure';args=NativeValidationRecoveryTests.arguments(self,work)
        with patch('vd_validate.execute',side_effect=injected()),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(vd_validate.main(args),3)
        receipt=json.loads((work/'validation-receipt.json').read_text())
        self.assertEqual(receipt['reason_code'],'VALIDATION_INCOMPLETE')
        error=json.loads((work/'run-summary.json').read_text())['errors'][0]
        self.assertEqual(error['frames'],receipt['failure']['frames'])
        self.assertNotIn('sensitive-fixture-name',json.dumps(error)+(work/'run.log').read_text())

    def test_log_does_not_follow_links_or_touch_unowned_destinations(self):
        target=self.base/'outside-log';target.write_text('unchanged');(self.output/'run.log').symlink_to(target)
        self.assertFalse(log(self.output,{'frames':[],'exception_class':'TypeError'}))
        self.assertEqual(target.read_text(),'unchanged')
