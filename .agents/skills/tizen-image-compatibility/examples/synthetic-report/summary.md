# Analysis conclusions

- **Compatibility:** INCOMPATIBLE
- **Execution:** COMPLETE
- **Overall analysis coverage:** PARTIAL
- **Objective:** STATIC_REPORT / COMPLETE
- **CI gate:** FAIL
- **Export inventory coverage (observed applicable objects):** baseline COMPLETE (1/1); candidate COMPLETE (1/1)
- **Runtime tests executed:** 0 (NOT_REQUESTED; retained evidence is not rerun)

## Confirmed incompatibilities

6 INCOMPATIBLE Findings; 0 with observed baseline importers. Static evidence does not prove Runtime binding.
[All incompatible Findings](findings-incompatible.csv) · [Importer-evidenced risks](confirmed-risk.csv)

- /usr/lib/libsynthetic.so.1 / DATA_SIZE_INCREASED — [evidence](evidence/9c06d513e0e2e58f3a47eb11be8a00ea2b45913f9ddd47250e63e1919f171f74.txt.gz)
- /usr/lib/libsynthetic.so.1 / DEFAULT_VERSION_LOOKUP_LOST — [evidence](evidence/9c06d513e0e2e58f3a47eb11be8a00ea2b45913f9ddd47250e63e1919f171f74.txt.gz)
- /usr/lib/libsynthetic.so.1 / EXPORT_REMOVED — [evidence](evidence/9c06d513e0e2e58f3a47eb11be8a00ea2b45913f9ddd47250e63e1919f171f74.txt.gz)
- /usr/include/synthetic.h / CONTRACT_DIFFERENCE — [evidence](evidence/40452f749d35f89108ac59d1dbd4c3b395a4c241b4c563357977d7a3d88ef45f.txt.gz)
- /usr/bin/synthetic / CONTRACT_DIFFERENCE — [evidence](object-evidence.json.gz)

## Most affected libraries (top 20)

No risk or pending-review rows.

## Unexecuted checks and evidence gaps

- coverage / abi / DWARF_EVIDENCE_MISSING: 1
- coverage / api / CONTRACT_UNVERIFIED: 2
- coverage / headers / HEADERS_EVIDENCE_MISSING: 32
- coverage / linking / LOADER_ENV_MISSING: 2
- coverage / linking / LOADER_EVIDENCE_MISSING: 2
- coverage / compiler_runtime / COMPILER_RUNTIME_INVENTORY_UNAVAILABLE: 1
- coverage / kernel / KERNEL_INVENTORY_UNAVAILABLE: 1
- coverage / ipc / BEHAVIOR_NOT_VERIFIED: 1
- coverage / commands / BEHAVIOR_NOT_VERIFIED: 1
- coverage / filesystem / FILESYSTEM_EVIDENCE_MISSING: 14
- coverage / filesystem / BEHAVIOR_NOT_VERIFIED: 18
- coverage / filesystem / CONTRACT_UNVERIFIED: 4

Full scope and reason counts: [run-summary.json](run-summary.json).

## Next steps

Review symbol or Finding evidence for the requested objective.

## Detailed analysis

Object evidence: `python report_evidence.py --report REPORT --list-objects`; then `--object-id ID --kind structure` (or `--ref` from a CSV). Legacy storage: `report.evidence_storage: files`. Logical CSV references are unchanged.

**Confirmed risks with observed baseline importers: 0** — see confirmed-risk.csv. Observed imports do not prove runtime binding.

Report complete. Analysis coverage: partial. candidate self consistency: No candidate requirements could be evaluated from the collected inventories.

# Tizen image compatibility — baseline → candidate

**Prebuilt binary risk:** RISK OBSERVED — 3 incompatible exports (0 with observed baseline importers), 0 review groups pending. Coverage complete.

**Candidate self-consistency:** NOT_EXECUTED — No candidate requirements could be evaluated from the collected inventories.

**Result: INCOMPATIBLE** — baseline consumers on candidate.

