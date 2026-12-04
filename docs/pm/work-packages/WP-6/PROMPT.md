> **FOR CODEX ONLY.** If you are ClineSR or another agent, stop: this is not your task.

# Codex Work Package WP-6
## Owner policy decisions from the full native run → v1.5.3-rc5

You are the implementation engineer for the Tizen Image Compatibility Skill. Claude is the technical PM and independently reviews your commits, tests and evidence. Communicate in English. Do not invent product requirements. If something here is ambiguous, or a demonstrably smaller and safer solution exists, implement the safe interpretation and disclose the deviation.

**Input** (in `$DOWNLOADS` = `<codex-workdir>/Downloads`): this file → put it at `docs/pm/work-packages/WP-6/PROMPT.md`.

Starting commit: `d7a5436840f88e4ac35420d2393b67e36cc25a3b` (rc4), plus any later documentation commits on `main`. Target: report by **Dec 2**.

**Keep native package, library and symbol names out of everything you commit.**

---

### 1. Record first (Step 0, in `DECISIONS.md` and `ISSUE_REGISTER.md`)

**rc4 accepted.** PM checks:
- suite OK;
- one flipped byte in a manifest gives `--reuse` exit 3 `ARTIFACT_INTEGRITY_FAILED: baseline_manifest`;
- kit revision 10 prints `unreadable baseline_manifest BadGzipFile` and completes;
- `artifact_integrity` is present.

**Native rc4 run on the full repositories (5,689 common RPMs per side):**

| Measure | Result |
|---|---|
| Run | exit 1, 1,951.7 s, peak RSS 9,776 MB, report 2,689,105,182 bytes |
| Artifact integrity | 2 manifests, the coverage sidecar and 49,155 evidence files all pass |
| Determinism | counts identical to rc3 |
| Python 3.10.22 suite | 407 run, 0 failures |

**rc3 corrupt manifest diagnosis.**
- The deflate stream is complete and the length matches: 1,266,758,719 bytes.
- The computed CRC is `0x2963c9a3`; the stored CRC is `0x1098398d`.
- Not reproduced. This was most likely a transient fault on the host. rc4 write-verification is the mitigation.

**EXPORT_REMOVED triage (19,022 findings in 1,584 objects of 1,084 packages; top-50 objects hold 57%).** Each finding is counted once, in this order:

| # | Bucket | Findings |
|---|---|---:|
| 1 | Test-path binaries (kit test-path flag) | 9,319 (9,301 in executables) |
| 2 | Versioned symbols in shared libraries (one library alone holds 1,045; it lost its symbol versioning in the candidate build) | 1,232 |
| 3 | GNU_UNIQUE C++ (template / guard / other), no observed importer | 1,683 |
| 4 | Executable exports, no observed importer | 2,310 |
| 5 | Executable exports with an observed importer | 556 |
| 6 | Shared-library GLOBAL C++ typeinfo / typeinfo name / vtable / guard / template, no importer | 2,482 |
| 7 | Shared-library GLOBAL C / other, no importer | 1,050 |
| 8–9 | Shared-library weak C or imported | 390 |

**DEFAULT_VERSION_LOOKUP_LOST:** 1,257 findings in 13 objects of 10 packages; the top 10 objects hold 99.4%. 126 of them are in test paths.

**Duplicate-identity objects (343 per side):**
- 341 are **import+import** duplicates and 2 are export+export.
- They come with readelf warnings of the class "local symbol beyond .dynsym sh_info" (about 12,200 per side).
- 342 per side differ in bytes between the builds.

### 2. Decisions to implement

**Owner decisions (Nov 30):**
- **D-POL-TEST** — test binaries are separate and not gating.
- **D-POL-UNIQUE** — GNU_UNIQUE C++ removals with no importer go to owner review.
- **D-POL-EXEC** — executable exports with no importer go to owner review.

**PM technical decision D-DUP-IMPORT:** import+import duplicates together with the sh_info warning class do not make the export inventory incomplete.

#### 2.1 D-POL-TEST

