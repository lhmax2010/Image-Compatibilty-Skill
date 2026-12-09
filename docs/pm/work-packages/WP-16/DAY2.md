> **FOR CODEX ONLY.** If you are ClineSR or another agent, stop: this is not your task.

# WP-16 Day 2 (Wed 12/9): PM decisions on the overnight report + three demo-blocking fixes → local 1.9.0-rc4

The PM reviewed the overnight report, `SR_DRYRUN.md`, `SR_LAYER_COUNTS.json` and the device-exchange code. The overnight work is accepted as a basis. The decisions and fixes below are normative and override earlier WP-16 documents where they differ.

Copy this file byte-for-byte into the dev clone (`docs/pm/work-packages/WP-16/DAY2.md`) and commit it first. All hard rules in PROMPT.md and OVERNIGHT_1.md still apply:
- No push until the PM says the baseline is ready.
- No device contact.
- No target execution on the host.
- Keep every file inside the workspace.

## A. Answers to PM_DECISIONS_NEEDED

**A1. Loader tests on the device: split `LOADER_RESOLVE` into two test types.**
The host rule "never execute target binaries" does not apply to the device. The owner has authorized device execution under F-18, and running the image's own dynamic loader on the device is the intended test.

| Test type | What runs on the device | Covers | Gate |
| --- | --- | --- | --- |
| `LOADER_LIST` | `<image loader> --list <target>`, or `LD_TRACE_LOADED_OBJECTS=1 <image loader> <target>` with no `LD_BIND_NOW` and no `LD_WARN`. The loader path is the one admission bound by sha256, never the target's own PT_INTERP. No relocation processing happens, so no constructors and no IFUNC resolvers run. | `LIB_NOT_FOUND`, `VERSION_NOT_FOUND` (including a missing `GLIBC_ABI_DT_RELR`-style requirement), `RESOLVED_ALL` | `allowed_test_types` contains `LOADER_LIST` |
| `LOADER_RELOCATE` | `ldd -r` semantics: `LD_TRACE_LOADED_OBJECTS=1 LD_BIND_NOW=1 LD_WARN=1`. This **may run IFUNC/IRELATIVE resolvers** of the target and of its dependencies. | `UNDEFINED_SYMBOL`, `LOADER_REJECTED` (unsupported relocation, TEXTREL denied) | `allowed_test_types` contains `LOADER_RELOCATE` **and** the authorization has `"allow_target_resolver_code": true` |

Rules for both types:
- No `LD_PRELOAD`, `LD_AUDIT` or `LD_LIBRARY_PATH`; clear them explicitly.
- Run under `timeout -k 2 <per_test_timeout>`, as the non-root SDB user, from a working directory the user cannot write to.
- The plan generator chooses `LOADER_LIST` by default. It chooses `LOADER_RELOCATE` only for rules that need relocation: removed exports, unsupported relocation, TEXTREL.
- Keep `TARGET_CODE_NONEXECUTION_UNPROVEN` only as the reason when `LOADER_RELOCATE` is requested without the explicit flag.
- Update `DEVICE_AUTHORIZATION_TEMPLATE.json` to match.
- Add fake-transport tests: each oracle for both types, the flag gate, the cleared environment and the exact argv.

**A2. Trust root: accepted.**
The F-18 owner authorization file is the trust root for this release. Results carry `attestation: OWNER_AUTHORIZED_UNSIGNED`, and the report shows that label. With that label, items may reach `DEVICE_REPRODUCED` / `DEVICE_NOT_REPRODUCED` as finding evidence levels. They do not change any verdict or exit code. Cryptographic attestation is Tier 2.

**A3. Sidecar write-back and the 100-entry history refusal: accepted.**

**A4. Conservative UNKNOWN / NOT_EXECUTED for missing evidence: accepted**, except where section B3 says otherwise.

**A5. Budget design: not accepted as is.** See section B1.

**A6. Archive placement: accepted.** The next candidate is **1.9.0-rc4**, in `docs/pm/hq-package/v1.9.0-rc4/`. Do not reuse the rc3 number.

