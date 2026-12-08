# Schema 1.2 (with conservative 1.0/1.1 import)

Each image has an independent JSON manifest:

- `schema_version`, `collector_version`, `collection_mode`, `tools`.
- `image`: name, source, format, user-declared toolchain, observed architecture list, os_version keys, kernel_version configuration-file labels.
- `elf_objects`: path/size/complete, metadata, exports/imports (lossless raw name, base_name, version, default_version, version_index, version_file on imports, size, value, type, binding, visibility, section), needed, SONAME, loader/search paths, version_definitions (index/name/parents/flags), version_requirements (file/name/index/flags), ARM attributes/EABI/PCS, TLS/sections/C++/unwind inventories, evidence. Full raw relocation/version text is external evidence.
- `collection_complete`, `loader_environment`, `loader_configuration`: inventory completeness, explicit effective loader model, collected ld.so.conf evidence.
- `sdk_headers`: SDK path and provenance, distinct from runtime image headers.
- `public_headers`: origin (`runtime_image`), path/hash, tokens, body_tokens, macros (kind/replacement), declarations, includes, conditions, context_hints, evidence.
- `packages`: installed records only, name/epoch/version/release/arch, provides/requires/conflicts/obsoletes (name, raw RPM flags, version), files, collection_status, provenance (kind/source/query/evidence), evidence. Parallel NEVRAs are retained.
- `available_packages`: RPM archive metadata, not installed ownership. `package_inventory`: status, installed_count (null if unavailable), reason and archive counts/status.
- `sdk_package_manifest`: explicitly associated SDK inventory, separate from runtime ownership.
- `expected_tests`: stable ET IDs, compiler/source/SDK identities, build provenance, configured target ABI, expected artifact, reference/destination images, required stages, actual stage results, outcome, verification, evidence/reason. `test_manifest_audit` lists missing/duplicate/unexpected IDs.
- `filesystem`, `configurations`, `services`, `commands`, `ipc`, `security_interfaces`, `kernel`, `hardware`, `network`, `development`, `runtime_libraries`, `capabilities`.
- `limitations`: dimension, component, reason. Missing RPM DB and tool failures are explicit.
- `test_results`: ID, image/compiler/kind/status, compile success/argv/version/diagnostics or runtime output/return code/environment, evidence.
- `cross_matrix`: four compiler/image cells with explicit build_sdk/build_provenance/reference_image, header/runtime status, and compile/deployment/execution/behavior stages; on reuse these are prior observations, never a new execution.

Top-level `results.json` contains `schema_version`, direction, image identities, global status, summary (findings and separately executable test counts), per-dimension statuses, findings, tests, matrix, limitations, excluded dimensions, missing interface IDs, compatible normalized difference IDs and normalization policy. `findings.csv` exposes the same finding records as flat cells; nested values are JSON strings.

Every finding contains:

```json
{
  "id": "TC-content-derived-id",
  "dimension": "abi",
  "component": "/usr/lib/libexample.so.1",
  "interface": "example@VERSION_1",
  "baseline": "exported",
  "candidate": null,
  "status": "INCOMPATIBLE",
  "severity": "HIGH",
  "confidence": "high",
  "evidence": ["evidence/content-hash.txt"],
  "detection_method": "ELF dynamic export/version comparison",
  "potential_impact": "Existing consumers cannot resolve this export.",
  "recommended_action": "Restore the exported interface or validate affected consumers."
}
```

`index.html` is self-contained, with summary, dimension overview, four-way matrix, filterable escaped details limited to first 1000 findings (full JSON/CSV retained), missing interfaces, compatible/normalized differences and limitations. `summary.md` is CI-readable and limits incompatible detail rows to 200; it includes the full coverage table. `baseline-manifest.json`, `candidate-manifest.json` and `collection.log` are always emitted; report format flags control HTML/results JSON/Markdown/CSV. `evidence/` preserves collection outputs; `build/` holds generated compile sources/artifacts if applicable. No timestamps are added to findings just for display. `expected-tests.json` is the pre-execution plan; `expected-tests-results.json` is its reconciled outcome. Manifest reuse does not re-run or regenerate those original artifacts; reconciled expected tests remain in results/manifests.

Phase 8A adds `execution` and `quality_gate.execution_status`. `execution.collectors` carries per-side outcomes, failure reasons and evidence. For legacy manifests without execution records, execution remains UNKNOWN. New manifests retain GNU ld version-node markers under `elf_objects[].version_node_markers`. `exports` continues to describe lookup-visible interfaces, and version definitions and requirements remain separate. Original tool output is retained in Evidence.

