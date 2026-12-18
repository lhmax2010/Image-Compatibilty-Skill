# 1.10.0-rc1 — STOP, not accepted for push

Build commit: `7303d925f4dc8b1e53514667c25b1e53eb0171fd`. Functionality, tests, limits and both kits are unchanged from the accepted development source `e515e74c5783452bfca0979f02b929b3c516b827`. B1-W5 is PM accepted and closed. Independent B6 host rerun is accepted at 18/18; vendor VDFS remains Preview pending native validation.

The archive is retained as an **unaccepted local candidate**. No push was attempted. All earlier package directories remain unchanged.

| Gate | Result | Evidence |
| --- | --- | --- |
| G1 source suites | PASS | 968 tests per mode: normal 953 PASS / 15 SKIP; restricted 945 PASS / 23 SKIP; zero failures/errors |
| G2 | PASS | compileall, whitespace and publication checks |
| G3 archive acceptance | PASS | Two byte-identical builds; 953 installed tests per mode in each build: 938 PASS / 15 SKIP and 930 PASS / 23 SKIP; zero failures/errors. All 123 scripts match the fixed build commit. Each build runs 12 demos twice and Markdown checks on 16 generated surfaces; anchors and disclosure guards pass. All 293 internal checksum entries pass. |
| G4 frozen functionality | PASS | Zero source/test/kit changes relative to the accepted development baseline; no new static replay is needed for version/documentation packaging. |
| G5 kit rehearsal | STOP | The private acceptance harness supplied a nonexistent examples/static report path. The summary kit returned 3: LAYER_SUMMARY_UNAVAILABLE FileNotFoundError. The packaged examples contain no run-summary.json. No valid report rehearsal or native-wrapper rehearsal completed. |

Archive: `tizen-image-compatibility-1.10.0-rc1.tar.gz`, SHA-256 `82f32f1813786a0b064e2928548f63548edcb7e466e36137a157001d0850e389`; 811710 bytes, 294 regular files, 293 inner checksum entries. The outer SHA256SUMS has one archive entry. This identity does not imply completion of G5.

Unchanged external kits:

- Summary revision 9: `6e680e422aab1b9c18044810378571a5ff7286b078d01cdeb5eefb6a2d46f4dd`.
- Native revision 8: `289133a2aba87f0fba8766f7d3b612f03b50c76cc3d49ce8b61db9ff3095322c`.

The preparation example is `docs/pm/work-packages/WP-17/vdfs-suppress-preparation.json`, SHA-256 `e3af99aa93278d8cf549b44f9a73bec81537376a5d909a119b14161857650fb4`. Its EROFS program is /usr/sbin/fsck.erofs. Both user guides explain that formats replaces the whole default map and every program path must match the actual bootstrap.

Privacy preflight checks the unpublished added lines, personal paths, known device/host identities and 2527 native object-basename tokens; no hit. Fixed-commit archive disclosure checks pass. Raw logs and both builds remain under `.local-work/wp17-rc1/`. No device contact, target execution, force push, API, tag, PR, Release or workflow operation occurred.

The stop is an acceptance-input error, not evidence of a production defect. Under the owner's explicit stop-on-test-failure rule, no retry was performed. A future continuation should use a valid saved report, or first generate a new report with the freshly unpacked demo; it can retain this fixed archive and needs no behavior change or higher limit.
