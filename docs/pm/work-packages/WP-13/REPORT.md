# WP-13 / 1.6.1 maintenance acceptance

The implementation and synthetic regressions pass. Real validation has two explicit qualifications below. The candidate awaits PM acceptance.

## Changes and tests

- D-MANGLE-LOOSE, commit `530e50b`. Exact demangled matches are labelled exact. A second key removes only the function-owned balanced template arguments while preserving class templates, overload parameters and qualifiers. Matching remains confined to the paired object. The observations retain candidate replacement names. Either match kind can qualify a complete public review group for Tier 2.
- D-STATIC-EXEC, commit `aef079c`, with equivalent evidence iteration in `14920da`. Complete segment and section evidence is required. Interpreter, dynamic segments, dynamic sections or dynamic symbols prevent static classification. Legacy manifests can be classified from their original saved Evidence. The inventory becomes NOT_APPLICABLE with STATIC_EXECUTABLE reason and explicit export role in the ELF CSV. Existing findings remain available.
- D-SELF-WORDING, commit `683a785`. Zero failed and positive unresolved requirements begin with No failures found and state the unresolved count, coverage and satisfied count. Machine verdict statuses retain their original meaning. The root and HQ guides describe this wording.
- Five synthetic maintenance tests cover actual GNU demangling of different template argument encodings, constrained template text from newer demanglers, different overloads, class template identity, exact precedence, missing tools, static collection, old Evidence replay, CSV role, dynamic/static-PIE and incomplete evidence controls. Both T-VERDICT-RENDER cases pass.

## Real SR reuse validation

The existing 20261127 system manifests were reused into new directories. No extraction or target execution was performed. The control uses the 1.6.0 code at `70ab3c9`; the maintenance run uses the same inputs, per-pair configuration and the following explicit demangler selection on both runs.

The default GNU demangler 2.42 could not decode a newer constrained-template candidate spelling. The retained SDK GNU demangler 2.43 also left it encoded. The existing trusted SDK LLVM demangler 22.1.8 decoded it, and was used as the configured demangler inside a read-only, network-isolated host-tool namespace. Its SHA-256 is `80a0290f3cb3af045ad65f3d0df15dc242ed5da2e213c9d79347df8db7c85ac7`. Default tool discovery is unchanged.

Every existing findings.csv field, including row order and the ID, status and reason columns, matched the 1.6.0 reuse control byte for byte in all three comparisons. INCOMPATIBLE counts and review totals also match the original collected reports.

| Profile | INCOMPATIBLE | Review groups / symbols | Tier 1 groups / symbols | Tier 2 groups / symbols | Tier 3 groups / symbols |
|---|---:|---:|---:|---:|---:|
| tizen-headed-armv7l | 495 | 494 / 36,002 | 4 / 254 | 0 / 0 | 490 / 35,748 |
| tizen-headless-aarch64 | 240 | 263 / 9,198 | 2 / 167 | 0 / 0 | 261 / 9,031 |
| tizen-headless-armv7l | 231 | 273 / 9,400 | 2 / 167 | 0 / 0 | 271 / 9,233 |

| Profile | INCOMPATIBLE exact / template_args | Review symbols exact / template_args |
|---|---:|---:|
| tizen-headed-armv7l | 318 / 0 | 14,679 / 52 |
| tizen-headless-aarch64 | 171 / 0 | 4,630 / 10 |
| tizen-headless-armv7l | 171 / 0 | 4,636 / 10 |

The earlier default-demangler reports had 317 / 171 / 171 tagged INCOMPATIBLE findings and 14,018 / 4,595 / 4,601 tagged review symbols respectively. These are observations under a different demangler; their increase is independent of compatibility grading.

