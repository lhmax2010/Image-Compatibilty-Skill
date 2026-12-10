# rc7 amendment C: local B4 acceptance, release still blocked

B4 implementation and all five local gates pass. This is not a real VDFS extraction acceptance or a completed device session. The existing second-defect STOP remains unresolved. No rc7 seal or push was performed; no device was contacted for amendment C.

## Fixed implementation

Implementation commits: `dad6aeccb971138175b65ea34f6cd81c9bdd96b0` and `3878005098c473051a611ed115d04e0cc101ff74`. VERSION remains 1.9.0-rc7. The latter commit is the exact candidate build source. Eleven reviewed files changed; per-file SHA256 and full count-only receipts are in [RC7_C_LOCAL_GATES.json](RC7_C_LOCAL_GATES.json).

The original eight-method fixture suite had two failures and six errors before production changes. The completed suite has nine passing methods, including a collection-to-summary-to-CLI control. A follow-up legacy counter with informational inode metadata independently reproduced a format-selection regression introduced by the initial patch; the final parser selects the new contract only from its primary volume-file label. Legacy regular-file counters remain regular-file counters. No ABI, API or Linking grading rule was changed.

## Final gates

| Gate | Observed result |
| --- | --- |
| G1 | Source: 866 run in each mode, zero failures/errors, 13 normal skips and 19 minimal-tool skips. Snapshot unchanged. |
| G2 | compileall, 12 shell syntax checks, tracked-path publication guard and committed-range diff check pass. |
| G3 | Two byte-identical accepted builds. Installed suite: 851 run per mode per build, zero failures/errors, 13/19 skips. Twelve demos, 16 Markdown-clean outputs, checksums, anchors, all 117 script-byte comparisons and disclosure guards pass. |
| G4 | Same saved inputs, manifest reuse only: 38800 and 38994 core records; both zero differences in ID/status/reason/component versus rc6; INCOMPATIBLE 231 in both. No new collection. |
| G5 | Revision-8 summary kit reads the freshly unpacked tool with a synthetic extraction receipt, a saved native replay and a legacy report. Count-only basis/root-rule output, canonical exchange hash and unchanged input hashes pass. Native wrapper help/syntax also pass; no real extraction is implied. |

The normal skips are the existing optional semantic/ABI tools, configured cross-compiler fixture wrappers, and standard EROFS utilities not provided to the suite. The minimal-tool mode additionally omits six sandbox-dependent controls; these are explicit skips rather than synthetic successes. No new optional-test skip was introduced by B4.

Independent G4 verification streams JSON and CSV into a private unique-ID table, compares both directions of each core set, and checks SHA256 plus gzip CRC/compressed/uncompressed lengths for every ledger entry. Each old/new legacy report has 8530 checked gzip entries and five plain entries; each old/new fresh report has 19877 checked gzip entries and five plain entries. All checks pass. Inputs/configuration and the Git-pinned engine remain unchanged.

D1: 25 items, 16288 bytes; categories 1/12/11/1; types 1/14/9/1; unknown reasons 7/5. Identity sample/deferred counts remain the PM-accepted 26/60 under the unchanged sixteen-KiB bound. Missing historical DWARF records are not treated as resolved or compatible: manifest reuse does not rerun DWARF and reports DIMENSION_NOT_EXECUTED. Fresh collection is unaffected.

## Unsealed candidate and kit pins

Archive: SHA256 `260e53dfeabc18ad142f6f645e5be62383243b7ca702628ae549d066767fc3f3`, 756930 bytes, 272 files, 117 scripts. Both accepted copies remain private in the workspace. The package has not been copied into a sealed rc7 delivery folder; rc5, rc6 and earlier archives are unchanged.

Summary kit revision 8: `8461242838e7ff3bbd426d0c2e5238f641e036c8989ea12b2d0f2f3da1d471e4`.

Paired native-validator wrapper revision 8: `289133a2aba87f0fba8766f7d3b612f03b50c76cc3d49ce8b61db9ff3095322c`.

Superseded private candidates, failed/preparatory harness attempts, source snapshots and old evidence are preserved. The final gate receipts identify the accepted build commit and archive, not an earlier candidate. No large/native report, private database, native component names, device selectors or credentials are included here.

## Boundaries and PM decisions

VDFS stays Preview. Only synthetic summaries and host fixtures have been exercised. An intranet same-build count match, classified metadata losses, verified cleanup and the assembled comparison are still needed before any /opt availability claim. Existing special-file refusal, hardlink confinement, metadata loss, timeout and resource guards remain unchanged.

The prior device attempt had an invalid digest field in its inventory response, followed by an independently reproducible ADMIT-result schema failure. No plan item executed and its temporary directory was verified removed. Amendment C does not fix or waive those defects. Under R190_RC7_DEVICE Part C, "A second defect: STOP and report", the release remains blocked pending a PM ruling; local B4 gates do not establish product Runtime compatibility. No device retry, policy change, force push or publication was performed. The other development track and the outer checkout were not modified.
