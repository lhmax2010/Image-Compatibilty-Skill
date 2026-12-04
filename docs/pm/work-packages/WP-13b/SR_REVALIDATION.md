# Real SR revalidation

Existing exact snapshot archives were reused; no image download, image modification or target execution occurred. All-profile batch exited 3 for the accepted candidate NO_ARCHIVE; selecting the five pairable profiles exited 1, with all 35 stage receipts verified and skipped. Both runs recorded ten REUSED archives and zero archive download bytes. Historical reports were left intact. Transport/header and completion fixes changed engine/stage fingerprints, so derived stages were regenerated when required rather than falsely credited as unchanged.

| Public profile | INCOMPATIBLE before / after | Review groups / symbols | Tier 1 groups / symbols | Tier 2 groups / symbols | Tier 3 groups / symbols | Baseline / candidate export coverage |
|---|---:|---:|---:|---:|---:|---:|
| tizen-headed-armv7l | 495 / 495 | 494 / 36002 | 4 / 254 | 0 / 0 | 490 / 35748 | 100% / 100% |
| tizen-headless-aarch64 | 240 / 240 | 263 / 9198 | 2 / 167 | 0 / 0 | 261 / 9031 | 100% / 100% |
| tizen-headless-armv7l | 231 / 231 | 273 / 9400 | 2 / 167 | 0 / 0 | 271 / 9233 | 100% / 100% |

All system INCOMPATIBLE observations retain reason EXPORT_REMOVED. Candidate failed/satisfied/unknown counts and both path and unique-content export coverage reconcile with the accepted 1.6.1 comparison through the unchanged WP-14 counters. Boot comparisons retain BOOT_PACKAGE, zero INCOMPATIBLE and NOT_EXECUTED candidate user-space self-consistency; their changed module CRC counts remain 2,284 and 1,859.

## Required real manifest reuse and summary sizes

The three accepted 1.6.1 GNU-demangler reports were separately replayed with --reuse and their original configuration. Compatibility, review and export counts stayed identical; new external ledgers passed independent source-artifact verification. All nine pre-recorded historical input hashes stayed unchanged and the three legacy artifact families independently verified after the replays.

| System case | Before bytes | After bytes | Integrity files verified / failed | Exit |
|---|---:|---:|---:|---:|
| headed | 3473831 | 43848 | 11657 / 0 | 1 |
| aarch64 | 1442651 | 43442 | 4759 / 0 | 1 |
| armv7 | 2554178 | 43422 | 8538 / 0 | 1 |
