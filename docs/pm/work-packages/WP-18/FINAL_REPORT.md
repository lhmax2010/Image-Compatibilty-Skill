# WP-18 rc3 continuation — final local acceptance

PASS for local static development on main in `.local-work/wp17-dev`, VERSION 1.11.0-dev. Published base `79ad36f66cd3a114f17b5bea1b532fceb1ebde6a`; tested source `afbf00c3329e97250969da50c0cb2c26f74b4ce1`. Final handoff SHA is returned separately. No push, package, branch, tag, API, device contact or target execution.

The requested original four commits and five modified/two untracked HTTP files were present. Verified backups preserve them and the unchanged completed donor. Finish HTTP and its eleven passing loopback controls as one commit before rebasing five unpublished commits onto accepted rc3. Replay separate existing items 5–11 rather than develop them again. Preserve both decision histories and rc3 release records. See [rebase mapping](RC3_REBASE_MAP.json).

Byte-level union verification proves all scripts/tests equal the verified WP-18 donor except trusted_extractor.py and test_vdfs_suppress.py, which equal accepted rc3 exactly. Guides retain its strict-count contract. No published history, old archive, kit, limit, worker or integrity/cleanup gate changes.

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

## Post-rebase regression

| Mode | Run | PASS | SKIP | FAIL | ERROR |
| --- | ---: | ---: | ---: | ---: | ---: |
| normal | 1009 | 994 | 15 | 0 | 0 |
| restricted | 1009 | 982 | 27 | 0 | 0 |

31 WP-18 additions over the 978-test rc3 baseline: HTTP 11, inputs 9, reports 7 and progress 4. Three net B6c tests explain 1006 to 1009 versus the previous local checkpoint. Source read-only and unchanged in both modes; original 4 GiB test temp namespace retained. Named skips identify unavailable optional host prerequisites. Compileall, publication and full-diff whitespace checks pass. Pre-rebase acceptance remains historical in the donor and Git history.

## Saved SR replay

Use unchanged B1-W5 manifests/configuration with no dimension exclusion, download or extraction. Frozen rc3 control package has verified checksums and 124 scripts identical to published main.

| Metric | Frozen rc3 reuse | Rebased development reuse |
| --- | ---: | ---: |
| Findings | 114043 | 114043 |
| INCOMPATIBLE | 573 | 573 |
| EXPORT_REMOVED | 572 | 572 |
| DATA_SIZE_INCREASED | 1 | 1 |
| UNKNOWN | 52386 | 52386 |
| With observed baseline importers | 91 | 91 |

Full ID/status/reason/component sets: zero lost, added or changed. Both manifests and findings.csv are byte-identical. All 34 checked quantitative sections remain unchanged, including review, coverage, linking, package/resource/runtime observations and inventory/check counters. New projections: confirmed-risk 91; split rows 573 incompatible / 52386 unknown; DT_NEEDED 1366 changed objects, 1041 additions and 672 removals. Split rows equal main CSV filters; confirmed risks have positive importer counts and actual examples.

Each report independently verifies all-column JSON/CSV equality, unique IDs, 26392 gzip CRC/SHA records and 5 plain-file hashes. Source hashes remain unchanged. Fresh has 117083 Findings: existing reuse omits 3041 per-object DWARF_ABI_UNAVAILABLE UNKNOWNs and adds one DIMENSION_NOT_EXECUTED UNKNOWN; common records stay unchanged. These observations are not resolved or compatible. No unexplained count change.

Wall times: control 319.198s / development 210.515s on shared storage, without a performance claim. Reuse does not execute fresh Phase 1 or increase its budget. Both actual SR sides have NOT_OBSERVED sanitizer evidence; positive controls are synthetic.

## Recomputed alternative-provider research

573 incompatible observations: 572 export removals and one data-size increase. Of the removals, 113 have another same-symbol/version candidate available object. Of 91 with observed importers, 90 have possible alternatives in every observed name-based dependency graph; one has all such graphs uniquely resolved and inventory-complete. All 8672 consumer associations lack proven root context; 8669 have possible alternatives across 179 distinct consumers. Loader environment/cache are incomplete. Confirmed downgrades: zero. All counts and method exactly reconcile to the preserved prior research.

