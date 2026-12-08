# Third local candidate delivery

Local source and package acceptance PASS. Native scale and device/product acceptance remain NOT_VERIFIED / NOT_EXECUTED. Publication is HELD until the separately authorized final baseline. This is not a final version instruction.

## Commits and package

- Plan/demo integration: `03a483a21fd0dffa258f7a05173943fb66e2b3e4`.
- Candidate version/docs: `b275fceafe7e050d67184dfd8edbc07560956aa5`.
- Final count-only handoff and package build: `c97b0f34602d053c0b7125675fe886e6847e1a8e`.
- Approved page-congruence correction: `d4bf725cb08d572d231712d5547df3c104e652aa`.
- Two original builds: byte-identical; archive `78cb96c3e758429b6dbabf8b05ca37089666f6adc84af18d1b7e34e785fb8ab5`, 675775 bytes, 233 files; all 104 scripts equal the fixed Git build. Checksums, guards, anchors and source immutability pass.
- [Sealed candidate](../../hq-package/v1.9.0-rc3/README.md) and [machine acceptance](../../hq-package/v1.9.0-rc3/ACCEPTANCE.json). Earlier archives remain unchanged. The first provisional build predates the final kit counter fix and is private only.

## Regression

| Snapshot | Run | PASS | SKIP | FAIL / ERROR |
| --- | ---: | ---: | ---: | ---: |
| Final source | 757 | 744 | 13 | 0 / 0 |
| Same source, restricted PATH | 757 | 738 | 19 | 0 / 0 |
| Installed, each build | 742 | 729 | 13 | 0 / 0 |
| Installed restricted PATH, each build | 742 | 723 | 19 | 0 / 0 |

Installed builds both repeat 12 scenarios and 14 Markdown-cleanliness surfaces. Fifteen repository-only tests are excluded from the package and executed in the source suite. Detailed per-test skip names/reasons are in the acceptance JSON. Optional compiler/ARM fixture wrappers, explicit libabigail integration and standard filesystem utilities account for 13 normal skips; removing optional sandbox/LLVM discovery adds six sandbox-dependent skips. These are not simulated real-tool passes.

Final source wall 72.38 seconds, peak 317176 KiB. Restricted PATH wall 68.28999999999999 seconds, peak 314528 KiB. All 693 snapshot files retain their hashes. These synthetic figures do not establish the native resource budget.

Eight old-report replays preserve original ID/status/reason tuples and exit codes. Fresh collection of the exact same frozen inputs preserves every original record, adding seven UNKNOWN observations and zero new incompatibilities. Source report hashes remain unchanged. Independent installed-demo reconciliation checks 13 report JSON/CSV populations, unique IDs and 558 gzip CRC streams. Maximum observed demo index: 196374 bytes. No target program runs.

## Config and execution boundary

- `target.page_size` and `target.glibc`: explicit target contracts; absent evidence cannot confirm a new failure. Actual target-page address/offset congruence replaces the rejected small-alignment rule.
- `target.isa`: explicit Boolean feature constraints; decoding profiles and image attributes never prove actual CPU support.
- `codegen.enabled`, `max_text_bytes_per_object`, `timeout_seconds`, `workers`: bounded host byte-reading. Zero workers inherits analysis concurrency; missing trusted host decoder is NOT_EXECUTED.
- `rootfs_content.hash_all_files`, `max_hash_bytes`: bounded full regular-file hashes with paged detail. Partial inventories cannot prove removal.
- New standalone reviewed Runtime config uses `verification_plan_binding`: plan/object/artifact identity and review basis. Default run stays plan-only. Only explicit owner-authorized existing workflow may dispatch. No such dispatch occurred.

## New output size examples

Full section/segment/dynamic/relocation/internal/container/function/RootFS/loader/build records live in verified content-addressed gzip pages and independent CSVs. Plans add `verification-plans.json`, `verification-plans.csv.gz`, checked SQLite relations and separate observation sidecars. Symbol and static Finding payloads remain traceable. Large detail is absent from the small handoff and HTML entry point.

