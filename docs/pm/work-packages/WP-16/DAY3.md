> **FOR CODEX ONLY.** If you are ClineSR or another agent, stop: this is not your task.

# WP-16 Day 3 (Thu 12/10): device-ready plans, risk precision, runtime headroom → local 1.9.0-rc5

The PM has reviewed `DAY2_REPORT.md` and accepts rc4 as a local basis. Copy this file byte-for-byte into the dev clone (`docs/pm/work-packages/WP-16/DAY3.md`) and commit it first.

All earlier hard rules still apply:
- No push until the PM says the baseline is ready.
- No device contact until the owner hands over a signed authorization file.
- Never execute target code on the host.
- Keep every file inside the workspace.

**B3 stays deferred for now.** On the SR pair, 1,737 of the 1,744 unknown requirements are `ALSO_UNSATISFIED_IN_BASELINE`, not loader-context gaps. The PM will decide on B3 after the VD `by_reason` numbers arrive from the intranet. Do not start it today.

## D1. Plan targets must be able to reproduce the risk on the device (demo blocker)

**Problem.** The sealed exchange has 34 items, all `LOADER_RELOCATE`, and they come from `EXPORT_REMOVED` findings. Those items target the **library** whose export was removed. Loading that library on the candidate device resolves cleanly by construction, and the run already shows 0 failed requirements for in-image consumers. So every such item would be `NOT_REPRODUCED` next to an INCOMPATIBLE verdict, which misleads the viewer.

**Fix.** Choose targets so that a device result means something:

1. **`EXPORT_REMOVED` / `DEFAULT_VERSION_LOOKUP_LOST` / `VERSION_DEFINITION_REMOVED`.** The failing party is a consumer built against the baseline.
   - In-image consumers are already checked statically. Do **not** emit a device item for the library itself.
   - Emit one aggregated item per rule, test type `FILE_IDENTITY` only. It confirms that the candidate library on the device is byte-identical to the analysed one, which is the precondition for the static verdict.
   - Set `expected.static_verdict_scope = "EXTERNAL_BASELINE_CONSUMERS"`.
   - The report states that device confirmation needs a baseline-built consumer probe (Tier 2, `DEFERRED_POST_DEMO`).
2. **Unknown requirements: device confirmation of the real loader context.** This replaces B3 for the demo.
   - Pick candidate-side **consumer** objects with UNKNOWN requirement records, grouped by unknown reason. Spread items across reasons, and prefer objects that also appear in findings.
   - Test type: `LOADER_RELOCATE` for undefined-symbol resolution, `LOADER_LIST` when only library or version lookup is unknown.
   - Ingest maps `RESOLVED_ALL` to `DEVICE_NOT_REPRODUCED` for those requirement records. The static status does not change.
   - The summary prints `unknown_requirements_sampled`, then device `resolved` / `failed` / `inconclusive`.
3. **ISA.** Add one aggregated `CPU_FEATURES` item that lists the union of ISA features observed in candidate code: NEON, VFPv3/v4, IDIV, CRC, crypto, half-precision and so on. Include it even when the target profile is unknown, because the device is the profile.
   - Ingest maps `FEATURE_PRESENT` for all features to "the candidate ISA is supported on this device".
   - Any `FEATURE_ABSENT` gives `REPRODUCED` for every `UNSUPPORTED_ISA_CANDIDATE` and every function-ISA row that needs the missing feature.
4. **New risk findings.** These are `RELRO_REMOVED`, `RELRO_REDUCED`, `TEXTREL_ADDED`, `RELR_ADDED_LOADER_CAPABILITY_UNKNOWN`, `IRELATIVE_ADDED`, `DYNAMIC_FLAGS_RISK`, `TLS_MODEL_CHANGED` and `PT_LOAD_ALIGNMENT_DECREASED`.
   - Emit up to 3 candidate-object items per reason.
   - Test type: `LOADER_RELOCATE` for TEXTREL/IRELATIVE/TLS, `LOADER_LIST` for the rest.
5. **Budget.** Keep the 40-item and 16 KiB caps. Allocate the slots in this order:
   1. `CPU_FEATURES`
   2. unknown-requirement consumers (up to 20)
   3. new-risk reasons
   4. `FILE_IDENTITY` aggregates

   Record deferred items by category in the header.
6. **Tests and proof.**
   - Add fake-transport tests for each category's ingest mapping, including "library-only `EXPORT_REMOVED` never yields a loader item".
   - Regenerate the SR exchange and report its `by_category` and `by_test_type` counts.

## D2. Risk precision: verify the 194 new risk findings before the demo shows them

The SR run added 194 risk findings:
- `RELRO_REMOVED` 125
- `ROOTFS_ENTRY_REMOVED` 46
- `DYNAMIC_FLAGS_RISK` 15
- `RELRO_REDUCED` 6
- `TLS_MODEL_CHANGED` 2

LLD emits RELRO by default, so 125 removals is surprising. Check each class for false positives.

