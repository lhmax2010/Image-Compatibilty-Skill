"""All additive CSVs retain the existing fail-closed artifact reuse checks."""
import json
from test_framework import Environment
from compat.artifacts import OBSERVATION_ARTIFACTS,record_report_artifact,publish_integrity,reuse_integrity,ArtifactIntegrityError

class ObservationIntegrityTests(Environment):
    def test_every_additional_csv_is_verified_on_reuse_and_tampering_is_rejected(self):
        self.assertEqual(len(OBSERVATION_ARTIFACTS),19);ledger={};payload=b'status,record\nUNKNOWN,fixture\n'
        for name in OBSERVATION_ARTIFACTS:
            path=self.output/name;path.write_bytes(payload);ledger[name]=record_report_artifact(path)
        pointer=publish_integrity(self.output,ledger)
        (self.output/'run-summary.json').write_text(json.dumps({'artifact_integrity':pointer}))
        manifests=(self.output/'baseline-manifest.json',self.output/'candidate-manifest.json')
        reuse_integrity(manifests)
        for name in sorted(OBSERVATION_ARTIFACTS):
            path=self.output/name;path.write_bytes(payload+b'altered')
            with self.assertRaises(ArtifactIntegrityError) as raised:reuse_integrity(manifests)
            self.assertEqual(raised.exception.reason_code,'ARTIFACT_INTEGRITY_FAILED')
            path.write_bytes(payload)
        reuse_integrity(manifests)

    def test_old_report_without_observation_artifacts_still_reuses(self):
        path=self.output/'resource-summary.csv';path.write_bytes(b'fixture\n')
        pointer=publish_integrity(self.output,{'resource-summary.csv':record_report_artifact(path)})
        (self.output/'run-summary.json').write_text(json.dumps({'artifact_integrity':pointer}))
        reuse_integrity((self.output/'baseline-manifest.json',))
