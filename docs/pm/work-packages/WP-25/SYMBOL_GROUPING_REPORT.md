# WP-25 item 7: per-symbol confirmed-risk summary

VERSION stays 1.12.0-dev; local commits only. No new Finding, CSV, exit rule or configuration field. No package, push, download, device contact or target execution.

## Counting rules

The preview groups by exact exported symbol text, including its version. Each row counts distinct provider files and unions the complete observed baseline importer-path sets after the existing per-provider self exclusion. It never sums baseline_importer_count and never treats the five example_importers in the CSV as the full set. Consumers sort descending, then provider files descending, then symbol text; at most five groups. File and consumer counts are not additive across symbols. Missing identities cannot establish a multi-provider union; the preview explicitly says it is not recorded. Non-removal incompatible observations use change wording rather than falsely claiming removal. All CSV writers and original Finding payloads keep their existing contract.

For unfinished reasons, a required-check instance is identified by coverage dimension, obligation interface and required-check ID. Repeated occurrences of that identity count once. When the full reason population cannot be attributed to individual checks, count only the distinct named execution/coverage check groups and label that unit explicitly. Objects are distinct literal inventory paths across either rootfs, not inode or unique-content counts. Repeated path obligations are deduplicated; no object count is shown when attribution is incomplete, ambiguous or repository paths lack global uniqueness. A missing count never becomes zero. Original coverage checks/statuses and unknown-evidence counts are unchanged.

## Tests

Ten new methods in `test_wp25_symbol_groups.py`:

| Test | Contract |
|---|---|
| test_equal_size_different_provider_sets_are_unioned_not_summed_or_maxed | Equal-size but different provider consumer sets produce their actual union; inputs unchanged |
| test_union_uses_full_importer_inventory_not_five_csv_examples | More than five consumers; complete inventory used; CSV projection unchanged |
| test_rank_by_consumers_then_provider_files_and_cap_at_five | Both ranking keys, deterministic ties and five-group limit |
| test_distinct_symbol_versions_are_not_merged | Preserve version identity |
| test_rendered_views_show_one_symbol_and_provider_count_with_escaping | Markdown, HTML and compact CLI share grouped wording and safe escaping |
| test_without_importer_identities_does_not_invent_a_multi_provider_union | Missing identities remain unmeasured |
| test_checks_deduplicate_by_obligation_and_objects_by_inventory_path | Distinct required checks, shared object path and no input mutation |
| test_unattributed_aggregate_omits_object_number_and_names_the_check_unit | Aggregate-only evidence uses named check groups, no invented object count |
| test_unknown_object_or_incomplete_accounting_never_becomes_a_zero_count | Exact attribution required; incomplete accounting omits counts |
| test_compact_preserves_count_units_and_stays_bounded | Count units survive compact rendering within 3.5 KiB |

Existing presentation assertions now expect a symbol group rather than one preview per provider file. Duplicate synthetic records still retain their original failure count. The separate CSV projection and all Finding invariants remain asserted. Synthetic red cases and the private forecast correction for compact symbol references are retained locally.

## Acceptance evidence

See SYMBOL_GROUPING_VALIDATION.json and the appended item 7 section of READABILITY_BEFORE_AFTER.md. Earlier item 6 snapshots and acceptance records remain unchanged. The prior native TypeError and ID investigations are not closed by this presentation task.

## Measured results

Both modes: 1297 tests, zero failures/errors; 16 normal and 28 restricted-tool skip events, including subtests. Ten new methods. All named reasons are in SYMBOL_GROUPING_VALIDATION.json. The normal and restricted suites exercise the same committed source with read-only projection and unchanged resource limits.

All 117981 old Findings agree across every decoded field, with no additions or lost IDs. INCOMPATIBLE 573 / confirmed-risk records 91; all 84 prior CSVs and both manifests are byte-identical. Analysis exit remains 1. Original execution/coverage/check/CI states agree. Full artifact digest, CRC and size checks and twenty-column JSON/CSV reconciliation pass.

The 91 records comprise eight exact symbols across 52 distinct provider files. Top five provider-file/consumer counts: 49/173, 12/13, 1/3, 6/2, 1/2. Independently reconstructed complete importer sets agree with every stored per-provider count; in this SR population every provider for a symbol has the same consumer set. The synthetic differing-set case proves union behavior instead of relying on that coincidence.

| Static reason | Affected required-check instances | Distinct inventory object paths |
|---|---:|---:|
| FILESYSTEM_EVIDENCE_MISSING | 17494 | 17494 |
| GNU_UNIQUE_DROPPED | 4288 | 293 |
| DWARF_EVIDENCE_MISSING | 3023 | 3023 |
| COMMANDS_EVIDENCE_MISSING | 990 | 990 |

Those four rows have a separate streaming audit using check-ID predicates and inventory path sets. CONTRACT_UNVERIFIED is reported as four affected named check groups; no exact required-check or object total is claimed. Logical package identities and filtered reference occurrences do not provide full path/check attribution. Gap occurrences remain overlapping internal data, not a displayed total. Static UNKNOWN Findings remain 13325; runtime-only exclusions stay as in item 6.

Actual compact CLI: **3514 bytes including newline**; --full equals the saved summary. The full Markdown assessment is 4024 bytes including its collapsed reference body; with that body replaced by its collapsed marker it is 3240 bytes. These measurements distinguish visible assessment content from hidden reference details. The CLI and expanded assessment remain within approximately 3.5 KiB.

Compileall, document versions/links, diff, publication and unchanged privacy checks are recorded separately before the evidence commit. Both kits are unchanged. All raw identities, reports, logs and verified backup bundles remain local. No package or push.
