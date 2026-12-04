Report complete. Analysis coverage: partial. candidate self consistency: No candidate requirements could be evaluated from the collected inventories.

# Tizen image compatibility

**Prebuilt binary risk:** RISK OBSERVED — 3 incompatible exports (0 with observed baseline importers), 0 review groups pending. Coverage complete.

**Candidate self-consistency:** NOT_EXECUTED — No candidate requirements could be evaluated from the collected inventories.

**Result: INCOMPATIBLE** — baseline consumers on candidate.

Baseline: baseline; candidate: candidate.

Tests: 0; passed: 0; failed: 0; unknown: 0.
Findings: 54; incompatible: 6; unknown: 44.

Static findings are not executable test counts. No runtime execution means no runtime pass.

- **Input scope** RUNTIME_ROOTFS
- **Requested objective** STATIC_REPORT
- **Objective completion** COMPLETE
- **Execution status** PARTIAL
- **Compatibility status** INCOMPATIBLE
- **Coverage status** PARTIAL

See `run-summary.json` for the compact machine-readable handoff.

## Compiler runtime dependencies

| Family | Baseline objects | Candidate objects | Baseline packages | Candidate packages | Gained | Dropped |
| --- | --- | --- | --- | --- | --- | --- |
| libgcc_s | 0 | 0 | 0 | 0 | 0 | 0 |
| libstdcxx | 0 | 0 | 0 | 0 | 0 | 0 |
| libcxx | 0 | 0 | 0 | 0 | 0 | 0 |
| libunwind | 0 | 0 | 0 | 0 | 0 | 0 |
| libatomic | 0 | 0 | 0 | 0 | 0 | 0 |
| openmp | 0 | 0 | 0 | 0 | 0 | 0 |
| compiler_rt | 0 | 0 | 0 | 0 | 0 | 0 |
| sanitizer | 0 | 0 | 0 | 0 | 0 | 0 |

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

| Component | Delta bytes | Growth percent |
| --- | --- | --- |

### Top objects growth by percent

| Component | Delta bytes | Growth percent |
| --- | --- | --- |

### Top packages growth by bytes

| Component | Delta bytes | Growth percent |
| --- | --- | --- |

### Top packages growth by percent

| Component | Delta bytes | Growth percent |
| --- | --- | --- |

## Linking UNKNOWN by reason

| Reason | Findings | Next action |
| --- | ---: | --- |
| CONTRACT_UNVERIFIED | 2 | Provide the required tool, debug information, SDK or authorized target environment. |
| LOADER_ENV_MISSING | 2 | Configure loader.environments for the affected image. |

## Collector execution

**PARTIAL**

- baseline readelf COMPLETE
- baseline rpm NOT_EXECUTED RPM database unavailable
- candidate readelf COMPLETE
- candidate rpm NOT_EXECUTED RPM database unavailable

## Coverage

| Dimension | Applicable | Complete | Partial | Unexecuted | Compatible | Incompatible | Unknown | Complete coverage % | Compatible / applicable % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| elf | 1 | 1 | 0 | 0 | 1 | 0 | 0 | 100.0 | 100.0 |
| abi | 2 | 1 | 1 | 0 | 0 | 1 | 1 | 50.0 | 0.0 |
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

| Package | GCC baseline version | LLVM candidate version | ABI | API | Linking | Complete coverage % | Overall |
|---|---|---|---|---|---|---:|---|

First 200 packages shown; full records, ownership, findings and gaps are in results.json and packages.csv.

Review priority: Demangler: /usr/bin/c++filt — GNU c++filt (GNU Binutils for Ubuntu) 2.42 / Copyright (C) 2024 Free Software Foundation, Inc. / This program is free software; you may redistribute it under the terms of / the GNU General Public License version 3 or (at your option) any later version. / This program has absolutely no warranty.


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
- lexical headers: COMPLETE — Requested lexical declarations need a complete header inventory.
- installed package inventory: NOT_REQUESTED — Installed inventory is requested when a package database is observed; absent databases remain UNKNOWN observations.
- loader resolution: NOT_REQUESTED — Requires an explicitly configured matching environment or provider; unrequested checks retain UNKNOWN compatibility observations.
- dwarf layout: NOT_REQUESTED — Requires an explicitly configured matching environment or provider; unrequested checks retain UNKNOWN compatibility observations.
- sdk headers: NOT_REQUESTED — Requires an explicitly configured matching environment or provider; unrequested checks retain UNKNOWN compatibility observations.
- runtime: NOT_REQUESTED — Requires an explicitly configured matching environment or provider; unrequested checks retain UNKNOWN compatibility observations.
- performance: NOT_REQUESTED — Requires an explicitly configured matching environment or provider; unrequested checks retain UNKNOWN compatibility observations.

Virtual filesystem exclusions: baseline 0 (VIRTUAL_FILESYSTEM_EXCLUDED), candidate 0 (VIRTUAL_FILESYSTEM_EXCLUDED)
