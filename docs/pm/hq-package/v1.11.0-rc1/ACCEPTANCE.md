# 1.11.0-rc1 candidate acceptance

Fixed build: `2cbdf6317495c33c2583d8d2f32a75dab66c1bd9`. This candidate includes input/report improvements, the six PARTIAL A-group inventories and nine PARTIAL B-group observation views. The nineteen additional CSV families do not alter original Findings, compatibility or exit grading. The retained WIP 5fcc833 is completed by the fresh-output fixture correction and subsequent accepted candidate commits. Existing production scripts, original tests, kits, scanner rules and limits are unchanged in this continuation; no failing test is waived.

## G1–G5

| Gate | Result | Evidence |
|---|---|---|
| G1 source | PASS | 1073 per mode: normal 1058 PASS / 15 named SKIP; restricted 1046 PASS / 27 SKIP; zero failures/errors. Source read-only/unchanged proof retained. |
| G2 local checks | PASS | Compileall, complete diff whitespace, publication guard and unchanged original native-token scanner. Final HEAD checks also required before push. |
| G3 package | PASS | Two byte-identical archives. Each installed suite: 1058 per mode, normal 1043 PASS / 15 SKIP, restricted 1031 PASS / 27 SKIP; zero failures/errors. All 330 internal sums and 141 shipped script byte identities pass. Both builds run twelve demo scenarios twice, Markdown cleanliness, anchors and disclosure checks. |
| G4 scope | PASS | Saved-input static replay retains 114043 core records, 573 INCOMPATIBLE and 91 confirmed-risk. All 70 CSVs are byte-identical to the accepted B-group control: 51 original and 19 additive. Healthy observation counts match; complete ledger CRC/SHA and all 20 Finding JSON–CSV columns verify. No fresh extraction or target execution. |
| G5 installed rehearsal | PASS | A fresh installed demo produces COMPLETE static/run-summary.json before the unchanged summary revision 9 runs. Plan JSON/SHA and unchanged source report hashes pass. Unchanged native revision 8 performs host-only fresh/resume with exits 0/0, both scopes COMPLETE, expected 1/2 ELF objects and 100% unique-content export coverage; mutated input exits 3 at RESUME_VALIDATION. |

Five directed tests pass. A synthetic writer exception leaves both CLI exits at 1 and findings.csv byte-identical, marks only that writer FAILED with reason/class, discards all its partial tables and artifact registrations, and permits healthy later writers and the original report to finish. Interrupts remain interrupts.

## Sealed artifact

- Archive: `tizen-image-compatibility-1.11.0-rc1.tar.gz`.
- SHA-256: `ed32a0fb40f1ea3eb36bd94eff22041487cc252ef661641c31bb59c6c8995168`.
- Bytes: 887770; regular files: 331; internal checksum entries: 330; outer checksum entries: 1.
- Summary revision 9: `6e680e422aab1b9c18044810378571a5ff7286b078d01cdeb5eefb6a2d46f4dd`.
- Native revision 8: `289133a2aba87f0fba8766f7d3b612f03b50c76cc3d49ce8b61db9ff3095322c`.

## Scope and publication

VD operator layout: `{"do_not_use.img":"/opt","prd_t.img":"/prd"}`, recorded as OPERATOR_DECLARED, not image-proven. PM-confirmed native rc3 VDFS suppression is Available for content only, with EXTRACTED_WITH_METADATA_LOSS and exact NON_DIRECTORY_PATHS matches. Strict suppression accepts exact REGULAR_PATHS or NON_DIRECTORY_PATHS vendor counts; unique-inode-only matching is non-strict only. Restored security metadata and Runtime remain unverified. Assembled-image archives, HTTP repositories and sanitizer identification await intranet validation. Original SR TAR/EXT remains NOT_EXECUTED with unavailable originals and no download.

The replay has the pre-existing DWARF reuse limitation: 3,041 prior DWARF_ABI_UNAVAILABLE UNKNOWN records are not carried over and one DIMENSION_NOT_EXECUTED limitation is added. This is neither risk resolution nor a compatibility claim. Historical packages and the earlier STOP record remain unchanged.

Raw inputs/reports/logs and verified bundles remain only in the private workspace. Privacy requires zero native-token hits using the original scanner and unchanged whitelist, plus the installed builder disclosure guard. Ordinary fast-forward main publication is owner-authorized only after all final checks and the specified unchanged remote. No downloads, device contact, target execution, branches, tags, Releases, Actions, API or force push.

Final staged native-token/privacy scan: 94 changed paths, 2,524 private native tokens checked, zero hits. Scanner bytes and its three pre-existing public-vocabulary exceptions are unchanged; no whitelist expansion. Final HEAD publication checks and unchanged-remote verification remain mandatory before push.