A static finding is not counted as an executable test. Missing environments leave all runtime cells unknown. Empty evidence or an absent collection section is never evidence of success.

## Coverage and quality gates

`coverage_policy` defines counting units and denominators. Each `coverage.<dimension>` includes:

- `applicable`, `completely_verified`, `partially_verified`, `unexecuted`, `not_applicable`.
- `confirmed_compatible`, `confirmed_incompatible`, `unknown` (outcome counts).
- `complete_verification_coverage_percent` = 100 × completely_verified / applicable.
- `compatibility_percent` = 100 × confirmed_compatible / applicable.
- Compatibility aliases retained: `verified` = completely_verified, `coverage_percent` = complete_verification_coverage_percent; `compatible` / `incompatible` alias their confirmed counts. **Since 1.2, verified is no longer compatible + incompatible.**
- `units`: interface, status/compatibility, verification, required_checks, finding_ids, evidence, confidence, limitations. Each check has a unique local ID, status, verification, evidence, reason.

Outcome is IDENTICAL / COMPATIBLE / INCOMPATIBLE / UNKNOWN / NOT_APPLICABLE. Completeness is COMPLETE / PARTIAL / NOT_EXECUTED / NOT_APPLICABLE. A confirmed break plus unknown checks remains INCOMPATIBLE + PARTIAL and earns no COMPLETE credit. Duplicate finding rows cannot add coverage. Baseline ABI export and type-layout contracts are separate. Header obligations use expected IDs; runtime obligations use matrix cells and declared custom probes. Unsupported/missing inventory creates an unknown discovery obligation. N/A items leave the denominator; excluded/all-N/A ratios are null, never 100%.

`quality_gate` retains PASS/FAIL, thresholds and `failures` (coverage dimension/minimum/actual), adding `coverage_status`, `compatibility_status`, `compatibility_failures` and `strict_status`. A configured coverage shortfall returns CLI 1 independently of severity. Strict also rejects partial/unexecuted/unknown obligations. Compatibility failure preserves the configured severity threshold. Old finding counters under `dimensions` remain separate from coverage.

Loader findings add `resolution`, check_id, consumer_path/image, root_consumer/image, provider_path and ordered lookup-candidate evidence. Deep ABI findings retain coverage_unit and debug_coverage. Package attribution adds `package_ownership` with distinct consumer, candidate provider and root consumer associations, owner IDs, canonical path, target owners, status/reason. Finding CSV retains its original flat columns; structured additions are in JSON. Raw symbol names retain `@` versus `@@`.

## Package reports

`package_inventory` contains both runtime inventory statuses/counts, matched IDs, baseline_only/candidate_only, unresolved_matches, candidate_additions, available_archives, sdk_inventories, unassigned_interfaces and unassigned_finding_ids. Unknown installed counts are null. Candidate additions describe inventory additions only. Matching multiple NEVRAs never silently overwrites identities.

`package_results` retains every baseline installed package, including explicit SDK packages with scope `sdk`. Each row includes ID/name/arch/scope, baseline/candidate versions and full package metadata; availability, metadata, abi, api and linking obligations; overall, verification, confidence, limitations, coverage; owned_interfaces/candidate_interfaces (ELFs and full exports, headers, development files, ambiguous paths); finding IDs, missing interfaces and evidence. Per-package ABI/API/linking obligations expose their own coverage. Renamed/split/replacement candidates remain unresolved unless interface evidence establishes a relationship. Runtime ELF availability alone never verifies API compatibility.

`packages.csv` exports all baseline rows with identities/versions, ABI/API/linking/overall/completeness, coverage, finding IDs and limitations. Markdown shows the first 200 packages. HTML filters the first 1000 packages with expandable ELF/symbol/header/finding/gap/evidence previews (up to 100 items per field). Machine JSON/CSV remain complete. Candidate-only packages are represented in inventory additions, not misreported as baseline contracts. See [packages.md](packages.md).

## Migration

Importing schema 1.0/1.1 preserves confirmed failures, but prior successful tests and matrix cells become UNKNOWN with recorded_status on tests and migration_notes. Legacy ELF lookup completeness is untrusted. No old completeness credit or absent expected-test IDs are inferred. Recollect for 1.2 lookup, provenance and ownership metadata. Collector version 1.2.0-rc.1 invalidates earlier ELF cache entries. A reused manifest contains historical observations, not a new execution. Compare percentages only after aligning schema/denominators and required checks.

