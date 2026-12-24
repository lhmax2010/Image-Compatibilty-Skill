# WP-18 group A local acceptance

Status: local implementation and manifest-reuse regression PASS. VERSION remains 1.11.0-dev. Original raw-TAR validation remains PAUSED, not completed. No package, push, device contact or target-program execution.

## Pause and preserved state

The original native validation was already blocked at ORIGINAL_INPUT_ADMISSION: the matching original TAR pair was unavailable. At the owner switch there were zero active owned native processes and zero tracked uncommitted edits; zero processes needed stopping and no WIP commit was necessary. Preserve blocker commit `436017249f565f6f26505a0d4090fecb9ac86693`, SR_NATIVE.md and all existing local evidence. No archive was substituted, manually extracted or deleted. This group uses the separately authorized saved B1-W5 manifest replay only.

Verified workspace-local backups preserve the initial state and each code checkpoint, including the unpublished pre-correction symbol-inventory commit. All logs, caches and temporary output remain local. Existing kits, old packages, limits and Finding grading remain unchanged.

## Requirement-to-test mapping

Read the six original mandatory v1.1 clauses. Each matrix row changes DEFERRED_POST_DEMO to PARTIAL; no other deferred item is promoted. Paths below are relative to the skill root.

| Requirement | Additions | Primary permanent test | Remaining boundary |
| --- | --- | --- | --- |
| C04-02 | All nine identity fields, explicit field status/source, Build ID, corrupt/truncated/unsupported records | tests/test_wp18_c04.py::C04Tests.test_c04_02_all_identity_fields_and_failures_are_recorded | Missing/conflicting evidence stays UNKNOWN; no certification from identity alone |
| C04-03 | Decoded PT_INTERP; DSO, PIE, ordinary/static executable or UNCERTAIN | tests/test_wp18_c04.py::C04Tests.test_c04_03_interpreter_and_roles_without_dyn_assumptions | Ambiguous or incomplete evidence does not establish executable role or loading success |
| C04-04 | ARM EABI, existing AEABI file-scope tags, AArch64 BTI/PAC; field-level before/after observations | tests/test_wp18_c04.py::C04Tests.test_c04_04_arm_fields_unknowns_and_field_level_changes | Other vendors/tags/scopes and absent properties are explicit gaps; no architecture-compatibility inference |
| C07-01 | Separate physical dynsym/symtab rows with type, value, size, section, binding, visibility and definition state | tests/test_wp18_c07.py::C07Tests.test_c07_01_both_tables_keep_all_fields_and_symbol_types | Stripped, truncated, incomplete and legacy-subset evidence remains explicit |
| C07-03 | Separate public/local/internal/undefined strong/weak/ABS/COMMON and type/binding/visibility counts | tests/test_wp18_c07.py::C07Tests.test_c07_03_public_local_strong_weak_abs_and_common_counts | Classification axes overlap; observed incomplete rows cannot prove absence |
| C07-05 | Alias/same-address/ICF/LTO/clone candidates; section-range byte union and non-additive symbol tables | tests/test_wp18_c07.py::C07Tests.test_c07_05_alias_icf_and_lto_are_candidates_with_union_bytes | No equivalence from similar names; actual linker/compiler provenance and physical-byte mapping remain unverified |

Additional tests cover absent AArch64 attributes, unchanged legacy structure hashes, independent sidecar restoration, report links, missing row fields, bounded raw evidence and GNU version-table boundaries. C04 contributes six tests; C07 contributes nine. Matrix references exact primary tests and explicit boundaries.

## Implementation and reporting

- C04 commit: `b0bda660fa54ecb58a32ebc580ca8d1a18610629`.
- C07 commit: `9a3a38624248325635c046d754d9dcbc9fb3f297`.
- C04 uses elf_struct.py plus elf_inventory.py and an independently verified identity sidecar. Legacy structural detail bytes and grading are preserved. Supplemental reads share the existing reader limits/deadline.
- C07 uses symtab.py and already captured readelf text, plus existing internal-symbol detail. Existing ABI export/import records, matching and legacy symtab detail remain intact. There is no added tool execution. Candidate records explicitly deny identity equivalence.
- analysis_detail.py verifies/restores/caches the new optional sidecars. structured_report.py streams the new CSV projections. Legacy projections remain byte-identical.
- CHANGELOG.md, RELEASE_NOTES.md, structured_analysis.md, DECISIONS.md and mandatory_v1.1_matrix.md record the scope.

summary.md links all six added structured files. Small index.html reports link them directly; the existing large-report paged index links summary.md, which provides the detail entry. The real saved-input replay verifies that paged route:

