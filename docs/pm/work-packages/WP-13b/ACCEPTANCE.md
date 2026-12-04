# 1.7.0-rc2 hardening acceptance

PASS for the specified hardening implementation and observed static validations. PM acceptance of the C1 requested-work policy and this candidate is pending. No final 1.7.0 version commit was made.

## Tests and reproducible delivery

490 source tests, zero failures/errors and 13 optional skips; 475 unpacked-package tests, zero failures/errors and the same 13 skips; eight HQ builder tests passed. The 15-test source/package difference is the established exclusion of repository-only host-administration tests. The source added 19 hardening test methods. Existing integrity, HTTP/evidence and history/impact tests were updated for the intentional ledger/authentication interfaces; compatibility test expectations were not weakened.

Both independent package builds passed internal checksums, all 79 shipped script blobs, disclosure guards, 475 installed tests, all nine demos, T-MARKDOWN-CLEAN on ten Markdown files and internal anchor validation. Archive SHA-256 `d5dfd2a71480b16e514875e627eaca9c9e9311e2dfe9e123533bdcde2ec5194d`, 492670 bytes, pinned build acff767f211d8d90136a51f3ba6124b7a971200c. Both builds are byte-identical. Compilation, Git whitespace and tracked personal-path scans passed.

## Default requested-work policy for PM review

The default synthetic static workflow completes with exit 1 for observed incompatibilities and partial broad coverage, rather than exit 3 for unconfigured work. A default run without incompatibilities may exit 0. The two top compatibility answers keep their original scope and NOT_EXECUTED semantics when inputs are absent. Findings, reason codes and coverage are not promoted to compatible.

| Check | NOT_REQUESTED condition | Still blocking when |
|---|---|---|
| Runtime | runtime.enabled is false | Enabled work lacks valid evidence |
| Loader resolution | No configured or recorded loader profile | A requested/recorded profile is incomplete |
| SDK / semantic headers | Compilation is disabled or no compiler/sysroot/probe/semantic request exists | Configured work is incomplete |
| DWARF layout | No configured debuginfo roots | Explicit layout work lacks complete evidence |
| Performance | Performance is disabled | Enabled required work lacks evidence |
| Installed package inventory | No database is observed and collector evidence explicitly records absence/non-applicability | A database is observed, a query fails, or required receipts are missing |

Observable paths, applicable collector receipts, dynamic export inventories and requested lexical headers still require evidence. Failed header collection cannot become NOT_REQUESTED merely because it produced no declarations. Explicit strict and minimum-coverage policies still block. The default synthetic case lists the six rows above; real system images with an installed database list the other five. The streamed real audit found zero Header targets and declarations in all six system manifests despite false legacy global Header completeness flags. Their lexical-header completion check is NOT_APPLICABLE, while broad API coverage and the original completeness flags remain unchanged. The intermediate over-conservative C1 result is preserved as a real negative control. PACKAGE_INVENTORY retains its stronger explicit inventory obligation. Virtual roots are recorded with count and VIRTUAL_FILESYSTEM_EXCLUDED without reducing scoped path completion.

## Bounded extraction measurement

The crafted gzip is 1223093 bytes with a 1258291200-byte GNU extension payload. A controlled legacy stdlib parse reached 1329220 KiB RSS under an 1,800 MiB address-space ceiling before ReadError. The new raw check rejected it with TAR_HEADER_LIMIT_EXCEEDED at 22072 KiB RSS, below 200 MiB. No target code was executed. The two configurable analysis keys are max_tar_long_header_bytes (65,536 default) and max_tar_pax_header_bytes (1,048,576 default), enforced consistently in direct and staged preparation.

## Real evidence and remaining limits

See [the per-item table](FINDINGS.md), [real size/count reconciliation](SR_REVALIDATION.md), [count-only JSON](SR_VALIDATION.json) and [preserved historical evidence](RETIRED_EVIDENCE.md). All five real comparisons finished; full-profile exit 3 and five-profile exit 1 were independently observed with no archive downloads. Every measured reuse ledger verified and no compatibility-count discrepancy remained.

REPORT-PAGING and the remaining F-16 cached-JSON trust issue stay in the backlog. The 13 optional integration skips do not prove SDK, Runtime or standard/vendor EROFS product support. Formal cross-image Runtime remains outside this work. Current-tree personal paths are removed and neutral fixtures rebuilt; retained Git history is not rewritten and still requires the owner’s repository access controls. Original raw SR reports, images and logs stay local.

## Commits and backup

Every implementation/documentation step was committed on main and preserved in a verified workspace-local backup. Publication uses ordinary git push only.

| Commit | Step |
|---|---|
| 97518b91055ea5ac682dbd2bc243023deb2daa61 | docs: preserve revised WP-13b hardening work package |
| 16c1554b1a7ba7a5dffb538c2b160ae94b479ef6 | fix: harden static report completion and batch execution boundaries |
| e872be56ae8e97c3683ec6a6ada91d8fe1608944 | docs: remove personal paths and retire archived raw review outputs |
| 5b7f670f758aff96b4f40cf3f58003112696e577 | fix: preserve a failure receipt when integrity ledger publication fails |
| 4ce5e8a18e7d518074eed94ed42e95db2cda2695 | fix: admit configured extraction tools and reject filesystem mount roots |
| d836f9c76c3a546461ce54ef7c692f48873cdafa | fix: parse JSON workflows without the optional YAML dependency |
| e13bd945033a04cdb856bdfd43a61c64525d5a24 | release: preserve the reproducible 1.7.0-rc2 HQ candidate |
| 60c33cf9e5c56c1c4c603fef4526b87da92d3a05 | fix: apply configured TAR metadata bounds to partition staging |
| 0503c4b24f15d4d9ab05ff8ed6da535f53ec674c | test: enforce the integrity budget on a complete summary schema |
| b7eadd34811c7f688b662babfbebbf7d582c009a | fix: retain requested collection failures in static completion checks |
| 91013ea5a813040317307e6114e964436f004ddf | test: guard issue closure records and the optional skip inventory |
| 53e4e208ad9c36216c01ea277e7c0cc92f80cd12 | release: finalize the hardening candidate from the verified source tree |
| 08909b00e27174f7bd73ef360583c84d816b975a | fix: finalize empty snapshot batches with incomplete exit status |
| acff767f211d8d90136a51f3ba6124b7a971200c | fix: distinguish absent Header targets from incomplete collection |
| 5e71f6a8aafe719e0a07851475eb822e8e118d05 | test: cover all account-prefix forms in the publication guard |
| 2fdc097399c634f58120c55e184299973f87d5df | release: refresh rc2 with the verified real Header applicability control |
| 6b44daca1a3710cfa4d935dadec7f5ff8edbee48 | fix: distinguish documented account placeholders from personal paths |
