# 1.10.0-rc1 — G1–G5 PASS

Build commit: `7303d925f4dc8b1e53514667c25b1e53eb0171fd`. Functionality, tests, limits and both kits are unchanged from the accepted development source `e515e74c5783452bfca0979f02b929b3c516b827`. B1-W5 is PM accepted and closed. Independent B6 host rerun is accepted at 18/18; vendor VDFS remains Preview pending native validation.

The original archive is unchanged and accepted as a release candidate for scoped intranet validation. G1–G4 retain their recorded results from the fixed build; only G5 was rerun on a fresh extraction, with no package rebuild. The owner authorizes ordinary fast-forward publication after the final privacy and remote-head checks. All earlier package directories remain unchanged.

| Gate | Result | Evidence |
| --- | --- | --- |
| G1 source suites | PASS | 968 tests per mode: normal 953 PASS / 15 SKIP; restricted 945 PASS / 23 SKIP; zero failures/errors |
| G2 | PASS | compileall, whitespace and publication checks |
| G3 archive acceptance | PASS | Two byte-identical builds; 953 installed tests per mode in each build: 938 PASS / 15 SKIP and 930 PASS / 23 SKIP; zero failures/errors. All 123 scripts match the fixed build commit. Each build runs 12 demos twice and Markdown checks on 16 generated surfaces; anchors and disclosure guards pass. All 293 internal checksum entries pass. |
| G4 frozen functionality | PASS | Zero source/test/kit changes relative to the accepted development baseline; no new static replay is needed for version/documentation packaging. |
| G5 kit rehearsal | PASS | Run the included demo from a fresh extraction of the unchanged archive into a new workspace-local demo-output directory. All 12 scenarios and 16 Markdown surfaces pass. Confirm demo-output/static/run-summary.json exists and is COMPLETE before invoking summary kit revision 9. It exits zero; the 2-item plan JSON/canonical SHA matches, and all 82 source report files remain unchanged. Native kit revision 8 on installed host fixtures passes first run and resume (exit 0 / 0); both system-only and assembled scopes are COMPLETE, with 1 / 2 ELF objects per side and 100% unique-content export coverage. The reference report and prepared output hashes remain unchanged on resume. An intentionally changed fixture input is rejected with exit 3 at RESUME_VALIDATION. |

Archive: `tizen-image-compatibility-1.10.0-rc1.tar.gz`, SHA-256 `82f32f1813786a0b064e2928548f63548edcb7e466e36137a157001d0850e389`; 811710 bytes, 294 regular files, 293 inner checksum entries. The outer SHA256SUMS has one archive entry. This exact identity was checked before extraction and after G5; all 293 inner checksum entries still pass. No rebuild occurred.

Unchanged external kits:

- Summary revision 9: `6e680e422aab1b9c18044810378571a5ff7286b078d01cdeb5eefb6a2d46f4dd`.
- Native revision 8: `289133a2aba87f0fba8766f7d3b612f03b50c76cc3d49ce8b61db9ff3095322c`.

The preparation example is `docs/pm/work-packages/WP-17/vdfs-suppress-preparation.json`, SHA-256 `e3af99aa93278d8cf549b44f9a73bec81537376a5d909a119b14161857650fb4`. Its EROFS program is /usr/sbin/fsck.erofs. Both user guides explain that formats replaces the whole default map and every program path must match the actual bootstrap.

Privacy preflight checks the unpublished added lines, personal paths, known device/host identities and 2527 native object-basename tokens; no hit. Fixed-commit archive disclosure checks pass. Raw logs and both builds remain under `.local-work/wp17-rc1/`. No device contact, target execution, force push, API, tag, PR, Release or workflow operation occurred.

## Authorized G5 continuation

The prior attempt stopped on an incorrect examples/static input path; the PM accepted that stop as an acceptance-input error, not a code defect. This separately authorized continuation uses an actually generated full report, not the packaged example fragments. Freshly unpacked demo command: `bash demo/run_demo.sh DEMO_OUTPUT`, with DEMO_OUTPUT pointing to a new directory under the authorized workspace. The selected report is its `static/` directory, whose run-summary.json is verified before any kit call. This command builds only synthetic host fixtures for static analysis; it executes no target code.

Both external kits use the freshly unpacked tool. The summary rehearsal verifies count-only output, plan schema and canonical block SHA, and the complete source-report file hash set. Native-wrapper host rehearsals cover fresh extraction/comparison, unchanged-input resume with an independent reference, and changed-input refusal. Raw host-only logs and synthetic outputs remain under `.local-work/wp17-rc1-g5/`; count-only receipt G5_FINAL.json has SHA-256 `1df1a2036c6eec3cee03da6bce05f91c38066b3dd6c2b1f07fd94d01d2bca929`.

No source, test, kit, version, archive or limit changed in this continuation. No full suite or archive build was repeated. Vendor VDFS extraction remains NOT_VERIFIED / Preview; these host protocol checks establish no product runtime or security-metadata compatibility. No device contact or target execution occurred.
