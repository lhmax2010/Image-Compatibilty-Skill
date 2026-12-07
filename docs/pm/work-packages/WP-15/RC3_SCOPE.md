FOR CODEX ONLY — R15 (07dfc71) is fine. Full text of R12–R14 for 1.8.0-rc3 (with R15):

Context from the native rc2 run (system partition, both sides): unique-content export coverage 100% (4,603 / 4,601); collectors and
export_inventory COMPLETE; 0 failed requirements; unknown 15,924. EXPORT_REMOVED went from 4,218 (the 1.7.0 reference) to 4,122. The PM attributed
the −96 by finding id: all 96 are ABSENT in rc2. They come from exactly 6 objects whose 1.7.0 baseline export inventory was incomplete
(DYNSYM_ROWS_INCONSISTENT ×3: −43, −25, −4; VERSION_RECORDS_INCONSISTENT ×3: −22, −1, −1). They were false positives from misparsed rows, which
G9a/G9b removed.

R12. Correctness guard (EXPORT_INVENTORY_INCOMPLETE). A finding derived from an export inventory (export removed, binding / type / size / version
    change, default-version or version-definition loss) for an object whose baseline OR candidate export inventory is not COMPLETE must never be
    INCOMPATIBLE.
    - Emit it as UNKNOWN with reason_code EXPORT_INVENTORY_INCOMPLETE, keeping the would-be reason in scope_original_reason (or an equivalent
      existing column).
    - Count these in run-summary: guarded_findings by would-be reason, and objects_with_incomplete_inventory per side.
    - NOT_APPLICABLE objects (static executables, malformed ELF) are not "incomplete" for this rule.
    - Tests:
        * a synthetic baseline whose dynsym has garbled rows (as before G9a), so the old false removals now come out as UNKNOWN /
          EXPORT_INVENTORY_INCOMPLETE;
        * a complete pair, unchanged;
        * a candidate-incomplete case.
    - Check that review grouping and the two top answers handle the new UNKNOWN reason (prebuilt_binary_risk counts it as coverage, not as a
      risk).

R13. No PARTIAL without a reason. On the rc2 system report, execution_status = PARTIAL and coverage_status = PARTIAL, while
    execution.partial_reasons = {} and required_checks_not_executed = []. Every execution or coverage status that is not COMPLETE must list at
    least one reason code with a count:
    - execution.partial_reasons;
    - a coverage.partial_reasons equivalent.
    Find the actual source of this PARTIAL (for example the failed sibling /opt partition carried into the system-only report, virtual
    filesystem exclusions, requirement unknowns, or malformed ELF counts), report it, and expose it.
    - If the source is something that by design must not lower completion (virtual filesystem exclusions, NOT_APPLICABLE objects), fix the
      status instead.
    - Tests per source.

R14. Reference attribution in the validator. When --reference-system-report is given, the validator also prints, count-only:
    - findings that are INCOMPATIBLE in the reference and absent or not INCOMPATIBLE in the new run, grouped by would-be reason, and by object
      (anonymized index) with that object's reference export-inventory status / reason code;
    - the same in the other direction (new INCOMPATIBLE findings not INCOMPATIBLE in the reference).
    Set component_attribution = VERIFIED when every delta is attributed to objects, otherwise PARTIAL.
    - Read the reference findings.csv through the R1 helper.
    - Test with synthetic reference and new reports.

Then build 1.8.0-rc3: VERSION 1.8.0-rc3; the package twice byte-identical into docs/pm/hq-package/v1.8.0-rc3/; the kit updated; package acceptance
incl. the minimal PATH. Report the commits, test counts, and the package and kit sha256. Also save this message as
docs/pm/work-packages/WP-15/RC3_SCOPE.md in the first commit (backup).
Rules unchanged: main only; git push / git pull only — no Releases, tags, Actions or API; no names in commits; never execute target binaries.
