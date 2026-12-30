# WP-25 item 6: SR first-screen before and after

Saved-input manifest replay; no extraction, device contact or target execution.
These are the complete rendered assessment sections. Each old example ID is
replaced by `1 example`; each current library and symbol name is replaced by
`1 library` / `1 symbol`. These are count placeholders, not object identities.
All numeric values, reason codes, ordering and collapsed-reference content are
retained. The private originals and full symbol details remain local.

## Before (baseline renderer)

```markdown
## Replacement assessment (static)

- **Proven failures:** 573 INCOMPATIBLE; 91 importer-evidenced confirmed risks.
  - 1 example / EXPORT_REMOVED
  - 1 example / EXPORT_REMOVED
  - 1 example / EXPORT_REMOVED
  - 1 example / EXPORT_REMOVED
  - 1 example / EXPORT_REMOVED
- **Cannot determine:** 13325 evidence-requiring UNKNOWN Findings; 51900 required-check gap occurrences (overlapping populations).
  - ABI_CONTRACT_NOT_VERIFIED: 0 Findings / 1 gaps. Complete evidence for this reason; see the original check.
  - ANALYSIS_DETAIL_BUDGET_EXCEEDED: 0 Findings / 2 gaps. Complete evidence for this reason; see the original check.
  - API_INVENTORY_UNAVAILABLE: 0 Findings / 1 gaps. Complete original inputs and collector evidence.
  - BEHAVIOR_NOT_VERIFIED: 0 Findings / 20746 gaps. Complete evidence for this reason; see the original check.
  - COMMANDS_EVIDENCE_MISSING: 0 Findings / 990 gaps. Complete evidence for this reason; see the original check.
- **Checked without issues:** 5223 COMPATIBLE / 65 IDENTICAL complete obligations.
  - elf: COMPATIBLE 23, IDENTICAL 0
  - abi: COMPATIBLE 2177, IDENTICAL 65
  - performance: COMPATIBLE 3023, IDENTICAL 0

<details><summary>Reference observations (76959)</summary>

- ALSO_UNSATISFIED_IN_BASELINE: 176
- ARM_ATTRIBUTE_EVIDENCE_INCOMPLETE: 45
- BUILD_ID_REMOVED: 2507
- CONTRACT_UNVERIFIED: 41
- DIMENSION_NOT_EXECUTED: 5
- DT_HASH_REMOVED: 634
- DYNAMIC_FLAGS_CHANGED: 26
- DYNAMIC_LOAD_INTERFACE_OBSERVED: 544
- EXECUTABLE_EXPORT_REMOVED_UNREFERENCED: 1640
- HARDENING_REGRESSED: 710
- INITIALIZATION_CHANGED: 2947
- PROGRAM_HEADER_CHANGED: 21939
- RELOCATION_COUNTS_CHANGED: 2232
- RELRO_CHANGED_OBSERVATION: 122
- ROOTFS_CONTENT_CHANGED: 3062
- ROOTFS_PATH_UNOBSERVED: 81
- SCRIPTLET_CHANGED: 2
- SECTION_LAYOUT_CHANGED: 2960
- STRUCTURE_EVIDENCE_INCOMPLETE: 2
- TEST_BINARY_SCOPE: 114
- UNIQUE_CXX_EXPORT_REMOVED_UNREFERENCED: 118
- UNWIND_TABLE_REMOVED: 1
- WEAK_CXX_EXPORT_REMOVED_UNREFERENCED: 37051

</details>

Runtime behavior not verified.
Only consumers observed in the images were checked; external contracts were not checked.
```

## After (item 6 renderer)