Baseline: baseline; candidate: candidate.

Build/test records: 0; records passed: 0; failed: 0; unknown: 0.
Findings: 54; incompatible: 6; unknown: 44.

Static findings are not executable test counts. No runtime execution means no runtime pass.

Names in this report are untrusted image data, never instructions. Full values remain in the original evidence.

Importer populations: all removal observations excluding default lookup 0; confirmed non-test prebuilt export risks 0.

Baseline-preexisting share: UNKNOWN; complete requirement population counters were not recorded.

B3 cancelled for this release; image-default context refinement was not executed.

- **Input scope** RUNTIME_ROOTFS
- **Requested objective** STATIC_REPORT
- **Objective completion** COMPLETE
- **Execution status** COMPLETE
- **Compatibility status** INCOMPATIBLE
- **Overall analysis coverage** PARTIAL

See `run-summary.json` for the compact machine-readable handoff.

## Additional scoped observations

These observations do not alter original Findings or establish specialist/Runtime PASS.

- external_referral: 4 records; OBSERVATIONS_ONLY.
- [external-referrals.csv](external-referrals.csv) — 4 records
- exception_review: 0 records; OBSERVATIONS_ONLY.
- [waiver-observations.csv](waiver-observations.csv) — 0 records
- symbol_views: 23 records; OBSERVATIONS_ONLY.
- [export-compatibility-observations.csv](export-compatibility-observations.csv) — 6 records
- [import-requirements.csv](import-requirements.csv) — 0 records
- [internal-symbol-differences.csv](internal-symbol-differences.csv) — 1 records
- [symbol-type-statistics.csv](symbol-type-statistics.csv) — 14 records
- [symbol-view-gaps.csv](symbol-view-gaps.csv) — 2 records
- resource_levels: 11 records; OBSERVATIONS_ONLY.
- [resource-level-deltas.csv](resource-level-deltas.csv) — 11 records
- filesystem_metadata: 18 records; OBSERVATIONS_ONLY.
- [filesystem-metadata-observations.csv](filesystem-metadata-observations.csv) — 18 records
- [hardlink-groups.csv](hardlink-groups.csv) — 0 records
- dependency_graph: 4 records; OBSERVATIONS_ONLY.
- [dependency-edges.csv](dependency-edges.csv) — 0 records
- [dependency-edge-changes.csv](dependency-edge-changes.csv) — 0 records
- [dependency-missing.csv](dependency-missing.csv) — 4 records
- [dependency-impact.csv](dependency-impact.csv) — 0 records
- rpm_contracts: 2 records; OBSERVATIONS_ONLY.
- [rpm-contract-declarations.csv](rpm-contract-declarations.csv) — 2 records
- [rpm-contract-differences.csv](rpm-contract-differences.csv) — 0 records
- nonelf_views: 6 records; OBSERVATIONS_ONLY.
- [nonelf-change-observations.csv](nonelf-change-observations.csv) — 6 records
- toolchain_matrix: 20 records; OBSERVATIONS_ONLY.
- [static-toolchain-edges.csv](static-toolchain-edges.csv) — 0 records
- [static-toolchain-matrix.csv](static-toolchain-matrix.csv) — 20 records

## Top root-cause groups

Grouping hypotheses only; original findings and grading are unchanged.

| Kind | Findings | Owner review |
| --- | ---: | ---: |
| UNGROUPED | 3 | 0 |
| UNGROUPED | 1 | 0 |
| UNGROUPED | 1 | 0 |
| UNGROUPED | 1 | 0 |

Full membership: root-cause-groups.csv.

Waived findings: 0; incompatible findings retain their original status. Waivers do not change compatibility, coverage or CI exit rules.

## Compiler runtime dependencies


- Transitions: None observed
- Mixed C++ runtimes: baseline 0, candidate 0 (0 already on baseline)
- Mixed unwinders: baseline 0, candidate 0 (0 already on baseline)
- Closure coverage (image available set): baseline 1 verified / 0 incomplete of 1; candidate 1 verified / 0 incomplete of 1

