# 1.10.0-rc2 — G1–G5 PASS

Build commit: `60b0897e80c0210a152ae9a2c54f5eea20967233`. The PM accepts B1-W5 and the host B6b design: only namespace DAC_OVERRIDE, no UID override, CapEff 2, NoNewPrivs 1 and read-only EROFS denial. VDFS remains **Preview**, pending native validation. These host checks do not resolve unexplained vendor file-open errors or establish product security/Runtime compatibility.

| Gate | Result | Measured result |
| --- | --- | --- |
| Directed normal / optional-tools-absent | PASS | 25 run / 25 PASS; 25 run / 21 PASS / 4 named SKIP; zero failures/errors |
| G1 source suites | PASS | 975 per mode: normal 960 PASS / 15 SKIP; restricted 950 PASS / 25 SKIP; zero failures/errors. Source snapshot unchanged. |
| G2 | PASS | compileall, git diff --check and publication checks; final privacy preflight required before publication |
| G3 fixed-commit package | PASS | Two byte-identical builds. Each runs 960 installed tests per mode: normal 945 PASS / 15 SKIP; restricted 935 PASS / 25 SKIP; zero failures/errors. 124 scripts byte-identical to the build commit. Each build runs twelve demos twice, checks sixteen Markdown surfaces, anchors and disclosure guards. All 295 internal checksum entries pass. |
| G4 scope preservation | PASS | Four non-suppressed sandbox argument projections are byte-for-byte equivalent to the published baseline. Default limits and both kits are unchanged. Changes are restricted to opted-in VDFS extraction/admission, recording and corresponding tests/docs. EROFS and non-suppressed behavior remain unchanged. No device or target execution. |
| G5 new-package rehearsal | PASS | Freshly unpack rc2; run its demo to a new workspace-local demo-output directory. All twelve scenarios and sixteen Markdown surfaces pass. Confirm static/run-summary.json exists and is COMPLETE before calling summary revision 9. Summary exits zero, its 2-item canonical plan SHA matches, and 82 source report files retain their hashes. Native revision 8 uses installed host-only fixtures: fresh and resume exits 0/0, both scopes COMPLETE with 1/2 ELF objects per side and 100% unique-content export coverage; reference/prepared hashes unchanged. Changed fixture input exits 3 at RESUME_VALIDATION. |

Archive: `tizen-image-compatibility-1.10.0-rc2.tar.gz`; SHA-256 `5b2628b135b39320392cb9d54bb2b9bb271fceef57b34398f220cd3b665075d0`; 816710 bytes; 296 regular files; 295 internal checksum entries. Outer SHA256SUMS contains one archive entry. Both build archives and the sealed copy have the same hash. Earlier packages remain unchanged.

Unchanged external kits:

- Summary revision 9: `6e680e422aab1b9c18044810378571a5ff7286b078d01cdeb5eefb6a2d46f4dd`.
- Native revision 8: `289133a2aba87f0fba8766f7d3b612f03b50c76cc3d49ce8b61db9ff3095322c`.

Preparation example: `docs/pm/work-packages/WP-17/vdfs-suppress-preparation.json`, SHA-256 `e3af99aa93278d8cf549b44f9a73bec81537376a5d909a119b14161857650fb4`. Its format map replaces defaults; extractor paths must match the trusted bootstrap. VDFS declares preserves_mode false.

## Capability, live limits and historical STOP

Only suppressed VDFS EXTRACTION and its dedicated bounded host probe add `--cap-add CAP_DAC_OVERRIDE` after `--cap-drop ALL`. No `--uid 0`, other capability or namespace-map change is used. Version/listing and default calls retain drop ALL. Admission requires capability masks containing no other bits, CapEff 2, NoNewPrivs 1, successful private 0644-directory creation, EROFS on the read-only canary and VERIFIED child cleanup. The retained capability and actual observations are recorded; inability fails closed with EXTRACTOR_CAPABILITY_UNAVAILABLE.

After VERIFIED cleanup, restore only the newly created private probe directory to 0700 before reading both canaries. The real host regression records EXTRACTOR_ENTRY_UNREADABLE while a 0644 directory is present. Live totals cannot measure hidden descendants. The final private normalization/inventory sees the full 24-byte fixture and rejects it against the unchanged 20-byte limit despite a clean extractor exit. Peak unreadable-entry observations are recorded per scan and separately by scope, not as unique-file totals across polls. No guard, reserve, input identity, listing, cleanup or final byte/entry condition is relaxed.

`docs/pm/work-packages/WP-17/B6B_STOP.md` retains the original 24-test STOP and its failure explanation. Its appended PM-authorized continuation records the minimal correction and passing directed tests. The STOP history is preserved, not rewritten as a success. This acceptance records the subsequent full gates. The original WIP commit remains in history; the accepted correction and rc2 preparation are separate commits.

Security xattrs, SMACK, ACL and file capabilities remain NOT_RESTORED. Content-only success is EXTRACTED_WITH_METADATA_LOSS. VDFS ownership and mode fidelity are not claimed. Raw evidence and verified backups stay workspace-local under `.local-work/wp17-b6b-rc2-continue/`; only counts and hashes are published. No device contact, target execution, force push, API, PR, tag, Release or workflow operation occurs. Ordinary fast-forward main publication is conditional on the final unchanged-remote and privacy checks.