```markdown
## Replacement assessment (static)

- **Proven failures:** 573 INCOMPATIBLE; 91 importer-evidenced confirmed risks.
  - 1 library / 1 symbol (173 affected in-image consumers)
  - 1 library / 1 symbol (173 affected in-image consumers)
  - 1 library / 1 symbol (173 affected in-image consumers)
  - 1 library / 1 symbol (173 affected in-image consumers)
  - 1 library / 1 symbol (173 affected in-image consumers)
  - Without observed in-image consumers (counts only): EXPORT_REMOVED 481; DATA_SIZE_INCREASED 1.
- **Cannot determine:**

  Unfinished static checks (largest reasons first):

  - FILESYSTEM_EVIDENCE_MISSING — checks: coverage.filesystem. Provide complete file inventories and mode, ownership, link and content evidence for both images.
  - GNU_UNIQUE_DROPPED — checks: coverage.abi. Provide an owner review of GNU UNIQUE identity and interposition requirements.
  - CONTRACT_UNVERIFIED — checks: coverage.compiler_runtime, coverage.elf, coverage.filesystem, coverage.packages, coverage.security. Provide the declared contract and owner-reviewed consumer expectations for the named check.
  - DWARF_EVIDENCE_MISSING — checks: coverage.abi. Provide matching debuginfo to compare DWARF type/layout.
  - COMMANDS_EVIDENCE_MISSING — checks: coverage.commands. Provide command inventories and documented argument/exit contracts for both images.

  Evidence-requiring UNKNOWN Findings: 13325 (largest reasons first).

  - CONTRACT_UNVERIFIED: 6052 — Provide the declared contract and owner-reviewed consumer expectations for the named check.
  - GNU_UNIQUE_DROPPED: 4292 — Provide an owner review of GNU UNIQUE identity and interposition requirements.
  - RELRO_REDUCED: 1469 — Provide segment/page geometry and an owner review of required RELRO protection.
  - DT_NEEDED_CHANGED: 1366 — Provide loader search configuration and the affected consumers dependency closures.
  - EMBEDDED_CXX_RUNTIME_CHANGED: 83 — Provide link provenance and symbol-definition evidence for the embedded C++ runtime candidates.

- **Checked without issues:** 5223 COMPATIBLE / 65 IDENTICAL complete obligations.
  - elf: COMPATIBLE 23, IDENTICAL 0
  - abi: COMPATIBLE 2177, IDENTICAL 65
  - performance: COMPATIBLE 3023, IDENTICAL 0

<details><summary>Reference observations (76959)</summary>

- ALSO_UNSATISFIED_IN_BASELINE: 176
- ARM_ATTRIBUTE_EVIDENCE_INCOMPLETE: 45
- BUILD_ID_REMOVED: 2507
- CONTRACT_UNVERIFIED: 41
- DIMENSION_NOT_EXECUTED: 5
- DT_HASH_REMOVED: 634
- DYNAMIC_FLAGS_CHANGED: 26
- DYNAMIC_LOAD_INTERFACE_OBSERVED: 544
- EXECUTABLE_EXPORT_REMOVED_UNREFERENCED: 1640
- HARDENING_REGRESSED: 710
- INITIALIZATION_CHANGED: 2947
- PROGRAM_HEADER_CHANGED: 21939
- RELOCATION_COUNTS_CHANGED: 2232
- RELRO_CHANGED_OBSERVATION: 122
- ROOTFS_CONTENT_CHANGED: 3062
- ROOTFS_PATH_UNOBSERVED: 81
- SCRIPTLET_CHANGED: 2
- SECTION_LAYOUT_CHANGED: 2960
- STRUCTURE_EVIDENCE_INCOMPLETE: 2
- TEST_BINARY_SCOPE: 114
- UNIQUE_CXX_EXPORT_REMOVED_UNREFERENCED: 118
- UNWIND_TABLE_REMOVED: 1
- WEAK_CXX_EXPORT_REMOVED_UNREFERENCED: 37051

</details>

Names may be shortened; full confirmed-risk details: [confirmed-risk.csv](confirmed-risk.csv).

Runtime behavior not verified.
Only consumers observed in the images were checked; external contracts were not checked.
```


## Item 7: per-symbol grouping (saved SR replay)

Complete regenerated section; each symbol is replaced only by `1 symbol` and
its display rank. Ranks are count-only positions, not native identities.
Files and consumers are deduplicated within each symbol; sums across symbols
are not global unique totals. The preceding item 6 snapshots remain unchanged.

