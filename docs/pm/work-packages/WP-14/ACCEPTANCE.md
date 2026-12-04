# WP-14 / 1.7.0-rc1 acceptance

PASS for snapshot input and the specified five-pair functional validation. The expected missing candidate archive remains NO_ARCHIVE. The snapshot batch exits 3 for that unpaired profile while preserving five completed comparisons.

## Implementation

The standalone snapshot client performs opt-in, allowlisted HTTPS discovery and serial downloads using urllib. Directory HTML supplies profile names only. Required SHA256SUMS selects the exact archive; HEAD supplies exact bytes; optional manifest metadata has its identity recorded. Request journals capture URL, method, status, bytes, timestamp, duration and range headers. Unsafe names, credential-bearing URLs or proxies, foreign redirects and empty inventories are refused.

Content-addressed downloads use partial files, Range/If-Range, bounded retries, checksum verification and atomic final naming. Verified cache entries are hashed before reuse. Byte budgets select complete pairs and bound actual transfer bytes; disk admission occurs before archive download. Each failed pair retains a reason while other pairs continue. Normal source descriptors hand verified local archives to the existing partition, filesystem and report stages. Each report records snapshot URL, ID, archive URL, published SHA-256 and optional manifest SHA-256 in provenance.

## Acceptance A

The public [plan table](SR_PLAN.md) and [plan projection](SR_PLAN.json) record five PAIRED profiles and candidate headed-aarch64 NO_ARCHIVE. The HTTP-form URLs succeeded through HTTPS normalization. Exact paired download bytes were 2,509,243,603, with zero initial cache bytes. The available unpaired baseline archive was inspected by HEAD and excluded from the download set. All 12 archive requests in plan were HEAD, with zero archive GETs or body bytes.

## Acceptance B

The real first download was interrupted once after 1,048,576 bytes. An INTERRUPTED receipt and retained partial were observed. The resume sent Range bytes=1048576- with If-Range and received 206. All ten archives completed SHA-256 verification. Total archive bytes read across interruption and resume equal the planned 2,509,243,603 bytes.

Both later cache runs recorded ten REUSED archives and zero archive download bytes. A transport-hardening commit changed the engine fingerprint, so the first cache run appropriately regenerated inventory reports. Its findings.csv files matched the first completed reports byte for byte. The following unchanged-code run skipped all 35 stages and preserved all 25 independently checked report-file digests. Prior report generations remain present. [Public reuse receipt](BATCH_REUSE.json).

## Acceptance C

Reference is the GNU-demangler branch of the accepted 1.6.1 SR manifest-reuse validation. The current reports were freshly collected through snapshot batch. All requested counters, tiers and coverage matched, as did the candidate requirement counts. The previously accepted collection-versus-reuse DWARF observation distinction remains applicable to whole-report Finding totals.

| Profile | INCOMPATIBLE before / after | Reason code | Review groups / symbols before and after | Tier 1 groups / symbols | Tier 2 groups / symbols | Tier 3 groups / symbols | Export coverage baseline / candidate |
|---|---:|---|---:|---:|---:|---:|---:|
| tizen-headed-armv7l | 495 / 495 | EXPORT_REMOVED | 494 / 36,002 | 4 / 254 | 0 / 0 | 490 / 35,748 | 100% / 100% |
| tizen-headless-aarch64 | 240 / 240 | EXPORT_REMOVED | 263 / 9,198 | 2 / 167 | 0 / 0 | 261 / 9,031 | 100% / 100% |
| tizen-headless-armv7l | 231 / 231 | EXPORT_REMOVED | 273 / 9,400 | 2 / 167 | 0 / 0 | 271 / 9,233 | 100% / 100% |

The [count-only comparison](SR_COMPARISON.json) retains before/after reason distributions, tier counts, path/unique-content coverage and candidate failed/satisfied/unknown counts. All five final report provenances contain both snapshot identities and verified checksums.

| Boot profile | Scope | INCOMPATIBLE | Candidate self-consistency | Changed module CRCs |
|---|---|---:|---|---:|
| tizen-boot-aarch64-rpi | BOOT_PACKAGE | 0 | NOT_EXECUTED | 2284 |
| tizen-boot-armv7l-rpi | BOOT_PACKAGE | 0 | NOT_EXECUTED | 1859 |

## Acceptance D and regression

README and SKILL.md contain one-snapshot inventory and two-snapshot plan/batch examples. The target version is 1.7.0-rc1. Full source regression: 471 run, 458 PASS, 13 SKIP, zero failures or errors. All 12 snapshot tests passed. They cover discovery outcomes, unsafe names, HTTP/HTTPS and port normalization, redirect refusal, credential refusal, empty inventory refusal, no archive GET in plan, interrupted/ignored/changed-validator transfers, checksum retry isolation, verified cache reuse, disk refusal, smaller complete-pair byte budgets and real source-file handoff into the existing batch. Existing local/archive/source tests passed unchanged. Compilation and Git whitespace checks passed.

Skips require optional Clang, matching ARM fixtures, libabigail or EROFS tooling. The optional .packages enrichment was not requested for execution and is deferred. Cleartext HTTP is restricted to the explicit allowlisted loopback fixture setting. Snapshot metadata does not establish product runtime compatibility. Boot/FAT/HAL coverage limits remain explicit. Trusted vendor filesystem extraction is WP-15. No HQ package is produced for this RC.

## Evidence and commits

Images, partitions, root filesystems, request journals and full reports remain in local workspace storage. Public files contain only public snapshot metadata, checksums and counts. Each change step has a verified workspace-local backup.

| Commit | Step |
|---|---|
| 60a1f4d197579957c957fb5e84ef5f0933729246 | docs: preserve WP-14 snapshot input work package |
| 55a0825667f70767c5d36aa589cb6191308e0bc9 | feat: plan and download snapshot directories for release batches |
| 4dec52140cfe51de917e071b9d62e39f863e296d | release: document snapshot input in 1.7.0-rc1 |
| 0870ffe450875379e838d097595d4293b579e7cc | test: cover constrained snapshot budgets and CLI examples |
| c02f51e86311ecedd1d981908f9566f701ad60d3 | fix: normalize HTTP ports and refuse bare proxy credentials |
| b2fa4f896479a9b3579c65b1f4410d06c761dddc | fix: reject empty snapshot inventories before batch execution |
