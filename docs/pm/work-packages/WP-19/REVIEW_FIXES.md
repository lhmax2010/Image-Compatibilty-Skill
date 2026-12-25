# Local review corrections S1–S8

Continue from clean local main at the previous HTTP acceptance, retaining 1.11.0-dev. Each item has a failing defensive synthetic regression before its production correction. Raw logs, source identities and verified backups stay workspace-local. No package, push, target execution, device contact, external download, changed kit, weakened check or raised limit.

## Changes

- S1 normalizes absolute POSIX anchors, including repeated leading separators, into the image namespace and checks containment before probing and copying. Fixtures prevent outside-image probes; no host-root file is read. Direct and indirect TAR hard links remain supported within the image.
- S2 compares the unrounded verified/applicable ratio with the CI threshold. Display remains rounded: 20,000/20,001 displays 100.00 but fails minimum 100; minimum 99.99 passes.
- S3 propagates actual child CI failure to batch exit 1. A resource budget observation with child CI PASS remains exit 0. Existing incomplete-batch exit 3 keeps priority. An additional report-only counterexample was reproduced before the narrowing follow-up.
- S4 rejects a true export-inventory marker unless status is explicitly COMPLETE, including missing/UNKNOWN/PARTIAL/NOT_APPLICABLE status. No production completeness is inferred. Existing synthetic factories and fixture cases now specify consistent status; explicit contradictory-status fixtures remain rejected.
- S5 marks uncompressed TAR without its two end blocks PARTIAL / TAR_END_MARKER_MISSING. The reason reaches image collection, preparation and objective completion; release planning cannot attest completeness. Compressed-container acceptance is unchanged. One intermediate new test omitted report scope; its fixture was corrected without changing a guard.
- S6 checks release HTTPS redirects before following them and rejects downgrade before HTTP transport. HTTPS redirects and local streams retain their behavior. Tests mock transport and send no network request.
- S7 reproduces both requested cases plus a traversal variant. Permission failure previously yielded COMPLETE / 100% ELF coverage / CI PASS. Simulated bounded-readelf failure already yielded PARTIAL exports but still 100% ELF coverage / CI PASS. Missing header/traversal evidence and candidate-only failed collections now become UNKNOWN coverage obligations and PARTIAL completion. An explicit 100% ELF threshold fails; healthy candidate-only additions keep the existing directional behavior. Original Finding IDs/verdicts and the default UNKNOWN policy are unchanged.
- S8 blocks statically rejected inputs in plan, including bare EXT, empty/unrecognized files and OCI layouts. Runtime format explanations are shared, with identical reason codes and the existing bounded summary rendering. Valid directories and compressed TAR candidates remain ready to attempt. Plan does not extract or modify inputs. Runtime-dependent extraction/tool failures still need the run receipt.

## Regression

Final source suites run 1,124 each, 19 above the 1,105 baseline: normal 1,109 PASS / 15 SKIP; optional-tools-restricted 1,097 PASS / 27 SKIP; both zero failures/errors. The preliminary full suite found old synthetic true-without-status inventories. Production validation was retained, and only the invalid generators/cases were corrected; the fixture-dependent cases run successfully in both final modes.

All names in the test map belong to ReviewSafetyTests in test_review_safety.py. Workspace-local red/green histories are retained for all eight items, including the report-only S3 and traversal S7 counterexamples. Real target Runtime is unverified.

## Per-item commits and regression names

### S1 — `15841fc`

- `test_s1_absolute_multislash_symlinks_resolve_inside_image`
- `test_s1_tar_link_resolution_cannot_follow_multislash_alias_outside`
- `test_s1_tar_absolute_hardlink_targets_remain_root_relative`

### S2 — `b3f34c3`

- `test_s2_rounded_full_display_cannot_pass_incomplete_hundred_percent_gate`

### S3 — `91a7dc2`, `382a95d`

- `test_s3_batch_preserves_completed_child_resource_gate_failure`
- `test_s3_report_only_budget_violation_does_not_invent_child_ci_failure`

### S4 — `5794f08`, `fe008b7`

- `test_s4_complete_export_marker_rejects_contradictory_inventory_status`

### S5 — `139c90a`

- `test_s5_unterminated_raw_tar_carries_partial_inventory_and_reason`
- `test_s5_complete_raw_and_compressed_tar_behavior_is_unchanged`
- `test_s5_preparation_and_release_plan_do_not_complete_missing_tar_ending`

### S6 — `f3b611e`

- `test_s6_https_downgrade_is_rejected_before_plaintext_transport`
- `test_s6_verified_https_redirect_and_local_stream_remain_available`

### S7 — `b34498f`

- `test_s7_candidate_permission_gap_cannot_earn_complete_or_full_elf_credit`
- `test_s7_candidate_output_limit_gap_cannot_earn_full_elf_credit`
- `test_s7_healthy_candidate_only_elf_does_not_change_directional_gate`
- `test_s7_candidate_traversal_permission_gap_cannot_earn_full_elf_credit`

### S8 — `d61d902`

- `test_s8_plan_blocks_bare_ext_with_the_run_reason`
- `test_s8_supported_local_sources_are_still_ready_without_extraction`
- `test_s8_other_known_rejections_and_compressed_tar_admission_agree`

## Saved-input SR replay and independent acceptance

Accepted previous saved-input control and this manifest-reuse replay contain 114,043 findings, 573 INCOMPATIBLE (572 EXPORT_REMOVED and 1 DATA_SIZE_INCREASED), and 91 confirmed-risk. All 70 existing CSVs and both compressed manifests are byte-identical. Full core record sets (ID/status/reason/component) are equal, with zero missing, added or changed core records. Protected quantitative summary sections are equal; installed inventory remains 1,248 per side and RPM state differences are zero. Control inputs and source/kit identities remained unchanged.

Independent verification passed every ledger artifact: 26,398 compressed artifacts with SHA-256, compressed/uncompressed lengths and CRC, and 24 plain artifacts with SHA-256. All 20 Finding CSV columns agree row-for-row with streamed results JSON; IDs are unique. The integrity-ledger pointer was also verified.

This is reuse-to-reuse comparison, without fresh extraction or target execution. Manifest reuse does not rerun DWARF ABI analysis: prior per-object DWARF UNKNOWN records are not carried, and the dimension remains DIMENSION_NOT_EXECUTED. No records are described as resolved or compatible on that basis. Native HTTP transport, device Runtime and a fresh TAR extraction are outside this acceptance.

## Checks and retained evidence

Both source modes have zero failures/errors. Normal: 1,124 run, 1,109 PASS and 15 SKIP. Restricted optional tools: 1,124 run, 1,097 PASS and 27 SKIP. Compileall, whitespace and publication checks pass. Privacy uses the existing scanner and unchanged whitelist, with zero hits. Raw red/green logs, full-suite logs, source identities, resource observations, independent reconciliation and verified backup bundles stay workspace-local.

No package or upload; VERSION remains 1.11.0-dev, kits unchanged, no device contact or target execution. No resource budget, blocking condition, finding verdict or default unknown policy was relaxed.
