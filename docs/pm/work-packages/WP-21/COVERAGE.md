# Replacement-probe coverage

All rows are PARTIAL static observations, never product or Runtime certification. Test data is fabricated. Legacy manifests without required evidence stay NOT_EXECUTED / NOT_VERIFIED. Native replay acceptance is recorded separately.

| Item | Code | Tests | Boundary |
|---|---|---|---|
| 1 section presence | replacement_sections.py | test_wp21_sections.SectionPresenceTests (4) | Complete paired section tables required; summaries preserve duplicate occurrences; linker sets need observed baseline references. |
| 2 ELF kind | replacement_kind.py | test_wp21_kind.KindTests (3) | UNCERTAIN/incomplete pairs are not classified as transitions. |
| 3 hardening | replacement_hardening.py | test_wp21_hardening.HardeningTests (3) | Missing import/stack evidence remains partial; no exploitability assertion. |
