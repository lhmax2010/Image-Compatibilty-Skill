"""Forward-only observation admission regressions; synthetic, no device access."""
import copy
import subprocess
from test_framework import Environment
import test_plan_exchange as fixtures
from compat.core import write_json
from compat.plan_exchange import legacy_create_exchange, export_report, block_sha
from compat.device_verify import authorize


class ForwardDeviceTests(Environment):
    def test_admission_od_header_is_one_complete_protocol_record(self):
        from compat import device_protocol as wire
        from compat.sdb_runtime import section_values
        header = bytearray(20); header[:6] = b'\x7fELF\x01\x01'; header[18] = 40
        path = self.base/'fixture-loader'; path.write_bytes(header)
        line = next(line for line in wire.ADMIT.splitlines() if line.startswith("printf 'LOADER_ELF="))
        r = subprocess.run(['sh', '-c', 'loader=$1\n'+line, 'fixture', str(path)],
                           capture_output=True, text=True, check=True)
        self.assertEqual(bytes(map(int, section_values(r.stdout)['LOADER_ELF'].split())), bytes(header))

    def manifest(self):
        return {'image': {'name': 'fixture', 'os_version': {'BUILD_ID': ['synthetic-build']}},
                'elf_objects': [
                    {'path': '/usr/bin/fixture', 'machine': 'ARM', 'size': 32, 'sha256': 'a'*64,
                     'interpreter': '/lib/fixture-loader'},
                    {'path': '/usr/lib/fixture-real', 'machine': 'ARM', 'size': 64, 'sha256': 'b'*64}],
                'filesystem': [
                    {'path': '/lib', 'type': 'symlink', 'resolved': '/usr/lib'},
                    {'path': '/usr/lib/fixture-loader', 'type': 'symlink', 'resolved': '/usr/lib/fixture-real'}]}

    def test_directory_and_file_aliases_bind_observed_loader_not_basename(self):
        m = self.manifest()
        p = legacy_create_exchange(m, m, [])
        self.assertEqual(p['image_binding']['candidate_loader_sha256'], 'b'*64)
        for broken in (None, '/absent/fixture-real', '/lib/fixture-loader'):
            n = copy.deepcopy(m); n['filesystem'][1]['resolved'] = broken
            self.assertIsNone(legacy_create_exchange(n, n, [])['image_binding']['candidate_loader_sha256'])
        n = copy.deepcopy(m)
        n['elf_objects'] += [{'path': '/lib/fixture-loader', 'machine': 'ARM', 'sha256': 'c'*64}]
        self.assertIsNone(legacy_create_exchange(n, n, [])['image_binding']['candidate_loader_sha256'])

    def test_streamed_export_retains_only_required_filesystem_link_evidence(self):
        root = self.output
        for side in ('baseline', 'candidate'):
            write_json(root/(side+'-manifest.json'), self.manifest())
        (root/'findings.csv').write_text('id,status,component,reason_code\n')
        p = export_report(root, regenerate=True)
        self.assertEqual(p['image_binding']['candidate_loader_sha256'], 'b'*64)
        self.assertEqual(p['items'], [])

    def test_owner_role_with_bounded_consent_annotation_keeps_all_pins(self):
        fixture = fixtures.ExchangeTests(); p, _ = fixture.plan(); a = fixture.auth(p)
        a['signed_by'] = 'OWNER (consent relayed by PM in OVERNIGHT_2, 2026-12-09)'
        self.assertEqual(authorize(p, block_sha(p), a), 'CANDIDATE')
        for bad in ('ADMIN', 'OWNER-other', 'NOT_OWNER (fixture)', 'OWNER ()', 'OWNER (fixture)\n',
                    'OWNER ('+'x'*161+')', None):
            with self.assertRaises(ValueError): authorize(p, block_sha(p), a|{'signed_by': bad})
        for fields in ({'plan_sha256': 'd'*64}, {'exchange_sha256': 'd'*64},
                       {'expires_utc': '2000-01-01T00:00:00Z'}, {'device_fingerprint_sha256': None}):
            with self.assertRaises(ValueError): authorize(p, block_sha(p), a|fields)
