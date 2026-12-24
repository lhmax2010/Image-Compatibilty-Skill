# WP-18 local acceptance — 1.11.0-dev

PASS for the requested local static-development scope. No push, release package, branch, tag, API, device contact or target-binary execution. Work is on main in `.local-work/wp18`; evidence, logs, test temp areas and verified backups stay in `.local-work/wp18-implementation/`. The original workspace and the pre-existing development draft are preserved. Before reuse, the earlier local A1–A3 progress was reviewed and backed up; the new checkout was synchronized from the authorized repository with a fast-forward-only pull. Starting VERSION was exactly 1.10.0-rc2 at `18293858b0579a4c47601383c14bd2101b7303cd`.

Tested functional source: `1d8e90a27b07f40c3534085e3f3bc643ee1f53ad`. VERSION remains 1.11.0-dev. This document's commit is the final local handoff; the table below lists its preceding commits. Historical packages are unchanged.

## Design and permanent regression references

| Item | Result and boundary | Evidence |
| --- | --- | --- |
| A1 | preparation.tar_member selects an exact signature-recognized TAR member; a unique EXT rootfs.img gets DEFAULT_ROLE; unresolved choices stay ambiguous with a bounded member list/config hint. Ordinary Rootfs TAR handling remains. | preparation.py; test_wp18_inputs.py TarSelectionTests |
| A2 | Reuse the existing read-only bwrap/debugfs projection. Independently enumerate paths, types and file sizes; exact extracted inventory, source/tool identity, cleanup and unchanged limits are mandatory. Ownership/security metadata are not credited as restored. Pin EXT/shared sandbox code in resume identity. | ext_extract.py, release_stages.py, assembly.py; real mke2fs EXT4 controls and resume identity test |
| A3 | Keep EROFS_FEATURE_UNSUPPORTED; give a trusted-bootstrap recovery hint and complete validator preparation example, with the whole-format-map replacement rule. | erofs.py; USER_GUIDE and ErofsHintTests |
| A4 | Empty-by-default snapshot.http_allowed_hosts; shared snapshot/RPM boundary, no TLS downgrade/off-boundary redirect. Support standard architecture/noarch repository layouts, resumable checksummed packages, incremental primary XML, existing byte/count/RSS limits and private-database signature checks. HTTP_UNVERIFIED never means authenticated source. | repository_download.py, snapshot.py, compat_workflow.py; loopback protocol and real RPM Payload workflow tests |
| B5 | confirmed-risk.csv is the INCOMPATIBLE subset with existing observed baseline-importer evidence. Include bounded actual importer examples; put the count first in the handoff/human report. Running/blocked count is null, not a fabricated zero. This subset does not narrow the compatibility gate. | report_triage.py; TriageTests |
| B6 | Produce incompatible/unknown CSVs in the same pass with exactly the main CSV cells. Preview count is configurable, default 5, maximum 200. | report.py, run_summary.py, core.py; split-cell and bound controls |
| B7 | status exposes current stage, processed/total units and existing budget; run.log records transitions. Counters are throttled and distinct from coverage. Include repository metadata/packages, snapshots, object pairs, content groups and batch pairs. Unknown totals/aggregate budgets remain null. | progress.py, workflow_receipts.py, analysis_pipeline.py; ProgressTests and real HTTP workflow stage checks |
| B8 | Preserve DT_NEEDED Finding ID, UNKNOWN status and DT_NEEDED_CHANGED reason; add needed_added/needed_removed and a dedicated CSV/counters. Counters are set differences; ordering-only changes remain object changes with empty directional sets. | compare.py; test_needed_add_remove_fields_preserve_existing_identity |
| B9 | An absent database points to a same-build repository for package coverage. Available packages do not prove installation, and unrequested inventory stays informational. | run_summary.py/report.py; absent-database guidance control |
| B10 | Observe runtime dependencies and sanitizer import/export prefixes per side. Separate symbol CSV and opening size-comparability warning. NOT_OBSERVED does not prove an unsanitized build; no automatic grading change. | sanitizer_report.py; sanitizer observation/projection control |
| C11 | Research only; preserve all provider-contract Findings and resolver gates. | ALTERNATIVE_PROVIDER_RESEARCH.md; count-only summary below |