| Added structured CSV | Saved-input replay rows |
| --- | ---: |
| structure-architecture-diff.csv.gz | 80 |
| structure-architecture-fields.csv.gz | 24957 |
| structure-elf-identity.csv.gz | 6082 |
| structure-symbol-candidates.csv.gz | 203140 |
| structure-symbol-counts.csv.gz | 12164 |
| structure-symbol-inventory.csv.gz | 1930575 |

The symbol CSV carries the table name; counts are per table and non-exclusive. Function bytes are unions of observed virtual ranges, not physical file or RSS bytes; dynsym and symtab are never summed. Supplemental legacy projection does not fabricate missing values or rewrite manifests.

Independent field checks cover every projected record: 3041 identities per side, all nine required identity fields and PT_INTERP, all required symbol fields and per-table row-count reconciliation. Architecture fields retain 6802 OBSERVED and 18155 UNKNOWN values; missing attributes are never compatible by default. All candidate records retain CANDIDATE and identity_equivalence=false.

## Automated verification

Tested functional source: `9a3a38624248325635c046d754d9dcbc9fb3f297`; the later acceptance commit changes documentation only.

| Mode | Run | PASS | Named SKIP | Failures | Errors |
| --- | ---: | ---: | ---: | ---: | ---: |
| Normal | 1024 | 1009 | 15 | 0 | 0 |
| PATH without bubblewrap and LLVM demanglers | 1024 | 997 | 27 | 0 | 0 |

Run `python3 -m unittest discover -s .agents/skills/tizen-image-compatibility/tests -v` in the existing builder test sandbox, with source bound read-only. Repeat using the builder's missing-optional-tools mode. Before/after tracked-file hashes match. The sandbox retains its existing temporary-space limit; analysis budgets and durability checks are unchanged. Named skips identify unavailable optional integration tools, explicit opt-in fixtures or unsupported host privileges. New C04/C07 tests all execute.

compileall, git diff --check and tools/check_publication.py pass. The exact diff privacy scan checks personal paths, host/IP identities and the local native-object token set with zero disclosure hits. No tracked private output or workflow is introduced.

Development evidence retained: an initial legacy-row assumption and a report-link fixture needed correction. The first SR rehearsal also exposed the new supplemental dynsym parser consuming following GNU version rows; only the new parser boundary was corrected, with a permanent counterexample. That owned replay was interrupted and its incomplete output retained. The corrected full suites and final replay below supersede it; no incomplete output is counted as success.

## Saved-input SR reconciliation

The control is the accepted post-rc3 WP-18 manifest-reuse report over the same B1-W5 input, with original analysis scope and parameters. Reproduce with tizen_compat.py --reuse <saved-fresh-report> --config <same-config> --mode static --output <new-output>. This does not resume the paused original-TAR task or perform a fresh collection.

| Measurement | Accepted control | Group A replay |
| --- | ---: | ---: |
| Total Findings | 114043 | 114043 |
| INCOMPATIBLE | 573 | 573 |
| EXPORT_REMOVED | 572 | 572 |
| DATA_SIZE_INCREASED | 1 | 1 |
| UNKNOWN | 52386 | 52386 |
| Confirmed-risk rows with baseline-importer evidence | 91 | 91 |
| Old-only / new-only / changed core records | 0 / 0 / 0 | 0 / 0 / 0 |

All 34 pre-existing quantitative summary sections match. Both manifest gzip files and findings.csv are byte-identical. All 43 pre-existing CSV/gzip-CSV files are byte-identical; the six new observation tables are additions only. Original saved-input hashes are unchanged. Split CSVs, confirmed-risk rows, DT_NEEDED counts and core ID/status/reason/component sets reconcile.

Independent final-output verification streams every JSON Finding against every CSV column, checks unique IDs, and verifies all ledger records: 26398 gzip CRC/SHA/length records and 5 plain SHA records. JSON/CSV full-column equality and all artifact checks PASS.

The fresh reference has 117083 Findings. The known reuse contract omits 3041 per-object DWARF_ABI_UNAVAILABLE UNKNOWN records and adds one DIMENSION_NOT_EXECUTED limitation, giving 114043. No other shared core record changes. These are not resolved or compatible; this is an existing fresh-versus-reuse distinction, not a Group A grading change.

## Evidence and remaining limits

Private workspace-local records contain TEST_COUNTS.json, G1_SOURCE_IDENTITY_CORRECTED.json, SR_RECONCILIATION_FINAL.json, PROJECTION_FIELDS.json, SR_FINAL_INDEPENDENT.json, source identities, privacy results, backups and complete logs. Only this count-only acceptance is committed; no native package, object or symbol names are published.

All six matrix rows remain PARTIAL for their stated evidence/semantic boundaries. Product/runtime compatibility is not established. The original TAR/EXT real-input validation still requires the matching original archives and remains paused. No new release package is produced and no push is authorized by this task.