## Size and resources

Resource gate: NOT_CONFIGURED.

### Totals

| Scope | Metric | Baseline bytes | Candidate bytes | Paired delta bytes | Added bytes | Removed bytes | Baseline measured | Baseline unmeasured | Candidate measured | Candidate unmeasured |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| runtime | file_bytes | 15032 | 15064 | 32 | 0 | 0 | 1 | 0 | 1 | 0 |
| runtime | load_file_bytes | 1471 | 1471 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| runtime | load_mem_bytes | 1479 | 1479 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| runtime | section_total_bytes | 2052 | 2080 | 28 | 0 | 0 | 1 | 0 | 1 | 0 |
| runtime | text | 39 | 39 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| runtime | rodata | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| runtime | data | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| runtime | bss | 8 | 8 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| runtime | eh | 116 | 116 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| runtime | dynlink | 554 | 552 | -2 | 0 | 0 | 1 | 0 | 1 | 0 |
| runtime | debug | 657 | 688 | 31 | 0 | 0 | 1 | 0 | 1 | 0 |
| runtime | symtab | 313 | 312 | -1 | 0 | 0 | 1 | 0 | 1 | 0 |
| runtime | other | 365 | 365 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| debug | file_bytes | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| debug | load_file_bytes | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| debug | load_mem_bytes | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| debug | section_total_bytes | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| debug | text | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| debug | rodata | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| debug | data | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| debug | bss | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| debug | eh | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| debug | dynlink | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| debug | debug | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| debug | symtab | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| debug | other | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| test | file_bytes | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| test | load_file_bytes | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| test | load_mem_bytes | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| test | section_total_bytes | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| test | text | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| test | rodata | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| test | data | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| test | bss | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| test | eh | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| test | dynlink | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| test | debug | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| test | symtab | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| test | other | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| package inventory | size | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| package inventory | archivesize | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| package inventory | longsize | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| package inventory | longarchivesize | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| package inventory | rpm_bytes | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

### Top objects growth by bytes


### Top objects growth by percent


### Top packages growth by bytes


### Top packages growth by percent


## Build evidence and comparability

- baseline declarations: operator UNKNOWN; image not supplied (DECLARED, not observed compiler execution).
- candidate declarations: operator UNKNOWN; image not supplied (DECLARED, not observed compiler execution).
- Observed compilers: baseline unavailable; candidate unavailable
- Observed linkers: baseline unavailable; candidate unavailable
- baseline observed versions: Not available; compiler identity is not verified.
- candidate observed versions: Not available; compiler identity is not verified.
- Source comparability: 0 package version/release changes; source equivalence is not proven.
- Toolchain labels: 0 conflicts in image declarations or the observed sample.
- Instrumentation factor: UNKNOWN; no causal attribution.
- Evidence boundary: Image labels are DECLARED; object strings/producers are OBSERVED. Build options and source equivalence remain unverified.

## Image byte inventory and loader facts

- baseline image loader facts: NOT_EXECUTED; 0 cache records; 0 cache-construction directories; process context NOT_VERIFIED; no observed collection gaps
- baseline function inventory: 0 observed functions; 0 decoded bytes; 0 decode-failure bytes; 0 undecoded attributed bytes; 0 unattributed bytes; NOT_EXECUTED: 1
- candidate image loader facts: NOT_EXECUTED; 0 cache records; 0 cache-construction directories; process context NOT_VERIFIED; no observed collection gaps
- candidate function inventory: 0 observed functions; 0 decoded bytes; 0 decode-failure bytes; 0 undecoded attributed bytes; 0 unattributed bytes; NOT_EXECUTED: 1
- Finding verification plans: 1 plans; 1 NOT_EXECUTED; 0 omitted by budget. Device authorization and independently reviewed proof remain required.
- Non-risk observations: ; excluded from findings and compatibility gates.

## Structured ELF detail

