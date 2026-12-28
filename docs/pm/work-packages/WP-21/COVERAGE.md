# Replacement-probe coverage

All rows are PARTIAL static observations, never product or Runtime certification. Test data is fabricated. Legacy manifests without required evidence stay NOT_EXECUTED / NOT_VERIFIED. Native replay acceptance is recorded separately.

| Item | Code | Tests | Boundary |
|---|---|---|---|
| 1 section presence | replacement_sections.py | test_wp21_sections.SectionPresenceTests (4) | Complete paired section tables required; summaries preserve duplicate occurrences; linker sets need observed baseline references. |
| 2 ELF kind | replacement_kind.py | test_wp21_kind.KindTests (3) | UNCERTAIN/incomplete pairs are not classified as transitions. |
| 3 hardening | replacement_hardening.py | test_wp21_hardening.HardeningTests (3) | Missing import/stack evidence remains partial; no exploitability assertion. |
| 4 ARM unwind | replacement_unwind.py, elf_struct.py | test_wp21_unwind.UnwindTests (4) | Legacy content not recorded; optional failures do not downgrade old structure; ratio threshold is ten percentage points. |
| 5 labels | comparison_labels.py, report.py, report_paging.py, enhanced-report.js | test_wp21_labels.LabelTests (3) | Display-only; machine CSV keys and observed compiler families unchanged. |
| 6 replacement focus | replacement_focus.py, compat_workflow.py, tizen_compat.py | test_wp21_focus.FocusTests (4) | Operator declaration; target behavior always unverified; unknown categories rejected. |
| 7 C++ boundaries | replacement_closure.py, replacement_cxx.py | test_wp21_cxx.CxxBoundaryTests (3) | Conditional available-set closure and mangled-token candidates; no actual process loading/binding proof. |
| 8 unwind providers | replacement_unwinder.py | test_wp21_unwinder.UnwinderTests (3) | Conditional static closure; ambiguous family and actual binding remain unverified. |
| 9 time/large-file modes | replacement_modes.py | test_wp21_modes.ModeTests (3) | Imported API hints, not macro/type-layout proof; mixed or absent APIs unknown. |
| 10 glibc components | replacement_glibc.py, collect.py | test_wp21_glibc.GlibcComponentTests (14) | File presence is not loading. Private imports are same-path additions only; shared imports are PRE_EXISTING and runtime-source/module-directory exemptions apply. Missing baseline evidence is unverified. |
| 11 build flags | replacement_flags.py | test_wp21_flags.FlagTests (3) | Debug producers may omit switches; absent options not defaults; missing producer evidence NOT_EXECUTED. |
| 12 kernel compiler | replacement_kernel.py | test_wp21_kernel.KernelCompilerTests (3) | Image config is not running-kernel identity; ambiguous configs and missing module comments unverified. |

Integration: `test_wp21_integration.IntegrationTests` (4) checks same-contract append-only core records, explicit exclusions, missing-evidence status and relocation-derived linker references. The original 114-item grades remain unchanged; a replacement-probe supplement is added to the mandatory matrix.

Side-scoped integration adds two tests in `test_wp21_integration.IntegrationTests`; runtime-source attribution adds two tests in `test_wp21_glibc.GlibcComponentTests` (now 6 tests). The added-test total is 48. Both sides are observed independently; runtime-family and package-source identity remain explicitly conditional.

Publication/input closure adds one mode test (now 4) and one optional-text test (glibc now 7). Total new synthetic tests: 50. API inventory equivalence is proved without performing a host file operation; optional new text failures leave legacy file collection unchanged.

Historical pre-correction saved SR validation: section presence 3035 complete / 10 unverified pairs; ELF kind 3031 / 14; hardening 945 complete, 2090 partial, 10 unverified. ARM contents remain unavailable in all 3045 comparison rows. Each closure-based probe has 1912 process-root rows blocked by incomplete path inventory across the two sides, not a clean result. Producer options are NOT_EXECUTED; three kernel-config rows unverified. Original records and 573/91 remain unchanged; full counts are in REPORT.md and VALIDATION.json.

Correction acceptance adds seven tests (57 new synthetic tests total; fourteen in the private-component class). The four readiness gaps are now distinguished by a verified fresh run: 2894 exception-table pairs measured, 151 conservative unverified rows, explicit path-loss declarations, missing usable producers and absent kernel configs. Differential private-import findings are zero; 256 old false positives are withdrawn, with every other original row unchanged. Current counts and prerequisites are in CORRECTION.md and CORRECTION_VALIDATION.json.
