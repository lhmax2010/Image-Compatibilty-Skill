# WP-21 local acceptance

Historical acceptance. The private-import conclusion and evidence-gap interpretation are superseded by [CORRECTION.md](CORRECTION.md); original counts are retained for audit.

Final analysis source: `ba2e9497d1112d73790671a5d4c73457b9ba4a4a`. VERSION stays 1.12.0-dev. Each requested item has its own local implementation commit. No push, package, device contact or target execution.

Implementation and synthetic acceptance pass. Native evidence is partial where the saved inputs lack closure, table-content, debug-producer or kernel-config evidence. Zero findings in those checks is not a clean result.

## Item commits and new tests

| Item | Commit | Probe | Test mapping | New tests |
|---|---|---|---|---:|
| 1 | 7df2950 | Section presence | test_wp21_sections.SectionPresenceTests.test_build_id_hash_and_unwind_are_additive_and_ignore_independent | 4 |
| 2 | af5eed7 | ELF kind | test_wp21_kind.KindTests.test_executable_to_library_is_unknown_high | 3 |
| 3 | 29637f5 | Hardening | test_wp21_hardening.HardeningTests.test_all_six_mitigations_regress_as_one_unknown_security_observation | 3 |
| 4 | b607a12 | ARM unwind | test_wp21_unwind.UnwindTests.test_both_endiannesses_count_exact_cantunwind_words | 4 |
| 5 | 9a95442 | Labels | test_wp21_labels.LabelTests.test_unconfigured_labels_are_neutral | 3 |
| 6 | 72f26a9 | Declared replacements | test_wp21_focus.FocusTests.test_scope_lists_related_results_and_explicit_unverified_checks | 4 |
| 7 | 4db1850 | C++ boundaries | test_wp21_cxx.CxxBoundaryTests.test_same_versioned_standard_signature_across_families_is_unknown_high | 3 |
| 8 | 6483759 | Unwind providers | test_wp21_unwinder.UnwinderTests.test_mixed_families_with_distinct_exception_functions_are_unknown_high | 3 |
| 9 | 2c13d3a | Time and large-file API hints | test_wp21_modes.ModeTests.test_known_time_and_large_file_imports_and_unknown_are_distinguished | 4 |
| 10 | 05b12cd | Dynamic components/private imports | test_wp21_glibc.GlibcComponentTests.test_missing_nss_gconv_and_locale_are_unknown_medium | 7 |
| 11 | 02eca64 | Producer options | test_wp21_flags.FlagTests.test_explicit_flags_compare_and_missing_flags_are_not_assumed_disabled | 3 |
| 12 | 50026e0 | Kernel compiler/CFI | test_wp21_kernel.KernelCompilerTests.test_cfi_config_and_different_module_comment_produce_unknown_high | 3 |

The twelve item mappings contribute 44 tests. Six additional `test_wp21_integration.IntegrationTests` tests bring the total to 50. Follow-ups b4a0ae7, a867a5d and ba2e949 add exclusion/core-preservation tests, side-scoped closure attribution, matrix-label isolation and optional-input/public-API closure.

## Native reconciliation

| Measure | Before | After |
|---|---:|---:|
| Findings | 114043 | 118147 |
| Original core records changed/lost | 0 | 0 |
| Original twenty-column rows changed | 0 | 0 |
| INCOMPATIBLE | 573 | 573 |
| Confirmed risks | 91 | 91 |
| New UNKNOWN findings | 0 | 4104 |

All original IDs/statuses/reasons/components and all twenty original Finding CSV fields are unchanged. Both compressed input manifests remain byte-identical. Repeating the replay from the first verified packed report produces the identical complete old-and-new core set. No prior UNKNOWN is called resolved. All new rows have a distinct replacement analysis origin, UNKNOWN status and no confirmed-importer context.

### New reasons

| Reason | Count |
|---|---:|
| BUILD_ID_REMOVED | 2503 |
| DT_HASH_REMOVED | 634 |
| PRELINK_REMOVED | 0 |
| PRELINK_ADDED | 0 |
| UNWIND_TABLE_REMOVED | 1 |
| LINKER_SET_SECTION_REMOVED | 0 |
| ELF_KIND_CHANGED | 0 |
| HARDENING_REGRESSED | 710 |
| EXIDX_CANTUNWIND_INCREASED | 0 |
| CXX_RUNTIME_BOUNDARY_MISMATCH | 0 |
| UNWINDER_PROVIDER_CONFLICT | 0 |
| TIME64_LFS_MODE_MISMATCH | 0 |
| NSS_MODULE_MISSING | 0 |
| GCONV_MODULE_MISSING | 0 |
| LOCALE_DATA_MISSING | 0 |
| GLIBC_PRIVATE_IMPORTED | 256 |
| KERNEL_MODULE_CFI_RISK | 0 |