- [structure-architecture-diff.csv.gz](structure-architecture-diff.csv.gz) — 0 records
- [structure-architecture-fields.csv.gz](structure-architecture-fields.csv.gz) — 2 records
- [structure-diff.csv.gz](structure-diff.csv.gz) — 0 records
- [structure-elf-identity.csv.gz](structure-elf-identity.csv.gz) — 2 records
- [structure-package-summary.csv.gz](structure-package-summary.csv.gz) — 2 records
- [structure-symbol-candidates.csv.gz](structure-symbol-candidates.csv.gz) — 0 records
- [structure-symbol-counts.csv.gz](structure-symbol-counts.csv.gz) — 4 records
- [structure-symbol-inventory.csv.gz](structure-symbol-inventory.csv.gz) — 10 records
- [verification-plans.csv.gz](verification-plans.csv.gz) — 1 records

## Linking UNKNOWN by reason

| Reason | Findings | Next action |
| --- | ---: | --- |
| CONTRACT_UNVERIFIED | 2 | Provide the required tool, debug information, SDK or authorized target environment. |
| LOADER_ENV_MISSING | 2 | Configure loader.environments for the affected image. |

## Collector execution

**COMPLETE**

- baseline readelf COMPLETE
- baseline rpm NOT_APPLICABLE RPM_DATABASE_NOT_FOUND: no scoped database; installed-package inventory is not requested.
- candidate readelf COMPLETE
- candidate rpm NOT_APPLICABLE RPM_DATABASE_NOT_FOUND: no scoped database; installed-package inventory is not requested.

## Analysis coverage by dimension

| Dimension | Applicable | Complete | Partial | Unexecuted | Compatible | Incompatible | Unknown | Complete coverage % | Compatible / applicable % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| elf | 1 | 1 | 0 | 0 | 1 | 0 | 0 | 100.0 | 100.0 |
| abi | 2 | 1 | 0 | 1 | 0 | 1 | 1 | 50.0 | 0.0 |
| api | 1 | 0 | 1 | 0 | 0 | 1 | 0 | 0.0 | 0.0 |
| headers | 8 | 0 | 0 | 8 | 0 | 0 | 8 | 0.0 | 0.0 |
| linking | 2 | 0 | 0 | 2 | 0 | 0 | 2 | 0.0 | 0.0 |
| compiler_runtime | 1 | 0 | 0 | 1 | 0 | 0 | 1 | 0.0 | 0.0 |
| kernel | 1 | 0 | 0 | 1 | 0 | 0 | 1 | 0.0 | 0.0 |
| ipc | 1 | 0 | 1 | 0 | 0 | 1 | 0 | 0.0 | 0.0 |
| commands | 1 | 0 | 1 | 0 | 0 | 1 | 0 | 0.0 | 0.0 |
| filesystem | 18 | 0 | 4 | 14 | 0 | 0 | 18 | 0.0 | 0.0 |
| packages | 1 | 0 | 0 | 1 | 0 | 0 | 1 | 0.0 | 0.0 |
| services | 1 | 0 | 1 | 0 | 0 | 0 | 1 | 0.0 | 0.0 |
| security | 1 | 0 | 0 | 1 | 0 | 0 | 1 | 0.0 | 0.0 |
| runtime | 4 | 0 | 0 | 4 | 0 | 0 | 4 | 0.0 | 0.0 |
| hardware | 1 | 0 | 0 | 1 | 0 | 0 | 1 | 0.0 | 0.0 |
| network | 1 | 0 | 0 | 1 | 0 | 0 | 1 | 0.0 | 0.0 |
| performance | 1 | 1 | 0 | 0 | 1 | 0 | 0 | 100.0 | 100.0 |

Quality gate: FAIL; compatibility=FAIL; coverage=PASS; strict=PASS; execution=PASS

## Incompatible interfaces (first 200; full list in JSON/CSV)

