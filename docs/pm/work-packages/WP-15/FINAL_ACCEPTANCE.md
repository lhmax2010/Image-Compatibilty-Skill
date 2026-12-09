# 1.8.0 final acceptance and publication

The PM accepted the native candidate as a SYSTEM_ONLY basis. The evidence below was relayed by the PM, not re-created locally. Full count-only data and the original summary digest are in FINAL_ACCEPTANCE.json.

- System extraction: 81327 / 81317 files; export coverage 100% per side.
- INCOMPATIBLE 5227: removed exports 4122, default-version loss 1104, version-definition loss 1; unchanged from the prior candidate.
- Failed requirements 0. Reference attribution VERIFIED: 96 no longer incompatible, 0 new.
- R17: zero mislabeled export-incomplete causes; all 17 incomplete dimensions have counted reasons.
- R18: missing unrequested database is informational; execution COMPLETE.
- Validator exit 3, PARTIAL / ROOTFS_INCOMPLETE. SYSTEM_PRODUCT_DATA NOT_EXECUTED.
- Wall time 899 seconds; peak RSS 5.4 GiB.
- PM attribution: 571639 satisfied / 15924 unknown measures candidate self-consistency (image available set) in summary.md. The separate validation-summary population measures baseline consumers against the candidate available set: 583953 satisfied / 16412 unknown, including 16057 ALSO_UNSATISFIED_IN_BASELINE. These are different populations, not drift. Each population is unchanged from rc3 to rc4 on the same inputs; no grading change.
- VDFS remains Preview: 11760 security-label EPERM and one system-xattr EINVAL per side. Probe exit 122 is informational.

This task isolates inherited debuginfod configuration and exposes the version-scoped feature limitations in all normal reports. It does not backport the later feature layers or R16 extraction policy. Existing detector grading is unchanged. Package and regression results follow after local sealing. No device contact or target execution occurred.

The owner relayed PUSH 1.8.0 APPROVED. The accepted final was published by ordinary fast-forward push to main, then verified by fetch. No tag, Release, workflow or device operation was used.

## Local sealed package

Build source `ef71f7f85320048faeaf6af42aa2d51f711a264c`; archive SHA-256 `703edad20d89c532b199793cf62bcf994d6f54641866c1c1a19ca419e021ba57`, 572376 bytes. Two builds are byte-identical, with 88 scripts matching Git. Source: 608 tests / 13 skips / zero failures or errors. Each installed normal suite: 593 / 13 skips; each minimal-PATH suite: 593 / 19 skips; all executable tests pass. Each build runs the nine scenarios twice and validates ten clean Markdown surfaces. Checksums, anchors and disclosure guards pass. Detailed named skips and results are in the package ACCEPTANCE.json. Kit unchanged, SHA-256 `eac983ecdc97ee32f38fea15bd4e550d40a76d3ff039dec640ffc6ed482c573d`.

Local backups were verified. Owner inputs remain untouched and untracked. The separately sealed later-version candidates must be re-sealed after the authorized baseline rebase.

## PM independent verification

PM independent rebuild: two builds identical to 703edad20d89c532b199793cf62bcf994d6f54641866c1c1a19ca419e021ba57 (572376 bytes, 194 files), with disclosure guards passing. Installed suite: 593 tests OK / 19 skips / zero failures or errors under a no-bwrap PATH with inherited DEBUGINFOD_URLS deliberately set. Archive and SHA256SUMS remain byte-unchanged. These are PM-supplied verification results; no duplicate rebuild or native run was performed for publication.