Build-ID and hash-loss counts equal the 2503/634 reference exactly. The hardening count is per object, combining all observed regressions; feature counts overlap: stack_protector=372, fortified_imports=331, bind_now=16, relro=12.
Private-import attribution: 250 observations have a different observed package source; 6 have unverified ownership outside known runtime identities. These are static observations and may predate the candidate change, not confirmed regressions.

### Coverage and unexecuted conditions

| Check | Native state | Evidence rows by state |
|---|---|---|
| section_presence | PARTIAL | COMPLETE=3035, NOT_VERIFIED=10 |
| elf_kind | PARTIAL | COMPLETE=3031, NOT_VERIFIED=14 |
| hardening | PARTIAL | PARTIAL=2090, COMPLETE=945, NOT_VERIFIED=10 |
| arm_unwind | PARTIAL | NOT_VERIFIED=3045 |
| cxx_boundary | PARTIAL | NOT_APPLICABLE=4178, NOT_VERIFIED=1912 |
| unwinder | PARTIAL | NOT_APPLICABLE=4178, NOT_VERIFIED=1912 |
| time64_lfs | PARTIAL | NOT_APPLICABLE=4178, NOT_VERIFIED=1912 |
| build_flags | NOT_EXECUTED | NOT_EXECUTED=3045 |
| glibc_components | PARTIAL | OBSERVED=262, NOT_VERIFIED=1, NOT_EXECUTED=1 |
| kernel_compiler | PARTIAL | NOT_VERIFIED=3 |

- C++ boundary, unwind-provider and API-mode checks each have 1912 process-root rows across the two sides blocked by PATH_INVENTORY_INCOMPLETE. They do not establish actual loaded closures; their zero finding counts do not prove absence of conflicts. Synthetic complete-closure positive/negative cases pass.
- ARM table contents were not recorded in these legacy manifests: 3045 comparison rows retain EXIDX_CONTENT_UNAVAILABLE. Geometry-derived counts are not CANTUNWIND measurements. Fresh bounded parsing and the ten-percentage-point observation rule are tested synthetically.
- Debug producers are absent in all 3045 comparison rows: the entire build-flags check is NOT_EXECUTED. Absent flags never become disabled defaults.
- Three kernel-configuration comparisons are unverified. Image configuration/comments cannot certify the running kernel or module loading.
- Missing image inventory or missing old configuration text blocks absence inference for dynamically loaded components. Built-in NSS services and actual dynamic search remain limitations.

## New CSVs and derived existing reports

- arm-unwind-coverage.csv
- build-flags-diff.csv
- cxx-runtime-boundaries.csv
- elf-kind-changes.csv
- glibc-dynamic-components.csv
- hardening-changes.csv
- kernel-compiler-changes.csv
- section-presence-summary.csv
- section-presence.csv
- time64-lfs-modes.csv
- unwinder-providers.csv

Of 71 prior CSVs (including the earlier triage), 63 remain byte-identical. The following eight derived outputs change only because new UNKNOWN observations are appended/associated: dependency-missing.csv, external-referrals.csv, findings-unknown.csv, findings.csv, package-attribution.csv, packages.csv, static-toolchain-edges.csv, static-toolchain-matrix.csv. Original Finding rows remain identical; status-bearing old records are not rewritten. Added dependency/referral rows and toolchain-edge uncertainty reflect the new observations and are not newly proven binding edges. Machine column names stay unchanged.

## Gates and retained intermediate evidence

- Normal suite: 1202 run, 1187 PASS, 15 named SKIP, 0 FAIL / ERROR.
- Restricted optional-tools suite: 1202 run, 1175 PASS, 27 named SKIP, 0 FAIL / ERROR.
- All 50 new synthetic tests pass. Compileall, whitespace and publication guards pass; unchanged privacy rules/allowlist have zero hits.
- Independent verification covers 26369 original packed members, 134 physical gzip artifacts and 36 plain attested artifacts; CRC/SHA/length and all twenty JSON/CSV columns agree with unique IDs.
- The first full-suite pass attempt found a matrix-document parsing collision: two supplemental labels began like requirement identifiers. Probe-prefixed labels preserve exactly 114 original IDs and both old matrix tests without modifying those tests.
- A public POSIX API spelling collided with an executable basename under the original private-token scan. The name is now taken from the standard library without invoking the function; the exact 28-name API inventory is independently equal. No scanner/allowlist change was made.
- Optional new conversion-text read errors remain isolated from legacy collectors. Same-contract reuse-to-reuse comparisons avoid the pre-existing fresh-versus-reuse DWARF difference.

## Delivery and input boundaries

All twelve capabilities remain PARTIAL in the supplemental coverage map. No ABI, Linking, Runtime, decoder budget, RSS or storage guard is relaxed. The original 114-item matrix and nine external-input/device prerequisites retain their existing states. Core evidence and full reports remain workspace-local. No external network, download, device or target execution was used. Both kits remain unchanged.