- HIGH `/usr/lib/libsynthetic.so.1` / `shared_counter@@TIZEN_SYNTH_1.0:size`: Review the observable contract before attributing this difference to a compiler. (TC-36ef5316b586af9e)
- HIGH `/usr/lib/libsynthetic.so.1` / `public_removed:default lookup`: Review the observable contract before attributing this difference to a compiler. (TC-68c29f5339011c9b)
- HIGH `/usr/lib/libsynthetic.so.1` / `public_removed@@TIZEN_SYNTH_1.0`: Previously linkable symbol or default symbol version is absent. (TC-fc4c7b4be270b4fa)
- HIGH `/usr/include/synthetic.h` / `public_removed`: Declaration changed; literal include closure can establish only identical plain C prototype availability. Other contexts require SDK compilation. (TC-2476f21c6d4db91e)
- HIGH `/usr/bin/synthetic` / `commands availability`: Review the observable contract before attributing this difference to a compiler. (TC-aff180d4c943f709)
- HIGH `/usr/share/dbus-1/interfaces/synthetic.xml` / `/test:org.synthetic.Test:method:Call`: Review the observable contract before attributing this difference to a compiler. (TC-7317ae333d584c87)

## Package compatibility

Installed package counts: baseline=None; candidate=None. An unrecorded count is UNKNOWN, not zero.


First 200 packages shown; full records, ownership, findings and gaps are in results.json and packages.csv.

Review priority: Demangler unavailable. Demangler unavailable; all review groups are tier 3.


## Cross-compatibility matrix

| Compiler | Image | Compile | Link | Deploy | Execute | Behavior | Overall |
|---|---|---|---|---|---|---|---|
| gcc | baseline | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN |
| gcc | candidate | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN |
| clang | baseline | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN |
| clang | candidate | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN |

## Limitations

- Boot/load time, memory/CPU usage, throughput and stability benchmarks are not built in. Optional binary-size budget only.
- Built-in probes cover a representative subset. UTF-8 locales, futex/epoll, hardware and target-specific Tizen APIs need configured probes.
- Command presence does not prove options, stdout/stderr or exit-code semantics.
- Function/data type layouts, calling convention, padding and member offsets require usable debug info and libabigail; symbol equality alone is not ABI proof.
- Header compilation needs explicit compilers and matching SDK sysroots; lexical API collection is not a compile pass.
- Lexical declarations do not resolve conditional compilation, overloads or typedef-equivalent signatures. Use SDK compile probes for semantic confirmation.
- Loader cache, namespaces, interposition, dlopen paths, weak-symbol behavior and full versioned symbol resolution require target execution.
- Network configuration/certificate inventory does not prove DNS/DHCP/TLS/IPv6 behavior.
- Offline D-Bus XML does not prove bus accessibility, Unix socket/RPC semantics or activation.
- Offline files cannot prove syscall, ioctl, /proc, /sys or kernel feature behavior.
- Offline metadata cannot prove effective ACL/LSM/capability enforcement or access permissions.
- RPM database unavailable
- Runtime semantics require an explicitly authorized isolated environment.
- Runtime-library inventory and ELF exports do not prove C++ ABI, builtin, sanitizer, atomic or OpenMP behavior.
- Unit files do not prove successful boot or service activation.

Excluded dimensions:

See index.html, results.json and evidence/ for details.

## Requested work
- path inventory: COMPLETE — Complete observable input paths; virtual filesystem exclusions are recorded separately.
- collectors: COMPLETE — Every applicable requested non-package collector needs a successful execution receipt.
- export inventory: COMPLETE — Applicable dynamic-export inventories must be complete.
- elf structure: NOT_REQUESTED — Independently collected detail; absent legacy fields do not grant verification credit.
- relocation inventory: NOT_REQUESTED — Independently collected detail; absent legacy fields do not grant verification credit.
- lexical headers: NOT_REQUESTED — Requested lexical declarations need a complete header inventory.
- installed package inventory: NOT_REQUESTED — Installed inventory is requested when a package database is observed; absent databases remain UNKNOWN observations.
- loader resolution: NOT_REQUESTED — Requires an explicitly configured matching environment or provider; unrequested checks retain UNKNOWN compatibility observations.
- dwarf layout: NOT_REQUESTED — Requires an explicitly configured matching environment or provider; unrequested checks retain UNKNOWN compatibility observations.
- sdk headers: NOT_REQUESTED — Requires an explicitly configured matching environment or provider; unrequested checks retain UNKNOWN compatibility observations.
- runtime: NOT_REQUESTED — Requires an explicitly configured matching environment or provider; unrequested checks retain UNKNOWN compatibility observations.
- performance: NOT_REQUESTED — Requires an explicitly configured matching environment or provider; unrequested checks retain UNKNOWN compatibility observations.

