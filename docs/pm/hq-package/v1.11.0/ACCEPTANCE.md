# 1.11.0 documentation-only reseal acceptance

Fixed rebuild: `53f930e03314a48912b3640896a5e4667c2f804c`, based on local HEAD `7974edf`. VERSION stays 1.11.0. Two EROFS wording corrections describe vendor-specific VD image features; every other part of the original sentences is retained. Scripts, tests, both kits and builder bytes are unchanged. The previous 1.11.0 seal remains in Git history and a verified workspace-local backup; only the current versioned package is replaced. No push, tag, download, device contact or target execution.

## Gates

| Gate | Result | Evidence |
|---|---|---|
| G1 source | PASS — REUSED | Owner-authorized reuse from the accepted `7974edf` seal, not rerun. Frozen source/tests match. 1128 per mode: normal 1113 PASS / 15 SKIP, restricted 1101 PASS / 27 SKIP; zero failures/errors. |
| G2 checks | PASS — NEW | Compileall, complete diff/whitespace and publication checks. Original privacy scanner and whitelist retained; final staged privacy scan PASS with zero hits. Non-archive retired-token search has zero matches. |
| G3 package | PASS — NEW | Two independently rebuilt archives byte-identical. Each runs 1113 installed tests per mode: normal 1098 PASS / 15 SKIP and restricted 1086 PASS / 27 SKIP, zero failures/errors. All 334 internal sums and 141 shipped script identities pass; all twelve demos run twice per build with Markdown, anchor and disclosure guards. |
| G4 SR replay | PASS — REUSED | Owner-authorized reuse from `7974edf`, not rerun: 573 INCOMPATIBLE / 91 confirmed-risk; all 70 CSVs and two manifests byte-identical, core records and full ledger/CRC/20-column JSON–CSV reconciliation unchanged. The existing manifest-reuse/DWARF limitation remains. |
| G5 installed rehearsal | PASS — NEW | Fresh installed twelve-scenario demo creates a COMPLETE report; unchanged summary revision 9 verifies report hashes and plan JSON/SHA. Unchanged native revision 8 performs host-only fresh/resume exits 0/0 and refuses changed input with exit 3 at RESUME_VALIDATION. No vendor or device execution is claimed. |

## Current artifact

- File: `tizen-image-compatibility-1.11.0.tar.gz`.
- SHA-256: `d52ee85afc1b6ce5c6707a7198fc2652583b4180827b94447649e60c5fe47e03`.
- Bytes: 909210; regular files: 335.
- Internal checksum entries: 334; outer checksum entries: 1.
- Two builds: byte-identical.
- Summary kit revision 9: `6e680e422aab1b9c18044810378571a5ff7286b078d01cdeb5eefb6a2d46f4dd`.
- Native kit revision 8: `289133a2aba87f0fba8766f7d3b612f03b50c76cc3d49ce8b61db9ff3095322c`.

Compared with the previous archive, only these regular-file contents differ:

- `tizen-image-compatibility-1.11.0/SHA256SUMS`
- `tizen-image-compatibility-1.11.0/tizen-image-compatibility/references/image_preparation.md`

The rebuilt archive has no retired platform-name token. The changed source guide wording is generic to VD vendor-specific EROFS features; no extraction support, validation scope, resource threshold or compatibility claim is expanded. Existing HTTP/authentication/time-limit, metadata-loss, operator-layout, no device/sanitizer execution, original SR TAR/EXT NOT_EXECUTED and matrix PARTIAL/NOT_EXECUTED limits remain unchanged. Raw evidence and the prior package backup stay workspace-local. Final privacy/publication/checksum checks are recorded before the local seal commit.

Final staged privacy/publication/whitespace checks PASS: 118 changed paths and 2524 native tokens checked, zero hits; scanner and whitelist unchanged. Internal/external checksums verify, frozen source/tests/kit/builder hashes match, and the non-archive retired-token search has zero matches.
