# Offline workflow controller

Set `SKILL` to the directory containing `SKILL.md`. Run `python3 "$SKILL/scripts/compat_workflow.py" doctor` to inspect available tools without launching them. Copy [workflow.json](../examples/workflow.json) and edit its paths. Run `plan --config job.json`, then `run --config job.json`. Read `summary --output reports/job`; `status` returns its scope/status and completed exit-receipt fields.

| Field | Meaning |
| --- | --- |
| `baseline`, `candidate` | Two supported local inputs. Baseline consumers are evaluated on the candidate |
| `baseline_manifest`, `candidate_manifest` | Alternative pair of prior manifests. Reuse credits original recorded evidence and performs no new collection |
| `output` | New/empty directory outside source inputs. A run retains its exclusive reservation and evidence |
| `objective` | `EXPORT_SYMBOLS` (default), `PACKAGE_INVENTORY`, or `STATIC_REPORT` |
| `rpm_mode` | `payload` (default) or `metadata`. Export objectives require Payload |
| `mode` | `static` (default) or `quick`. Explicit SDK and Runtime operations use their existing CLIs |
| `baseline_rpm_fallback`, `candidate_rpm_fallback` | Both matching local RPM inputs, used only after an EROFS preparation blockage |
| `same_build_confirmed` | Operator declaration required with both fallback paths. The controller does not infer upstream provenance |
| `engine_config` | Optional trusted engine YAML. Relative legacy engine paths used by this workflow are interpreted from that YAML directory |
| `cache` | Dedicated private local ELF cache, optional and disposable. Reuse within a trusted account only |
| `index_output` | Optional separate enhanced report destination. Basic outputs remain available if this stage fails |

The workflow JSON uses only these fields and rejects duplicate keys. The directory containing it anchors relative paths. Explicit workflow inputs and mode take precedence over engine defaults. Legacy CLI relative paths continue to resolve from its invocation directory. Report, cache and index destinations must be separate. Use filesystem ownership to isolate unrelated users and do not share a writable cache across untrusted accounts.

For advanced stages configure SDK and target identities through [execution.md](execution.md). Keep credentials in company-approved credential stores or preauthenticated adapters. YAML and workflow JSON are trusted operator input. They can select host tools and are not a mechanism for running untrusted configurations.

Status dimensions are independent. An `INCOMPATIBLE` result can accompany a `COMPLETE` export objective and overall `PARTIAL` coverage. A metadata-only objective can complete while export collection is intentionally unexecuted. Rootfs detail CSVs match exact paths and emit unmatched paths as observations. Existing ABI Findings retain the engine's verified or unresolved replacement semantics.

A workflow exit 0 requires both the requested objective and configured CI gate to complete. Exit 1 indicates the engine's compatibility or strict/coverage gate failed with a completed objective. Exit 2 is input/configuration failure. Exit 3 is an incomplete required objective or infrastructure failure. Exit 130 denotes interruption of the main collection. The compact summary records optional-index failures independently. The original CLI retains its existing CI gate behavior.

## RPM payload status additions

`comparison_validity` describes observed instrumentation comparability, and `confounders` lists the qualifying kinds and their baseline/candidate shares. Compatibility, coverage, and objective status remain independent. The statistics include instrumentation adjustments, available-set requirement counts, and unsatisfied baseline export identity counts.

A confirmed missing library under complete inventories can finish the export objective with incompatibility and exit 1. An ambiguous or incompletely inventoried match can leave the objective partial and produce the controller's existing exit 3. A defect in a pre-existing baseline requirement remains UNKNOWN. The full available-set failure and uncertainty rows are in requirement-findings.csv with CSV reporting enabled.

## WP-3 report fields and collector limits

Rootfs linking requires the actual side profiles under `loader.environments`
(or profiles recorded in reused manifests). Missing profiles produce one
`LOADER_ENV_MISSING` per absent side and a NOT_EXECUTED linking obligation.
Static SONAME and DT_NEEDED deltas can still appear. A configured but partial
profile yields conditional observations and cannot establish a complete scope.

`results.json` and `run-summary.json` contain `linking_summary` with UNKNOWN
finding counts, up to 20 example IDs per reason and the next action.
Linking findings retain the consumer, provider and representative root.
`roots` holds the total and up to 20 examples. `search_context` records the
relevant paths, loaded SONAME evidence or projected symbol lookup scope.
Finding IDs for linking can change from older reports. Strict mode continues
to fail when a required linking obligation is UNKNOWN or unexecuted.