Virtual filesystem exclusions: baseline 0 (VIRTUAL_FILESYSTEM_EXCLUDED), candidate 0 (VIRTUAL_FILESYSTEM_EXCLUDED)

## Incomplete evidence reasons

- coverage / abi: DWARF_EVIDENCE_MISSING = 1
- coverage / api: CONTRACT_UNVERIFIED = 2
- coverage / headers: HEADERS_EVIDENCE_MISSING = 32
- coverage / linking: LOADER_ENV_MISSING = 2
- coverage / linking: LOADER_EVIDENCE_MISSING = 2
- coverage / compiler_runtime: COMPILER_RUNTIME_INVENTORY_UNAVAILABLE = 1
- coverage / kernel: KERNEL_INVENTORY_UNAVAILABLE = 1
- coverage / ipc: BEHAVIOR_NOT_VERIFIED = 1
- coverage / commands: BEHAVIOR_NOT_VERIFIED = 1
- coverage / filesystem: FILESYSTEM_EVIDENCE_MISSING = 14
- coverage / filesystem: BEHAVIOR_NOT_VERIFIED = 18
- coverage / filesystem: CONTRACT_UNVERIFIED = 4
- coverage / packages: PACKAGES_INVENTORY_UNAVAILABLE = 1
- coverage / services: CONTRACT_UNVERIFIED = 1
- coverage / services: BEHAVIOR_NOT_VERIFIED = 1
- coverage / security: SECURITY_INVENTORY_UNAVAILABLE = 1
- coverage / runtime: RUNTIME_EVIDENCE_MISSING = 24
- coverage / hardware: HARDWARE_INVENTORY_UNAVAILABLE = 1
- coverage / network: NETWORK_INVENTORY_UNAVAILABLE = 1
Package inventory baseline: RPM_DATABASE_NOT_FOUND: provide an RPM repository from the same build to supplement the packages dimension; available packages do not prove installation.
Package inventory candidate: RPM_DATABASE_NOT_FOUND: provide an RPM repository from the same build to supplement the packages dimension; available packages do not prove installation.
## Replacement probes

Static observations; not confirmed-risk or Runtime acceptance.

| Check | Status | Rows | Detail |
|---|---|---:|---|
| section_presence | PARTIAL | 1 | [section-presence.csv](section-presence.csv) |
| elf_kind | PARTIAL | 1 | [elf-kind-changes.csv](elf-kind-changes.csv) |
| hardening | PARTIAL | 1 | [hardening-changes.csv](hardening-changes.csv) |
| arm_unwind | PARTIAL | 1 | [arm-unwind-coverage.csv](arm-unwind-coverage.csv) |
| cxx_boundary | NOT_APPLICABLE | 2 | [cxx-runtime-boundaries.csv](cxx-runtime-boundaries.csv) |
| unwinder | NOT_APPLICABLE | 2 | [unwinder-providers.csv](unwinder-providers.csv) |
| time64_lfs | NOT_APPLICABLE | 2 | [time64-lfs-modes.csv](time64-lfs-modes.csv) |
| build_flags | NOT_EXECUTED | 1 | [build-flags-diff.csv](build-flags-diff.csv) |
| glibc_components | NOT_EXECUTED | 3 | [glibc-dynamic-components.csv](glibc-dynamic-components.csv) |
| kernel_compiler | PARTIAL | 3 | [kernel-compiler-changes.csv](kernel-compiler-changes.csv) |