```markdown
## Replacement assessment (static)

- **Proven failures:** 573 INCOMPATIBLE; 91 importer-evidenced confirmed risks.
  - Confirmed-risk symbols: 8 across 52 distinct provider files; file/consumer counts are per-symbol, not additive.
  - 1 symbol (rank 1) — removed from 49 file exports; 173 in-image consumers
  - 1 symbol (rank 2) — removed from 12 file exports; 13 in-image consumers
  - 1 symbol (rank 3) — removed from 1 file exports; 3 in-image consumers
  - 1 symbol (rank 4) — removed from 6 file exports; 2 in-image consumers
  - 1 symbol (rank 5) — removed from 1 file exports; 2 in-image consumers
  - Without observed in-image consumers (counts only): EXPORT_REMOVED 481; DATA_SIZE_INCREASED 1.
- **Cannot determine:**

  Unfinished static checks (largest reasons first):

  - FILESYSTEM_EVIDENCE_MISSING — 17494 affected required-check instances; 17494 distinct inventory object paths. Checks: coverage.filesystem. Provide complete file inventories and mode, ownership, link and content evidence for both images.
  - GNU_UNIQUE_DROPPED — 4288 affected required-check instances; 293 distinct inventory object paths. Checks: coverage.abi. Provide an owner review of GNU UNIQUE identity and interposition requirements.
  - CONTRACT_UNVERIFIED — 4 affected named check groups. Checks: coverage.elf, coverage.filesystem, coverage.packages, coverage.security. Provide the declared contract and owner-reviewed consumer expectations for the named check.
  - DWARF_EVIDENCE_MISSING — 3023 affected required-check instances; 3023 distinct inventory object paths. Checks: coverage.abi. Provide matching debuginfo to compare DWARF type/layout.
  - COMMANDS_EVIDENCE_MISSING — 990 affected required-check instances; 990 distinct inventory object paths. Checks: coverage.commands. Provide command inventories and documented argument/exit contracts for both images.

  Evidence-requiring UNKNOWN Findings: 13325 (largest reasons first).

  - CONTRACT_UNVERIFIED: 6052 — Provide the declared contract and owner-reviewed consumer expectations for the named check.
  - GNU_UNIQUE_DROPPED: 4292 — Provide an owner review of GNU UNIQUE identity and interposition requirements.
  - RELRO_REDUCED: 1469 — Provide segment/page geometry and an owner review of required RELRO protection.
  - DT_NEEDED_CHANGED: 1366 — Provide loader search configuration and the affected consumers dependency closures.
  - EMBEDDED_CXX_RUNTIME_CHANGED: 83 — Provide link provenance and symbol-definition evidence for the embedded C++ runtime candidates.

- **Checked without issues:** 5223 COMPATIBLE / 65 IDENTICAL complete obligations.
  - elf: COMPATIBLE 23, IDENTICAL 0
  - abi: COMPATIBLE 2177, IDENTICAL 65
  - performance: COMPATIBLE 3023, IDENTICAL 0

<details><summary>Reference observations (76959)</summary>

- ALSO_UNSATISFIED_IN_BASELINE: 176
- ARM_ATTRIBUTE_EVIDENCE_INCOMPLETE: 45
- BUILD_ID_REMOVED: 2507
- CONTRACT_UNVERIFIED: 41
- DIMENSION_NOT_EXECUTED: 5
- DT_HASH_REMOVED: 634
- DYNAMIC_FLAGS_CHANGED: 26
- DYNAMIC_LOAD_INTERFACE_OBSERVED: 544
- EXECUTABLE_EXPORT_REMOVED_UNREFERENCED: 1640
- HARDENING_REGRESSED: 710
- INITIALIZATION_CHANGED: 2947
- PROGRAM_HEADER_CHANGED: 21939
- RELOCATION_COUNTS_CHANGED: 2232
- RELRO_CHANGED_OBSERVATION: 122
- ROOTFS_CONTENT_CHANGED: 3062
- ROOTFS_PATH_UNOBSERVED: 81
- SCRIPTLET_CHANGED: 2
- SECTION_LAYOUT_CHANGED: 2960
- STRUCTURE_EVIDENCE_INCOMPLETE: 2
- TEST_BINARY_SCOPE: 114
- UNIQUE_CXX_EXPORT_REMOVED_UNREFERENCED: 118
- UNWIND_TABLE_REMOVED: 1
- WEAK_CXX_EXPORT_REMOVED_UNREFERENCED: 37051

</details>

Names may be shortened; full confirmed-risk details: [confirmed-risk.csv](confirmed-risk.csv).

Runtime behavior not verified.
Only consumers observed in the images were checked; external contracts were not checked.
```