## B. Demo-blocking fixes (reproduce first: write a failing test before each change)

### B1. Stage scheduling: the expensive layer must not starve the cheap ones

The dry run shows the defect. Baseline C12 used 1,161 s of the shared 1,800 s additional-stage budget, so 1,226 to 1,413 **candidate** objects lost every new layer, including structure, relocations and symtab (`ANALYSIS_STAGE_TIMEOUT`). Segments and relocations are the top demo items, and they take about 2–4 minutes per side.

Required behaviour:
1. **Phase order:**
   - Phase 1 runs the cheap layers on both sides: object formats, structure, relocations, dynamic flags, build evidence, symtab, loader profile, RootFS content. Phase 1 has its own budget (default 1,200 s) that C12 can never consume.
   - Phase 2 is C12 only.
2. **C12 ordering:**
   - The candidate side goes first. The ISA risk is a candidate-side property.
   - Within the candidate, objects named in findings or plan items go first, then the rest by ascending size.
   - Baseline C12 runs only with the budget that remains. When it is skipped, it is NOT_EXECUTED with reason `BASELINE_CODEGEN_DEFERRED`, which is not a failure.
   - The C12 budget defaults to 1,800 s and is configurable.
3. **Symtab short-circuit:** when parsed section headers show no `.symtab`, report `ABSENT_STRIPPED` without invoking a tool. The baseline currently spends 266 s for 1,930 stripped objects.
4. **Acceptance:** re-run the SR dry run (same inputs, same isolation, debuginfod cleared). Phase 1 layers must be COMPLETE on both sides except for genuine parse errors and unreadable files. Report the before/after table, and the C12 counts per side with the deferred reason.

### B2. New-layer differences must not inflate the UNKNOWN count

The dry run added 10,145 UNKNOWN findings, taking UNKNOWN from 17,317 to 27,462. Most are plain differences: content changes, header and layout changes, counts. Demo story 1 is "fewer UNKNOWN". A larger UNKNOWN count contradicts it and hides the real risks.

Required behaviour:
1. **Observations:** differences from the new layers are **observations**, not findings. Keep them in the new layer tables, CSV and SQLite, with their reason codes. They do not appear in the findings list or the finding status histogram, and they never affect exit codes. The summary shows them as `observations_by_reason`.
2. **Closed risk list:** only these new-layer reasons become findings, with status UNKNOWN unless DESIGN §5 allows INCOMPATIBLE:
   - `TEXTREL_ADDED`
   - `EXECSTACK_ADDED`
   - `RELRO_REMOVED` / `RELRO_REDUCED`
   - `PT_LOAD_ALIGNMENT_DECREASED` (page size unknown)
   - `RELR_ADDED_LOADER_CAPABILITY_UNKNOWN`
   - `IRELATIVE_ADDED`
   - `TLS_MODEL_CHANGED`
   - `COPY_RELOCATION_SIZE_CHANGED`
   - `DYNAMIC_FLAGS_RISK`: `NODELETE`, `NOW`, `ORIGIN`, `INITFIRST`, `NOOPEN` or `GLOBAL` added or removed
   - `ARM_ATTRIBUTE_CHANGED`
   - `HELPER_ABI_CHANGED`
   - `LTO_IR_IN_SHIPPED_ARCHIVE`
   - `ROOTFS_ENTRY_REMOVED` (only for ELF files and for files owned by a package in the baseline)
   - `UNSUPPORTED_ISA_CANDIDATE`
   - `TOOLCHAIN_LABEL_MISMATCH`
   - the two existing §5 INCOMPATIBLE rules

   If a current reason is a superset, such as `PROGRAM_HEADER_CHANGED`, split it so that only the risky sub-kinds above become findings.
3. **Synthetic baseline:** on the synthetic suite, the seven same-input additions from the overnight report become observations, except `ROOTFS_ENTRY_REMOVED` when it qualifies. List the resulting finding deltas by finding id and object.
4. **Dry-run report:** report the new UNKNOWN finding count and `observations_by_reason`.

