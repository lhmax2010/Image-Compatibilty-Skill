# WP-21 correction acceptance

Analysis source: `a93bc30f48c5be18adf326a80009cb3c8b15a200`. VERSION remains 1.12.0-dev. Local commits only; no push, package, download, device contact or target execution. Historical REPORT.md and VALIDATION.json retain their original context; this report supersedes their private-import conclusion.

## Differential private imports

Only a candidate import not present in a complete same-path baseline emits GLIBC_PRIVATE_IMPORT_ADDED, UNKNOWN/MEDIUM. A normalized symbol/version identity is used; name suffixes and structured version records agree. Missing, ambiguous or incomplete baseline inventories do not establish an addition. Shared imports produce PRE_EXISTING CSV rows only. Runtime-source companions and conversion-module directories are exempt; source ownership is observed rather than inferred from a package name.

All 256 earlier private-import findings are withdrawn. Of those objects, 247 are exempt and 9 have pre-existing imports; 3 additional pre-existing rows were not formerly flagged. Total PRE_EXISTING rows: 12. New GLIBC_PRIVATE_IMPORT_ADDED findings: **0**, in both replay and fresh collection. No private-import absence claim is made for unmeasured inventories.

Every other prior Finding is unchanged across all twenty CSV columns: **117891 records**, with no unexpected ID loss or core change. This includes all 114043 pre-probe records. INCOMPATIBLE remains **573** (572 removed exports, 1 data-size increase), confirmed-risk **91**. Both replay manifests remain byte-identical. Of 82 prior CSVs, 74 are byte-identical; the eight changed reports are the private-import CSV and its dependent Finding/package/dependency/toolchain summaries, listed in CORRECTION_VALIDATION.json.

## Tests

| Mode | Run | PASS | SKIP | Failures / errors |
|---|---:|---:|---:|---:|
| Normal | 1209 | 1194 | 15 | 0 / 0 |
| Optional tools unavailable | 1209 | 1182 | 27 | 0 / 0 |
| Focused private-import tests | 14 | 14 | 0 | 0 / 0 |

Seven new tests in test_wp21_glibc.GlibcComponentTests cover new versus pre-existing imports, mixed/deduplicated import sets, conversion-directory exemptions, incomplete/missing/ambiguous baselines, structured version identity, and loader-source companion ownership. Existing source-companion and unknown-ownership tests now use a genuinely new import against a separate baseline. Permanent tests use fabricated data only. Compileall, whitespace, publication and unchanged privacy guards pass.

## Fresh collection and replay are separate contracts

The original flashing archives are still unavailable; their extraction path remains NOT_EXECUTED. Both saved, normalized SR Rootfs TAR inputs exist and match the previously verified identities. A full workflow run, **without --reuse**, used those TARs and the original engine configuration byte-for-byte. Inputs and configuration match again after collection. Budgets, workers and all guards are unchanged.

Fresh engine exit: **3**, report_status COMPLETE, with explicitly partial evidence; this is not a fully covered product compatibility result. Workflow wall time: **2972.095 s**, peak process-tree RSS **4845903872 bytes**. Phase 1: **504.701 s** of 1200, **695.299 s** remaining. All source/tool activity is host-side static analysis.

Replay totals 117891 Findings; fresh totals 121232. Their common core records are identical. Exact contract differences: fresh has 3041 DWARF_ABI_UNAVAILABLE UNKNOWN records and 301 EXIDX_CANTUNWIND_INCREASED UNKNOWN/INFO observations; replay instead has one aggregate DIMENSION_NOT_EXECUTED record. Manifest reuse does not repeat DWARF analysis. No missing UNKNOWN was resolved or declared compatible. All incompatible/confirmed-risk counts remain 573/91.

## What the four gaps actually mean

| Gap | Replay | Fresh | Cause and required evidence |
|---|---|---|---|
| PATH_INVENTORY_INCOMPLETE | 1912 process-root rows per closure probe, both sides combined | Same 1912 | The field exists and is false. The original job explicitly declares paths NOT_RESTORED on both sides. Fresh collection cannot override this declaration. This is not merely an old-schema gap. Each probe also has 4178 NOT_PROCESS_ROOT rows. |
| EXIDX_CONTENT_UNAVAILABLE | All 3045 pairs NOT_VERIFIED | 2894 COMPLETE, 151 NOT_VERIFIED | Legacy structure details lacked table-content records. Fresh reads the bytes. Remaining rows: 141 lack a table on one/both sides, 8 are unpaired, 2 have partial structure. Inner absent-table states are NOT_APPLICABLE, although the conservative comparison row remains NOT_VERIFIED. |
| DEBUG_PRODUCER_NOT_RECORDED | 3045 pairs NOT_EXECUTED | Same 3045 | Each side has only two debug-marked objects; both are DEBUG_ONLY. Their structure evidence is PARTIAL with ELF_DYNAMIC_UNTERMINATED / STRUCTURE_PARSE_MISMATCH, leaving no usable section inventory for the precollection producer path. All 3041 producer-source summaries per side are NOT_APPLICABLE; no valid producer was obtained. This is a real input/collector-route limitation in fresh mode, not just replay missing a field. It does not prove those debug files malformed. |
| Kernel configuration | 3 NOT_VERIFIED flag comparisons | Same 3 | Neither input contains a matching boot config. The underlying config observation is NOT_EXECUTED / KERNEL_CONFIG_UNAVAILABLE. No host or running-kernel identity is substituted. |

Fresh EXIDX inner evidence per side: baseline 2899 COMPLETE / 140 table-absent / 2 missing content from partial structures; candidate 2943 / 96 / 2. Each comparison adds four rows where that side has no object. The two fresh partial structures still receive the historical missing-content fallback label; it must not be interpreted as proof that fresh collection never ran.

## Run9 prerequisites

- Use complete, verified same-build root filesystems or properly assembled partitions; preserve their path inventory. Do not keep an unsupported paths-loss declaration and expect a closure verdict. Do not flip it solely to obtain a pass. Traversal errors and ambiguous providers still block evaluation. These remain conditional available-set closures, not observed loader bindings.
- Supply actual ARM ELF contents including the exception tables and run fresh collection. Manifest-only replay cannot reconstruct omitted table bytes. Absent tables and unpaired objects remain separate from measured table content.
- For build flags, provide matching, parseable embedded DW_AT_producer evidence. Supply same-build debuginfo for investigation, but **an external debuginfo RPM/root alone is not a supported producer fallback**: current debuginfo.roots augments function/debug-symbol evidence, not this build-flags collector. DEBUG_ONLY producer collection or an external-producer bridge needs a separately approved follow-up if run9 requires that coverage. Even valid producer strings may omit switches or differ between compilation units; those cases remain PARTIAL, never implicit disabled defaults.
- Include the partition containing the exact matching image kernel configuration, exposed at the recognized boot config location. Exactly one config is needed, with explicit values/not-set statements for the three compared keys. Multiple configs are ambiguous. A module comment alone cannot provide these flags, and a workstation or live device config is not a replacement.

## Integrity and retained evidence

Both reports pass independent ledger/SHA-256/CRC/length checks and streamed JSON-to-CSV equality for all twenty columns with unique IDs. Replay verifies 26369 packed members, 134 gzip artifacts and 36 plain artifacts; fresh verifies 34488 / 165 / 36. Detailed counts, input identity checks, timings and source identity are recorded in CORRECTION_VALIDATION.json. Raw native inputs, original reports, commands and logs remain local. Neither kit nor any existing compatibility, resource or Runtime gate changes.
