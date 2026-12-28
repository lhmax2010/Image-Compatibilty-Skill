# WP-22 local acceptance

VERSION remains **1.12.0-dev**. Implementation/test/snapshot commit: `9a021fbfb0a82dde78d3a404cbfdb03897a3d8b4`. Native replay source: `8b6aadca652658421739416a7298f45fbf405638`. Production scripts and both kits are byte-identical between those points. No push, release package, download, device contact or target execution.

**Local gates pass; one native diagnostic is NOT_VERIFIED.** PM has not yet supplied the precise non-ARM readelf version, failing argv, exit and stderr. The injected failure reproduces the reported PARTIAL shape but does not establish the native root cause. Local hermetic tests must not be represented as a native server acceptance or as proof that every P0 cause is closed.

## Items and commits

| Item | Main commit | New tests | Result |
|---|---|---:|---|
| 1 alternate host environment | 16d8f07 | 8 | Cache/retry isolation, extractor capability admission, failed relocation capture kept PARTIAL; exact native relocation cause pending |
| 2 current docs and history | 1a5c875 | 3 | Current identifiers generated from VERSION; preserved history/index, repaired navigation and new sealing template |
| 3 synthetic example | d181b99 | 2 | Regenerated synthetic evidence, frozen semantics and full artifact checks |
| 4 front and CLI | b6b7927 | 7 | Ordered shared front, scoped coverage, explicit Runtime observations, English folded triage, bounded summary and --full |
| 5 possible providers | 9089e58 | 6 | Report-only positive provider hints and priority; unchanged Findings/gates |
| 6 acceptance | This record | — | Full suites, real saved SR reconciliation, disclosure and backup |

Follow-ups: `1d9a821` separates build/link records and retained receipts from current Runtime execution. `8b6aadc` migrates old presentation tests to the explicitly requested ordering and --full contract. `9a021fb` refreshes the final fixture/artifact references and rephrases archival terminology. No published history is rewritten.

## Environment reproduction and fix boundary

Two cache tests and the optional-attribute call-count test fail with an injected host ELF decoder. Decoder architecture/digest/version admission must remain before a function-evidence cache hit; it is part of cache identity. Cache restoration does not rerun ELF collectors. Tests now explicitly exclude the unrelated decoder while preserving their original zero-collector and 4/5-call assertions. Separate tests retain decoder identity admission.

A frozen EROFS test fails with a fake old extractor missing extraction options. The production path already rejects it; bounded feature admission is now shared with the real integration test. Both extract and no-preserve capabilities are required. Unsupported integration has a specific capability skip; no broad exception-to-skip handling or weaker extraction rule is introduced.

A frozen non-ARM test fails when relocation capture returns exit 1. Production still reports PARTIAL / RELOCATION_COLLECTION_INCOMPLETE. The wiring test now uses controlled readelf-shaped replies, and a dedicated negative test preserves fail-closed behavior. This removes an unjustified host-version assumption without claiming to explain the server's exact failure. Native metadata remains a PM prerequisite.

## Regression and fixture

| Mode | Run | SKIP events | Failures | Errors |
|---|---:|---:|---:|---:|
| Normal | 1235 | 16 | 0 | 0 |
| Optional tools restricted | 1235 | 28 | 0 | 0 |

Baseline 1209 -> 1235: **26 new test methods**. Every named skip is retained in VALIDATION.json. Unittest skip events include subtests; counts are reported directly rather than silently treating every subtest as a separate test method. A superseded attempt found four old UI expectations; these were migrated while retaining exact large-receipt equality, review notices and gate assertions. An intentionally interrupted attempt is not counted as PASS. All logs remain local.

The checked-in example has 54 Findings: 6 INCOMPATIBLE, 44 UNKNOWN, 2 COMPATIBLE, 2 NOT_APPLICABLE and 0 IDENTICAL. STATIC_REPORT objective/completion and execution are COMPLETE, overall coverage PARTIAL, compatibility INCOMPATIBLE and CI FAIL. A new replay preserves all frozen populations and key gaps. The example's full artifact digests, CRC and lengths are tested, including top-level/nested summary references. Repository CSV separators and Markdown whitespace are canonicalized and the ledger republished. Fixture target files are never executed.

## SR replay and top twenty — counts only

All **117891** original Finding rows are identical across all **twenty CSV columns**: no lost ID or changed status/reason/component/payload cells. INCOMPATIBLE remains **573** (572 removed exports, 1 data-size increase); confirmed-risk remains **91**. Both manifests are byte-identical. Of **82** prior CSVs, **81** are byte-identical; only intended triage.csv changes. Original reports are read-only and remain preserved.

Independent verification passes for **26369 packed members**, **134 gzip artifacts**, **36 plain artifacts**, CRC/SHA-256/length, unique IDs and streamed JSON/CSV equality. Replay wall time is about 342.35 seconds; peak process-tree RSS 3361083392 bytes. No fresh extraction or target execution.

Full triage: **752 libraries**, **91 confirmed risks**, **752 review groups**. Fifty-one confirmed-risk libraries have a POSSIBLE alternative for every observed association; one is NOT_OBSERVED_OR_UNVERIFIED. Seven hundred rows are review-only.

| Top-20 population | Before | After |
|---|---|---|
| Importer distribution | 14 at 173; 6 at 174 | 1 at 3; 13 at 173; 6 at 174 |
| Possible-alternative libraries | Not recorded | 19 |
| Unobserved/unverified alternative | Not recorded | 1, now rank 1 |
| Selected top-20 risk subtotal | 58 | 57 |
| Global confirmed risks | 91 | 91 |

Nineteen identities overlap between old/new top twenty. The subtotal changes because membership changes, not grading. Anonymous per-rank counts are in VALIDATION.json; no native identities are committed.

POSSIBLE is not VERIFIED. Matching type, visibility and symbol/version/default lookup are observed in another candidate object reached from the baseline consumer's existing DT_NEEDED contract. The bounded name graph can over-approximate ambiguous loader choices; actual path, process-root, namespace, preloading and binding are unproven. Absent evidence is not declared absence. Uncovered confirmed risks rank first, all-association possible alternatives next, review-only rows last; the original importer/risk ordering stays within each group. No resolver or compatibility gate is relaxed.

## Presentation, links and remaining scope

Actual SR Markdown and HTML have conclusions, incompatible evidence, folded triage, evidence gaps and next steps in order. Overall analysis coverage and observed export-inventory coverage are separate. Build/link records and retained receipts are not current Runtime executions. Default summary is **3026 bytes** with six major gaps and five risk previews; --full is **1437846 bytes** and equals the saved summary.

Relative Markdown navigation is checked in its intended layout. A real HQ demo projection physically generates the two future-only example links and passes the existing internal-anchor checker. **12** synthetic demo scenarios pass; **16** generated Markdown files pass T-MARKDOWN-CLEAN. This does not claim browser, package or device acceptance.

Compileall, whitespace and publication checks pass. The unchanged privacy scanner/allowlist has zero hits. Two archival lines say “hard link”; original wording remains in earlier commits and verified backups. All failed/interrupted evidence is retained. Current documentation is not unrestricted rollout or formal Runtime certification.

PM still needs to provide the native non-ARM tool/version/argv/exit/stderr evidence. No guessed production normalization was made. This task builds no release package, pushes nothing and leaves VERSION and both kits unchanged.
