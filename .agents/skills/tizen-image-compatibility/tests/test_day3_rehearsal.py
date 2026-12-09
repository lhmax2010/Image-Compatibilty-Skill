"""The actual CLI can rehearse without even constructing an SDB transport."""
import io,json,contextlib
from unittest.mock import patch
from test_framework import Environment
import test_day3_plans as fixtures
from compat.plan_exchange import save_block,block_sha


class RehearsalTests(Environment):
    def test_full_cli_dry_run_and_ingest_are_synthetic_without_real_factory(self):
        from device_verify import main
        f=fixtures.Day3Plans();f.setUp();self.addCleanup(f.doCleanups)
        rows=[f.row('ALSO_UNSATISFIED_IN_BASELINE',status='UNKNOWN',kind='UNVERSIONED_IMPORT',consumer='/usr/bin/fixture')]
        plan=f.generate(rows,candidate_features={'idiv':2});save_block(self.base/'plan.json',plan)
        auth=f.auth(plan)|{'allowed_test_types':['CPU_FEATURES','FILE_IDENTITY','LOADER_LIST','LOADER_RELOCATE'],'allow_target_resolver_code':True}
        file=self.base/'synthetic-owner.json';file.write_text(json.dumps(auth));file.chmod(0o600)
        with patch('device_verify.make_transport') as real,contextlib.redirect_stdout(io.StringIO()):
            code=main(['execute','--dry-run','--plan',str(self.base/'plan.json'),'--plan-sha256',block_sha(plan),
                '--authorization',str(file),'--output',str(self.base/'rehearsal')])
        real.assert_not_called();self.assertEqual(code,0)
        result=json.loads((self.base/'rehearsal/device-results.json').read_text())
        self.assertEqual(result['evidence_source'],'SYNTHETIC');self.assertEqual(result['attestation'],'SYNTHETIC_ONLY')
        from compat.plan_exchange import ingest_exchange
        state=ingest_exchange(plan,result,rows);self.assertEqual(state['candidate_isa']['status'],'SYNTHETIC_ONLY')
        self.assertEqual(state['unknown_requirements']['resolved'],1)
