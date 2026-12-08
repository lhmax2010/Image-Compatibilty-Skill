FOR CODEX ONLY — WP-16 Addendum B: split-host device verification (replaces the device part of T1-11 in ADDENDUM_A and WS-D "execution by ClineSR" in DESIGN.md)

## Why this changes

The owner confirmed the network topology:

| Host | Reaches the VD board over SDB | Downloads VD images | Downloads SR images |
| --- | --- | --- | --- |
| Work machine (where you run) | yes | **no** | yes |
| Intranet server (ClineSR) | no | yes | yes |

So static analysis of VD images runs only on the intranet. Device execution runs only on the work machine. The two hosts exchange data only as text that the owner pastes by hand: ClineSR output → owner → you, and back. That channel must never carry native package, library, symbol or path names. Everything that crosses it is therefore **hash-only**.

## Flow

1. **Intranet (ClineSR):** `verification_plan.py export-exchange` writes `plan-exchange.json`, prints it as one compact JSON block, and prints its sha256.
2. **Owner:** pastes the block to you, together with an owner-signed authorization file kept locally on the work machine.
3. **Work machine (you):** `device_verify.py admit`, then `device_verify.py execute`. Both write `device-results.json` (hash-only), print it as one block, and print its sha256.
4. **Owner:** pastes the results block to ClineSR.
5. **Intranet (ClineSR):** `verification_plan.py ingest-exchange` checks that the results are bound to the plan and writes the verification status back into the report.

## plan-exchange.json (schema `plan-exchange/1`)

- **Header:**
  - `plan_sha256`: the canonical hash of the item list.
  - `report_run_id`: an opaque hash.
  - `target_arch`: `armv7l` or `aarch64`.
  - `image_binding`: sha256 of the candidate `BUILD_ID` value, sha256 of the baseline `BUILD_ID` value, and sha256 of the candidate dynamic loader file.
  - `created_utc`.
- **Items:** at most 40, ordered by severity, then by finding id hash. Each item has:
  - `plan_id`
  - `finding_ref`: sha256 of the finding id. Not the id text, because ids can embed names.
  - `rule_code`
  - `test_type`
  - `target_sha256`
  - `target_size`
  - `expected`: the oracle codes.
  - `side`: CANDIDATE or BASELINE.
- **Forbidden content:** no paths, no basenames, no sonames, no symbol or version-node strings, no package names.
- **Size limits:** the compact text form must be ≤ 16 KiB. If more than 40 items qualify, put the overflow count in the header as `deferred_items`.
- **Validation:** reject or redact on both export and import. A test feeds a plan that contains a `/`, `.so`, `@` or `GLIBC_` string and expects rejection.

## Allowed test types (the only device actions)

- `CPU_FEATURES` (read-only):
  - Read `/proc/cpuinfo` and `AT_HWCAP` through `/proc/self/auxv` (via `od`, if present).
  - Compare with the ISA features the item requires.
  - Oracle `FEATURE_PRESENT` or `FEATURE_ABSENT`. `FEATURE_ABSENT` on the candidate side means REPRODUCED.
- `LOADER_RESOLVE`:
  - Run the board's own dynamic loader on the resolved target with `LD_TRACE_LOADED_OBJECTS=1 LD_BIND_NOW=1 LD_WARN=1` (the `ldd -r` semantics). The target's own code never runs: no constructors, no `main`.
  - Oracle codes: `RESOLVED_ALL`, `UNDEFINED_SYMBOL`, `VERSION_NOT_FOUND`, `LIB_NOT_FOUND`, `LOADER_REJECTED` (unsupported dynamic tag, RELR without loader support, TEXTREL denied), `TIMEOUT`.
  - Covers rules EXPORT_REMOVED, DEFAULT_VERSION_LOOKUP_LOST, VERSION_DEFINITION_REMOVED, RELR/TEXTREL/IRELATIVE loader capability and COPY.
- `FILE_IDENTITY` (read-only): `sha256sum` of the resolved target. Every other test type runs this first.
- **Not allowed:** running any target program or probe, `dlopen` harnesses, writing outside the authorized device directory, flashing, rebooting, changing the image, or `su`/root. The four-quadrant probe execution stays Tier 2.

## device_verify.py (new CLI on the work machine; reuses compat/sdb_runtime.py transport and compat/sdb_protocol.py style)

### Inputs
`--plan plan-exchange.json --plan-sha256 <hex> --authorization <file> --output <new dir>`, plus `admit` | `execute`.

### Authorization file (`device-authorization/1`, owner-signed, local only, never committed)
- `sdb_serial`. Stays local and is never printed.
- `device_fingerprint_sha256`.
- `build_id`. It must hash to the candidate or baseline `image_binding` value, and that also decides which side the board is.
- `plan_sha256`.
- `allowed_test_types`.
- `device_root_allowlist`: the directories scanned to resolve sha → path. Default `/usr/lib`, `/lib`, `/usr/bin`, `/usr/apps`, `/opt/usr/lib` when present.
- `per_test_timeout_seconds`: 10 by default.
- `total_timeout_minutes`: 30 by default.
- `expires_utc`.
- `signed_by`: the role name only.

