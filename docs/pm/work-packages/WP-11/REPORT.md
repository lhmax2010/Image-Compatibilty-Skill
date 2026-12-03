# WP-11 validation, v1.6.0-rc7

## 1. Changes

| Step | Commit | Scope |
| --- | --- | --- |
| Decisions | c429c76 | PM decisions and original work package. Release target updated to rc7. |
| Plan | 8285ed7 | Pairing, checksums, byte signatures, partition scope, tools and space estimates. |
| Resume | 7a58523 | Input and output digests, per-stage receipts and isolated partition extraction. |
| Batch | cab4646 | Serial per-pair comparison, failure isolation and one JSON/HTML index. |
| Priority | 7f7b3fe | Public-interface evidence, demangled replacements and stable decision import. |
| Status | 26d0645 | Report completion receipt, coverage wording and unavailable checks. |
| Package | 54caae7 | Version, installation instructions and changelog. |
| Admission and identity | ff3b3ff, 50fe722 | Partition metadata and extractor gates, source checksum matching, exact executable and report-template identities. |
| Filesystem receipt fix | 6a5f460 | Two real headless extractions exposed owner-unreadable entries. The private working copies now grant their owner only the access needed to process them and record the observed and adjusted modes. |

## 2. Tests

446 tests ran, 433 passed, 13 skipped, zero failures or errors. The optional tests require Clang, LLVM readelf, configured ARM compiler wrappers, libabigail or EROFS utilities. The new tests are test_t_plan, test_t_resume, test_t_batch, test_t_review_priority, test_t_status_wording, test_demangler_observes_equivalent_encodings, test_partial_archive_uses_original_checksum and test_restrictive_working_copy_modes_remain_hashable. The demangler test invoked the installed host binutils on names. Compileall, diff whitespace, package checksum and installed CLI help checks passed.

## 3. Plan and batch

The fresh plan found six profiles. Four had comparable filesystem partitions and exclusions. Two were blocked at planning. Three retained archive fragments failed published SHA-256 checks and one side had no archive. Eight complete archives passed their published checksums. Four full reports and two blocked entries appear in the single index. Required static coverage is incomplete for the four reports. The process returned 3 for the two blocked pairs on both runs.

| Profile | Report | Findings | Incompatible | Tier 1 | Tier 2 | Tier 3 | Review symbols | Outstanding check entries |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Boot AArch64 | complete | 461 | 0 | 0 | 0 | 1 | 1 | 17 |
| Boot ARMv7 | complete | 544 | 0 | 0 | 0 | 1 | 1 | 17 |
| Headed AArch64 | blocked at plan | — | — | — | — | — | — | — |
| Headed ARMv7 | blocked at plan | — | — | — | — | — | — | — |
| Headless AArch64 | complete | 44865 | 240 | 2 | 0 | 261 | 9198 | 17 |
| Headless ARMv7 | complete | 40923 | 231 | 2 | 0 | 271 | 9400 | 17 |

The four reports retained the rc6 incompatible counts, for a total of 471. The two boot profiles retained all finding IDs. For each headless profile, 14 historical filesystem UNKNOWN rows recorded permission-denied observations. Fresh extraction produced three different filesystem configuration UNKNOWN rows, giving a net reduction of 11 per profile. All changed IDs were in the filesystem dimension.

## 4. Resume timing

The fresh run took 454.82 s and completed 28 stages. The unchanged repeat took 193.66 s, skipped all 28 stages and regenerated the index. The elapsed saving was 261.16 s (57.4%). Timings include actual verification reads on a shared work volume. Independent reconciliation compared per-pair data across runs, counted findings and review groups from CSV, checked tier sorting, checked indexed resource totals and verified linked outputs.

## 5. Review priorities

The table counts groups by tier. A replacement requires a different candidate export with the same demangled spelling on the paired object. Evidence of a public development interface comes from package ownership or a matching development package. Existing compatibility grades and decision-file keys remain in force. The detailed queue marked 4,595 AArch64 and 4,601 ARMv7 headless symbol observations MANGLING_CHANGED. A matching demangled spelling alone does not attest binary interchangeability.

## 6. Release payload

Commit `6a5f460c860ee1273f66f1f9076e331b29b56fe1`. Archive SHA-256 `cb42590e6104e812d527bebca99cb034d32237ef099d5af0821577c8ad36c9a4`.

## 7. Boundaries

The headed inputs remain blocked in this fresh archive batch. The separate rc6 validation preserves the previously accepted headed manifest replay. Partition extraction provides user-space contents. Original ownership, access-control metadata, hard-link identity and excluded boot/ramdisk contents have limited coverage. Resource and comparison observations apply to the included files. Serial scheduling is enforced. HTTPS archive inputs and configurable external filesystem adapters were outside this local SR run. Raw plans, stage receipts, manifests, CSVs and timings stay in the private workspace.
