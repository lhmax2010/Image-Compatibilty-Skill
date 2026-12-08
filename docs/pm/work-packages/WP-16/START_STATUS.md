# Initial local implementation checkpoint

Publication is held until final 1.8.0 appears on origin/main. Original release history and the root checkout are unchanged. The first maintenance commit preserves PROMPT.md and DESIGN.md exactly. The reference list is read locally, not published. No device dispatch, target ELF execution or final version change occurred.

## Verified work

- Bounded ELF32/ELF64, both byte orders, extended counts, entry, sections, program headers, NOBITS, section-to-segment mapping, LOAD geometry and conservative executable roles.
- Sectionless PT_DYNAMIC recovery, mapped file offsets, RELR bitmap decoding with expansion/overflow controls and GNU property observation.
- Content-addressed structure gzip uses the existing durable publication and read-back CRC/SHA contract. New-family corruption, symlink and traversal controls cover reuse as well as collection. Large detail stays outside the manifest.
- Additive report_schema 1.4; manifest schema_version 1.2 remains readable. Inventory revision 15 invalidates prior object caches. Legacy summary/status controls pass.
- D/A/P/F, A/D, P/(P+F), P/D; zero denominators remain null. Existing coverage fields retain their meanings.
- Per-object measured intervals aggregate to active stage wall time and worker-seconds. Peak RSS explicitly means the process high-water mark, not attributed stage allocation. Measurements remain outside deterministic manifests.

## Reproduce-first evidence

| Control | Before | After |
| --- | --- | --- |
| Structure parser, 11 tests | Missing module | 11 PASS |
| Detail/coverage integration | Missing module | PASS |
| Corrupt detail on reuse | No rejection | Artifact integrity failure |
| Detail restoration | Missing method | Verified copy, invalid path rejected |
| Existing cache equality | Four failures from measurement fields | All four restored |

Tests: test_elf_structure.StructureTests and test_structure_integration.StructureIntegrationTests. The complete source suite at this checkpoint is 627 run, 614 PASS, 13 SKIP, zero failures/errors. No existing detector or finding-ID constructor changes were made. Logs and verified input identity are private workspace evidence; native paths/names are not publication evidence.

## Not complete yet

This checkpoint is not rc1 acceptance. WS-ST paired CSV/SQLite and comparison, WS-R, WS-Y, remaining WS-S, E1 paging, E4 server tooling, E6 complete capability matrix and later workstreams remain in progress. Real VD resource/coverage acceptance and device-generated tests remain for the authorized native environment. No native success is inferred from synthetic tests.