| Synthetic case | Output | Bytes |
| --- | --- | ---: |
| structured-report | index.html | 161952 |
| structured-report | structure-build-evidence.csv.gz | 419 |
| structured-report | structure-diff.csv.gz | 1625 |
| structured-report | structure-dynamic.csv.gz | 746 |
| structured-report | structure-internal-symbols.csv.gz | 1679 |
| structured-report | structure-loader-cache.csv.gz | 100 |
| structured-report | structure-loader-config.csv.gz | 100 |
| structured-report | structure-package-summary.csv.gz | 199 |
| structured-report | structure-relocations.csv.gz | 895 |
| structured-report | structure-rootfs-files.csv.gz | 471 |
| structured-report | structure-sections.csv.gz | 2185 |
| structured-report | structure-segments.csv.gz | 964 |
| structured-report | summary.md | 16584 |
| structured-report | verification-plans.csv.gz | 735 |
| structured-report | verification-plans.json | 371 |
| toolchain-report | index.html | 132882 |
| toolchain-report | structure-build-evidence.csv.gz | 502 |
| toolchain-report | structure-diff.csv.gz | 89 |
| toolchain-report | structure-dynamic.csv.gz | 600 |
| toolchain-report | structure-internal-symbols.csv.gz | 1459 |
| toolchain-report | structure-loader-cache.csv.gz | 100 |
| toolchain-report | structure-loader-config.csv.gz | 100 |
| toolchain-report | structure-package-summary.csv.gz | 194 |
| toolchain-report | structure-relocations.csv.gz | 741 |
| toolchain-report | structure-rootfs-files.csv.gz | 475 |
| toolchain-report | structure-sections.csv.gz | 1843 |
| toolchain-report | structure-segments.csv.gz | 784 |
| toolchain-report | summary.md | 15737 |
| toolchain-report | verification-plans.csv.gz | 117 |
| toolchain-report | verification-plans.json | 241 |
| isa-report | codegen-diff.csv.gz | 289 |
| isa-report | index.html | 138961 |
| isa-report | structure-build-evidence.csv.gz | 100 |
| isa-report | structure-diff.csv.gz | 89 |
| isa-report | structure-dynamic.csv.gz | 100 |
| isa-report | structure-function-ranges.csv.gz | 298 |
| isa-report | structure-functions.csv.gz | 354 |
| isa-report | structure-internal-symbols.csv.gz | 100 |
| isa-report | structure-isa-observations.csv.gz | 297 |
| isa-report | structure-loader-cache.csv.gz | 100 |
| isa-report | structure-loader-config.csv.gz | 100 |
| isa-report | structure-package-summary.csv.gz | 165 |
| isa-report | structure-relocations.csv.gz | 100 |
| isa-report | structure-rootfs-files.csv.gz | 383 |
| isa-report | structure-sections.csv.gz | 703 |
| isa-report | structure-segments.csv.gz | 344 |
| isa-report | summary.md | 16528 |
| isa-report | verification-plans.csv.gz | 696 |
| isa-report | verification-plans.json | 358 |

## Matrix, kit and deferred scope

All 114 identifiers have actual source/test or optional/deferred mapping: 77 PARTIAL, 30 DEFERRED_POST_DEMO, 7 OPTIONAL. See [matrix](../../../../.agents/skills/tizen-image-compatibility/references/mandatory_v1.1_matrix.md). Every implemented row cites a checked real test method. PARTIAL states its limitation and must not be interpreted as product certification. Retained auxiliary helpers are internal-symbol inventories/alias and clone candidates, conservative executable roles and GNU properties; full internal-symbol diff, auto-debuginfo, ICF equivalence, general lifecycle/waivers, expanded attribution/options, resource dedup and device differential validation remain deferred.

Count-only kit revision 2: `docs/pm/clinesr/wp16_validate.sh`, SHA256 `46d4da16db9a55f724cc69549d4159726b00580729bbf60bb9b8849df4498f14`. It reads only a bounded small summary and emits numeric layer/verdict/plan counters; raw manifests/results are never opened. Five installed report checks pass, including structural and fixture-only ISA cases. Missing layers remain explicitly unexecuted.

Native image execution and full-scale resource measurements need the server dataset and separate review. Original linking grades receive zero confirmation upgrades from new cache facts alone. Cache/config do not attest namespace, credentials, AT_SECURE, runtime loads or HWCAP. Independent target proof, risk-specific frozen probes/oracles and owner enrollment remain absent; all generated plans stay NOT_EXECUTED. Formal product compatibility remains UNKNOWN. Full-size SQLite remains independently unverified.

Root checkout stays at the accepted earlier candidate. No push, branch, tag, PR, Release, Actions or API operation occurred. Final-baseline integration must preserve/rebase unpublished local commits and rebuild/revalidate before publication. No final version or later development phase starts here.