### B3. Use the image loader profile to narrow existing linking UNKNOWNs (demo story 1)

T1-6 now collects `ld.so.conf` and `ld.so.cache` (COMPLETE on both SR sides) but uses neither, so no existing UNKNOWN is narrowed.

Required behaviour:
1. **Resolution context:** add an explicit context `IMAGE_DEFAULT_ASSUMED`, configurable as `target.loader_context`. It is on by default in the kit and in the demos, and off by default in the CLI for backward compatibility. It assumes:
   - no `LD_LIBRARY_PATH` or `LD_PRELOAD`;
   - `AT_SECURE=0`;
   - the default namespace.
2. **Search order** (glibc):
   1. DT_RPATH, only if there is no DT_RUNPATH, with `$ORIGIN`, `$LIB` and `$PLATFORM` expanded where determinable, otherwise that entry is UNKNOWN;
   2. DT_RUNPATH;
   3. the image `ld.so.cache` with its hwcap subdirectories, using the existing parser;
   4. the default directories.

   Take the default directories from the bytes of the image's loader, as its system-dirs string, if you can parse them reliably. Otherwise use the arch default: `/lib:/usr/lib` for 32-bit ARM, `/lib64:/usr/lib64` plus `/lib:/usr/lib` for aarch64. Record which one you used.
3. **Refinement, not mutation:** never change an original finding tuple. For each original UNKNOWN linking or requirement finding, and for each unknown requirement count in the run summary, add a refinement record:
   - `SATISFIED_IN_IMAGE_DEFAULT_CONTEXT`, with the provider sha256;
   - `UNSATISFIED_IN_IMAGE_DEFAULT_CONTEXT`, with a reason;
   - or `STILL_UNKNOWN`, with a reason.
4. **Reporting:** the summary and the kit print `original_unknown → satisfied / unsatisfied / still_unknown`.
5. **Device plans:** every `UNSATISFIED_IN_IMAGE_DEFAULT_CONTEXT` item gets a `LOADER_LIST` plan item. That is the demo chain: static narrowing, then device confirmation.
6. **Tests:**
   - RPATH vs RUNPATH precedence
   - `$ORIGIN`
   - cache hit
   - default-directory fallback
   - hwcap subdirectory
   - an ambiguous provider stays `STILL_UNKNOWN`
   - originals unchanged
7. **Dry run:** report the refinement counts on the SR dry run.

### B4. Device admission robustness (the VD board is not the RPi)

1. **Architecture check:** `uname -m` reports the **kernel**. A 64-bit kernel with a 32-bit userland reports `aarch64` for an `armv7l` plan. Accept the plan arch when the bound loader's ELF class and machine match it, reading the ELF header bytes on the device with `od`. Record `kernel_machine` separately, and test both cases.
2. **INVENTORY:** an unreadable file currently aborts the whole `find` batch (`exit 1`). Skip it and count it as `UNREADABLE=<n>` instead. Test this.
3. **`MACHINE_ID` source:** support `/etc/machine-id` being absent; that is an admission refusal with a clear reason code.

## C. Kit, seal and report

1. **Kit:** extend `docs/pm/clinesr/wp16_validate.sh`. It must print:
   - Phase 1 and Phase 2 budgets and their consumption;
   - `observations_by_reason`;
   - the refinement counts;
   - plan item counts by test type.

   Keep the count-only guarantee and its self-test.
2. **Seal 1.9.0-rc4:** set VERSION to `1.9.0-rc4`. Then:
   - build twice, byte-identical, with `docs/pm/hq-package/build_hq_package.py`;
   - run the installed suite and the minimal-PATH suite;
   - run all demos;
   - replay the old reports;
   - re-run the SR dry run.
3. **`DAY2_REPORT.md`:** use the overnight report format. Include the B1, B2 and B3 numbers before and after, and a new `PM_DECISIONS_NEEDED` section.

**Target:** sealed locally by Wed 12/9 18:00 (owner time). If B3 cannot be finished safely, ship B1, B2 and B4, and mark T1-6 PARTIAL with the reason. Do not ship a red item.
