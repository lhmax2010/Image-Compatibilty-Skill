# Third local candidate: plan integration and demo evidence

## Implementation and scope

The revised demo scope is implemented without device access. `compat.verification_plan` derives bounded, paged plans for ISA, RELR, TEXTREL, indirect resolvers, COPY data, lost default versions and dynamic-loading hints. Plans pin static object bytes and declared input identity, but do not attest a device. Fresh plans are PLAN_ONLY / NOT_EXECUTED; potential risk is separate from static compatibility. The standalone verification-plan CLI has bounded, no-follow JSON reads and rejects overlapping inputs/outputs.

Explicit admit/execute delegates to the existing frozen Runtime workflow and its owner authorization. A reviewed binding must identify the plan, actual object bytes, frozen artifact and matching release. No static rebuild is performed. Configuration alone cannot dispatch a controller. No dispatch was attempted here.

Result ingestion preserves raw receipt/review bytes in a new directory and writes only a separate observation. A controller cleanup string is insufficient. Explicit owner review must bind the independent proof, attempt, image/profile, artifact, PID/starttime, cgroup, observed running membership and empty/released boundary. Even a reviewed REPRODUCED / NOT_REPRODUCED observation leaves formal compatibility UNKNOWN. These are explicit reviewed-import trust conditions, not cryptographic authenticity or a new trusted device supervisor. Existing SDB formal gates remain unchanged.

SQLite plans reference original Finding IDs through a checked association table. Missing referenced findings fail indexing rather than being discarded. Independent CSVs do not require enhanced indexing. Original static payloads are never rewritten by observation ingestion.

## Reproduce-first controls

- Nine `test_verification_plan` controls cover stable identity, rule families, budgets, default-off dispatch, forged receipts, incomplete cleanup, explicit reviewed proof, CLI retention and SQLite references.
- `test_verdict_render.StructuredRiskHeadlineTests` first reproduced a misleading export-only headline with a confirmed new page-contract failure. Now the three admitted structural rules are separately counted and visible as static contract failures; export/importer counts retain their prior definition. Old export-only cases are unchanged; UNKNOWN, test-scoped and unrelated origins do not gain confirmation.
- `test_image_evidence` reproduces includes through confined directory aliases and preserves operator-attested cache facts. Image observations cannot overwrite operator process evidence or grant process-context credit.
- `test_build_evidence` bounds version previews, retaining a full-set identity so truncated display cannot hide differences. Cache revision 3 invalidates old collector detail; inventory revision remains 15 and report schema 1.4 remains additive.
- Actual host LLVM decoding of a four-byte ARM integer-division fixture first failed under a restrictive v7 decoding profile. The decoder now uses a broad documented ARM/Thumb decoding model separately from target capability; the same bytes decode to the expected instruction. The original stripped Thumb control still decodes fourteen bytes with zero failures, retaining forty-eight unattributed bytes and PARTIAL status. No target code executes.

## Demonstrations

The first nine packaged scenarios are retained. Three additions are deterministic: (1) actual host-built ELF with changed segment geometry and RELR/TEXTREL facts, (2) declared versus observed toolchain discrepancy, (3) a genuine synthetic ARM ELF plus explicitly recorded synthetic decoder evidence producing UNKNOWN ISA candidates and NOT_EXECUTED plans. The third scenario is not labeled real decoder execution; a separate actual LLVM byte-reading control supports its instruction fixture. No target binaries run in any demo.

The independent pre-package demo run passed 12 scenarios and 14 Markdown-cleanliness surfaces. The final fixed-commit builder repeats them in each unpacked package. `test_structured_demo` also checks the ARM fixture through real readelf without executing it.

## Coverage and unchanged evidence

All 114 mandatory identifiers have concrete source/test or deferred/optional reasons: 77 PARTIAL, 30 DEFERRED_POST_DEMO, 7 OPTIONAL. This is capability mapping, not a count of fully certified requirements. Count-only kit revision 2 reads the bounded summary only and filters raw names/paths. It includes structural, relocation, ARM, toolchain, function provenance/bytes, RootFS, loader and plan counters.

Original linking grades are retained: image cache/config facts do not establish namespace, secure execution, environment, hardware or runtime loading. Confirmed UNKNOWN-to-COMPATIBLE reductions from these facts: zero. Native before/after requirement attribution needs the server dataset and matching process evidence; none is invented locally. Host synthetic performance does not establish the native eight-GiB/hour budget. Dynamic-load imports add attributable observations, not discovered runtime provider paths.

## Held publication and remaining acceptance

The root checkout, old archives and historical native reports are unchanged. Development commits and candidates remain local until the separate final 1.8.0 baseline is authorized and integrated. No final 1.9.0 VERSION or target execution is authorized. Native data, full resource evidence and independent target execution remain NOT_VERIFIED / NOT_EXECUTED. Final source and unpacked acceptance counts, hashes, sizes and reconciliation are recorded with the candidate, not inherited from older checkpoints.

## Fixed source checkpoint

Before the version/docs-only seal, commit 03a483a21fd0dffa258f7a05173943fb66e2b3e4 passes 757 source tests: 744 PASS, 13 named SKIP, zero failures/errors, 68.89 seconds wall and 314056 KiB peak RSS. The identical immutable snapshot on restricted PATH passes 757: 738 PASS, 19 SKIP, zero failures/errors, 66.77 seconds wall and 316612 KiB peak RSS. Source hash reconciliation passes. The initial new headline negative control had an overbroad assertion about test-scope counts; its correction explicitly preserves the pre-existing test-scope population. All failed and corrected logs remain private. Compileall, shell syntax, staged whitespace and small-file/credential checks pass. These source counts are not substituted for unpacked fixed-build acceptance.

A final count-only kit control reproduced omission of the two verdict populations from the compact handoff. The narrow reader now includes their numeric counters, retaining the name/path filter and bounded input. Existing test coverage includes populated export and self-consistency counters; no detector, receipt or finding payload changes. The first provisional package build is retained privately; the sealed candidate is rebuilt twice from the later fixed commit including this correction.
