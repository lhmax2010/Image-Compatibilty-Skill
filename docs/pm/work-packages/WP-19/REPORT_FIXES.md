# Local reporting fixes and observation-writer measurement

Scope: local main commits after the clean authorized baseline; VERSION 1.11.0-dev. No package, push, download, device contact, target execution, changed kit, relaxed guard or raised limit. Numeric evidence is in REPORT_FIXES_COUNTS.json; raw run reports, curves, logs and verified backups remain workspace-local.

## Empty installed database

A successful zero-row RPM query is EMPTY / RPM_DATABASE_EMPTY, with returned_records 0, query_status COMPLETE and installed_count unavailable. Inventory evidence remains PARTIAL; the packages dimension cannot infer zero installed packages or absence. Missing and empty inventory both give same-build repository guidance; repository availability does not prove installation. Nonempty query behavior is unchanged. The collector forwards the explicit reason without requiring a tool-failure field. Typed manifest validation rejects an EMPTY inventory carrying an installed count or installed records.

Four new synthetic tests cover empty, nonempty, missing database and report/receipt propagation. The existing real-database regression still initializes and queries a database under the assembled image namespace and proves no source writes; its obsolete COMPLETE/zero expectation now requires EMPTY/unavailable/PARTIAL. The initial fixture-signature error and initial obsolete-assertion failure are retained in local logs. Legacy reused manifests are not silently rewritten or re-queried; recollect an old zero-count database to obtain the new EMPTY receipt.

## Root-layout provenance

A configured root not explicitly present in partition_layout is SYSTEM_ROOT_SELECTED, with selection_basis SYSTEM_PARTITION_CONFIG. Root inference from an explicit `/` mapping records PARTITION_LAYOUT_ROOT. Explicit mappings, including an explicitly mapped root, remain OPERATOR_DECLARED with unchanged layout-file and mapping digests. Only explicit mappings count toward operator_declared_mounts. Root selection alone is not image mount proof. No extraction, permission or mount behavior changes.

The three RootSourceTests cases cover configured root, inferred explicit root and both selectors together. All check persisted assembly, resume, collected manifest and run-summary provenance. In the mixed synthetic case the operator count is 1 rather than 2; the selected root and image-derived mount have separate sources.

## Tests and replay

After the RPM fix: 1,077 per mode; normal 1,062 PASS / 15 SKIP; restricted 1,050 PASS / 27 SKIP. Final source: 1,080 per mode; normal 1,065 PASS / 15 SKIP; restricted 1,053 PASS / 27 SKIP. Every accepted run has zero failures and errors. The restricted suite uses the existing builder acceptance discovery restriction for optional sandbox and demangler tools; source bytes are read-only in both modes. Seven new tests are added in total.

The saved B1-W5 input is replayed through manifest reuse, with the same configuration and existing host-tool projection as the previous accepted candidate replay. The same-contract control and new replay both contain 114,043 Findings: 573 INCOMPATIBLE (572 EXPORT_REMOVED and 1 DATA_SIZE_INCREASED), 91 confirmed-risk. ID/status/reason/component sets are identical. All 70 existing CSVs, including the nineteen observation tables and nested tables, are byte-identical; no new CSV is introduced. Both input manifests are byte-identical. All reconciled headline, quantitative, coverage, execution and observation sections are unchanged.

Both saved inventories are nonempty, COMPLETE with 1,248 installed records each. RPM-related state differences on this replay: 0. The layout fix applies to newly prepared assemblies, not by mutating historical source provenance.

Fresh-to-reuse limitation: the original fresh input has 117,083 records. The established reuse contract omits 3,041 per-object DWARF_ABI_UNAVAILABLE UNKNOWNs and adds one DIMENSION_NOT_EXECUTED record; all common core records are unchanged. Those records are neither resolved nor compatible. This is saved-input replay, not fresh extraction or Runtime certification.

Independent verification checks all 26,398 ledger gzip artifacts for digest/CRC/length, all 24 plain ledger artifacts for digest, the ledger pointer, unique IDs and every one of 20 Finding CSV columns against streamed JSON. Original control hashes remain unchanged.

## Nine writers

Measurements wrap the nine existing write calls only in a private host process; production code is not instrumented or optimized. Wall time includes CSV output and the private measurement overhead. Linux process RSS is sampled every 10 ms plus first/every 1,000/final emitted rows; before/after RSS and sampled peak increments are recorded separately. MB means 1,000,000 bytes. The 1 GB trigger means 1,000,000,000 bytes of incremental RSS.

