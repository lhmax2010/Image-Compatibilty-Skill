> **FOR CODEX ONLY.** If you are ClineSR or another agent, stop: this is not your task.

# WP-5 Addendum A — P0: full-repository run aborts on duplicate export names

Put this file at `docs/pm/work-packages/WP-5/ADDENDUM_A.md`. It extends WP-5. **Do it first**: right after WP-5 Step 0 (kit revision 8), before IDENT. Then push it on its own, so ClineSR can repeat the full-repository dry run while you continue WP-5.

## A0. Evidence (record in `DECISIONS.md` and `ISSUE_REGISTER.md` as DUP-CRASH, P0)

The VD-2 dry run on rc2 used the full repositories: 5,689 common packages per side (9.6 GB and 9.4 GB), all copied.

- The tool ran 1,620 s, reached a 9,629 MB peak RSS, then exited **2**: `Input error: Duplicate required check ID in <path>`.
- The report directory holds only `collection.log`, `evidence/`, `requirement-findings.csv` and `run-summary.json`. The run summary says `BLOCKED` / `FAILED`. **No manifests were saved**, so the 27-minute collection cannot be reused.
- Source: `compat/coverage.py` `obligation()` raises `ValueError` when check IDs repeat. `coverage_report()` builds the ABI unit `path + ':exports'` with one `check('export:' + s['name'])` per entry of `dynamic_exports(obj)`. An object whose export list holds the same name twice therefore aborts the whole run. `main()` maps `ValueError` to exit 2, "Input error".
- **PM reproduction:**
  1. Take any rc2 rootfs report.
  2. In both gzip manifests, append a copy of one object's first export.
  3. Run `tizen_compat.py --reuse <dir> --mode static --output <new>`.

  It gives `Input error: Duplicate required check ID in /usr/lib/libd.so.1:exports`, exit 2.
- The 600-package sample did not crash. So its 341 `DUPLICATE_DYNSYM_IDENTITY` objects were not export+export duplicates; the full repositories contain at least one that is.

## A1. Fix (approved design)

1. **Coverage never aborts on data.**
   - In `coverage_report`, build ABI export checks keyed by check ID. When the same ID occurs more than once, emit **one** check:
     - status `UNKNOWN`, verification `PARTIAL`;
     - reason `DUPLICATE_DYNSYM_IDENTITY`;
     - an `occurrences` count;
     - all related findings attached.
   - Apply the same merge rule inside `obligation()` for every dimension: merge duplicates the same way and add the limitation `DUPLICATE_REQUIRED_CHECK_ID`. It no longer raises.
   - Count merged duplicates in the run summary: `coverage_duplicate_check_ids`.
2. **One object cannot abort a repository run.**
   - Wrap the coverage computation per unit. An unexpected exception for one object becomes that unit's `UNKNOWN` / `NOT_EXECUTED` with reason `COVERAGE_UNIT_FAILED`.
   - Record the exception class name only, no message, in the summary counter `coverage_unit_failures`, and keep going.
   - Programming errors still surface in tests: in the test environment set `TIZEN_COMPAT_STRICT_INTERNAL=1` to re-raise.
3. **Save the collection before analysis.**
   - Write both manifests (gzip) as soon as collection finishes, before requirements, comparison and coverage.
   - When a later stage fails, the failure summary names the stage and says the manifests are reusable with `--reuse`.
   - Add the failed stage to `run-summary.json` as `failed_stage`.
4. **Exit codes.** A `ValueError` that is not an `InputError` and happens after input validation is an internal failure: exit **3**, not 2. Exit 2 keeps meaning invalid input or configuration.

## A2. Tests

- **T-DUPX:** the PM's reproduction as a test. The run completes and exits 0 or 1. The duplicated symbol's check is `UNKNOWN` with `DUPLICATE_DYNSYM_IDENTITY` and `occurrences == 2`, and `coverage_duplicate_check_ids == 1`. The other exports of the same object are unaffected.
- **T-UNIT-FAIL:** inject an exception into one coverage unit (mock). The run completes; the unit is `COVERAGE_UNIT_FAILED`; the counter is 1. With `TIZEN_COMPAT_STRICT_INTERNAL=1` it re-raises.
- **T-MANIFEST-FIRST:** force a failure in a stage after collection. Both manifests exist, `failed_stage` is set, and `--reuse` on that directory completes.
- **T-EXIT:** a post-validation non-input `ValueError` gives exit 3; a real `InputError` still gives exit 2.

## A3. Delivery

- Commit, make the verified backup, `git push origin main` immediately. Put the commit ID in the first line of your message to the owner, because ClineSR reruns the full-repository dry run on it.
- `VERSION` stays `1.5.3-rc2` until rc3 packaging.
- Then continue WP-5 (IDENT, REVIEW-GROUP, RPT-SIZE-4, DUP-ID, rc3), and include A0–A3 in the final report.
