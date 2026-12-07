# R17/R18 pre-rc4 acceptance

LOCAL PASS for the two requested fixes. Native rc3 system observations are PM-supplied; this task does not rerun the vendor images. R16 remains pending. VERSION stays 1.8.0-rc3. No package, kit, VDFS classifier or original report was changed, and no target binary ran.

## Fixed commits

| Step | Commit |
| --- | --- |
| Scope and native record | 7a416b2f86d401f76822b06aae4093034dd8c82d |
| R17 reason attribution | 8a98d580dc9536a09f146ff0289b656f41667cdc |
| R18 scoped RPM absence | 940350ab4093af5dcc3e1e5b17d2188977f55f5b |
| Complete unit/check reason reconciliation and tested source | 6dfcd6c6aec6a01169fc6d5d34702ca1babbc65c |

## R17 — PASS

The red complete-inventory fixture emitted the wrong ABI export-inventory reason for pending owner review. The old fallback replaced every other ABI unknown cause with EXPORT_INVENTORY_INCOMPLETE. Another red fixture proved that an unknown observation outside the required-check list lost its cause whenever another check was missing.

`compat/coverage.py` now retains actual UNKNOWN reason counts in finding-backed checks and reconciles them with observations attached to the whole obligation. Missing collection, peer, layout, header, loader or behavior evidence uses a specific evidence code. Complete/inapplicable work creates no artificial cause. Missing coverage detail receives COVERAGE_DETAIL_UNAVAILABLE rather than an empty map or invented success. `compat/report.py` provides a temporary ID-to-reason lookup and releases it before the later resource/package aggregation.

Within coverage counters, EXPORT_INVENTORY_INCOMPLETE is reserved for observations carrying the R12 guard. An older generic collection observation using that raw code is reported as EXPORT_COLLECTION_INCOMPLETE; its original Finding remains unchanged. Counts describe unknown observations within obligations/required checks plus missing checks, not a unique global Finding population. Test-scoped observations remain in their separate scope and do not inflate production coverage gaps.

Six `CoverageReasonTests` in `test_rc4_reporting.py` cover complete inventories with pending review and test-scoped UNKNOWNs; actual API/ELF/security/services observation codes; a real R12 guard counter; observations outside checks, both alone and beside a missing check; and missing versus complete/inapplicable detail. Original Finding ID/status/reason triples are unchanged. Ten independently checked demo summaries have nonempty reason maps for every reported incomplete execution/coverage group, and no R12 coverage counter when both inventories are complete.

The supplied native numbers establish the mislabel, but do not reproduce every native unit payload here. The fixture for missing detail is explicit; it is not presented as a recovered copy of the server report. Native per-reason totals require the next server run.

## R18 — PASS

The red rootfs fixture had no requested installed inventory but execution was PARTIAL solely because both RPM slots were NOT_EXECUTED / RPM_DATABASE_NOT_FOUND. The shared `package_inventory_requested()` predicate in `compat/run_summary.py` now drives both requested-work completion and execution applicability.

`compat/report.py` derives NOT_APPLICABLE/informational only for proved rootfs/image absence with complete scoped paths, no requested installed inventory and no query/archive failure. Repository scope, missing receipts, incomplete paths, disabled tools and recorded failures do not qualify. A database on either side requests the comparison; the missing peer retains an incomplete observation. Original collection receipts remain unchanged; the derived slot retains its recorded status. The compact summary exposes informational collectors, and Markdown/HTML preserve the absence code.

Installed count remains null/UNKNOWN for absence. A real host RPM database was initialized under a private data-mount fixture, reached through the ordinary virtual database alias and queried through the existing temporary-copy collector. That real empty database correctly reports zero and COMPLETE; its original files retain their hashes. This creates no system installation, runs no scriptlet and executes no image program. Five `RpmAbsenceTests` cover absence, a present peer, query/receipt/path/archive/disabled failure controls, repository isolation and the actual private database query.

Two historical R13 assertions now expect the explicitly authorized informational-absence behavior. Missing/failed-collector gates remain covered. R18 changes execution applicability only; it does not turn unknown package compatibility into COMPATIBLE.

## Full verification

Fixed-source suite: **606 run, 593 PASS, 13 optional SKIP, zero failures/errors**. This adds eleven permanent tests to the rc3 baseline. Wall time 53.33 seconds; time-command peak RSS 159,380 KiB. All 624 copied source files remain unchanged. All nine demos and T-MARKDOWN-CLEAN on ten Markdown reports pass. Compileall, publication and whitespace checks pass. A second full source suite with bubblewrap and all LLVM demanglers omitted from PATH passes 606 tests: 587 PASS, 19 SKIP, zero failures/errors (49.748 seconds). The six additional skips are the existing five native-kit integrations and one confined EROFS command fixture. The new private RPM database test still executes. No archive is built for this check.

The thirteen normal skips retain the existing optional compiler/ARM/libabigail/standard-EROFS prerequisites. No new normal-path skip was added by these changes. Raw logs and synthetic outputs stay in private workspace-local storage; reviewed log hashes and counters are in [R17_R18_VALIDATION.json](R17_R18_VALIDATION.json).

All eleven tracked HQ archives checked recursively remain byte-identical, including the accepted rc3 package. Its SHA256 remains ad6056084bee90f86376d4b6ba60eda70bc4335115b4250f83c8e2fe83e672ee. The kit remains a3b93a21de49e8c6a8a488542b34486dd3c38aecc38125eeae68ced8db821f3c. No rc4 candidate has been built. Existing rc3 distribution evidence remains tied to its original build commit; these source fixes will ship with the combined candidate only after R16 is supplied and verified.

No runtime, SDK, full enhanced SQLite, fresh image analysis or guessed VDFS-error change is included. The native data-partition failure remains open. Main publication uses ordinary Git push only, with verified workspace-local per-step backups and no branch, tag, PR, Release, Action or API operation.