| Writer | Rows | Seconds | RSS before MB | RSS after MB | End increment MB | Sampled peak increment MB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `external_referral` | 56 | 0.02877 | 3273.716 | 3273.720 | 0.004 | 0.004 |
| `exception_review` | 0 | 0.00014 | 3273.720 | 3273.720 | 0.000 | 0.000 |
| `symbol_views` | 877,756 | 9.29867 | 3273.720 | 3281.945 | 8.225 | 39.682 |
| `resource_levels` | 18,028 | 1.43307 | 3281.945 | 3281.961 | 0.016 | 0.033 |
| `filesystem_metadata` | 17,669 | 0.55887 | 3281.961 | 3281.961 | 0.000 | 0.000 |
| `dependency_graph` | 133,975 | 0.92515 | 3281.961 | 3282.330 | 0.369 | 0.369 |
| `rpm_contracts` | 81,856 | 0.90947 | 3282.330 | 3282.330 | 0.000 | 0.000 |
| `nonelf_views` | 9,444 | 0.18677 | 3282.330 | 3282.338 | 0.008 | 0.213 |
| `toolchain_matrix` | 79,422 | 3.23274 | 3282.338 | 3282.338 | 0.000 | 0.000 |

The shared report model already occupies about 3.27 GB before the first writer; that is not writer-exclusive memory. The whole replay lasts 408.299 seconds; its observed process-tree peak is 3,306,680,320 bytes, and the process high-water mark recorded at writer entry is already 3,331,702,784 bytes. These different sampling/HWM measures must not be subtracted as exclusive allocation. Total writer rows are 1,218,206; row counts reconcile with both the generated and control summaries.

No writer exceeds the 1 GB incremental trigger; the largest sampled increment is symbol_views at 39,682,048 bytes. A single full-size run with progress curves does not establish asymptotic linearity, and allocator reuse can hide additional live allocations. This result is not a memory bound for larger inputs or other optional configurations. exception_review emits no rows because no waiver file was requested; the configured large-waiver case was not measured.

Read-only retention inspection identifies bounded-by-input structures for later consideration, without changing behavior: symbol_views keeps per-object symbol maps; resource_levels keeps identity/package aggregates; filesystem_metadata and nonelf_views keep path/group maps; dependency_graph keeps both edge sets, change maps and reverse reachability; rpm_contracts keeps package/field groups; toolchain_matrix keeps object/Finding indexes and cell ID sets. Configured exception_review indexes Findings; its inactive path does not. external_referral streams rows. These are source-level allocation candidates, not proof of a greater-than-1-GB native regression. No optimization or automatic grading change is proposed from this measurement alone.

## Outcome and retained boundaries

Both requested fixes and measurement are complete locally. No immediate PM decision is needed under the measured 1 GB trigger. Input-size scaling or a configured exception ledger would need a separate measurement if desired. Original TAR/EXT and Runtime gaps are unchanged. The kit and all production measurement-time source hashes remain unchanged. Original accepted reports and old packages are preserved; only this task's disposable test copies/caches are eligible for cleanup, with new report/evidence and summaries retained.

Final local compileall, diff and publication checks pass; the unchanged private scanner reports zero hits. Five task-created disposable test/cache directories are removed after verification; all reports, raw evidence, summaries, logs and verified backups are retained. No historical data is deleted.


## Before rc2: local HTTP corrections

The next local maintenance commits permit original literal project colons in repository-base path components while keeping colon-free metadata locations and unchanged content-addressed caches. URL admission is pair-wide, then both bounded metadata inventories pass before any RPM request. Caught run errors now finalize FAILED summaries and verified completion receipts with concrete codes visible in status/summary.

Users may supply snapshot-root addresses directly. Bounded same-origin relative discovery checks repos/repository/architecture/packages with debug/debuginfo exclusions, no discovery redirects, three child levels, at most 64 listing entries and existing metadata limits. An optional exact rpm_repository.discovery_arch narrows the selection; only one available root is accepted. Provenance records discovery and the selected relative root, while missing/ambiguous errors contain candidate counts without addresses. Direct and parent repodata lookup remain available.

Twenty-five new loopback/synthetic tests in test_repository_admission cover R1–R4; the existing eleven HTTP tests also passed before discovery was added. Full two-mode regression, final legacy HTTP/snapshot tests and saved-input 573/91 plus 70-CSV acceptance are required before this task is closed. VERSION remains 1.11.0-dev; no native HTTP validation, package or push is claimed.