The signature receipt review corrected a new implementation issue: exact filename-prefix removal plus verified signature records replace substring recognition. Unsigned digest-only output is NOT_PRESENT; missing, negative or unrecognized signature output fails closed. Tests distinguish synthetic receipt validation from real unsigned RPM transport/Payload execution. RPMs are queried/extracted, never installed; scriptlet canaries remain absent.

## Automated regression

| Mode | Run | PASS | SKIP | FAIL | ERROR |
| --- | ---: | ---: | ---: | ---: | ---: |
| Normal | 1006 | 991 | 15 | 0 | 0 |
| Without bwrap and LLVM demangler on PATH | 1006 | 979 | 27 | 0 | 0 |

31 tests added over the accepted 975-test baseline. New permanent cases:

| File | Test methods |
| --- | ---: |
| test_wp18_http.py | 11 |
| test_wp18_inputs.py | 9 |
| test_wp18_progress.py | 4 |
| test_wp18_reports.py | 7 |

Both suites run against read-only source; before/after source bytes match. Temporary test namespace size remains 4 GiB. Compileall, publication and whitespace checks accompany the final handoff. No analysis budget, worker count, RSS/storage ceiling, evidence CRC/SHA or production durability barrier is raised or removed. Earlier fixture/context/arity and version-documentation failures are corrected and retained in local logs; the final suite has no unexplained failure.

## Real saved-input revalidation

No images are downloaded or extracted again. Both engines reuse the same accepted saved manifests with the same static configuration and full original dimension range. The control is the frozen unpacked rc2 tool; the candidate is the local development engine.

| Metric | rc2 reuse | development reuse |
| --- | ---: | ---: |
| Findings | 114043 | 114043 |
| IDENTICAL | 436 | 436 |
| COMPATIBLE static observations | 60646 | 60646 |
| INCOMPATIBLE | 573 | 573 |
| UNKNOWN | 52386 | 52386 |
| NOT_APPLICABLE | 2 | 2 |
| EXPORT_REMOVED | 572 | 572 |
| DATA_SIZE_INCREASED | 1 | 1 |
| With observed baseline importers | 91 | 91 |

Full ID/status/reason/component sets match: 0 lost, 0 added, 0 changed. Both manifests and findings.csv are byte-identical between control and candidate. All 19 checked quantitative summary sections agree, including requirements/statistics, review, package/resource/runtime families, inventory gaps, structure, symtab, relocations and requested checks.

Both reports independently pass JSON–CSV all-column reconciliation, unique-ID checks and every ledger artifact: per report 26392 gzip CRC/SHA records and 5 plain-file hashes. Original source hashes remain unchanged. The split CSVs exactly match filtered original cells: 573 incompatible and 52386 unknown. Confirmed-risk has 91 rows with positive counts and importer examples. Directed dependency statistics are 1366 changed objects, 1041 added entries and 672 removed entries. The two saved SR sides have NOT_OBSERVED sanitizer evidence; positive sanitizer controls are synthetic.

Fresh-to-reuse is a pre-existing contract difference, not a resolved risk: the fresh report has 117083 records; 3041 per-object DWARF_ABI_UNAVAILABLE UNKNOWNs are not carried and one aggregate DIMENSION_NOT_EXECUTED UNKNOWN is added. Every common core record is unchanged. An initial rehearsal also excluded two performance UNKNOWNs through an unnecessary legacy option; both corrected final replays include them. The initial rehearsal/output is retained. No record is relabelled compatible to reconcile counts.

Control/development replay wall times were about 1300.262 / 235.051 seconds on the shared storage. This is not a performance improvement claim: storage/cache conditions differ. Manifest reuse does not execute the fresh-collection Phase 1; total replay wall time must not be confused with its unchanged 1200-second budget. Production integrity and persistence requirements remain in force.

## Alternative-provider research

Of 573 incompatible observations, 113 export removals have another same-symbol/version candidate available object. Of 91 removals with observed importers, 90 have a possible alternative for every observed importer's name-based dependency graph; one has all such graphs uniquely resolved and inventory-complete. All 8672 consumer associations are DSOs without proven root execution context; there are 179 distinct consumers. Loader environment/cache completeness are false. Confirmed downgrades: zero.

Retain provider export-removal Findings: another object exporting the same name does not restore that provider contract or establish external-consumer compatibility. A future consumer-scoped refinement needs complete root/search/cache/version/ABI/security context and a separately approved policy. No such behavior is implemented here.

