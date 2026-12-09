# R190_RC6 amendment: PM ruling on the G4 STOP

PM ruling date: 2026-12-09. Supersedes only the original G4 comparison. All original workspace, backup, main-only, no-force, no-device and no-target-execution rules continue.

The STOP was correct. The original gate compared fresh-collection counts (40934 / 41128) to manifest reuse. By the existing roots=None contract, reuse does not run advanced_abi() or carry prior per-object DWARF_ABI_UNAVAILABLE UNKNOWNs; it reports manifest reuse / DIMENSION_NOT_EXECUTED. The preceding candidate already used 38800 as its reuse-to-reuse baseline. The 2135 records represent the pre-existing contract, not an rc6 regression, resolution or compatibility proof.

Both amended conditions are required:

- G4a: the same saved legacy inputs under frozen rc5 and rc6 reuse produce identical full ID/status/reason/component sets, with 38800 records and 231 INCOMPATIBLE each. Re-verify intact outputs without rerunning.
- G4b: compare the rc6 D1 plan to DAY3_D1_PLAN_COUNTS.json: 25 items, categories 1/12/11/1, test types 1/14/9/1, unknown reasons 7/5, within forty items and sixteen KiB. Complete independent CRC and JSON-CSV verification.

If both pass, record G4 PASS (amended), retaining the original wording, failure and exact missing-DWARF cause. Do not describe omitted UNKNOWN records as resolved or compatible.

No code, test or packaged document may change. Keep build commit 6574e4ab68192dc6646736c479c7c6eeb1fa5a61 and archive SHA256 8d347d7297f092d9422e9e14a4ffa7affcdbec1da4d94d5be200170c54513be4 (744108 bytes, 266 files). Verify both builds, complete G4, rehearse kit revision 7, seal a new rc6 directory, retain rc5 unchanged and add the exact known limitation outside the archive and in ACCEPTANCE.json. The final user guide update is deferred to 1.9.0 final.

Run publication, whitespace and builder disclosure checks; commit exact paths as `build: seal 1.9.0-rc6 after rebase onto published 1.8.0 with amended replay gate`. Ordinary main push is pre-authorized only when G1-G3, G5 and amended G4 pass, final disclosures pass and history remains a fast-forward of 3db5e5cfb7d4ec88ab517760304575ddca0fc51c. On a failure stop without pushing.