Repository `requirement-findings.csv` preserves failed and unknown detail
rows except those counted in `omitted_baseline_unsatisfied_rows`. Set
`report.requirement_rows: all` to include those rows. A suppressed row points
to the leading row by `suppressed_by`. `suppressed_dependents` is the number
of represented detail rows. `by_kind`, `by_reason` and `finding_count`
include individual requirements regardless of CSV mode. `emitted_count` counts
aggregate findings before the per-reason JSON example limit. Example selection
is independent of CSV output.

The `analysis.timeout_seconds` short-tool default stays at 60 seconds.
`extract_timeout_seconds` defaults to 3600 for SquashFS, RPM payloads and EROFS.
`rpmdb_timeout_seconds` defaults to 900 for installed RPM queries.
`abi_timeout_seconds` defaults to 1800 for abidiff. All three accept integer
seconds from 1 to 86400. A legacy RPM-specific timeout ceiling can still
limit payload extraction. The VDFS adapter keeps its separate setting.
`rpm_payload.max_metadata_bytes` defaults to 128 MiB per archive with a
1 GiB maximum. A timeout records `TOOL_TIMEOUT` and an exceeded capture cap
records `OUTPUT_LIMIT`. The collector log retains bounded output evidence.
The three large JSON files use compact serialization with the same data types.

## WP-3b linking details and symbol reports

The main rootfs CLI stages individual import and GNU version checks in a
workspace-local SQLite scratch database. It streams `linking-details.csv` when
CSV reports are enabled. Each row records the detail ID, its anchor finding ID,
consumer image and path, check ID, state, observed provider path, root count,
and SHA-256 over the full lookup context. The anchor includes a check count and
up to 20 example check IDs. Anchors share requiring object, direction, state,
search flags and the ordered image-qualified provider scope. The hash on each
detail retains the per-symbol evidence distinction. DT_NEEDED observations
stay individual. Confirmed failures also stay individual and link to their
own finding. Coverage uses direct check counts and transitive root relations.
`linking_detail_counts` reports detail totals by state, status and kind.
`linking_summary.count` counts findings and `check_count` counts the represented
checks and remaining individual observations. CSV-disabled runs keep the
counters and omit the detail file.

`report.symbol_differences` defaults to `changes`. Set it to `all` for MATCHED
rows in the CSV. The per-role and global summary retain the MATCHED counts in
both modes. Package assessments link to the manifest symbol inventory using
`symbol_inventory_ref` with image, scope and virtual path. Manifest symbols
and content-addressed evidence are still available to the enhanced index.
It also recognizes the embedded symbol inventories in older reports.

`finding_integrity.missing_reason_codes` audits UNKNOWN and INCOMPATIBLE
findings. `export_incomplete_by_reason` separates incomplete export inventories
from ABI conclusions. `removed_exports` counts removal observations by reason,
binding, type and C++ class. Importer counts cover distinct sampled objects
with exact name and version identities, excluding the provider itself.


## Owner review and report settings

The static CLI writes one row per package and SONAME (or path) to
`weak-export-review.csv` and one row per symbol to
`weak-export-review-details.csv`. Copy the file you want to edit and fill
`review_decision` with `ACCEPT` or `REJECT`, plus a reviewer and note.
Repeat the flag to import both files in a new output directory.

```bash
python3 "$SKILL/scripts/tizen_compat.py" --reuse reports/first --output reports/reviewed \
  --review-decisions owner-groups.csv --review-decisions owner-symbols.csv
```

A symbol decision overrides its group's decision. Blank symbol rows inherit
a populated group decision. Rows without either decision stay pending, and
unmatched IDs are reported with no effect. The WP-4 per-symbol CSV remains
valid. The run summary records each input SHA-256 under
`decision_files_sha256`, the symbol-level counts, `groups_required` and
`groups_pending`. Its separate `review_gate` is PENDING, COMPLETE or NONE.
Existing CI gates and exit codes continue to describe collection, coverage
and compatibility. Owners should check package variants and the full consumer
set. Set `policy.weak_cxx_export_removal: incompatible` for legacy grading.

