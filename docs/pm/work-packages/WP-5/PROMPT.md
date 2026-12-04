> **FOR CODEX ONLY.** If you are ClineSR or another agent, stop: this is not your task.

# Codex Work Package WP-5
## Identical-object proof, reviewable owner review, report size for full repositories → v1.5.3-rc3

You are the implementation engineer for the Tizen Image Compatibility Skill. Claude is the technical PM and independently reviews your commits, tests and evidence. Communicate in English. Do not invent product requirements. If something here is ambiguous, or a demonstrably smaller and safer solution exists, implement the safe interpretation and disclose the deviation.

**Input files** (in `$DOWNLOADS` = `<codex-workdir>/Downloads`; copy them yourself, do not delete anything there):

| File | Put it at |
|---|---|
| `WP-5_CODEX_PROMPT.md` (this file) | `docs/pm/work-packages/WP-5/PROMPT.md` |
| `vd1_measure.sh` (revision 8, SHA-256 `735ae9920d77605b8c0fd56c63bc2cb1a3bf36b2d35bdc1d56989f50b15c9057`) | `docs/pm/clinesr/vd1_measure.sh` (see §2) |

Starting commit: `c34ec353eb7b10ffe5602293d1b441ca7eeff4ff`. Target: report by **Dec 2**. VD-2 runs on rc3.

---

### 1. Record first (Step 0, in `DECISIONS.md` and `docs/pm/work-packages/WP-4/PM_REVIEW.md`)

**v1.5.3-rc2 (`fe5b1b3`) is accepted.** PM checks:
- 392 tests OK on the PM host.
- REV-HEAD: the console and `summary.md` headline show "Owner review: 9 … pending", and `review_gate` is `PENDING`.
- Kit revision 7 (`4a8b6ae5…`) was accepted with your allowlist and role-field fixes.

**Native evidence (ClineSR, Python 3.10.22):** `run_suite.sh` on rc2 gave run=392, failures=0, errors=0, skips=13, SUITE OK.

**VD real data, the same 600-package sample per side:**

| Metric | `2633672` | rc2 `fe5b1b3` | Projection ×9.5 to 5,693 |
|---|---:|---:|---:|
| Wall time | 223 s | 248 s | ≈ 40 min |
| Peak RSS | 1,535 MB | **926 MB** | ≈ 9 GB (server has 72 GB free) |
| Report | 1,316 MB | **620 MB** | **≈ 5.9 GB** |
| INCOMPATIBLE | 23,253 | **1,386** (1,380 `EXPORT_REMOVED`, 6 `DEFAULT_VERSION_LOOKUP_LOST`) | — |
| Owner review pending | — | **21,078** | **≈ 200,000** |
| Consumer requirements failing on candidate | 0 | 0 (51,387 satisfiable checked) | — |

Further rc2 results on this sample:
- **Copy relocations:** 108 baseline objects hold 826 entries; 140 checks satisfied, 0 failed. The `VERSION_RECORDS_INCONSISTENT` count fell from 108 to 1.
- **Binding:** 25,512 `SYMBOL_BINDING_WEAKENED` are COMPATIBLE; 729 are `GNU_UNIQUE_DROPPED`.
- **rc2 report bytes:**

  | File | Size |
  |---|---:|
  | `results.json` | **262 MB** |
  | `symbol-differences.csv` | 113 MB |
  | `findings.csv` | 77 MB |
  | `requirement-findings.csv` | 62 MB |
  | evidence | 49 MB |
  | manifests (together) | 28 MB |
  | `weak-export-review.csv` | 13 MB |
- **Unexplained, identical on both sides:**
  - 340 shared libraries per side: role `UNKNOWN`, `DUPLICATE_DYNSYM_IDENTITY`, about 35 readelf warnings each (≈12,200 per side, class "other"), `elf_complete` false.
  - 352 `extraction-errors.csv` rows per side at stage `elf`; the reason code is not in the allowlist.
  - The PM checked that LOCAL symbols are already excluded and that `foo@V1` / `foo@@V2` are handled correctly, so the source of the duplicates is still unknown. Kit revision 8 classifies it: export+export, import+import or export+import; binding, type and versioning; and whether each object is identical on the other side by build ID and size.