## Acceptance supplement (additive 1.2 fields)

- `package_inventory.count_reconciliation`: runtime/SDK declared installed count, discovered/assessed/unverified records and tri-state consistency. Inconsistent complete inputs are rejected on manifest read; direct aggregation downgrades them and reports null installed count.
- `candidate_assessments`: every reliable candidate installed identity, its match_status, baseline_assessment_id (if any), owned interfaces and finding IDs. This complements directional baseline `package_results`; it does not claim reverse compatibility. `unverified_package_records` retains records lacking installed provenance.
- `provider_consumers`: candidate provider package → consumer image/package, ownership status and finding IDs; root consumers are included. `interface_findings`: image/scope/path → dimension/finding IDs. Underlying RPM package file arrays remain the package → owned-path index.
- `replacement_hints`: possible rename/replacement or split based on shared owned file paths. Always UNKNOWN; never confirmed package lineage or automatic matching. Package rows add `match_status` and `replacement_hint`. `baseline_only` means no same-identity match, not proven interface removal.
- Complete interface N/A evidence yields overall NOT_APPLICABLE for data-only packages rather than manufacturing compatibility from metadata equality. Inventory/metadata coverage still has its documented denominator.
- `finding_integrity`: unique_findings, source_occurrences and deduplicated ID/occurrence counts. Exact duplicates are combined visibly. Conflicting ID payloads or unfinalized duplicate IDs are rejected instead of silently overwriting. CSV exports one row per unique finding; occurrence accounting is in JSON. Linker IDs include consumer/root/provider context so distinct affected roots are not duplicates.
- `quality_gate.compatibility_obligation_failures`: confirmed failing obligations without associated finding rows, treated as HIGH severity subject to fail_on. Global status includes confirmed obligation/test/package failures. Missing expected metadata invalidates prior successful matrix checks; recorded failures remain PARTIAL.
- HTML package/finding elements carry escaped data IDs/statuses for consistency auditing. Preview limits do not remove machine records. Candidate-only inventory is displayed separately.

## Final review / release candidate

Schema stays 1.2; collector is 1.2.0-rc.1. `elf_objects.resolution_metadata_complete` must be a boolean when supplied; absence is not a pass. Successful dynamic readelf collection records `resolution_metadata_evidence`. Old/incomplete manifests need recollection for lookup verification; do not manually add true to obtain coverage.

Compile target diagnostics separate `abi_status`, `isa_assessment` (probe/reference CPU tags) and `hardware_assessment`. ABI conflicts can remain INCOMPATIBLE while ISA evidence is UNKNOWN. CPU tag inequality alone is UNKNOWN; tag equality is not hardware capability proof.

`candidate_additions[].inventory_status` is ADDED; its compatibility `status` is UNKNOWN. Candidate assessment records likewise do not claim an untested package compatible. Missing-interfaces and normalized-differences HTML sections now filter first, then display up to 1000 matching records, with total/shown/hidden counts. JSON/CSV remain complete.

## Additive report projection v1.3

`enhance_report.py build` accepts schema 1.2 and leaves its detector schema unchanged. `overview.json` identifies `report_version: 1.3`, the source schema/path, per-image unique/attributed observed export totals, original coverage and status histograms. `validation.json`, `run.json`, `stages.json`, `source-before.json`, `source-after.json` and `resource-samples.jsonl` record reconciliation, time, memory, disk and immutable input hashes.

The enhancement preflight estimates new allocation as twice the on-disk bytes of the two input manifests, results JSON, findings CSV and package CSV, plus 1 GiB for SQLite work. It requires the remaining allocation plus a 1 GiB free-space reserve throughout the build. Resource records include the estimate and current required space. The 15 GiB allocation cap and memory limits still apply.

`report-index.sqlite` is a derived read-only browser index after build. `findings.payload` is zlib-compressed canonical JSON retaining every original field, with SHA256 in `payload_hash`; `id` is the original ID. `unassigned` preserves the original unassigned IDs. `packages.assessment` preserves original ABI/API/Linking/Overall/Verification/Coverage/Confidence/Limitations fields, not a recalculated verdict. `elf`, `aliases`, `ownership`, `symbols`, `pairs` and `differences` expose report-only identities and observations. `groups` plus `findings.group_id` retain one membership for each original Linking finding; roles/ELF/package references retain separate attribution paths.

