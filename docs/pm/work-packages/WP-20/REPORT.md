# WP-20 local acceptance

Measured analysis source: `a3ad99f6c1a1db1a1854f9b93fc197157a9cb79b`. VERSION is 1.12.0-dev. Local commits only; no package, push, device contact or target execution.

## Changes and tests

| Step | Commit | Implementation | Regression coverage |
|---|---|---|---|
| 0 | 37442ff | Unmodified analysis baseline recorded before production edits | Saved native replay and independent reconciliation |
| 1 | c0dfa67 | Existing library/package/importer risks and pending groups; top twenty collapsed first in Markdown/HTML | test_wp20_triage.LibraryTriageTests, 4 tests |
| 2 | 59350da | Lossless blocked gzip evidence, sealed member/physical checksums, object-ID reader; report.evidence_storage files restores legacy output | test_wp20_shards.ShardTests, 9 tests |
| 3 | fda95a3 | Identical pairs skipped; observed risks, other existing risks, review, uncertainty, ordinary; deterministic barriers and original decoder budget | test_wp20_codegen.CodegenPriorityTests, 3 tests; original paired scheduler tests |
| 4 | 49c6155 | One shared bounded pool after both preflights; default 4 / maximum 16; deterministic audit/signature/receipt/progress order and shared retry byte caps | test_wp20_download.ParallelDownloadTests, 5 tests |
| 5 | 8e3ad78 | Absolute response-body deadline, single socket reads, remaining socket timeout, DOWNLOAD_TIMEOUT without retry | test_wp20_deadline.AbsoluteDeadlineTests, 3 tests; original snapshot tests |
| Integration | a3ad99f | Preserve all started request logs when another download fails; preserve the timeout code; synchronize development-family docs and intentional triage-front assertions | Download failure audit plus both full suites |

## Native replay comparison

| Metric | Before | After |
|---|---:|---:|
| Wall seconds | 411.272499 | 450.712694 |
| Logical report bytes | 2350642842 | 2341820164 |
| Allocated bytes | 2417434624 | 2351136768 |
| Regular files | 30767 | 4504 |
| Peak process-tree RSS bytes | 3304165376 | 3332145152 |
| Findings | 114043 | 114043 |
| INCOMPATIBLE | 573 | 573 |
| Confirmed risks | 91 | 91 |
| Original CSVs unchanged | 70 | 70 |

File count decreases 85.3609%, exceeding the 75% target. Logical bytes decrease 8822678 (0.3753%). Original CSVs, manifests and navigation previews remain unchanged; large root JSON/CSV exports dominate bytes. The new catalog and triage are additive.
The final measured run did not overlap the test suites. Shared-host wall-time observations are not a controlled throughput benchmark; evidence packing adds work. No speedup is inferred from the file reduction.

### Stage seconds

| Stage | Before | After |
|---|---:|---:|
| TOOL_DISCOVERY | 0.094418 | 0.089964 |
| INPUT_PREPARATION | 0.000396 | 0.000406 |
| REUSE_INTEGRITY | 133.839856 | 143.525755 |
| MANIFEST_CHECKPOINT | 13.957126 | 13.742614 |
| COMPARISON | 23.452673 | 23.302583 |
| COVERAGE | 6.638266 | 6.835096 |
| REPORT | 232.565972 | 262.456825 |
| COMPLETE | 0.505116 | 0.611360 |

### Before: largest nonempty subdirectories

| Directory | Bytes | Files | Share of all bytes |
|---|---:|---:|---:|
| report-pages | 132579464 | 4315 | 5.6401% |
| evidence | 103103730 | 11705 | 4.3862% |
| functions | 65517022 | 4127 | 2.7872% |
| relocations | 53049567 | 5051 | 2.2568% |
| structure | 19701484 | 5481 | 0.8381% |

### After: largest nonempty subdirectories

| Directory | Bytes | Files | Share of all bytes |
|---|---:|---:|---:|
| evidence-shards | 212731688 | 104 | 9.0840% |
| report-pages | 132579464 | 4315 | 5.6614% |
| functions | 18430146 | 2 | 0.7870% |

## Scope and independent checks

Both replays use the saved manifests: fresh collection and decoder scheduling are NOT_EXECUTED. Inherited same-content / compared / deferred / unpaired pair counts remain 65 / 2244 / 728 / 8. All 2244 compared pairs are partial comparisons, not completed function or Runtime acceptance. The new priority policy and per-category completed/partial/deferred observations are tested on fresh host-only synthetic scheduling. Scheduling units are object pairs; reuse never invents fresh category measurements.
Codegen comparison wall seconds: 7.663229 before, 7.668083 after. Budgets, worker defaults, RSS limits and storage limits are unchanged.
All 114043 core records (ID/status/reason/component), all seventy original CSV bytes, both manifest bytes and thirty-five original summary sections reconcile. INCOMPATIBLE reasons remain 572 EXPORT_REMOVED and 1 DATA_SIZE_INCREASED. No prior UNKNOWN is called resolved.
Independent checks cover 26369 original packed member SHA-256/CRC/lengths, 134 physical gzip artifacts and 25 plain attested artifacts. All twenty Finding JSON/CSV columns match, with unique IDs. Native object-ID evidence reading and descending triage order pass; 752 library triage rows contain the same 91 confirmed risks.
Legacy mode and packed-to-packed/packed-to-files replay are tested. Default packing starts at 128 eligible files; smaller reports and oversized members keep the per-file layout. Collector text references ending in .txt are resolved as stored .txt.gz references from the object catalog when using the standalone reader. No historical evidence is deleted.

## Full suites and retained intermediate evidence

- Normal: 1152 run, 1137 PASS, 15 named SKIP, 0 FAIL / ERROR.
- Restricted optional tools: 1152 run, 1125 PASS, 27 named SKIP, 0 FAIL / ERROR.
- Added tests: 24 relative to the 1128 baseline. Compileall, publication and whitespace checks pass; unchanged privacy rules and whitelist have zero hits.
- The first full suite exposed two presentation/documentation expectation mismatches; these were corrected without changing compatibility gates.
- The concurrent failure audit reproduced five actual package requests but four journal entries. The integration fix drains started requests in canonical order; the regression now verifies complete evidence.
- The first exploratory replay overlapped the suites and took 645.100710 seconds. Its controller stopped before comparing results because a private checksum guard pointed at the wrong control report. The guard location was corrected, with the original control still independently verified; the saved report then passed full reconciliation and independent checks. Its evidence remains local. The final run uses the fixed guard and a frozen source identity.

## Kits and delivery boundary

- wp16_validate.sh: `6e680e422aab1b9c18044810378571a5ff7286b078d01cdeb5eefb6a2d46f4dd` (unchanged).
- wp15_vd_validate.sh: `289133a2aba87f0fba8766f7d3b612f03b50c76cc3d49ce8b61db9ff3095322c` (unchanged).

No compatibility, Runtime, resource or network-admission gate is relaxed. No new native input was downloaded. Only loopback HTTP services were used. Raw reports, native identities, hashes per object and logs stay workspace-local. No unresolved PM decision blocks this local delivery; fresh real-input codegen ordering performance remains unmeasured under the manifest-replay contract.