**Decision:** a **VD-2 dry run on rc2** over the full repositories runs now on ClineSR. Formal VD-2 runs on rc3.

### 2. Publish kit revision 8 first (Step 0)

1. Verify the SHA-256 of the downloaded kit; stop if it differs.
2. Revision 8 is revision 7 plus only these additions:
   - a fixed readelf class, `local symbol beyond dynsym sh_info`;
   - counts of objects identical across sides (same path, build ID and size);
   - for export-incomplete objects: identical-on-other-side, the duplicate source, and the binding/type/versioning of duplicated exports, as fixed labels;
   - extraction-error reason codes printed only if they match `^[A-Z][A-Z0-9_]{2,40}$`; tool basenames from a fixed set.
3. Your same-class privacy-fix authority applies. If you change the file, put the new SHA-256 in the first line of your Step 0 message.
4. Append a "Revision 8" record to `VD-1_PROMPT.md`. Commit, make the verified backup, **push immediately**.

### 3. Approved design

#### 3.1 IDENT — byte-identical objects are proven identical

- Compute the SHA-256 of every extracted ELF's bytes, in both repository and rootfs modes, streamed while extracting or reading. Store it as `sha256` in the manifest object.
- For each paired object with equal `sha256`:
  - emit one `IDENTICAL` interface finding with reason `BYTE_IDENTICAL_OBJECT`;
  - skip the export, binding and size diff for that pair: identity proves zero differences;
  - export-coverage and duplicate-identity UNKNOWN findings for that pair are **not** emitted, because identity makes them moot for the comparison;
  - record the inventory limitation once in the object's manifest and in the summary counter `identical_objects_with_incomplete_inventory`.
- Requirement checks still use each side's inventory as today. A consumer requirement satisfied in the baseline by an identical provider is satisfied in the candidate. Implement this as a direct consequence of identity, with its own reason `PROVIDER_BYTE_IDENTICAL` on the satisfied requirement row.
- Summary counters: `identical_objects`, `identical_objects_with_incomplete_inventory`.
- Tests:
  - an identical pair with an injected duplicate-identity inventory gives one IDENTICAL finding and no UNKNOWN coverage finding;
  - a one-byte difference falls back to today's path;
  - SHA-256 is computed from the bytes, not from RPM header digests. You may cross-check the header digest when one is available, and a mismatch is a `COLLECTION` error.

#### 3.2 DUP-ID — prepare, do not change classification yet

- Build fixtures for each duplicate source you can produce: export+export unversioned, import+import, export+import with the same name.
- Document for each source how glibc's `ld.so` resolves lookups. The dynamic linker walks the hash chain and takes the first matching defined, non-LOCAL entry. Say which source makes the inventory ambiguous for ABI comparison and which is harmless.
- **Do not change grading.** The PM decides once kit revision 8 data arrives, and you then implement it as a small follow-up.

#### 3.3 REVIEW-GROUP — make owner review practical

Today one row per symbol gives about 200,000 rows for the full repositories. The owner asked for the per-symbol list; keep it, and add library-level decisions.
- `weak-export-review.csv` becomes **one row per (package, SONAME or path)**:
  - `review_id`, `package`, `soname`, `path`;
  - a `symbols` count and counts per `cxx_class`;
  - up to 5 example demangled names (`;`-separated);
  - `review_decision`, `reviewer`, `review_note`.
- New `weak-export-review-details.csv`: one row per symbol, as today. It adds a `group_review_id` column and its own `review_decision` / `reviewer` / `review_note`.
- `--review-decisions` accepts either file, or both.
  - A symbol-level decision overrides its group's decision.
  - A group decision applies to every symbol in the group.
  - Unmatched IDs are reported and change nothing.
  - Both input files are read-only, and their SHA-256 values are recorded.
