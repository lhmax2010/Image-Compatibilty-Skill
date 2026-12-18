# B1-W5 acceptance — local development only

PASS at source commit `8085c2b3b42d685f3f4761a9474ece0178f3f89d`. B6 has not started. Version remains `1.10.0-dev`; no push, device contact or target execution occurred.

The W5 whitelist contains only shared stage timeout and shared RSS-stop reasons. Local relocation detail limits and parse gaps stay on their original layer and side. The 128 MiB detail limit, two workers and all budgets are unchanged. Four regressions were added; the pre-fix local-gap controls failed as expected, and all 25 focused controls now pass.

| Check | Fresh 1 | Fresh 2 |
| --- | ---: | ---: |
| Structural precollection seconds | 224.239 | 592.486 |
| Phase 1 seconds | 459.487 | 922.686 |
| Phase 1 remaining seconds | 740.513 | 277.314 |
| Findings | 117083 | 117083 |
| INCOMPATIBLE | 573 | 573 |
| EXPORT_REMOVED / DATA_SIZE_INCREASED | 572 / 1 | 572 / 1 |
| Exact frozen subset restored | 216 | 216 |
| Missing frozen records / changed core records | 0 / 0 | 0 / 0 |
| New UNKNOWN: RELRO_REDUCED / DYNAMIC_FLAGS_RISK / RELRO_REMOVED | 397 / 20 / 4 | 397 / 20 / 4 |
| Structure-timeout missing UNKNOWN | 0 | 0 |
| Lost original COMPLETE: four structural layers / interfaces | 0 / 0 | 0 / 0 |
| Full run seconds | 2553.541 | 3022.925 |
| Peak process-tree RSS bytes | 4729294848 | 4692557824 |
| Report status / exit | COMPLETE / 3 | COMPLETE / 3 |

Both sides have the same final layer inventory in each run: structure 3039 COMPLETE plus 2 existing parse-related PARTIAL; relocations 3039 COMPLETE plus 2 existing local gaps; symtab 3 COMPLETE plus 3038 ABSENT_STRIPPED; build evidence 3039 COMPLETE plus 2 existing section gaps. The precollection retains PARSE_ERROR for the two malformed structures; the collected manifest normalizes them to PARTIAL with explicit parse reasons. These are not new losses. All original interface COMPLETE flags remain intact. The 421 additional UNKNOWN observations follow restored structural coverage; no old finding is removed or changed. Two fresh core sets are identical: 117083 versus 117083, zero old-only/new-only/changed records.

The instrumented full Phase 1 measurement fell from 1768.410 to 644.005 seconds, with 555.995 seconds remaining. Precollection fell from 1200.165 (deadline-censored) to 232.350 seconds. Evidence-write worker time fell from 2850.311 to 398.831 seconds. Phase-1 per-evidence fsync calls fell from 41444 to 0; the run boundary uses 5 engine fsync calls and one syncfs, with a 0.876-second barrier (0.839 seconds in syncfs). Each accepted fresh report also has one successful syncfs barrier before its ledger. The prior slow sample was deadline-censored, so this is not a claim of equal measured work.

G1: source suite 950 tests in both modes; normal 935 PASS / 15 SKIP, restricted 929 PASS / 21 SKIP, zero failures/errors. G2: compileall, whitespace and publication checks pass. G3: two byte-identical local development archives, 802019 bytes and 292 files; 122 shipped scripts equal the source commit. Each archive acceptance runs 935 installed tests per mode (920 PASS / 15 SKIP; 914 PASS / 21 SKIP), 12 demos, Markdown and disclosure guards. The 15 source-only builder tests are not shipped.

G4: both fresh reports pass independent all-ledger checks (26400 and 26554 gzip artifacts, plus 5 plain artifacts each), CRC/SHA/length checks and JSON-versus-CSV reconciliation of all 20 fields for 117083 rows. Both have unique IDs and core SHA-256 `dddbebc8dc9abd0d3b057ac497c96483b25b28336aa1004722d585d12669f2f2`. The legacy reuse comparison has 113620 records on each side and zero core differences. Manifest reuse still does not rerun DWARF ABI analysis; this is not fresh-versus-reuse equality.

G5: unchanged revision 9 kit passes current-fresh and legacy-report rehearsals; SHA-256 `6e680e422aab1b9c18044810378571a5ff7286b078d01cdeb5eefb6a2d46f4dd`.

Phase 2 remains PARTIAL: each run consumes the unchanged 1800-second budget. The measured compared/deferred pairs differ with timing (2244/728 versus 2328/644), while the full core record sets remain identical. No runtime compatibility is claimed. Existing parse, detail-budget and stripped-symbol boundaries remain explicit.

Count-only receipts and their hashes are in `W5_ACCEPTANCE.json`; original logs, independent check programs and native outputs remain workspace-local under `.local-work/wp17-b1-w5/`. The saved two inputs and config hashes remain unchanged. No release archive is published.