Five complete CSVs provide package counts, ELF counts, symbol differences, Linking groups and UNKNOWN reasons. Additional `finding-index.csv`, `linking-group-members.csv`, `unassigned-findings.csv` support independent ID audits. Nested package/ELF statistics are flattened into dotted column names; symbol attributes and group keys remain JSON-valued CSV cells. Nulls serialize as UNKNOWN. Formula-leading text is escaped for spreadsheets; exact original values remain in SQLite. Difference types are MISSING/ADDED/TYPE_CHANGED/CODE_SIZE_CHANGED/DATA_SIZE_CHANGED/SIZE_CHANGED_UNKNOWN/VISIBILITY_CHANGED/BINDING_CHANGED/VERSION_CHANGED/MATCHED/UNKNOWN. A changed symbol can emit multiple attribute rows; aggregate changed-symbol counts count the symbol once.

PR #2 correction: equal FUNC/IFUNC types use CODE_SIZE_CHANGED (machine-code observation); equal OBJECT/TLS types use DATA_SIZE_CHANGED (data interface size observation); unknown or differing types use SIZE_CHANGED_UNKNOWN. Original attributes, versions, Finding IDs, evidence and source compatibility statuses remain intact. `changed` retains its original all-change meaning; additive `code_size_changes`, `data_size_changes`, `unknown_size_changes` and `potential_abi_attribute_changes` distinguish observations per ELF/package. Potential ABI attributes include type/version/binding/visibility/data size changes, never a new compatibility verdict; categories can overlap for one symbol.

Linking groups expose distinct `(image, package_id)` counts: `associated_package_count` (union), `affected_consumer_package_count`, `affected_root_package_count`, `provider_package_count`, with corresponding `observed_*` counts. Roles overlap and must not be summed. Complete counts conservatively require complete ownership for every required role; otherwise null/UNKNOWN. The legacy `affected_package_count` and `observed_affected_package_count` retain their union semantics and are explicitly deprecated via the definition field. HTML labels the union as associated packages. Direct/root consumer counts only accept normalized absolute file paths and known image identities. NULL/empty/nonstandard paths are excluded from observed distinct counts and separately counted as not recorded; complete counts remain UNKNOWN. These counts establish recorded paths, not target execution.

Groups use recorded status/resolution/interface/check/provider/image direction and baseline/candidate values. Missing resolution is NOT_RECORDED, not an inferred diagnosis. Counts of known owners/consumers and complete affected counts are separate; evidence-file presence never establishes loader verification. `finding_index` gives the SQLite group lookup and the browser supports paged members and exact ID lookup. JSON/CSV are complete; HTML/API pages cap at 100 rows (UI uses 50), displaying matching total and rows outside the page.

Package list responses defer full coverage/limitations to the individual package endpoint; group list responses defer full group keys/evidence arrays to the group endpoint. These fields can be several MiB per record. Complete detail endpoints, SQLite payloads and CSVs retain them without truncation.
## v1.6 static resource and runtime additions

- Manifests append `resource_bytes` per observed ELF. It contains
  `file_bytes`, `load_file_bytes`, `load_mem_bytes`, `section_total_bytes`
  and a `section_bytes` category map. JSON null denotes missing data.
- RPM records append weak dependency arrays, `scriptlets`, `triggers`
  and available RPM header size fields. Scripts contain their
  interpreter, SHA-256 and UTF-8 byte length. The RPM evidence retains
  the original XML.
- `run-summary.json` appends `resource_gate`, compact `resource`
  totals and budget counts, `package_field_changes` and
  `compiler_runtime_summary`. Deprecated size Findings are omitted.
- Resource CSVs include scope, directory, addition/removal and budget
  rows, per-object and per-package measurements, and observed partition
  or filesystem measurements when applicable. Historical unknown fields
  render as `not recorded`.
- `compiler-runtime.csv` has family totals and individual transition
  rows. The aggregate closure counts distinguish verified and incomplete
  objects. Plain CSV sidecars have SHA-256 and byte length in the
  artifact ledger.
- Package reasons `WEAK_DEPENDENCY_CHANGED`, `SCRIPTLET_CHANGED` and
  `TRIGGER_CHANGED` describe static header observations. Runtime reasons
  `MIXED_CXX_RUNTIME` and `MIXED_UNWINDER` describe verified static
  closures. Legacy manifests can omit all the new fields.

