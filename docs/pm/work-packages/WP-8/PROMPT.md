> **FOR CODEX ONLY.** If you are ClineSR or another agent, stop: this is not your task.

# Codex Work Package WP-8
## D-LOCAL-UND: nameless local placeholder rows → v1.5.3-rc7

You are the implementation engineer for the Tizen Image Compatibility Skill. Claude is the technical PM and independently reviews your commits, tests and evidence. Communicate in English. Do not invent product requirements. If something here is ambiguous, or a demonstrably smaller and safer solution exists, implement the safe interpretation and disclose the deviation.

**Input** (in `$DOWNLOADS` = `<codex-workdir>/Downloads`): this file → put it at `docs/pm/work-packages/WP-8/PROMPT.md`.

Starting commit: `7d5259dbcfd189497e850c926d78c499a4af755e` (rc6), plus any later documentation commits on `main`. Target: report by **Dec 3**. This is a small, focused change.

**Keep native package, library and symbol names out of everything you commit.**

---

### 1. Record first (Step 0, in `DECISIONS.md` and `ISSUE_REGISTER.md`)

**rc6 accepted** (PM checks: suite OK; diff limited to `elf.py`, `report.py`, `run_summary.py`; kit revision 13 SHA-256 `e5e5d502…c5b3` matches).

**Native rc6 run on the full repositories (5,689 common RPMs per side), kit revision 13:**

| Measure | Result |
|---|---|
| Python 3.10.22 suite | 415 run, 0 failures, 0 errors, 13 skips |
| Run | exit 1, 1,826.6 s, peak RSS 9,620 MB, report 2,609,116,499 bytes |
| Artifact integrity | 2 manifests, the coverage sidecar and 49,155 evidence files all pass |
| Findings | identical to rc5: INCOMPATIBLE 6,889 (EXPORT_REMOVED 5,756; DEFAULT_VERSION_LOOKUP_LOST 1,131; 2 others); requirements failed 0 |
| Review | 87,725 symbols in 756 groups pending (WEAK_CXX 83,779; UNIQUE_CXX 1,683; EXECUTABLE_EXPORT 2,263) |
| Test scope | 1,166 objects |

**D-LOCAL-ROWS (rc6) did not apply natively.**
- `local_anchor_rows` is 0 on both sides; the duplicate-import rule is still blocked for 341 objects per side, all by `ROWS_INCONSISTENT`.
- Kit 13 row details: all 341 objects per side contain nameless LOCAL rows whose section is **`UND`** (`UNNAMED_NONZERO_LOCAL_UND_ROW` 341). None has the numeric-section anchor shape and none has another shape. No index, count or field mismatch.
- So the rc6 rule targeted the wrong row shape (PM design error). The rc6 rule stays: it is correct and tested, just not the shape this toolchain emits.
- The 2 export+export objects stay blocked, as intended.

### 2. D-LOCAL-UND (PM technical decision)

A dynsym row is a **local placeholder row** when all of these hold:
- index > 0;
- binding `LOCAL`;
- the name is empty or whitespace (no `[...]`);
- section `UND`;
- type and visibility are among the values `rows_valid` already accepts.

Implement:
1. A helper `local_placeholder_row(row)` next to `local_anchor_row`. In `rows_valid`, treat placeholder rows like anchor rows (the name check is exempt; index, type, binding and visibility checks still apply).
2. Placeholder rows are **neither imports nor exports**. The parser already skips nameless rows; keep it that way and add an assertion test.
3. `obj['local_placeholder_rows']` (int, default 0), and an informational diagnostic `DYNSYM_LOCAL_PLACEHOLDER_ROWS` when > 0. Add it to `INFORMATIONAL_INVENTORY`, and update **every** place that subtracts `LOCAL_ANCHOR_DIAGNOSTIC` before comparing with `IMPORT_DUPLICATE_DIAGNOSTICS` (e.g. `elf.py` around line 475) so that it subtracts both.
4. Run summary: `local_placeholder_rows: {baseline, candidate}` (row sums) and `local_placeholder_objects: {baseline, candidate}`, next to `local_anchor_rows`.
5. `ELF_INVENTORY_REVISION` becomes 11.

**Still rejected (unchanged):**
- a nameless GLOBAL, WEAK or UNIQUE row in any section;
- a nameless LOCAL row whose section is `ABS`, `COM` or anything that is neither `UND` nor a valid numeric section;
- any readelf diagnostic outside the sh_info class;
- export+export duplicates.

**Rationale (for `DECISIONS.md` and `references/correctness.md`):**
- The dynamic linker satisfies symbol lookups only from GLOBAL, WEAK or unique *defined* symbols. A LOCAL entry never takes part in symbol lookup, an undefined entry defines nothing, and an entry with no name cannot be looked up.
- So such a row can neither hide a removed export nor stand for an unmet import.
- Linkers commonly leave such zeroed local slots when a symbol that already had a dynamic-symbol slot is later made local (for example by a version script or hidden visibility). This also matches the readelf warning class "local symbol … at index >= .dynsym's sh_info", which these objects carry.

### 3. Kit revision 14

Extend kit revision 13, minimal change:
- print `local_placeholder_rows` and `local_placeholder_objects` from the run summary (print `not recorded` for rc6 and older reports);
- the `d_dup_import` line also prints the placeholder row total.

Test it on an rc7 report and an rc6 report, publish it at the same path as revision 14, push it as soon as it is tested, and give the SHA-256.

### 4. Tests (all required)

- **T-LOCAL-UND:**
  - import+import duplicates, nameless LOCAL NOTYPE `UND` rows beyond sh_info and the matching sh_info warnings → export inventory COMPLETE, object complete, informational diagnostics include `IMPORT_DUPLICATE_ENTRIES`, `DYNSYM_SH_INFO_LOCAL` and `DYNSYM_LOCAL_PLACEHOLDER_ROWS`;
  - the placeholder rows are in neither `imports` nor `exports`;
  - a nameless GLOBAL `UND` row → still `DYNSYM_ROWS_INCONSISTENT`;
  - a nameless LOCAL `ABS` row → still inconsistent;
  - placeholders plus one other readelf warning → still UNKNOWN;
  - placeholders together with export+export duplicates → still UNKNOWN.
- **T-LOCAL-UND-E2E:** a library pair where both sides carry placeholder rows and the candidate has dropped one export → the removal is now graded (INCOMPATIBLE, or the review kind its policy selects) instead of UNKNOWN `EXPORT_INVENTORY_INCOMPLETE`.
- The rc6 anchor tests still pass.
- Use readelf-output fixtures or patched headers; never execute analyzed binaries.
- Full suite, `compileall`, `git diff --check`.

### 5. Steps

- **Step 0:** verify the commit; copy the prompt; record §1; commit, back up and push.
- **Step 1:** D-LOCAL-UND with tests.
- **Step 2:** kit revision 14 (publish and push as soon as it is tested).
- **Step 3:** packaging: `VERSION` becomes `1.5.3-rc7`, CHANGELOG, documentation. **No tag and no Release.**
- **Step 4:** report; commit, back up and push.

### 6. Constraints

- Never execute analyzed ELF files.
- No sudo, no host mounts, no network beyond GitHub push/pull.
- All writes stay in the workspace.
- `main` only. No branches, PRs, force-push, history rewrite, or tags. **No GitHub Releases.**
- New fields are appended; readers keep reading rc1 to rc6 reports.

### 7. Final report format

1. Step 0 state.
2. Changes, with SHAs.
3. Test results (counts) and the new test names.
4. Kit revision 14 SHA-256 and the commit that publishes it.
5. The rc7 commit SHA.
6. Deviations, if any.
