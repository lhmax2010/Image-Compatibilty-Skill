> **FOR CODEX ONLY.** If you are ClineSR or another agent, stop: this is not your task.

# Codex Work Package WP-11
## Resumable image preparation, batch runs with one index, review-queue priority → v1.6.0-rc6

Start **only after the PM has accepted WP-10 (v1.6.0-rc5)**. Put this file at `docs/pm/work-packages/WP-11/PROMPT.md`.
Same rules as WP-10:
- Claude is the PM and reviews your commits; communicate in English;
- no names in commits; validation data stays in `.local-work/`;
- `main` only; no tags or Releases;
- never execute analyzed binaries.

Target: report by **Dec 9**.

### 0. Why (record as D-PREP-PLAN, D-PREP-RESUME, D-BATCH, D-REVIEW-PRIORITY, D-STATUS-WORDING)
Your SR 20261127 run needed manual pairing of five image profiles. One profile had no archive. You hit storage stalls, sandbox device limits and too little temporary space. The batch index had to be written by hand afterwards. All five reports said `PARTIAL`, which reads as "report unfinished". The largest review queue was 494 groups / 36,002 symbols with no order.

### 1. D-PREP-PLAN: a plan before any extraction
`compat_workflow.py plan` takes two release sources: local folders, or folder/URL lists given in a JSON file. It writes `plan.json` and `plan.md` and changes nothing.
- Pairable profiles/architectures; profiles present on only one side (for example, an archive missing).
- Per archive: size, checksum status (when the release publishes one), and the recognized layers (the existing `--inspect`), without extraction.
- Partition scope per pair: which partitions are extractable with the configured extractors and which are not (EROFS feature masks, VDFS).
- Required host tools and whether each is present.
- Estimated temporary space and report space, compared with the free space of the work directory.
- Each pair gets `READY`, `BLOCKED (reason)` or `PARTIAL (reason)`.

### 2. D-PREP-RESUME: preparation in stages with receipts
Preparation runs in stages:
1. archive verified;
2. partition selected and extracted;
3. filesystem extracted;
4. ELF/package inventory collected.

Each stage writes a receipt with input hashes and output hashes. A rerun skips a stage only if its receipt matches its inputs and its outputs still hash the same; otherwise it redoes that stage and everything after it. A failure in one stage stops that pair only, with the reason recorded. Show free-space and temporary-space checks before each heavy stage.

### 3. D-BATCH: run every pair, then one index
`compat_workflow.py batch --plan plan.json --output DIR` runs the comparison for each `READY` or `PARTIAL` pair, one after another:
- a failing pair does not stop the batch;
- `--max-parallel` stays 1 by default.

It then writes `batch-index.html` and `batch-summary.json`. For each pair:
- report generated: yes or no;
- required checks completed: yes or no, with the list of checks that did not run;
- the two answers from WP-10 A1 (prebuilt-binary risk; candidate self-consistency);
- coverage (path and unique content);
- the INCOMPATIBLE count, review groups, kernel-module summary and resource headline;
- provenance (WP-10 A4);
- the stage and reason for any failure.

Add a batch-level total and the list of blocked pairs.

### 4. D-REVIEW-PRIORITY: an ordered review queue
Keep the full queue and the existing decision file format. Add a priority tier per group, and sort by tier, then by symbol count:
- **Tier 1:** the library has a development package or headers in the input (a public interface), and at least one removed symbol has no export with the same demangled name on the candidate side.
- **Tier 2:** public interface, and every removed symbol has a same-demangled replacement with a different mangled name. That is a mangling change like the `absl::Cord` case; tag those symbols `MANGLING_CHANGED`.
- **Tier 3:** everything else.

Use `c++filt` from binutils, run on symbol names only and never on binaries. Without `c++filt`, all groups stay in tier 3 and a coverage note says so.

Tag `MANGLING_CHANGED` on INCOMPATIBLE export findings too, with the candidate's replacement name in evidence. That tells a reader the function still exists but prebuilt consumers cannot bind to it.

### 5. D-STATUS-WORDING: "report complete" separate from "analysis coverage"
`run-summary.json` gets `report_status` (`COMPLETE` when all report files were written and their integrity checks passed). The first line of summary.md and index.html reads, for example: "Report complete. Analysis coverage: partial — requirement check not run (no loader profile); 148 paths unreadable (1 unique file)."
Keep the existing fields unchanged.

### 6. Tests
- **T-PLAN:** pairable, one-sided, unsupported-filesystem and low-space cases.
- **T-RESUME:** a completed stage is skipped; a changed input reruns that stage and the later ones; a corrupted output is detected.
- **T-BATCH:** one pair fails mid-way; the others finish; the index shows the failure stage.
- **T-REVIEW-PRIORITY:** tier assignment with and without a replacement symbol; `MANGLING_CHANGED`; no `c++filt` → tier 3 plus a note.
- **T-STATUS-WORDING.**
- Full suite, `compileall`, `git diff --check`.

### 7. Validation
Rerun the SR 20261127 set as one batch from a fresh `plan`. Then rerun it once more to show the resume path skips completed stages. Report, as counts, the time saved and the batch-index contents (no names). VERSION becomes `1.6.0-rc6`, with a CHANGELOG entry. Commit and back up after each step.

### 8. Final report format
1. Changes per step, with SHAs.
2. Test results and new test names.
3. Plan and batch output for SR 20261127, as counts.
4. Resume timing.
5. Review tier counts per image.
6. The v1.6.0-rc6 commit SHA.
7. Deviations.
