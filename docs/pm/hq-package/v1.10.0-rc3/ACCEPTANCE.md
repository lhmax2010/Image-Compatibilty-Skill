# 1.10.0-rc3 — G1–G5 PASS

Fixed build commit: `5bb2e8362077ed624666806d8fe215795ce742dc`. Narrow B6c correction only: strict VDFS_VOLUME_SUMMARY tries exact REGULAR_PATHS, then exact NON_DIRECTORY_PATHS, counting symlinks to files and directories as paths. A unique-inode-only match remains forbidden in strict mode. Receipts retain count_basis_matched and folder_count_rule. Folder/root, complete-tree, optional byte totals, zero-exit, no-error, cleanup, source/program identities and resource gates remain unchanged. Other formats and legacy listing contracts are unchanged. Vendor VDFS remains Preview pending native rc3 validation; host fixtures are not native extraction or Runtime evidence.

## Gates

| Gate | Result | Evidence |
| --- | --- | --- |
| Directed controls | PASS | 23 run / 23 PASS. Published baseline reproduces the mixed-symlink rejection; the correction accepts it, rejects an off-by-one and a unique-inode-only match, and retains legacy regular-path semantics. |
| G1 source | PASS | 978 per mode: normal 963 PASS / 15 named SKIP; restricted 953 PASS / 25 named SKIP. Zero failures/errors; source read-only and unchanged. Three net permanent tests added. |
| G2 | PASS | compileall, full-diff whitespace and publication checks; final disclosure/privacy checks required before push. |
| G3 package | PASS | Two byte-identical builds. Each installed suite: 963 per mode, normal 948 PASS / 15 SKIP; restricted 938 PASS / 25 SKIP. Zero failures/errors. All 295 internal sums pass; 124 scripts equal the fixed build. Each build checks twelve demos twice, sixteen Markdown surfaces, anchors and disclosure guards. |
| G4 scope | PASS | 1148 comparator cases unchanged; exactly 4 authorized vendor/strict exact-path cases corrected. Only trusted_extractor.py production code changes. Other formats, non-strict/legacy behavior, limits and kits unchanged. |
| G5 installed rehearsal | PASS | Fresh unpacked package demo produces COMPLETE static/run-summary.json before summary revision 9. Canonical plan JSON/SHA verified, report hashes unchanged. Native revision 8 host-only fresh/resume exits 0/0; both scopes COMPLETE with 1/2 ELF objects per side and 100% unique-content coverage. Input mutation exits 3 at RESUME_VALIDATION. |

## Sealed artifact

- Archive: `tizen-image-compatibility-1.10.0-rc3.tar.gz`.
- SHA-256: `527cde64919f8caa56102159b7975a236b8bb9169f580d24272168969e769820`.
- Bytes: 817314; regular files: 296; internal checksum entries: 295; outer SHA256SUMS entries: 1.
- Summary kit revision 9: `6e680e422aab1b9c18044810378571a5ff7286b078d01cdeb5eefb6a2d46f4dd`.
- Native kit revision 8: `289133a2aba87f0fba8766f7d3b612f03b50c76cc3d49ce8b61db9ff3095322c`.

Both kits and every older package remain unchanged. Raw logs, source state proofs, two builds, rehearsal evidence and verified backups stay in `.local-work/wp17-b6c-rc3/`. The independent WP-18 and earlier development checkouts remain untouched. No device contact, target-binary execution, new capability, namespace-map change, increased limit, force push, PR, tag, Release or API. Publication uses ordinary fast-forward main only, conditional on unchanged remote identity and final privacy/disclosure checks. Security xattrs, SMACK, ACL and file capabilities remain NOT_RESTORED; this content-only correction does not establish security or Runtime compatibility.