Image comparisons can append `statistics.requirements` with scope
`IMAGE_AVAILABLE_SET`, using the repository report's `by_kind` and `by_reason`
fields. Compiler-runtime closure counters carry a scope per image.
`kernel_modules` counts paired module paths, measured version magic and changed
import CRCs. Missing measurements have separate counters. A module with both
changes carries both codes in `module_reason_codes`.

## Additive structured analysis 1.4

`report_schema: "1.4"` identifies additive analysis fields. Manifest `schema_version: "1.2"` and compact summary `schema` remain unchanged so existing report readers continue to accept older reports. `ELF_INVENTORY_REVISION = 15` invalidates prior collected-object caches.

An ELF's `structure` field contains status, reason codes, conservative executable kind, counts and a `detail_file` reference. Full sections/program headers, section mappings, dynamic tags and RELR offsets are in `structure/<payload-sha256>.json.gz`. The hash identifies canonical uncompressed JSON. The compressed artifact also has CRC/length/SHA evidence in the artifact ledger. These files are verified and restored on reuse. Structural success never establishes export, ABI or runtime completeness. Partial parsing retains independently observed geometry under `observed` in its detail, without claiming a complete inventory.

Coverage adds `analysis_counts` (D applicable obligations, A obligations with some performed analysis, P confirmed compatible, F confirmed incompatible) and `analysis_rates` (A_over_D, P_over_P_plus_F, P_over_D). Rates are fractions; existing percentage fields retain their original units. Zero denominators and excluded dimensions have null rates. NOT_APPLICABLE obligations are outside D; partial analysis may count toward A without counting toward P or F.

Run-summary `measurements` is keyed by image side and stage. Wall time is the union of active worker intervals; worker_seconds is their sum. `process_peak_rss_bytes` is the Linux process high-water mark, not stage-attributed memory. Measurements are not persisted in reusable manifests. `structure` aggregate counters expose observed status/reasons only; no real-image acceptance is inferred from local fixtures.

## Additive structured detail (report schema 1.4)

Image-only `rootfs_content` stores counts, named gaps and bounded-page content-addressed references. Full path/type/original-mode/size/SHA records are projected into `structure-rootfs-files.csv.gz`. It does not modify old filesystem records. Hash absence and partial path inventories cannot prove deletion. Repository archive paths are excluded from this runtime-rootfs stage.

`loader_profile` contains image-derived config/cache summaries and a verified detail reference. Raw cache entries, flags, hwcap and provider identities stay in detail/CSV/SQLite. `image_loader_environment` is separate from the original operator `loader_environment`; it cannot manufacture process credentials, namespaces, AT_SECURE, preload or HWCAP. Config directories describe cache construction, not a proven default search path. Missing/incomplete same-image providers prevent selection credit.

An ELF's `functions` references a bounded static inventory: source priority is complete symtab, exact-Build-ID debug symtab, then observed dynsym. Mode, DATA, unattributed, undecoded and decode-failure bytes remain separate. The decoder is a recognized host LLVM ELF, never the input ELF. Absent LLVM is NOT_EXECUTED. `functions/baseline.csv.gz`, `functions/candidate.csv.gz`, `codegen-diff.csv.gz` and structural CSV projections remain available without SQLite; the index exposes a `functions` view over verified analysis records. Full disassembly is not retained. Function-layer P/F remain zero without separately verified function contracts; a missing inventory gives null D and ratios. A is only exact one-to-one static inventory matching.

ISA features are observed in bounded explicit-mode ranges. Only an explicit unsupported target feature produces UNKNOWN/HIGH `UNSUPPORTED_ISA_CANDIDATE`, with guard status NOT_VERIFIED. Attributes from candidate runtime objects describe minimum object requirements, not physical CPU capability or absence of optional instructions. Build observations, declared labels and comparability factors remain separate from compatibility proof.

Known target-page mapping checks use `(p_vaddr - p_offset) % page_size`. Small positive p_align alone is UNKNOWN; only complete geometry with actual target-page incongruence can confirm the structured mapping failure. This replaces the earlier small-alignment-only rule in new output. Historical reports are not rewritten.

`report_schema: "1.4"` is independent of the retained `schema_version: "1.2"`. New ELF summaries point to verified, content-addressed gzip detail; they do not inline large tables. See [structured analysis](structured_analysis.md) for field meanings, output projections, conservative target contracts and incomplete-collection semantics. New static observations preserve earlier Finding ID/status/reason records. New measurements stay outside manifests. New coverage rates expose D/A/P/F, A/D, P/(P+F), P/D with null zero denominators. Large report indexes link to bounded offline pages; full original records remain available separately.
