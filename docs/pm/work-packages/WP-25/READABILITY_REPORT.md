# WP-25 item 6: first-screen readability

Local development only; VERSION remains 1.12.0-dev. No new Finding, configuration field, exit rule, package or push. No device contact or target execution.

## Presentation changes

Confirmed examples reuse the existing confirmed-risk projection used by triage, with library, symbol and observed baseline in-image consumer count. Sort by consumers descending and stable name/ID ties; retain five. Incompatible records without observed consumers are counts by reason only. This does not validate actual binding or external consumers. Existing triage rankings and CSV bytes are preserved.

Unfinished static checks and evidence-requiring UNKNOWN Findings are separate lists, each sorted by its own count descending with reason-code ties. Omit the overlapping gap-occurrence total. The internal gap count remains auditable in the saved summary and is not a unique object count.

The concrete request table is `compat/assessment_reasons.py`: matching debuginfo for DWARF layouts, matching kernel configuration when not recorded, target loader configuration and provider inventories for resolution gaps, and owner-reviewed contracts for contract gaps. Unmapped reasons point to the actual named check; no guessed diagnosis or generic evidence instruction. Markdown/HTML and the compact CLI share these rules. Long names are explicitly shortened; consumer counts remain visible and complete names are in the existing confirmed-risk CSV.

Runtime-only presentation exclusions are exactly BEHAVIOR_NOT_VERIFIED and RUNTIME_EVIDENCE_MISSING. They are not removed from execution, coverage, CI or Finding data. COMPILER_RUNTIME_EVIDENCE_MISSING and embedded-runtime observations are static evidence questions and are not excluded by a word-matching heuristic. Runtime behavior and external contracts remain unverified.

## Synthetic regressions

The test module is `test_wp25_readability.py`:

| Test | Contract |
|---|---|
| test_named_confirmed_examples_sorted_by_consumers_unconsumed_counts_only | Names and consumer count; descending rank; no unconsumed examples; input unchanged |
| test_gap_and_unknown_populations_each_sort_by_count | Independent descending sorts; separate UNKNOWN line; no overlapping total |
| test_runtime_only_reasons_excluded_but_static_runtime_evidence_retained | Exact runtime-only exclusions; static compiler evidence retained; original state unchanged |
| test_concrete_requests_and_unknown_named_check_fallback | Central concrete requests and named-check fallback |
| test_escaping_and_long_names_keep_consumer_count | HTML escaping, Markdown readability and visible count suffix |
| test_compact_populated_view_bounded_with_names_and_separate_unknowns | Named compact examples, separate UNKNOWNs, 3.5-KiB budget |
| test_compact_wide_values_keep_count_suffix_and_budget | Unicode and long fields stay bounded without hiding counts |
| test_compact_keeps_empty_export_statistics_without_claiming_coverage | Preserve old empty-inventory statistics and null coverage |
| test_report_preview_uses_existing_confirmed_csv_rows_without_reordering_csv | Report projection agrees with the existing risk CSV |

## Evidence

See READABILITY_BEFORE_AFTER.md for complete count-only snapshots, and READABILITY_VALIDATION.json for measured gates. Private inputs, full reports, logs and verified backups stay local. The earlier TypeError root cause and two native ID causes remain NOT_VERIFIED; this presentation change does not close them.

## Measured acceptance

Both final modes: 1287 run, zero failures/errors, with 16 normal and 28 restricted-tool skip events (including subtests). Nine new methods. Named skip reasons are recorded in READABILITY_VALIDATION.json. A first normal attempt found one compact-summary regression (1286 run, one error): existing empty-export statistics had been omitted. Restore the old fields, retain the old assertion, add a permanent regression and rerun both full modes. The failed attempt remains local.

All 117981 original Findings match across every decoded field; no added/lost IDs. All 84 prior CSVs and both manifests are byte-identical. INCOMPATIBLE 573, confirmed-risk 91. Independent verification covers twenty JSON/CSV columns, unique IDs, 26369 packed members, 134 gzip artifacts and 38 plain artifacts, with digest, CRC and length checks.

There are 482 incompatible records without observed baseline consumers: 481 EXPORT_REMOVED and one DATA_SIZE_INCREASED. The five displayed confirmed examples each have 173 observed baseline consumers. UNKNOWNs requiring static evidence remain 13325. The separate unfinished-check list now starts with FILESYSTEM_EVIDENCE_MISSING, GNU_UNIQUE_DROPPED, CONTRACT_UNVERIFIED, DWARF_EVIDENCE_MISSING and COMMANDS_EVIDENCE_MISSING. UNKNOWNs start with CONTRACT_UNVERIFIED, GNU_UNIQUE_DROPPED, RELRO_REDUCED, DT_NEEDED_CHANGED and EMBEDDED_CXX_RUNTIME_CHANGED.

Runtime-only gaps excluded from the presentation: BEHAVIOR_NOT_VERIFIED 20746 and RUNTIME_EVIDENCE_MISSING 24. The remaining internal static gap occurrences are 31130, not unique objects and not displayed as a total. Checked-without-issues stays 5223 COMPATIBLE / 65 IDENTICAL COMPLETE obligations; reference observations stay 76959. Original execution/coverage status, check details, exit data and CI gate agree exactly.

Actual final CLI output is 3477 bytes including newline, preserves existing export statistics and five named risk examples, and --full equals the saved summary. Report generation was at the first implementation commit; the only subsequent function change restores compact CLI statistics. AST comparison confirms report-generation functions and the reason table are identical; final CLI and full suites exercise the final implementation. No repeated extraction or altered native input was used.

Both kits are unchanged. This is static presentation acceptance, not Runtime or product compatibility certification.