## Publication boundaries and remaining validation

Raw images, manifests, names, full CSV/JSON, keys and logs stay local. The native-object wordlist produced three lexical matches to public host-tool names/ordinary terminology already in the published source; context was verified against the starting commit. No private hostname, product/device identity, personal path, native-input name or build-identity value is committed. Review is contextual, not suppression of a real private-data hit.

Vendor EXT images, real intranet HTTP repositories and real signed repositories/key chains remain unverified; only local standard EXT4 and loopback real unsigned RPM flow are exercised. No real sanitizer image or Runtime environment is executed. EXT ownership/security metadata are not restored. Actual Loader selection and product compatibility remain unverified. No blocking PM decision is needed for this local scope; future alternative-provider grading and native-input validation require separate PM scope/inputs/authorization.

Both kits are byte-identical to the starting commit:

- Summary revision 9: `6e680e422aab1b9c18044810378571a5ff7286b078d01cdeb5eefb6a2d46f4dd`.
- Native revision 8: `289133a2aba87f0fba8766f7d3b612f03b50c76cc3d49ce8b61db9ff3095322c`.

## Local commits before this handoff

| Commit | Change |
| --- | --- |
| `01269041942b03d806f1e923b17e542e2a0a3a59` | docs: start WP-18 local development from accepted rc2 |
| `08c2a02760c0f81ff0e861f6a24b7d7e3f8d66f4` | feat: select recognized TAR partition members explicitly |
| `863362b21bfa4bbd8cad1326ccaff6ea1efffcfa` | feat: verify EXT extraction against bounded debugfs inventory |
| `1ff97fa356a509a86889dd66ad2a9cb898f1b3a1` | docs: explain trusted bootstrap recovery for EROFS features |
| `f280da6c2ed334a26b122371a31f69cd3319d292` | feat: admit explicit bounded HTTP repository acquisition |
| `b560560788cf12758138ea81c98d826125a4837b` | feat: project risks with observed baseline importers |
| `a2a31b4c077bd9934638b167ff3c1701060b7b26` | test: supply complete synthetic removal context |
| `8795378255b9c29d6000fccba13a39c136bb9110` | feat: emit status CSV projections and bounded risk preview |
| `ba695cb80f607faeaeb77e44f345bfdff7c0d9fb` | feat: expose throttled phase progress and stage logs |
| `06952d31cfb8c180af034c38ce87e95349a2505d` | feat: distinguish added and removed dependency entries |
| `a773b82f627950ace38afc6410b987c91825600a` | docs: explain same-build package inventory fallback |
| `76ce74f1e91b5f2a514d660aafa10d406b92ff0a` | feat: isolate sanitizer observations and size caveats |
| `549610039df967225f0506eada6a73b9f65cde5a` | test: exercise risk preview beyond the default bound |
| `758b0f85f654484a71c7b24e7a775125b2f017cb` | docs: synchronize unpublished development version labels |
| `191a482ebff9380c85ba3e29f74950a946b021ba` | docs: quantify alternative-provider evidence without changing grading |
| `ad8fd3828a6be91c742e5e0fcfe3c3a4c461aaa6` | docs: align remaining development-family markers |
| `7dc6e84b2d90c3b324a5c0a0c735b7811225c44d` | fix: bound repository metadata before building full trees |
| `e76673348705d7fd470442ac57f3aeeb8a1f4b36` | fix: leave unexecuted confirmed-risk counts unmeasured |
| `85e0661ac2c6dfe60ae33761c5d67c9a0332dc54` | fix: accept canonical RPM URL names independently of snapshots |
| `a5296c52cb7abac304ef2a420960f8c78bea8e84` | test: verify real RPM payload workflow over loopback HTTP |
| `68338dc2ccdfbdd2d480a71c807fcd2c1fb6db68` | fix: bind EXT preparation resume to extractor implementation |
| `4011345a8d321c0f371bfddb1ad0e4d4e3302599` | feat: expose acquisition progress before analysis starts |
| `8ba54ee97ef6104299ed311d405adf1ee9b24e0f` | docs: describe input selection and verified local regressions |
| `1d8e90a27b07f40c3534085e3f3bc643ee1f53ad` | fix: require explicit verified RPM signature records |
