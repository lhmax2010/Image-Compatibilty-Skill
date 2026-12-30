# WP-25 local acceptance

VERSION remains 1.12.0-dev. No push, package, external download, device contact or target execution. WP-24 remains deferred.

| Item | Commit | Result |
|---|---|---|
| 0 preserved design | 7574671 | Original bytes and SHA-256 verified |
| 1 static first-screen grouping | 8fecb44 | Existing outcomes only; six synthetic tests |
| 2 code locations | 77d39cf; c8d36c0; ce495b3 | Eight synthetic tests; messages/locals/source lines omitted, public diagnostics retained |
| 3 prelink deduplication | ee91180 | Two new synthetic tests; old performance record unchanged, security duplicate removed |
| 4 intermittent assembled failure | Final evidence record | NOT_REPRODUCED; no speculative product fix |
| 5 ID audit | e58ff34 | Four tests; algorithm/call sites unchanged historically; native two-record cause still NOT_VERIFIED |

## Final gates

Both modes: 1278 run, zero failures and errors; normal 16 skip events, restricted tools 28. Twenty new methods. All named skips and subtest contexts are recorded in VALIDATION.json. Source gate timings: 126.317 / 117.003 seconds.

An earlier suite exposed over-redaction of public CLI reason codes and static hints. Production diagnostics were corrected; integrity and input-gate assertions were retained. Its nine failure events and one cascading error are preserved as superseded evidence. An initial diagnostic used the wrong evidence root; its failed outputs were retained before the read-only reference projection was corrected. No integrity check was bypassed. One own superseded replay was interrupted and retained.

## SR reconciliation

117981 original Findings retained, no added/lost IDs and no decoded field changes. All twenty CSV fields and all 84 CSV files are byte-identical; both manifests are byte-identical. INCOMPATIBLE 573 and confirmed-risk 91 unchanged. Independent checks pass for 26369 packed members, 134 gzip artifacts and 38 plain artifacts, plus streamed JSON/CSV equality and unique IDs.

This SR input contains no PRELINK_REMOVED/PRELINK_ADDED Findings: removed count zero. Deduplication is demonstrated synthetically. The PM-reported native population was 436 objects with 872 duplicate observations; a corresponding single-direction native rerun should retain 436 performance observations, but that native rerun is not claimed performed here. For a two-direction change, retain the existing removal record; the CSV preserves both directions.

## First-screen reconciliation

Proven failures 573; importer-evidenced confirmed risks 91. Cannot determine: 13325 evidence-requiring UNKNOWN Findings and 51900 required-gap occurrences, explicitly overlapping populations. Checked without issues: 5223 COMPATIBLE and 65 IDENTICAL COMPLETE coverage obligations. Reference observations: 76959, including non-risk observation rows as well as reference UNKNOWN Findings. These different units must not be summed into one verdict total.

Actual default summary: 3533 bytes including newline. Markdown and HTML place Replacement assessment (static) immediately below conclusions, before incompatible details. Reference observations are collapsed; examples are limited to five; full counts and evidence needs remain in the summary. Runtime behavior and external contracts remain unverified. No goal field, exit policy or Finding grading was added.

## Intermittent TypeError investigation

Actual SR payload sample: 16 objects per side. Empty shared ELF cache: 30 collector calls and two valid content reuses; hot cache: zero collector calls and 32 cache hits. Two-worker barrier interleaving also completes cold/hot. Two processes with one worker each preserve the two-worker aggregate ceiling and complete both cold/hot shared-cache phases.

One-second budgets reach named ANALYSIS_STAGE_TIMEOUT degradation without TypeError. Separate codegen phases decode sixteen pairs cold and hot; tiny budget defers four pairs. These are host disassembly observations only, not target execution.

Full saved SR data (3041 objects per side): original path-incomplete and diagnostic path-complete branches each run cold/warm. In the complete branch, available-set closures verify 2918 objects per side with 121 incomplete; C++/unwinder probes complete 1860 rows combined across both sides. The path-complete flag is a diagnostic override, not evidence that the source image is complete. Application caches are cleared; the host OS page cache is not flushed.

Static review covers 38 changed scripts / 401 membership expressions since the 1.11.0 source through run9, expanded to 163 current scripts / 1348 membership expressions. No confirmed function-as-container data flow was found. Callback and cache boundaries were reviewed. No guessed fix was made. The native first-run failure remains NOT_REPRODUCED; use the new sanitized frames on run10. The copied rootfs TAR samples are not acceptance of original SR flashing TAR/EXT preparation.

## ID investigation and native limits

See ID_AUDIT.md. Seven relevant function ASTs are unchanged between 1.11.0 and the run9 baseline. WP-23 pairing is later than that baseline. A 129-Finding real-SR sample cold/hot comparison has zero ID or decoded-field differences. Evidence changes are a demonstrated ID-change mechanism, not proof of the native two-record cause. Do not infer collection nondeterminism without their decoded preimage differences.

The PM reports the successful native assembled retry as 5569 incompatible / 352 confirmed risks, 5417 / 5407 ELF and 99.96% coverage, with empty budget-reason counters. These are PM observations, not local acceptance data. Still needed: run10 code locations, and per-field differences or hashes for the two native run8/run9 records.

Both kits are unchanged. Compileall, diff, current-document/link, publication and unchanged privacy checks pass. Only counts and synthetic fixture content are committed; raw diagnostics, inputs, source identities and full reports remain local.

## Item 6 follow-up

The first-screen reconciliation above records the earlier baseline, not the current presentation. See [readability acceptance](READABILITY_REPORT.md), [complete count-only before/after sections](READABILITY_BEFORE_AFTER.md) and [measured validation](READABILITY_VALIDATION.json) for the supplemental change. Original Finding data and prior evidence are preserved; the runtime-only gap exclusions affect presentation only.

## Item 7 follow-up

The confirmed preview now groups exact symbols and unions observed consumer sets across providers. See [symbol-group acceptance](SYMBOL_GROUPING_REPORT.md), [validation](SYMBOL_GROUPING_VALIDATION.json) and the appended section in [the count-only snapshots](READABILITY_BEFORE_AFTER.md). Earlier records remain historical acceptance of their own source.
