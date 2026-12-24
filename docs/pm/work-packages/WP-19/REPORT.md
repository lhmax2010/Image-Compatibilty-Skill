# B-group local acceptance

Local engineering validation only. VERSION is 1.11.0-dev. All changes are local main commits; nothing was pushed or packaged. The predecessor rc1 task had already stopped before packaging; its evidence remains untouched. No downloads, device contact, target execution, changed kit, increased limit or weakened guard.

## Requirement delivery

All nine requested implementations and their regression gates completed. All nine matrix rows changed from DEFERRED_POST_DEMO to PARTIAL; all 114 identifiers and other row statuses remain intact. No item required a grading change or new input. PARTIAL is intentional and is not full requirement or product certification.

| Requirement | Local commit(s) | Design | Exact primary test |
|---|---|---|---|
| X01-06 | 3aeb392 | Specialist referrals remain EXTERNAL_REFERRAL / NOT_VERIFIED even with success-like source receipts. | `tests/test_external_referral.py::ReferralTests.test_x01_06_all_specialties_are_external_even_with_success_receipts` |
| X02-05 | 3229970 | Exact, expiring image-pinned owner exception annotations; preserve raw Findings and CI grading. | `tests/test_exception_review.py::ExceptionTests.test_x02_05_exact_approval_preserves_original_finding_and_gate` |
| C07-07 | d7c0163 | Separate public export contracts, imports, internal differences, type counts and explicit coverage gaps. | `tests/test_symbol_views.py::SymbolViewTests.test_c07_07_separate_views_reuse_a_tables_and_preserve_original_findings` |
| C05-04 | e7d4c26 | Three-level measured deltas/ratios, zero-baseline N/A, interval union and evidenced unique-file accounting. | `tests/test_resource_levels.py::LevelTests.test_c05_04_three_levels_exact_unions_hardlinks_and_ratios` |
| C03-03 | e652c97 + 0fd4295 | Original permission/owner/special-bit observations, virtual-image link resolution and explicit original-link uncertainty. | `tests/test_filesystem_metadata.py::MetadataTests.test_c03_03_modes_owners_and_all_special_bits_are_separate_observations` |
| C09-06 | cb67c96 | Two available-set graphs, changed edges, missing/ambiguous items and potential direct/transitive reachability. | `tests/test_dependency_graph.py::GraphTests.test_c09_06_both_graphs_changed_missing_and_transitive_impacts_keep_assumptions` |
| C02-03 | a260829 | RPM declarations, versions, file/rich/weak contracts and recorded runtime/script flags, separated archive/installed scope. | `tests/test_rpm_contracts.py::ContractTests.test_c02_03_header_contracts_include_versions_files_rich_weak_and_script_phase` |
| C03-05 | e4cc6b7 + 8aa0732 | Non-ELF candidate classes and potential startup/permission/search/plugin impacts; unmatched archives remain UNKNOWN. | `tests/test_nonelf_views.py::NonelfTests.test_c03_05_nonelf_classes_and_potential_startup_permission_loader_plugin_changes` |
| C14-01 | 24a2d35 | Observed compiler-marker edge quadrants plus UNKNOWN, evidence grades and distinct related Finding counts; Runtime unverified. | `tests/test_toolchain_matrix.py::MatrixTests.test_c14_01_four_static_quadrants_count_edges_findings_and_evidence_without_runtime` |

Common integrity integration: `353fa78` registers all 19 exact observation CSV names for existing reuse SHA/length checks. `test_observation_integrity.py` covers corruption of every new family and legacy-report reuse.

## Full-suite evidence

Each requirement was committed only after both full-suite modes passed. TEST_COUNTS.json records per-step counts, source read-only/unchanged proof and private-log hashes. The final source suite adds 44 tests to the 1,024-test baseline.

| Gate | Run per mode | Normal PASS / SKIP | Restricted PASS / SKIP | Failures / errors |
|---|---:|---:|---:|---:|
| X01-06 | 1028 | 1013 / 15 | 1001 / 27 | 0 / 0 |
| X02-05 | 1032 | 1017 / 15 | 1005 / 27 | 0 / 0 |
| C07-07 | 1038 | 1023 / 15 | 1011 / 27 | 0 / 0 |
| C05-04 | 1043 | 1028 / 15 | 1016 / 27 | 0 / 0 |
| C03-03 | 1048 | 1033 / 15 | 1021 / 27 | 0 / 0 |
| C09-06 | 1051 | 1036 / 15 | 1024 / 27 | 0 / 0 |
| C02-03 | 1055 | 1040 / 15 | 1028 / 27 | 0 / 0 |
| C03-05 | 1058 | 1043 / 15 | 1031 / 27 | 0 / 0 |
| C14-01 | 1064 | 1049 / 15 | 1037 / 27 | 0 / 0 |
| 10-c03meta follow-up | 1065 | 1050 / 15 | 1038 / 27 | 0 / 0 |
| 11-c14 follow-up | 1067 | 1052 / 15 | 1040 / 27 | 0 / 0 |
| 12-c03class follow-up | 1068 | 1053 / 15 | 1041 / 27 | 0 / 0 |
| 12-c03class follow-up | 1068 | 1053 / 15 | 1041 / 27 | 0 / 0 |