- **Configuration.** Add `scope.test_paths` to config: a list of regular expressions over the object's package path, with defaults equal to the kit's test-path flag:
  - a path segment that fully matches `testcase|tests?|unittests?|gtest|usr-ut`;
  - **or** a basename ending in `-ut`, `_ut`, `-test`, `_test`, `unittests` or `-tests`.

  Document them, and record the active list in `run-summary.json`.
- **Which findings change.** For an object on a test path, every finding that would be `INCOMPATIBLE` becomes:
  - `UNKNOWN`, severity `LOW`;
  - `reason_code` `TEST_BINARY_SCOPE`;
  - `scope_original_reason` holding the original code;
  - `scope: TEST`.

  This applies in any dimension, including requirement failures where the *consumer* is on a test path. Findings that were already `UNKNOWN` or `COMPATIBLE` keep their status and get `scope: TEST`.
- **Gating.** These findings never make `compatibility_status` INCOMPATIBLE, and they do not enter `review`.
- **Reporting.**
  - A report section **"Test binaries (not gating)"** with counts by original reason and the per-object list.
  - Run-summary counters: `test_scope: {objects, findings, by_original_reason}`.
- **Setting.** `scope.test_binaries: report | gate | exclude`, default `report`.
  - `gate` restores today's grading.
  - `exclude` skips them and only counts them.

#### 2.2 D-POL-UNIQUE

- **Qualifying finding.** All of the following:
  - `EXPORT_REMOVED` with both inventories complete;
  - baseline binding `GNU_UNIQUE` / `UNIQUE`;
  - `cxx_class` other than `c`;
  - `observed_importers` 0 on both sides;
  - not test scope.
- **Grading.** `UNKNOWN`, `LOW`, reason `UNIQUE_CXX_EXPORT_REMOVED_UNREFERENCED`, review kind `UNIQUE_CXX`.
- **Setting.** `policy.unique_cxx_export_removal: review | incompatible`, default `review`.
- **Rationale text** (report and `references/correctness.md`): GCC marks vague-linkage *data* — template static members, function-local statics of inline functions and their guard variables, and typeinfo in some cases — as `STB_GNU_UNIQUE`, so the dynamic linker keeps one instance per process. Clang never emits GNU_UNIQUE; it emits such data as weak copies, and each user carries its own. No analyzed object imports the removed symbol. The remaining risk is a consumer outside the analyzed set that imports this copy, or plugins loaded with `RTLD_LOCAL` that relied on one shared instance, so it waits for owner review.

#### 2.3 D-POL-EXEC

- **Executable.** `ET_EXEC`, or `ET_DYN` with `PT_INTERP` and no `DT_SONAME`, or `DF_1_PIE`. Use one shared helper, and make the kit's object-kind classification agree with it.
- **Qualifying finding.** All of the following:
  - `EXPORT_REMOVED` or `DEFAULT_VERSION_LOOKUP_LOST` on an executable;
  - `observed_importers` 0 on both sides;
  - not test scope.
- **Grading.** `UNKNOWN`, `LOW`, reason `EXECUTABLE_EXPORT_REMOVED_UNREFERENCED`, review kind `EXECUTABLE_EXPORT`.
- **Setting.** `policy.executable_export_removal: review | incompatible`, default `review`.
- **Rationale text:** a program's dynamic exports are used only by plugins it loads that call back into it. No analyzed object imports this symbol.
- Executables whose removed export *is* imported somewhere stay `INCOMPATIBLE`.

#### 2.4 Review table

One review system for all three review kinds: `WEAK_CXX` (existing), `UNIQUE_CXX` and `EXECUTABLE_EXPORT`.
- **Groups:** still one row per (package, SONAME or path), with counts per `review_kind` added as columns. A group decision applies to all of its symbols; symbol-level overrides stay.
- **Details file:** gets a `review_kind` column.
- **Run summary:** the `review` block gains `by_kind`.
- **Headline:** the line counts all pending kinds, for example "Owner review: N removals pending (weak C++ a, unique C++ b, program exports c)".
- **Compatibility:** WP-4 / WP-5 review files are still accepted.

#### 2.5 D-DUP-IMPORT (PM)

- **When the export inventory is COMPLETE.** Only when **both** hold:
  - every duplicate identity in the object comes from import+import entries (same name and version, undefined);
  - every readelf diagnostic for the object is of the class "local symbol … at index >= .dynsym's sh_info".