Loader profiles may set `ld_dynamic_weak: true` when the recorded loader context
enables that glibc behavior. See [the comparison rules](correctness.md#wp-4-export-and-copy-relocation-policy).

- `report.compress_manifests` defaults to true. Use the emitted
  `baseline-manifest.json.gz` and `candidate-manifest.json.gz` with the manifest
  arguments, `--reuse path/to/report`, or the workflow reuse pair. Legacy
  `.json` manifests remain readable. After a downstream failure, the
  `failed_stage` and `manifests_reusable` receipt fields identify the failed
  stage and indicate whether checkpointed manifests can be reused.
- The external `artifact-integrity.json.gz` ledger maps gzip artifact paths to
  compressed-file SHA-256, compressed and decoded byte counts, CRC status and
  artifact kind. The writer syncs the staged file and the publication directory
  and streams a read-back check. It retries one failed publication from the
  original collected data. Persistent corruption blocks the run with
  `ARTIFACT_INTEGRITY_FAILED` and exit 3.
- Manifest reuse checks compressed manifests, coverage details and evidence
  in the source report. Older reports are checked against gzip trailers.
  Available integrity ledger entries also check the saved digest and lengths.
  Integrity failures leave the source read-only and exit 3.
- Evidence retains its logical `evidence/<raw-sha256>.txt` reference. The CLI
  stores `.txt.gz` and the enhanced browser serves the original content.
- `report.symbol_differences: changes` omits MATCHED and code-size/address-only
  rows from the CSV. Counts remain in the summary. `all` emits the full CSV.
  `changed_rows_by_field` counts published CHANGED rows per distinct changed
  field. A row can contribute to multiple fields.
- `report.include_satisfied_requirements: true` includes requirements satisfied
  on both sides in the available-set CSV. The default counts them in the summary.
  `PROVIDER_BYTE_IDENTICAL` records satisfaction inherited from a previously
  satisfied available-set requirement proved by matching provider SHA-256.
- `report.inline_finding_text` defaults to `false`. Compact `results.json`
  uses zero-based `text_ref` indices in `texts` for repeated Finding prose.
  It also uses `{"$value": index}` in `report_values` for repeated evidence,
  ownership and review fields. `findings.csv` retains its existing columns,
  empties the three prose columns, appends `text_ref` and can reference
  `report_values` and manifest symbols in the evidence and before/after
  columns. Copy the JSON and manifests with the CSV for resolution. Set
  `inline_finding_text: true` for full prose and values in a stand-alone CSV.
  CSV-only output uses the inline form.
- A symbol in `results.json` can use `{"$symbol": [object_path, decorated_name]}`.
  Resolve it against the indicated baseline or candidate manifest's export list.
  The enhanced index and `compat.symbol_references.resolve_findings(source, results)`
  restore complete records from both compact and old formats. For compact
  repository coverage, keep `coverage-details.json.gz` and use
  `compat.report_compact.resolve_coverage(source, results)` to restore the
  detailed checks and limitations. Coverage summary, unit identities and
  Finding IDs are in `results.json`.
- When a confined Bubblewrap lacks `--size`, standard EROFS extraction needs
  private disk scratch with three times the image size plus a free-space reserve.
  On a host with `mkfs.erofs`, create standard fixtures using
  `bash "$SKILL/scripts/make_erofs_fixture.sh" .local-work/erofs-fixtures`.


## WP-6 test scope and owner review

`scope.test_paths` is a list of regular expressions matched against the
original package or Rootfs path. Defaults match the whole path segments
`testcase`, `test`, `tests`, `unittest`, `unittests`, `gtest` and `usr-ut`,
or a basename ending in `-ut`, `_ut`, `-test`, `_test`, `unittests` or
`-tests`. Matching is case-sensitive. The receipt records the active patterns.

- `scope.test_binaries: report` adds TEST scope. INCOMPATIBLE becomes UNKNOWN
  with LOW severity and `TEST_BINARY_SCOPE`. `scope_original_reason` retains
  the underlying failure. Existing UNKNOWN and COMPATIBLE statuses remain.
  Direct consumer scope governs dependency Findings. These rows contribute
  to diagnostic reporting outside the compatibility gates and owner review.
- `gate` treats those paths as ordinary production scope. The independent
  `policy` settings still apply.
- `exclude` counts test objects and omits their comparison rows. Original
  inventory and production consumers' provider evidence remain available.

Full per-object scope data is in `test-scope-objects.csv` and `results.json`.
`test_scope.findings` and its reason counts reconcile with retained Finding
rows. Repository requirement totals and detail CSVs account for requirements
independently of their Finding examples.

Owner review adds `UNIQUE_CXX` and `EXECUTABLE_EXPORT` to the existing
`WEAK_CXX` kind. Group CSV rows carry a count for each kind, and detail
rows carry `review_kind`. Existing group and weak-symbol decision IDs remain
readable. The report counts distinct review IDs, so a loss of a default
lookup and its removed export share one decision when they have the same
symbol and kind. A symbol decision overrides its group. Review selection
uses the enabled symbol-specific GNU unique or weak C++ rule first,
then the executable rule. Each setting supports `review` and `incompatible`.
[Policy evidence and rationale](correctness.md#wp-6-export-policies)

## Requested checks and batch completion

STATIC_REPORT completes the configured static work, separately from compatibility confidence. Runtime without enablement, loader resolution without a loader profile, SDK compilation without SDK configuration, DWARF layout without configured debuginfo roots and disabled performance are NOT_REQUESTED. Absent installed-package databases remain UNKNOWN observations rather than a claim of zero packages; PACKAGE_INVENTORY explicitly requires them. Incomplete applicable collectors and export inventories still block completion. Explicit strict and minimum-coverage gates remain enforced. The two top answers retain NOT_EXECUTED when their own inputs are absent.

Batch exits 3 for an empty plan, any blocked/failed pair or incomplete requested work/report. Otherwise it exits 1 when any pair has INCOMPATIBLE findings, or 0. Snapshot NO_ARCHIVE and ONLY_IN_* count as incomplete; selecting only pairable profiles with --profiles permits 0 or 1. A failed pair retains its stage, exception type and traceback log; other pairs continue.

Each side of --sources must be a JSON array of strings. Filesystem roots are refused before traversal. Snapshot exports keep source provenance in a separate metadata map. JSON operation needs no PyYAML; YAML configuration requires the optional module. The agent summary holds integrity counts and a verified reference to artifact-integrity.json.gz; older inline ledgers remain readable. Never read full HTML or results JSON into an agent context.

The local enhanced browser binds loopback on a random free port unless --port is supplied. Its printed first URL includes a fresh access token; subsequent requests require the resulting HttpOnly, SameSite=Strict cookie. Treat that URL as private. The original Host check remains active.

## Durable execution receipts and agent data

Workflow run and batch write `run-receipt.json` with `exit.code`, `exit.meaning`, `end_state` and `wall_seconds`. Finished receipts bind the current `run-summary.json` SHA-256 and attempt identity; stale or changed summaries cannot be reported as verified success. Status exposes these fields after completion. A running receipt carries no final code. The `.workflow-lock` is a local advisory lock. The engine's `.compat-run` JSON is an output-ownership reservation, not a completion or live-process claim. The legacy batch flock markers remain lock files; use receipts for their outcome.

Only a regular owner-controlled `run.log` may be present before a new workflow run. This supports `nohup` with both stdout and stderr redirected into the report directory. Other pre-existing report outputs are refused; authorized batch resume verifies its existing stage records. Two concurrent workflows cannot share a writable output.

Agent summaries include incompatible-by-reason/importer and review-by-kind counts. Image-derived text is control-stripped and bounded to 200 characters, and marked as untrusted data. Raw Findings, CSVs, manifests and Evidence keep the complete original values. Each requested incomplete check has reason-code counts in `execution.partial_reasons`; unrequested and inapplicable work is excluded. In particular, a complete path inventory with no Header targets makes lexical Header collection NOT_APPLICABLE. An exit of 3 with a COMPLETE report means a valid report with missing required evidence or a coverage/strict obligation; it is distinct from report-generation failure. Always read the reason counts rather than interpreting exit 3 alone as infrastructure failure.

For RUNTIME_ROOTFS image inputs, lexical Header completion is NOT_REQUESTED by default, even if incidental Header files exist. Set `analysis.header_checks: true` (and enable API analysis) to require it, or explicitly request semantic Header work. `header_inputs` reports found-file counts independently of that request. With an explicit request and proven empty scoped inputs, the check is NOT_APPLICABLE. Existing lexical observations are retained; this setting controls the requested-work obligation rather than regrading their original evidence.

Every incomplete collector is accompanied by nonempty reason text and `reason_counts`. For readelf, `export_inventory_paths` identifies the counting unit when export-gap categories supply those counts; collector error counts can have a different denominator. The export-gap parser is unchanged.

Importer headline populations are explicit. `removed_exports.exports_with_observed_importers` retains its legacy all-removal-observations population, excluding default-lookup duplicates. The prebuilt verdict counts only confirmed, non-test incompatible export risks. `confirmed_non_test_prebuilt_with_importers` exposes that subset beside the old counter. These can differ legitimately; no native server Finding is inferred solely from the two reported totals.
# Finding-derived device follow-up

Read [verification plans](verification_plans.md) for the separate plan-only catalog, frozen-bundle/SDB bridge and reviewed result sidecars. Plan generation never authorizes execution or updates static findings. Missing target identity, owner authorization, oracle or independent target-process proof stays explicitly unverified. No target binary is executed during offline analysis.