Exact symbol/version and ABI-filtered transitive graphs prove possibilities, not actual Loader binding. Preserve provider export-removal contracts. Future consumer-specific grading requires complete root/search/cache/version/ABI/security context and separate owner policy. No resolver/grading change here. See [full count-only method](ALTERNATIVE_PROVIDER_RESEARCH.md).

## Publication boundaries and remaining validation after rc3

Raw images, manifests, names, full CSV/JSON, keys and logs stay local. The native-object wordlist produced three lexical matches to public host-tool names/ordinary terminology already in the published source; context was verified against the starting commit. No private hostname, product/device identity, personal path, native-input name or build-identity value is committed. Review is contextual, not suppression of a real private-data hit.

Vendor EXT images, real intranet HTTP repositories and real signed repositories/key chains remain unverified; only local standard EXT4 and loopback real unsigned RPM flow are exercised. No real sanitizer image or Runtime environment is executed. EXT ownership/security metadata are not restored. Actual Loader selection and product compatibility remain unverified. No blocking PM decision is needed for this local scope; future alternative-provider grading and native-input validation require separate PM scope/inputs/authorization.

Both kits are byte-identical to the starting commit:

- Summary revision 9: `6e680e422aab1b9c18044810378571a5ff7286b078d01cdeb5eefb6a2d46f4dd`.
- Native revision 8: `289133a2aba87f0fba8766f7d3b612f03b50c76cc3d49ce8b61db9ff3095322c`.

Raw evidence/backups and full outputs remain in `.local-work/wp18-rc3-continuation/`. Both kits and old archives equal accepted rc3; no packaging/publication is authorized.

## Local commits after rc3, before final handoff

| Commit | Change |
| --- | --- |
| `b241b3759db78d3ead8e8aed32c22bba97100a68` | docs: start WP-18 local development from accepted rc2 |
| `d0fb7db7f5935633c3a3ecbef5b76635423cbd3b` | feat: select recognized TAR partition members explicitly |
| `55403bda35dc32dd95583e065521e95c248d87ca` | feat: verify EXT extraction against bounded debugfs inventory |
| `97ff251a80c03f27ff89dc2d1f51951486cb9959` | docs: explain trusted bootstrap recovery for EROFS features |
| `6d8e14227767201550d981d8c8d49e1027497415` | feat: complete bounded allowlisted HTTP repository acquisition |
| `a94abed4a2d676453d4185b842622e5c53c493a0` | feat: project risks with observed baseline importers |
| `2204d4629a404ad3798cc117d3a6ec9caa16099a` | test: supply complete synthetic removal context |
| `b0359bda8684a6568ca3a79fc2ea18cbe69f0293` | feat: emit status CSV projections and bounded risk preview |
| `5d1f81bd2eab1122abf14666417b1765dfaa1338` | feat: expose throttled phase progress and stage logs |
| `bdf2c0b9780945fa4810d4be1ff43621fdb72c65` | feat: distinguish added and removed dependency entries |
| `a86d64d3c03eebd9e2cb07aa706f65034173ae39` | docs: explain same-build package inventory fallback |
| `720291a19a7521adb08c4dee7f3644036c9f52a3` | feat: isolate sanitizer observations and size caveats |
| `a4c20d236957a3d7643ad9d484a3bfdb723d87fc` | test: exercise risk preview beyond the default bound |
| `9dea336a23181dbeaf95819b9ca45336ade127fc` | docs: synchronize unpublished development version labels |
| `d4d143e41b0bbad451589a33dedda8288619ff45` | docs: quantify alternative-provider evidence without changing grading |
| `ef1b31adbb3cb50d450a9cb9721e8833a3151430` | docs: align remaining development-family markers |
| `ab864ba29099feb7faa11a4490c8b600daf3a4ef` | fix: leave unexecuted confirmed-risk counts unmeasured |
| `aea03233d80d3c23b354a8c72abbb826aa1dd155` | fix: bind EXT preparation resume to extractor implementation |
| `479f956a9c44ebd26dc4ecab8a46c85d804c5dc7` | feat: expose acquisition progress before analysis starts |
| `b3327a7c976dd93e8f5d946d0d397d2e73aa3a1b` | docs: describe input selection and verified local regressions |
| `bbd7a073afc9d3b945f8afd8c594ab29f2faabb7` | docs: record WP-18 local acceptance and saved-input reconciliation |
| `afbf00c3329e97250969da50c0cb2c26f74b4ce1` | docs: record local rc3 rebase and preserved extraction scope |