1. **`RELRO_REMOVED` / `RELRO_REDUCED`.** Classify each finding with a counts-only sub-reason:
   - **`RELRO_ELIGIBLE_CONTENT_UNPROTECTED`:** the candidate has a writable PT_LOAD that holds `.got`, `.data.rel.ro`, `.init_array`, `.fini_array` or `.dynamic`, and no PT_GNU_RELRO covers it. This is a real risk and stays a finding.
   - **`NO_RELRO_ELIGIBLE_CONTENT`:** nothing in the candidate needs RELRO. This becomes an observation.
   - **`RELRO_MERGED_OR_RESIZED`:** coverage moved or changed but still protects the same section set. This becomes an observation.
   - **`EVIDENCE_INCOMPLETE`:** this stays UNKNOWN.

   Also check the object pairing: a RELRO change between unrelated objects (path moved, soname changed) is not a removal.
2. **`ROOTFS_ENTRY_REMOVED`.** Split it into "package-owned ELF removed with no candidate replacement at the same soname" (risk) and "moved or renamed" (observation). Cover this with a test.
3. **`DYNAMIC_FLAGS_RISK`.** Give a count per flag and direction, for example `NODELETE` removed or `NOW` added.
4. **`TLS_MODEL_CHANGED`.** Give the direction, for example IE → GD, and keep it a finding.
5. **Reporting.** Report before/after counts for every class on the SR pair. Write a test with synthetic ELF bytes for every sub-reason.

## D3. Runtime headroom for the intranet VD run

The fresh SR run took 3,528 s against a 3,600 s supervision line, with Phase 1 at 1,061 of 1,200 s. The VD run on the intranet must not hit these limits.

1. **Profile Phase 1.** If the structure and relocation layers re-invoke `readelf` for data that the legacy collector already obtains, the per-object flags being `-W -h -l -d --dyn-syms -V -S -A -n`, reuse the parsed output or run one combined invocation per object. Do not change the legacy detector's own invocation or its outputs.
2. **Target.** Fresh SR end-to-end at most 45 min, with Phase 1 at most 70 % of its budget. Measure on the same inputs and isolation, and report before/after per stage.
3. **Kit.** The kit prints the effective budgets. It must stop cleanly with PARTIAL and reason codes, never a crash, if VD exceeds them.

## D4. Device runbook for the work machine

Write `docs/pm/work-packages/WP-16/DEVICE_RUNBOOK.md` in English for the owner and the PM. Use placeholders only; no serials, IPs or BUILD_ID values. It covers:
1. Prerequisites: `sdb` on PATH, the board visible, `sdb shell` working as non-root.
2. How the owner fills `DEVICE_AUTHORIZATION_TEMPLATE.json` locally. Name each field, say where its value comes from, and include `allow_target_resolver_code` with an explanation.
3. The exact `device_verify.py admit` and `execute` commands.
4. The expected outputs, and what each exit code and reason code means.
5. How to paste the result block back for ClineSR `ingest-exchange`.
6. A troubleshooting table: `IMAGE_MISMATCH`, `TARGET_NOT_ON_DEVICE`, `TEST_TYPE_NOT_AUTHORIZED`, `AUTHORIZATION_EXPIRED`, a userland mismatch, `UNREADABLE` counts.

Add a dry-run mode that runs the full CLI against the fake transport, so the owner can rehearse without a device. Cover it with a test.

## D4b. Load-robust tests

**Evidence.** In the PM's independent run of the rc4 installed suite, without bwrap and on a host also running an unrelated heavy build (load average about 12), the suite took 1,574 s and gave one ERROR:

`test_rpm_payload.RealRpmPayloadTests.test_native_repository_manifest_replay_preserves_scope_and_rejects_dangling_objects`

Its subprocess hit the hard `timeout=30`. Run alone, it passed 3 out of 3 times. The intranet server can be loaded in the same way.

**Fix.** Replace the fixed subprocess timeouts in the tests with one helper: a base value multiplied by `COMPAT_TEST_TIMEOUT_SCALE` (default 1). Raise the minimum for whole-CLI replay tests to 180 s. Add a test showing that the scale is applied.

## D5. Seal and report

1. **Seal.** Set VERSION to `1.9.0-rc5`. Build twice, byte-identical, with `build_hq_package.py` into `docs/pm/hq-package/v1.9.0-rc5/`. Run:
   - the installed and minimal-PATH suites;
   - all demos;
   - the old-report replay;
   - the fresh SR rerun under the same isolation.
2. **Demo update.** Demo scenario (c) now shows the aggregated `CPU_FEATURES` item and one unknown-requirement consumer item.
3. **Kit.** Bump the kit revision. It prints the plan `by_category` and `by_test_type` counts, the D2 sub-reason counts and the D3 stage times.
4. **`DAY3_REPORT.md`.** Use the same format as DAY2_REPORT.md. Include the D1–D3 before/after numbers and `PM_DECISIONS_NEEDED`.

**Target:** sealed locally by Thu 12/10 13:00 owner time, so the intranet run and the device run can happen Thursday afternoon. If D3 is not done by then, seal D1, D2 and D4 and report D3 as PARTIAL.
