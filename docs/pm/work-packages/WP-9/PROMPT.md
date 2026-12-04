> **FOR CODEX ONLY.** If you are ClineSR or another agent, stop: this is not your task.

# Codex Work Package WP-9
## Resource report, extended package fields, compiler-runtime summary → v1.6.0-rc1

You are the implementation engineer for the Tizen Image Compatibility Skill. Claude is the technical PM and independently reviews your commits, tests and evidence. Communicate in English. Do not invent product requirements. If something here is ambiguous, or a demonstrably smaller and safer solution exists, implement the safe interpretation and disclose the deviation.

**Input** (in `$DOWNLOADS` = `<codex-workdir>/Downloads`): this file → put it at `docs/pm/work-packages/WP-9/PROMPT.md`.

Starting commit: current `main` (at least `ae574c5`). Target: report by **Dec 4**.

**v1.5.3-rc7 stays the release candidate for the Dec 10 decision.** Its archive in `docs/pm/hq-package/` and commit `e336c6b` must not change. This work package starts v1.6.0 on `main`.

**Keep native package, library and symbol names out of everything you commit.** Use synthetic fixtures only.

---

### 0. Why (record in `DECISIONS.md` as D-RES-SEP, D-RES-REPORT, D-PKG-FIELDS, D-RT-SUMMARY)

An external review and the PM's own code check found four gaps:
- **Size changes the compatibility verdict.** With `performance.enabled`, an ELF file that grows more than `tolerance_percent` becomes an INCOMPATIBLE finding (`compare.py`, the `binary size` block). `report.py` (the status line near line 65) counts every INCOMPATIBLE finding, so a 12% bigger library makes the whole result INCOMPATIBLE. Size is a resource budget, not a compatibility break.
- **No size report, although the data is mostly already read.**
  - `elf.py` parses every section and program header (`elf_runtime_role`) but keeps no sizes.
  - `rpm -qp --xml` / `rpm -qa --xml` headers carry installed and archive sizes; `parse_rpm_header` drops them.
  - The image preparation manifest records partition lengths.
- **Package headers are read but mostly dropped.** `parse_rpm_header` keeps only name/EVR/arch, provides, requires, conflicts, obsoletes and files. Weak dependencies, scriptlets and triggers are in the same XML.
- **No compiler-runtime view.** DT_NEEDED changes appear only as individual `DT_NEEDED_CHANGED` items (2,028 on the native rc7 run), not grouped by runtime library. For GCC→LLVM this is the first question reviewers ask.

### 1. D-RES-SEP: size never affects compatibility

- No size-based check may produce a finding that counts in `finding_counts`, `compatibility_status`, the review gate or exit code 1.
- Remove the `binary size` findings from `compare.py`. Size results go only into the resource report (§2).
- Add `resource_gate` to `run-summary.json`: `NOT_CONFIGURED` (no budget set, the default), `PASS` or `FAIL`.
  - `resource_gate` affects `ci_gate_status` and the exit code only when `resource.ci_gate: true` (default `false`). Document the exit-code behaviour.
- **Config compatibility.**
  - The old `performance.enabled` / `performance.tolerance_percent` keys keep working: they map to `resource.budgets.object_growth_percent`, with a deprecation note in the log and the docs.
  - The `performance` entry in `analysis.modes` now enables the resource report. Keep its coverage unit and do not break `--exclude performance`.
- Update `severity_rules.md`, `correctness.md` and `report_schema.md`.

### 2. D-RES-REPORT: resource report (static, both sides, with deltas)

**ELF level**, per object (record it in the manifest; `ELF_INVENTORY_REVISION` becomes 12):
- `file_bytes`;
- `load_file_bytes` and `load_mem_bytes` (sums of PT_LOAD FileSiz and MemSiz; MemSiz is the static memory-footprint proxy);
- `section_bytes` by category, using section-header sizes:
  - `text`: executable PROGBITS such as `.text`, `.init`, `.fini`, `.plt`;
  - `rodata`: `.rodata*`;
  - `data`: writable PROGBITS, `.got*` and `.init_array`/`.fini_array`/`.data.rel.ro`;
  - `bss`: NOBITS allocated, including `.tbss`;
  - `eh`: `.eh_frame*`, `.ARM.exidx`, `.ARM.extab`, `.gcc_except_table`;
  - `dynlink`: `.dynsym`, `.dynstr`, `.hash`, `.gnu.hash`, `.gnu.version*`, `.rel*.dyn`, `.rel*.plt`, `.dynamic`, `.interp`;
  - `debug`: `.debug_*`, `.zdebug_*`;
  - `symtab`: `.symtab`, `.strtab`;
  - `other`: everything else, so that the categories always add up to the total.