| Profile | Side | Original complete / applicable paths | Maintenance complete / applicable paths | Coverage before → after | Unique contents before → after |
|---|---|---:|---:|---:|---|
| tizen-headed-armv7l | baseline | 3,032 / 3,039 | 3,032 / 3,032 | 99.77% → 100.00% | 2,825/2,832 → 2,825/2,825 |
| tizen-headed-armv7l | candidate | 3,032 / 3,039 | 3,032 / 3,032 | 99.77% → 100.00% | 2,825/2,832 → 2,825/2,825 |
| tizen-headless-aarch64 | baseline | 2,125 / 2,131 | 2,125 / 2,125 | 99.72% → 100.00% | 1,926/1,932 → 1,926/1,926 |
| tizen-headless-aarch64 | candidate | 2,193 / 2,199 | 2,193 / 2,193 | 99.73% → 100.00% | 1,994/2,000 → 1,994/1,994 |
| tizen-headless-armv7l | baseline | 2,126 / 2,133 | 2,126 / 2,126 | 99.67% → 100.00% | 1,924/1,931 → 1,924/1,924 |
| tizen-headless-armv7l | candidate | 2,194 / 2,201 | 2,194 / 2,194 | 99.68% → 100.00% | 1,992/1,999 → 1,992/1,992 |

## Validation qualifications

1. TC-40596bb311f94711 now has MANGLING_CHANGED and nonempty candidate replacement evidence. Actual match is **exact**, rather than the requested template_args expectation. LLVM 22.1.8 normalizes both signatures to identical text, so exact precedence applies. Relabelling it would contradict D-MANGLE-LOOSE. The loose path is proved by synthetic controls and 52 / 10 / 10 real review symbols.
2. The literal original collected report and a --reuse report do not have identical complete Finding sets. The existing reuse path omits advanced DWARF observations and adds a manifest-reuse observation. This behavior is present in both 1.6.0 and 1.6.1. The strict identity comparison therefore uses reuse against reuse. This task preserves those semantics and does not claim full collected-versus-reused CSV identity.

| Profile | Original collected rows | Omitted original rows, all DWARF_ABI_UNAVAILABLE | Added reuse observation | Reuse rows in both versions |
|---|---:|---:|---:|---:|
| tizen-headed-armv7l | 109,269 | 3,041 | 1 | 106,229 |
| tizen-headless-aarch64 | 44,865 | 2,133 | 1 | 42,733 |
| tizen-headless-armv7l | 40,923 | 2,135 | 1 | 38,789 |

## HQ acceptance

Build input `a0181d68847ae3536964973c9799ff1843b6f718`. Two independent final archives matched byte for byte. Size 466,622 bytes; SHA-256 `fdd0e68a436bcaa650dfaba21c69fdfeebd041348c88b4056cf02b308d56508e`. Archive commit `4e91a56`.

Both fresh installations passed 440 tests (427 PASS, 13 SKIP), all nine demos and T-MARKDOWN-CLEAN on ten Markdown files. The source suite passed 455 tests (442 PASS, 13 SKIP). Compilation and whitespace checks passed. An independent reader verified 169 internal checksums and all 77 shipped scripts against the pinned Git blobs. Disclosure guards passed. An earlier attempted build was rejected because a Python stride slice resembled an address literal; equivalent explicit iteration resolved it without changing the guard.

The optional skips require compiler tools, matching ARM fixtures, libabigail or EROFS utilities. Earlier HQ archives remain byte-identical. Raw inputs, logs and native identifiers remain local. Each implementation and package step has a verified workspace-local backup. The two validation qualifications require PM consideration before declaring all acceptance expectations met.

## Step commits

| Commit | Step |
|---|---|
| `34a5b0acca6d2b0df9198d920200c79310077acc` | docs: record maintenance decisions for WP-13 |
| `530e50b668905ee1f0e6946ab9cb536ec0c70099` | fix: observe constrained-template encoding replacements |
| `aef079c68e2656fa00efa83c586c9063f720de26` | fix: classify proven static executable export applicability |
| `683a785fefd6c3a1287212f8b7ce82743d1c65cd` | fix: lead partial candidate answers with observed failures |
| `4de37871dec9bcc66da78d5a02289ae464bf0310` | release: prepare version 1.6.1 maintenance package |
| `14920da8d86a81d3c53512f5377a712237f642b9` | fix: keep evidence iteration clear of address-shaped source text |
| `a0181d68847ae3536964973c9799ff1843b6f718` | test: cover constrained template demangler spelling |
| `4e91a56e381f662da5af4c4e7de1d1e87ddc6f84` | build: archive verified reproducible 1.6.1 maintenance candidate |