- **What is recorded.** `export_inventory_diagnostics` (informational) gets `IMPORT_DUPLICATE_ENTRIES` and `DYNSYM_SH_INFO_LOCAL`; the run summary gets the counter `informational_inventory_diagnostics`.
- **Object completeness.** `elf_complete` follows the same rule.
- **Unchanged.** Export+export duplicates and any other readelf diagnostic keep today's `UNKNOWN`.
- **Rationale for the docs:** the dynamic linker resolves each relocation through its own symbol-table entry, so two identical undefined entries resolve to the same definition. ld.so does not use the section header's `sh_info`; it uses the dynamic segment's hash tables.

#### 2.6 Kit revision 11

Extend kit revision 10:
- allowlist the new reason codes (`TEST_BINARY_SCOPE`, `UNIQUE_CXX_EXPORT_REMOVED_UNREFERENCED`, `EXECUTABLE_EXPORT_REMOVED_UNREFERENCED`) and the review kinds;
- print the `test_scope` counters, `review.by_kind` and `informational_inventory_diagnostics`;
- the triage lines also report the new reasons.

Test it on an rc5 repository report and an rc4 report, publish it as revision 11 and give the SHA-256.

#### 2.7 Packaging

`VERSION` becomes `1.5.3-rc5`, with CHANGELOG and documentation (README sections for scope and review kinds, the new config keys). **No tag and no Release.**

### 3. Tests (all required)

- **T-TEST-SCOPE:**
  - a test-path executable with a removed export gives `UNKNOWN LOW TEST_BINARY_SCOPE` with the original reason kept, and `compatibility_status` is not INCOMPATIBLE because of it;
  - `gate` restores INCOMPATIBLE;
  - `exclude` only counts it;
  - a custom `scope.test_paths` works;
  - a requirement failure with a test-path consumer is downgraded the same way.
- **T-UNIQUE:**
  - an unimported GNU_UNIQUE C++ removal is reviewed;
  - an imported one stays INCOMPATIBLE;
  - a GNU_UNIQUE C symbol stays INCOMPATIBLE;
  - the strict setting restores the old grading.
- **T-EXEC:**
  - a PIE executable's unimported removed export is reviewed;
  - an imported one stays INCOMPATIBLE;
  - a shared library (with SONAME) is unaffected;
  - the strict setting works.
- **T-REVIEW-KINDS:**
  - group counts by kind;
  - a group ACCEPT covers all kinds;
  - a symbol-level REJECT overrides it;
  - an old review file is accepted;
  - the headline names the pending counts per kind.
- **T-DUP-IMPORT:**
  - import+import duplicates plus an sh_info warning give a COMPLETE inventory with informational diagnostics;
  - export+export stays UNKNOWN;
  - an extra, different readelf warning stays UNKNOWN.

  Build fixtures by patching section headers or by readelf-output fixtures; never execute analyzed binaries.
- Full suite, `compileall`, `git diff --check`.

### 4. Steps

- **Step 0:**
  1. Verify the commit.
  2. Copy the prompt.
  3. Record §1, then commit, back up and push.
- **Step 1:** D-DUP-IMPORT. **Step 2:** D-POL-TEST. **Step 3:** D-POL-UNIQUE. **Step 4:** D-POL-EXEC.
- **Step 5:** review kinds. **Step 6:** kit revision 11 (publish and push as soon as it is tested). **Step 7:** packaging.
- **Step 8:**
  1. Report.
  2. Commit, back up and push.

### 5. Constraints

- Never execute analyzed ELF files.
- No sudo, no host mounts, no network beyond GitHub push/pull.
- All writes stay in the workspace.
- `main` only. No branches, PRs, force-push, history rewrite, or tags. **No GitHub Releases.**
- New keys have defaults; new fields are appended; readers keep reading rc1 to rc4 reports.

### 6. Final report format

1. Step 0 state.
2. Changes per item, with SHAs.
3. Deviations.
4. Test table.
5. Policy before/after on fixtures: counts by status and reason.
6. Kit revision 11 SHA-256.
7. Backup and push evidence.
8. Open risks.
9. Recommended next step (one paragraph).
