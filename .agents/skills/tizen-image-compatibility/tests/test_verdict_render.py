"""T-VERDICT-RENDER checks the three human surfaces and the machine contract."""
import html
import json
from unittest.mock import patch

from test_wp5 import ReplayFixture
from compat.release_batch import batch
from compat.report import build_results, generate


class VerdictRenderTests(ReplayFixture):
    def check_surfaces(self, risk, candidate, answers):
        manifest = self.manifest()
        result = build_results(manifest, manifest, [], [], [], self.config)
        result['scope'] = 'RUNTIME_ROOTFS'
        with patch('compat.image_verdicts.prebuilt_verdict', return_value=risk), \
             patch('compat.image_verdicts.candidate_verdict', return_value=candidate):
            generate(self.output, manifest, manifest, result, self.config)
        verdicts = {'prebuilt_binary_risk':risk, 'candidate_self_consistency':candidate}
        self.assertEqual(json.loads((self.output/'results.json').read_text())['run_summary']['verdicts'], verdicts)
        row = dict(profile='synthetic', report='report/index.html', report_generated=True,
                   required_checks_completed=False, stages={}, verdicts=verdicts)
        plan = dict(schema='tizen-release-plan/1', pairs=[dict(profile='synthetic', inputs={})])
        directory = self.base/'batch'
        with patch('compat.release_batch.run_pair', return_value=row):
            batch(plan,directory)
        self.assertEqual(json.loads((directory/'batch-summary.json').read_text())['pairs'][0]['verdicts'], verdicts)
        markdown = (self.output/'summary.md').read_text()
        pages = [(self.output/'index.html').read_text(), (directory/'batch-index.html').read_text()]
        for label, phrase in answers:
            self.assertIn(label, markdown)
            self.assertIn(phrase, markdown)
            for page in pages:
                self.assertIn(html.escape(label), page)
                self.assertIn(html.escape(phrase), page)
                self.assertNotIn('&quot;incompatible_exports&quot;', page)
        return markdown, pages

    def test_t_verdict_render_not_executed(self):
        unrun = dict(status='NOT_EXECUTED', coverage='NOT_EXECUTED', reason='Missing "A&B" evidence.')
        markdown, pages = self.check_surfaces(unrun, unrun, [
            ('Prebuilt binary risk','NOT_EXECUTED — Missing "A&B" evidence.'),
            ('Candidate self-consistency','NOT_EXECUTED — Missing "A&B" evidence.')])
        for text in [markdown,*pages]:
            self.assertNotIn('0 satisfied',text)
        self.assertNotIn('&quot;A&amp;B&quot;', markdown)

    def test_t_verdict_render_populated(self):
        risk = dict(status='RISK_OBSERVED', coverage='PARTIAL', incompatible_exports=5287,
                    with_observed_baseline_importers=172,pending_review_groups=504,test_scope_findings=7)
        candidate = dict(scope='RPM_AVAILABLE_SET', status='UNKNOWN', coverage='PARTIAL',
                         failed=0,satisfied=592753,unknown=15536)
        self.check_surfaces(risk, candidate, [
            ('Prebuilt binary risk','RISK OBSERVED — 5,287 incompatible exports (172 with observed baseline importers), 504 review groups pending.'),
            ('Candidate self-consistency (RPM available set)','No failures found — 15,536 requirements could not be determined; coverage partial. Satisfied: 592,753.')])