Development failures and explicit red/green boundary regressions were repaired and retained privately. The final modes are 1,068 run: normal 1,053 PASS / 15 named SKIP, restricted 1,041 PASS / 27 named SKIP, both zero failures/errors. Restricted mode removes bubblewrap and LLVM demangler discovery through the existing acceptance harness. All test outputs/cache/tmp mounts stayed in task-owned workspace directories. Disposable full-suite trees were removed after validation; logs and identity receipts remain.

## Saved-input SR replay

The completed replay uses saved B1-W5 manifests with the same static configuration and existing host-only tool projection. No fresh extraction or target execution. Compare against the accepted pre-change A-group manifest-reuse report, rather than mixing fresh and reuse scopes.

| Check | Accepted control | Current replay | Result |
|---|---:|---:|---|
| Finding total | 114043 | 114043 | Identical ID/status/reason/component sets |
| INCOMPATIBLE | 573 | 573 | 572 EXPORT_REMOVED + 1 DATA_SIZE_INCREASED |
| Confirmed risk | 91 | 91 | Same CSV and importer evidence |
| Existing CSVs | 51 | 51 | All byte-identical: 49 root + 2 nested |
| Original quantitative sections | 34 | 34 | All unchanged |

Both manifests and findings.csv are byte-identical to the fixed control. JSON–CSV reconciliation checks every original Finding across all 20 columns, unique IDs, and all ledger artifacts: 26,398 gzip CRC/SHA/length checks plus 24 plain-file SHA/length checks. The ledger pointer is also verified. All passed.

Fresh-to-reuse contract remains unchanged: fresh input has 117,083 Findings; reuse has 114,043. Reuse omits 3,041 prior DWARF_ABI_UNAVAILABLE UNKNOWN rows and adds one DIMENSION_NOT_EXECUTED limitation. These were not resolved or made compatible by this task.

Local replay observation: 303.36 wall seconds; 3253328 KiB peak RSS; exit 1. This is not a controlled performance comparison with earlier runs.

## New output counts

All 19 new CSVs are linked in summary.md and reflected in run-summary.json observation_reports without SQLite. The declared counts equal independent row counts: 1,218,206 total observation rows. These rows are separate from Findings and never change headline compatibility, CI or Runtime status.

| CSV | Rows |
|---|---:|
| dependency-edge-changes.csv | 1923 |
| dependency-edges.csv | 39701 |
| dependency-impact.csv | 89093 |
| dependency-missing.csv | 3258 |
| export-compatibility-observations.csv | 101847 |
| external-referrals.csv | 56 |
| filesystem-metadata-observations.csv | 17669 |
| hardlink-groups.csv | 0 |
| import-requirements.csv | 711018 |
| internal-symbol-differences.csv | 12533 |
| nonelf-change-observations.csv | 9444 |
| resource-level-deltas.csv | 18028 |
| rpm-contract-declarations.csv | 79856 |
| rpm-contract-differences.csv | 2000 |
| static-toolchain-edges.csv | 79402 |
| static-toolchain-matrix.csv | 20 |
| symbol-type-statistics.csv | 46281 |
| symbol-view-gaps.csv | 6077 |
| waiver-observations.csv | 0 |

Zero waiver rows means NOT_REQUESTED; zero hardlink-group rows means legacy evidence does not establish original link topology, not a successful no-hardlinks test. Replay uses existing data; the new bounded companion/header facts are fixture-verified for future fresh collections. Available archives are not an installed rootfs.

## Boundaries and PM items

- No current item remains stopped. There are no unexplained SR differences and no request to change grading, limits, guards, workers or kits.
- Specialist testing remains an external referral. Unsigned owner annotations do not authenticate an approver or authorize execution, and never suppress original Findings.
- Missing original mode/ownership/identity, stripped tables and incomplete legacy headers remain UNKNOWN; resource totals remain scoped measured subtotals, not container size or Runtime RSS.
- Graph reachability is potential available-set reachability. Actual Loader search, namespace, secure context and dynamic binding remain unverified.
- Compiler markers are static observations, not complete authenticated build provenance. All four-quadrant Runtime cells remain NOT_VERIFIED.
- SR original TAR/EXT4 validation remains NOT_EXECUTED with unavailable originals and no download, inherited from the prior task. Resuming it needs separately supplied original inputs/authorization.
- An initial replay was interrupted at REPORT to correct only the new archive-member observation scope. Its unsealed output and stop note remain private and are excluded from acceptance. The final complete replay is the only accepted run.
- The predecessor packaging privacy STOP remains preserved; this local task does not certify or resume that publication attempt. No push or release is authorized by these local results.

Raw reports, native inputs and logs remain private. Only this count-only evidence is committed. Functional code/test/kit identities are fixed at `8aa0732`; the final acceptance commit changes documentation only.

Stopped-attempt cleanup removed 26,369 files (223,965,612 bytes) only after matching their SHA256 to the independently verified final ledger. Unique evidence, nested CSV reports, stop notes and raw logs were preserved. No historical input/report or other project data was deleted.