**Package level** (from the RPM header):
- `size` (installed), `archivesize`, and `longsize`/`longarchivesize` when present;
- in repository mode, also the `.rpm` file bytes.

**Image level:** when the input is a prepared image, the partition and filesystem sizes the preparation manifest records.

**Scopes:**
- Each object is `runtime`, `debug` (DEBUG_ONLY role, `.debug` files, `-debuginfo`/`-debugsource` packages) or `test` (the existing test scope).
- Totals are reported per scope. The headline totals are `runtime`.

**Aggregation:**
- totals per side and delta;
- per package (by ownership);
- per top-level directory;
- the contribution of added, removed and changed objects;
- Top-N growth (default 20) for objects and packages, by bytes and by percent, with a minimum of `resource.min_delta_bytes` (default 4096) so tiny files do not dominate the percent lists.

**Budgets (optional)**, under `config.resource.budgets`, each unset by default:
- `object_growth_percent`;
- `package_growth_percent`;
- `total_growth_percent` (runtime scope);
- `load_mem_growth_percent`.

A budget is exceeded only when the object also grows by at least `min_delta_bytes`. Exceeded budgets are listed in the resource report and set `resource_gate: FAIL`.

**Outputs:**
- `resource-summary.csv` (totals by scope and category, both sides, delta);
- `resource-objects.csv` (one row per object path present on either side);
- `resource-packages.csv`;
- `resource-partitions.csv` (only when image data exists);
- a `resource` block in `run-summary.json` (totals, counts, budget results, gate; no per-object rows);
- a "Size and resources" section in `summary.md` and `index.html` (totals table and Top-N lists).

Add the new files to the `artifact_integrity` handling like the other report files.

**Reuse:** a report reused from an older manifest that lacks section sizes still gets file and package sizes. The missing parts are marked `not recorded`, never shown as 0.

**Memory:** the native run has about 7,500 objects per side. The additions must stay bounded (no per-symbol data), and the peak-RSS change must be measured and reported.

### 3. D-PKG-FIELDS: extended RPM header fields

In `parse_rpm_header`, also keep:
- **weak dependencies:** `recommends`, `suggests`, `supplements`, `enhances`, each with name, flags and version (same shape as `requires`);
- **scriptlets:** `pretrans`, `prein`, `postin`, `preun`, `postun`, `posttrans`, plus `verifyscript` if present.
  - For each, record the interpreter (`*prog`), the SHA-256 of the script body and its length.
  - Do not store bodies in the manifest. An evidence file per changed script is fine.
- **triggers and file triggers:** name, flags, version and the SHA-256 of each trigger script (including interpreter);
- **sizes** for §2.

Comparison findings (dimension `packages`):

| Change | Status | Severity | Reason code |
|---|---|---|---|
| Weak dependency added, removed or changed | COMPATIBLE | INFO | `WEAK_DEPENDENCY_CHANGED` |
| Scriptlet added, removed, or interpreter/body changed | UNKNOWN | LOW | `SCRIPTLET_CHANGED` |
| Trigger added, removed or changed | UNKNOWN | LOW | `TRIGGER_CHANGED` |

- Recommended action for scriptlet and trigger changes: review the script change; install/upgrade behaviour is not verified statically.
- Identical fields produce no finding.
- Fields missing from an older manifest produce no finding and one coverage note.

Document the new reason codes in `severity_rules.md` and `report_schema.md`. Out of scope: transaction simulation, signature checks and install testing.

### 4. D-RT-SUMMARY: compiler-runtime summary

Classify DT_NEEDED entries by family:

| Family | Libraries |
|---|---|
| `libgcc_s` | `libgcc_s` |
| `libstdcxx` | `libstdc++` |
| `libcxx` | `libc++`, `libc++abi` |
| `libunwind` | `libunwind` |
| `libatomic` | `libatomic` |
| `openmp` | `libgomp`, `libomp` |
| `compiler_rt` | `libclang_rt.*` (non-sanitizer) |
| `sanitizer` | `libasan`, `libubsan`, `libtsan`, `liblsan`, `libclang_rt.*san*` |

Match on SONAME prefixes; list the exact patterns in `compatibility_dimensions.md`.

