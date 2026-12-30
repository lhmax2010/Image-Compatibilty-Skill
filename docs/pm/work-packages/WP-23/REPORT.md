# WP-23 local acceptance

VERSION remains 1.12.0-dev. Baseline eb3018f; implementation/test source e51701fb945daa5b12202c6ca01733a576a83221. Local commits only; no push, package, external download, device contact or target execution. The source and kit hashes remained unchanged during both test modes and native manifest replay.

| Item | Commit | New test methods | Scope |
|---|---|---:|---|
| Shared provider ABI identity | f4704d0 | 8 | ARM EABI and float PCS; unknown provider/consumer uncertainty; loader and fallback matchers share elf.abi_key |
| Unified image ELF pairing | 91a127d | 7 | Path first, then mutually unique complete SONAME+ABI; ambiguity unpaired; comparison/coverage/resources share the plan; audit CSV |
| Embedded C++ runtime definitions | e51701f | 8 | Public definitions in dynamic/internal tables, runtime SONAME exclusion, UNKNOWN family/presence changes and additive CSV |

All 23 new methods use fabricated metadata; the report-registration tests also exercise the existing report and integrity paths. One initial pairing test called the report API with the wrong argument order; one embedded report fixture omitted the scope/report-path field contract. Both test fixtures were corrected before full acceptance. No production gate was weakened. The first independent verifier assumed every addition came from the embedded-runtime probe and compared report-local compact indices. It was corrected to decode the existing compact schema and to attribute seven additional UNKNOWN observations to the four newly shared SONAME pairs. Original failed logs remain preserved; no product code was changed for this verification correction.

## Full suites

| Mode | Run | Skip events | Failure | Error |
|---|---:|---:|---:|---:|
| Normal | 1258 | 16 | 0 | 0 |
| Restricted optional tools | 1258 | 28 | 0 | 0 |

All named skips, including subtest context, are in VALIDATION.json. Skip events include subtests and are not silently subtracted as distinct test methods. Baseline 1235 plus 23 methods equals 1258. Compileall, whitespace, current-document/link checks, publication guard and unchanged privacy scanner pass; privacy hits zero.

## Saved SR replay — counts only

- Original Finding rows: 117891; lost IDs: 0; changed original rows: 0. Every decoded Finding field matches by ID, including text, payload, evidence, review and symbol references. Physical compact-table indices are report-local: 111321 old CSV rows have reindexed cells, with zero decoded changes. No claim of byte-identical findings.csv is made.
- Current total: 117981; added: 90, all UNKNOWN. New reasons: EMBEDDED_CXX_RUNTIME_CHANGED=83, RELRO_REDUCED=3, BUILD_ID_REMOVED=4.
- INCOMPATIBLE remains 573; confirmed-risk remains 91. No incompatibility delta requires attribution. The 83 embedded-definition changes are UNKNOWN. Four unique SONAME+ABI pairs now feed the existing structured/replacement probes, adding four BUILD_ID_REMOVED and three RELRO_REDUCED UNKNOWN observations; the independent verifier checks each such component against the pairing audit.
- Both saved manifests are byte-identical. Requirement headline aggregates unchanged: True.
- Prior CSV population: 82; changed prior files: arm-unwind-coverage.csv, build-flags-diff.csv, cxx-runtime-boundaries.csv, dependency-missing.csv, elf-kind-changes.csv, findings-unknown.csv, findings.csv, hardening-changes.csv, internal-symbol-differences.csv, observations.csv, package-attribution.csv, packages.csv, resource-level-deltas.csv, resource-objects.csv, resource-packages.csv, resource-summary.csv, section-presence-summary.csv, section-presence.csv, static-toolchain-edges.csv, static-toolchain-matrix.csv, structure-architecture-diff.csv.gz, structure-diff.csv.gz, test-scope-objects.csv, time64-lfs-modes.csv, unwinder-providers.csv. New files: elf-pairing.csv, embedded-runtime.csv.
- Full independent artifact SHA/CRC/length verification, unique Finding IDs and streamed JSON/CSV equality pass. Exact count-only details are in VALIDATION.json.

## Interpretation and boundaries

ABI uncertainty cannot prove satisfaction, including an unknown-ABI alternative next to a known matching SONAME provider. Non-ARM key shape is unchanged. Explicit same-path pairs are comparisons, not ABI agreement; repository safe-pair and ownership rules remain authoritative, with corrected ABI identity in their existing fallback indices.

The new pairing audit exposes paths and identity only inside local generated reports; no native names are committed here. Positive runtime symbol definitions are possible static embedding observations, not proof of static archive provenance. Namespace definitions can be template instantiations; generic exception/unwind helpers do not distinguish implementation families. Missing/hidden/stripped definitions cannot prove absence. Unpaired or runtime-library objects are not compared against fabricated empty inventories. New UNKNOWNs do not enter confirmed risk.

The complete decoded Finding contract is preserved; compact reference numbering and serialized CSV bytes are not stable after insertions. There are no functional deviations from the requested scope. ABI identity is strengthened as requested; no limits or authorization gates were relaxed, and the kits are unchanged. Runtime compatibility remains unverified. Prior WP-22's pending native non-ARM diagnostic remains a separate open evidence request; this work does not claim to resolve it.
