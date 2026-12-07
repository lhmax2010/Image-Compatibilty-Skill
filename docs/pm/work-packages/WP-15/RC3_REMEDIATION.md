# Candidate rc3 remediation

Scope: RC3_SCOPE.md; accepted R15 implementation: 07dfc7177b7640aebf6fed26b2957a926147baad. Preserve all historical inputs, reports and archives. No target executable runs.

## R12 — export evidence guard

The removed-export/default-lookup branches checked candidate completeness, while baseline completeness mainly controlled review and added-interface grading. Independently reproduced: a baseline with one retained export and a garbled advertised dynsym row still emitted a confirmed removal against a complete candidate. A partially collected candidate also allowed a confirmed data-size/type change. The readelf-shaped fixture and both directional controls reproduce these cases.

The comparison now checks both inventories before confirming export-derived losses/changes. A guarded observation is UNKNOWN / EXPORT_INVENTORY_INCOMPLETE, with the would-be reason in scope_original_reason and export_inventory_guarded=true. Existing would-be finding IDs and evidence remain attached; historical reports are not rewritten. Additions and independent target-machine/PCS checks retain their rules. Version-definition losses and pending weak removals are covered. NOT_APPLICABLE and debug-only objects are not counted as incomplete export inventories.

Run summaries count guarded_findings by would-be reason and objects_with_incomplete_inventory per side. Guarded observations contribute coverage gaps, not confirmed prebuilt risk or weak-review groups. Candidate self-consistency remains an independent available-set evaluation. The older partial-inventory size assertion and its report-browser filter were tightened to the newly authorized UNKNOWN behavior. The actual lossless JSON/CSV/SQLite/Evidence round trip still passes.

## R13 — incomplete-status attribution

Reproduced the exact empty-reason shape with a successful readelf collector and RPM_DATABASE_NOT_FOUND / NOT_EXECUTED: execution aggregation includes both, while requested-work completion excludes the absent package database. The old partial-reason loop visited only incomplete requested checks, so it emitted no collector reason. Every non-COMPLETE execution aggregate now retains actual applicable receipt reasons/counts, including missing/failed/partial receipts and the distinct no-applicable-collector case. The package inventory and CI semantics are unchanged; missing packages are never inferred from a missing database.

Coverage completeness has independent mandatory obligations, such as ABI type/layout and loader/symbol scope, even when no SDK/runtime provider was explicitly requested. Count incomplete required checks per dimension into coverage.partial_reasons; unknown observations that leave a partially verified obligation also receive an explicit code. This is distinct from the requested-work list. Both Markdown and HTML render the fixed reason codes and counts as readable text.

A separate red control proved that a structurally classified MALFORMED_ELF, already NOT_APPLICABLE in ABI/linking, incorrectly received an unexecuted generic ELF contract. That ELF obligation is now NOT_APPLICABLE too. Classification/counters remain visible; export denominators remain unchanged. Static export-inapplicability, virtual filesystem exclusions and failed excluded siblings do not independently lower the scoped checks. Genuine loader/DWARF/collector gaps retain their status and counted explanations.

The PM supplied native aggregate counts, not the raw native rc2 receipts/coverage units to this workspace. The collector mismatch and malformed-object defect are locally reproduced code causes; their individual contribution to that particular server report is not fabricated. The new kit exposes both reason maps so its next native run can reconcile them directly.

## R14 — reference transitions

The validator retains the aggregate reason delta and additionally join original CSV Finding IDs in both directions. Stream tool CSV through the shared bounded reader; retain only identity, status, reason and component in a private disk-backed join. Stream manifest records one object at a time. Public output contains anonymous object indices, would-be reason counts, counterpart ABSENT/NOT_INCOMPATIBLE counts and reference/current inventory status/reason, never component paths or Finding IDs.

Attribution is VERIFIED only with complete identity reconciliation and object inventory evidence. Missing/corrupt manifests, duplicate IDs, an ID changing component, missing CSV columns, ambiguous components or changed inputs retain PARTIAL with a counted reason. Object indices are local to this comparison; inventory lookup uses the recorded component path. NOT_PRESENT describes that path in a manifest, never proof that another provider is absent. Optional reference failure cannot stop extraction/comparison. The temporary join is not the separately deferred full enhanced SQLite acceptance and makes no claim about that task.

The first full regression exposed one additional historical assertion selecting EXPORT_NOT_OBSERVED. Its four removal-context observations now select EXPORT_INVENTORY_INCOMPLETE with scope_original_reason=EXPORT_REMOVED; importer/class counts remain the same. No production grading was relaxed to satisfy it.

## Permanent verification

test_rc3_correctness.py contains the export guard and completion-source controls. test_rc3_reference.py covers both transition directions, large CSV fields, absent/UNKNOWN counterparts, corrupt/missing manifests, duplicate IDs, new objects and name-free output. The existing test_static_fixes.py pipeline independently verifies full JSON/CSV/SQLite payload preservation and browsing after the guarded status change. R15 controls and actual host-only sandbox I/O remain in test_rc3_validation.py and test_native_validation.py.

Full fixed-source and unpacked-package results, reproducible archive identities and remaining native boundaries will be recorded in RC3_ACCEPTANCE.md and RC3_VALIDATION.json after packaging.