Without a valid, unexpired authorization whose `plan_sha256` matches, `execute` refuses. Config alone never enables it (F-18 unchanged).

### admit (read-only)
- **Generalize `ADMIT`.** The current script hard-codes `armv7l` and reads the device fingerprint from the Raspberry Pi `/proc/cpuinfo` `Serial` line, which a VD board may not have. Take the arch from the plan. Take the fingerprint as one of these, configurable:
  - cpuinfo `Serial`;
  - `/etc/machine-id`;
  - the sha256 of the SDB serial, computed host-side.

  Do not require `systemd --user`, cgroup access or `$HOME/.cache` when the authorized test types need no device writes. None of the three types here does. Keep the old RPi path working, and keep its tests green.
- **Image identity:** match `BUILD_ID` exactly against the authorization, check that its hash matches `image_binding`, and compare the sha256 of the device's loader with `image_binding`. A mismatch makes every item NOT_EXECUTED with reason `IMAGE_MISMATCH`.
- **Inventory:** run `find <allowlist> -xdev -type f` with a size filter that matches the plan's target sizes, then `sha256sum` only the size-matching files. This builds sha → path locally.
  - The sha → path map is written to `<output>/resolve.private.json`, mode 0600. It is never printed, never committed and never placed in results.
  - An unresolved target becomes NOT_EXECUTED, reason `TARGET_NOT_ON_DEVICE`.
  - A target resolved twice uses the first path in a stable sort and records `multiple_matches`.

### execute
- Run only the allowed test types, one SDB shell per item. Capture the exit code and only the stdout/stderr classification codes.
- Raw device output goes to `<output>/raw.private/` (0600) and is never printed.

### device-results.json (`device-results/1`)
- Echo `plan_sha256`.
- `device_fingerprint_sha256`, `build_id_sha256`, `side`.
- Per item: `plan_id`, `status` (REPRODUCED | NOT_REPRODUCED | NOT_EXECUTED | INCONCLUSIVE), `oracle_code`, `reason_code`, `duration_ms`, and `evidence_sha256` (the hash of the private raw output).
- Totals by status.
- No names or paths. Apply the same redaction validator as for the plan.

### Status mapping
- REPRODUCED: the oracle shows the predicted failure on the side the finding is about.
- NOT_REPRODUCED: the target resolves or loads cleanly.
- INCONCLUSIVE: a timeout or an unclassified stderr.
- Missing device, missing or expired authorization, image mismatch or unresolved target → NOT_EXECUTED with a reason. Never PASS.

## ingest-exchange (intranet side)

- Refuse a results file whose `plan_sha256` does not equal the exported plan's.
- Write `verification_status` on each finding that has a matching `finding_ref`, keeping the previous status in a history list.
- Count statuses in `validation-summary.json` and in the report.
- A REPRODUCED item does **not** create a new INCOMPATIBLE verdict on its own. It raises the finding's evidence level to `DEVICE_REPRODUCED`, which the report shows. This matches the DESIGN §5 whitelist ("device-reproduced defect"). It applies only when the finding's rule is already in that whitelist, or when the oracle is UNDEFINED_SYMBOL, VERSION_NOT_FOUND or LOADER_REJECTED on the candidate side.

## Tests (no device needed)

- A fake SDB transport, as in the existing runtime tests, covering:
  - admission with each fingerprint source;
  - `IMAGE_MISMATCH`;
  - unresolved and duplicate targets;
  - each oracle code;
  - timeout;
  - expired, missing or mismatched authorization;
  - a redaction rejection on export, on import and on results.
- The redaction test must also prove that `resolve.private.json` and `raw.private/` never appear in stdout.
- End to end: synthetic findings → export → fake device → results → ingest, with status counts asserted.
- The demo scenario (c) in `docs/pm/hq-package/demo/` uses this synthetic chain. Its README shows the three pasted blocks.

## Cadence and delivery

- These parts replace the T1-11 device part and ship in **rc3 (Thu early afternoon)**:
  - `export-exchange`
  - `device_verify.py` (`admit` and `execute`)
  - `ingest-exchange`
  - the fake-transport tests
- In the rc3 delivery report, show the exact commands for each of the three hosts' steps.
- Do not run anything against the real board until the PM sends the device prompt and the owner gives you the signed authorization file. A read-only `admit` is also gated by that authorization.
- Never commit a device serial, an IP, a hostname, a `BUILD_ID` value or anything from `*.private.*`.
- Everything else in ADDENDUM_A and PROMPT.md is unchanged.