Outputs:
- `compiler-runtime.csv`: per family, objects needing it on each side, packages, objects that gained it, objects that dropped it, and the family-to-family transitions per object (for example `libstdcxx→libcxx`).
- **Mixed-runtime check.** For each executable and shared library, use the existing provider-closure model to see whether its resolved dependency closure contains both `libstdcxx` and `libcxx`, or both `libgcc_s` and `libunwind`. If it does, create one UNKNOWN MEDIUM finding per object, reason `MIXED_CXX_RUNTIME` or `MIXED_UNWINDER`, dimension `compiler_runtime`.
  - Report these on the candidate side, and say how many already existed in the baseline.
  - If the closure is incomplete, record the coverage gap instead of guessing.
- A `compiler_runtime_summary` block in `run-summary.json` and a short section in `summary.md`/`index.html`.

### 5. Kit revision 15 (ClineSR)

Extend kit revision 14 minimally:
- print the run-summary `resource` totals (runtime scope: file, load-mem and section category bytes per side, delta), `resource_gate`, and the counts of budget violations;
- print the counts of `WEAK_DEPENDENCY_CHANGED`, `SCRIPTLET_CHANGED` and `TRIGGER_CHANGED`;
- print `compiler_runtime_summary` (counts per family per side, transition counts, mixed-runtime counts).

Counts only, no names. Print `not recorded` for older reports. Test it on a v1.6.0-rc1 report and on an rc7 report, publish it at the same path, push it as soon as it is tested, and give the SHA-256.

### 6. Tests (all required)

- **T-RES-SEP:**
  - with the old `performance` config and a 50% larger library, `compatibility_status` and `finding_counts` are unchanged and `resource_gate` is `FAIL`;
  - the exit code is unchanged unless `resource.ci_gate: true`;
  - `--exclude performance` still works.
- **T-RES-ELF:** categories add up to the section total; MemSiz ≥ FileSiz is handled; NOBITS sections count in `bss`, not file bytes; a debug-only object goes to the `debug` scope.
- **T-RES-AGG:**
  - package, directory, added/removed and Top-N aggregation on a synthetic pair;
  - `min_delta_bytes` filters noise;
  - an older manifest yields `not recorded`, not 0.
- **T-PKG-FIELDS:**
  - weak dependency, scriptlet body, interpreter and trigger changes produce the specified findings;
  - identical headers produce none;
  - the manifest contains hashes, not script bodies.
- **T-RT-SUMMARY:** family classification, transitions, a mixed `libstdc++`+`libc++` closure (finding), an incomplete closure (coverage gap, no finding), and baseline-existing mixed counts.
- **Regression:**
  - all rc7 tests pass;
  - the rc7 example reports regenerate with the same compatibility counts, except that size findings are gone where `performance` was enabled.
- Full suite, `compileall`, `git diff --check`. Report peak RSS and wall time against rc7 on the largest available fixture.

### 7. Steps

- **Step 0:** copy the prompt; record §0; commit, back up and push.
- **Step 1:** D-RES-SEP with tests.
- **Step 2:** D-RES-REPORT with tests.
- **Step 3:** D-PKG-FIELDS with tests.
- **Step 4:** D-RT-SUMMARY with tests.
- **Step 5:** kit revision 15 (publish and push as soon as it is tested).
- **Step 6:** documentation:
  - `USER_GUIDE.md`, `QUICK_START.md`, `report_schema.md`, `severity_rules.md`, `compatibility_dimensions.md`, `config.yaml` comments;
  - `KNOWN_LIMITATIONS.md`, stating that package transactions, runtime memory and boot time are out of scope.
- **Step 7:** packaging: `VERSION` becomes `1.6.0-rc1`, CHANGELOG. **No tag and no Release.**
- **Step 8:** report; commit, back up and push.

Commit after each step. Back up anything important on GitHub as you go.

### 8. Constraints

- Never execute analyzed ELF files or RPM scriptlets.
- No sudo, no host mounts, no network beyond GitHub push/pull.
- All writes stay in the workspace.
- `main` only. No branches, PRs, force-push, history rewrite, or tags. **No GitHub Releases.**
- New fields are appended. Readers keep reading rc1–rc7 reports and manifests.
- Do not change the v1.5.3-rc7 archive or `docs/pm/hq-package/`.

### 9. Final report format

1. Step 0 state.
2. Changes per step, with SHAs.
3. Test results (counts) and new test names.
4. Peak RSS and wall time against rc7.
5. Kit revision 15 SHA-256 and the commit that publishes it.
6. The v1.6.0-rc1 commit SHA.
7. Deviations, if any.