- The run summary `review` block adds `groups_required`, `groups_pending`, and keeps the symbol-level counts.
- The HTML and Markdown section lists groups sorted by symbol count, with the rationale paragraph unchanged.
- Tests:
  - a group ACCEPT with one symbol REJECT gives exactly one INCOMPATIBLE and the rest COMPATIBLE;
  - a group with no decision stays pending;
  - a details-only file still works;
  - the WP-4 per-symbol file format is still accepted (backward compatible).

#### 3.4 RPT-SIZE-4 — full repositories ≤ 3 GB

**Target:** on the 600-package VD sample the report should be ≤ 315 MB, from 620 MB. You cannot run VD, so prove the target with per-row and per-finding byte budgets on a synthetic fixture that reproduces the VD mix: many weak C++ removals, binding changes and requirement rows. ClineSR then measures it on VD.
1. **Measure first.** Give a byte attribution per field for `results.json` and `findings.csv` on that fixture: which keys or columns take the bytes. Today `results.json` is about 3.8 KB per finding.
2. **Deduplicate repeated text.**
   - `potential_impact`, `recommended_action`, `detection_method` and other per-finding texts that repeat go into a `texts` table in `results.json`. Findings reference them by key.
   - The enhanced index and the readers resolve them.
   - `findings.csv` keeps its columns: it may keep the text, or carry a `text_ref` with the text emptied, behind `report.inline_finding_text: true | false` (default `false`).
   - Document the reader impact in `references/workflow.md`.
3. **`symbol-differences.csv`.** The 600-package sample still writes 113 MB with 144,684 export CHANGED rows counted. Report how many rows are actually written per changed field. Rows are written only for ABI-relevant field changes (RPT-SIZE-3 rule); confirm or fix.
4. **`requirement-findings.csv`.** Rows whose only reason is `ALSO_UNSATISFIED_IN_BASELINE` are counted and not written by default (`report.requirement_rows: changes | all`, default `changes`). The findings keep their stored examples.
5. **Budgets on the fixture.**
   - `results.json` ≤ 1.2 KB per finding.
   - `findings.csv` ≤ 0.6 KB per row.
   - Total ≤ 50% of rc2 on the same fixture.

   Reconcile every row that is still written.

#### 3.5 Packaging

- `VERSION` becomes `1.5.3-rc3`, with a CHANGELOG entry.
- Update `references/workflow.md` for the review files and the new keys.
- **No tag and no Release.**

### 4. Out of scope

- DUP-ID grading.
- F-10 parallel collection: the dry-run wall time decides it.
- Larger MEM-SCALE refactors.
- EROFS real-tool validation: still waiting for a machine with the tools.

### 5. Steps

- **Step 0:**
  1. Verify the commit.
  2. Copy the inputs.
  3. Publish kit revision 8, then push.
  4. Record §1, then push.
- **Step 1:** IDENT. **Step 2:** REVIEW-GROUP. **Step 3:** RPT-SIZE-4. **Step 4:** DUP-ID fixtures and notes.
- **Step 5:** packaging.
- **Step 6:**
  1. Report.
  2. Commit, back up and push.
  3. Update `CODEX_STATE.md` around long runs.

### 6. Constraints

- Never execute analyzed ELF files.
- No sudo, no host mounts, no network beyond GitHub push/pull.
- All writes stay in the workspace.
- Do not change visibility, remotes, branches or tags. **No GitHub Releases.**
- New keys have defaults; new fields and columns are appended; readers keep reading WP-3b, rc1 and rc2 reports.
- Run the full suite; `compileall`; `git diff --check`.

### 7. Final report format

1. Step 0 state, with the published kit SHA-256.
2. Changes per item, with SHAs.
3. Deviations.
4. Test table.
5. IDENT before/after on fixtures.
6. REVIEW-GROUP example: group and symbol counts.
7. RPT-SIZE-4: byte attribution before and after, per-file table, budgets.
8. DUP-ID notes.
9. Backup and push evidence.
10. Open risks.
11. Recommended next step (one paragraph).
