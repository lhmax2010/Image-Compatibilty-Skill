> **FOR CODEX ONLY.** If you are ClineSR or another agent, stop: this is not your task.

# WP-16 Addendum A — demo scope for Friday 12/11 (re-prioritization)

Commit this file into the WP-16 clone as `docs/pm/work-packages/WP-16/ADDENDUM_A.md` before your next commit. It **supersedes the priority labels** in DESIGN.md §4 and the rc contents in PROMPT.md "Ordering and cadence". Everything else in DESIGN.md and PROMPT.md still applies: rules, decisions, the INCOMPATIBLE whitelist in §5, schema, budgets and Git.

## Why

The owner needs a demo-quality 1.9.0 this Friday. The mandatory list is a reference, not a contract. The PM triaged every item by how directly it finds or explains real GCC→LLVM/LLD migration breakage on Tizen ARM. Items that are mostly governance, performance-flavoured or input-dependent move to after the demo. Finish Tier 1 first. Start Tier 2 only when Tier 1 is complete and green.

## Tier 1 — demo, must ship in 1.9.0 (Friday)

| # | Item (DESIGN.md ref) | Mandatory IDs | Notes |
| --- | --- | --- | --- |
| T1-1 | Segments: per-PH records, PT_LOAD alignment/offset congruence/overlap, page-size check, RELRO / GNU_STACK / TLS / DYNAMIC / GNU_PROPERTY changes, section→segment map, added/removed segments (WS-ST) | C06-01/02/03/05 | LLD and BFD lay out segments differently. This is the most direct linker-change risk |
| T1-2 | Sections: per-section table, refined categories incl. `.relr.dyn`, `.init_array`/`.ctors`, `.ARM.exidx`, `.eh_frame*`, GOT/PLT; NOBITS/compressed handling; no-section-header path via PT_DYNAMIC (WS-ST) | C05-01/02/03/06 | Explains the size deltas we already report |
| T1-3 | Relocations for all machines: REL/RELA/RELR (encoded vs decoded counts), TEXTREL, IRELATIVE, COPY, TLS, JUMP_SLOT/GLOB_DAT, object/package/image aggregation, loader capability table + target glibc detection (WS-R) | C11-01/02/03/04 | The LLD rollout uses RELR opt-in. The skill must report RELR use and its loader requirement |
| T1-4 | Dynamic flags + INIT/FINI/*_ARRAY comparison (WS-S) | C11-05 | Cheap. BIND_NOW, DF_1_*, init-array differences |
| T1-5 | Linker/compiler evidence: `.comment` (incl. `Linker: LLD`), DWARF producer when unstripped/debug, image `toolchain_info.txt` as DECLARED; per-side observed toolchain; `TOOLCHAIN_LABEL_MISMATCH`; comparability factors SOURCE / TOOLCHAIN / INSTRUMENTATION / UNKNOWN (WS-B subset) | C01-03, C01-05 (partial) | Detects mislabelled images. The real VD LLVM image says GCC. Option extraction (C01-04) is Tier 2 |
| T1-6 | Image loader profile from `/etc/ld.so.conf`(+include) and `/etc/ld.so.cache` (WS-F) | C09-03 | Highest-value accuracy item: the 15,924 unknown requirements. Attribute every count change by reason |
| T1-7 | ARM attribute comparison (enum_size, wchar_t, align, FP ABI) + `__aeabi_*` classification + libstdc++ dual-ABI counts (WS-S) | C14-03, C13-02, C13-04 | Cheap. Clang-vs-GCC ABI defaults |
| T1-8 | LTO IR / LLVM bitcode detection and `.a` member inventory, classified separately from ordinary ELF objects (WS-S) | C14-05, C04-06 (.a part) | Devel RPM static libraries with compiler-specific LTO IR break SDK consumers of the other compiler |
| T1-9 | C12 minimal: function inventory (symtab → debug → dynsym), `UNATTRIBUTED_BYTES`, ARM/Thumb mode determination with decode-failure and `UNDECODED_MODE_UNKNOWN` accounting, **ISA check against the target profile** (`UNSUPPORTED_ISA_CANDIDATE`), Function-layer counts (WS-C subset). Finish the spike first | C12-01/02/03, X03-04 | Only the ISA check is directly compatibility-relevant. Statistics, clone and ICF tags are Tier 2 |
| T1-10 | RootFS: size + sha256 of all regular files, candidate-only entries produce findings, modified/type-changed/moved candidates (WS-F subset) | C03-02 | Today candidate-only files are invisible. That is a visible demo gap |
| T1-11 | Verification plans from findings (ISA, RELR/TEXTREL/IFUNC, lost default versions, dlopen, COPY size) + device execution path for loader-level tests through `sdb_runtime.py` with owner authorization + result write-back with a minimal state set POTENTIAL_RISK / REPRODUCED / NOT_REPRODUCED / NOT_EXECUTED (WS-D subset) | C15-01/03/04/07/08/09 (minimal), C10-05, X02-06 | The device is being prepared. Without the device, ship plans + write-back with NOT_EXECUTED |
| T1-12 | Engineering: E1 report paging (`index.html` ≤ 2 MB), E3 stage measurements, E5 schema/cache revision + old-report compatibility, E6 compliance matrix for all 114 IDs (Tier 2 items marked `DEFERRED_POST_DEMO` with a reason), X03-03 ratios A/D, P/(P+F), P/D | X03-03 | Required for a presentable demo |
| T1-13 | Demo: add at least three synthetic demo scenarios to `docs/pm/hq-package/demo/`: (a) RELR/TEXTREL/segment-alignment change, (b) declared-vs-observed toolchain mismatch, (c) ISA-beyond-profile candidate + generated verification plan. Each scenario must be reproducible in the package with no native data | — | The owner will present these |

## Tier 2 — after the demo (do only if Tier 1 is done; otherwise matrix status `DEFERRED_POST_DEMO`)

- Full lifecycle state machine, general waivers, CONDITIONAL_PASS verdict, declared contracts (X02-03/05, C08-01/07)
- Full attribution categories, confidence, alternative explanations (X01-01/02/03, X01-06)
- `.symtab` internal-symbol diff, alias/ICF groups (C07-01/03/05/07), automatic debuginfo (C07-06)
- C12 instruction statistics, inline/clone/outline/ICF tagging, high-risk function checks (C12-04/05/06), Map drill-down (C05-05, C11-06)
- Compile-option extraction and build-log analysis (C01-04, C02-05)
- Hardlink groups, broken links, file classification extension, full ownership statistics (C03-03/05/06), resource dedup (C05-04)
- Package extras: Source RPM, Requires phases, Conflicts/Obsoletes deltas, file conflicts, RPM×ELF cross-check (C02-01/03/04, C09-04)
- dlopen/plugin hints beyond the plan generator (C09-05), dependency graph export (C09-06)
- Compressed `.ko`, entry point / exec-kind classification (C04-02/03/06), AArch64 BTI/PAC (C04-04)
- Two-device differential behaviour (C15-05), four-quadrant device run (C14-01/06)

## Revised cadence

- **rc1 (Tue evening):** T1-1, T1-2, T1-3, T1-4, T1-7, T1-8, T1-12 (E1/E3/E5 + matrix skeleton), and the C12 spike note.
- **rc2 (Wed evening):** T1-5, T1-6, T1-9, T1-10.
- **rc3 (Thu early afternoon):** T1-11, T1-13, matrix complete, plus the updated native kit printing count-only results for every Tier 1 layer.
- **1.9.0 (Fri):** only native-finding fixes, then VERSION once the PM gives it.

If you already implemented a Tier 2 item, keep it only if it is tested and green. Otherwise leave it out of the release commits and keep it in the clone. Report which Tier 2 items you kept.
