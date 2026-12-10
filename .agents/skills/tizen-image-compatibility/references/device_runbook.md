# Owner work-machine device runbook

These instructions are for an owner-approved attempt. Initial protocol development used synthetic fixtures; later owner-authorized diagnostic observations are recorded separately. Static findings, headed/headless scope and product Runtime verdicts remain unchanged. Never execute the target on the analysis host.

## 1. Prerequisites and input pins

For a real attempt, install/provide trusted `sdb` on PATH, select exactly the owner-authorized connection, and independently confirm that the board is visible and `sdb -s "$SERIAL" shell` uses the existing session state. The session may be root or non-root; the launched test process never is. Do not discover other boards or change SDB state. Only the separately enrolled static launcher may be deployed into the tool-owned scratch; no mount-policy changes or writable product directories are permitted. The device must provide the fixed read-only tools checked by admission, including `od`, `sha256sum`, `timeout`, `find`, `stat`, `base64` and `env`.

Save the canonical PLAN_EXCHANGE_BEGIN block locally as `plan-exchange.json`. Preserve its exact bytes and the printed complete-block SHA256. Inspect image pins, architecture, categories, allowed test types and every expected feature. `plan_sha256` hashes the items; the separately printed block SHA256 also binds the header. They are different pins. A regenerated plan requires a newly approved owner authorization; never reuse mismatched pins.

## 2. Owner authorization fields

Copy [DEVICE_AUTHORIZATION_TEMPLATE.json](DEVICE_AUTHORIZATION_TEMPLATE.json) into a private local file. It is a placeholder, not authorization. Only the owner fills it after separate conversation consent; an agent must not authorize itself. Keep it owned by the current account, mode 0600, regular, with one hard link and no symlink. Do not upload it or raw device evidence.

| Field | Owner-supplied value and source |
| --- | --- |
| schema | Exact `device-authorization/1` identifier. |
| sdb_serial | Exact already-approved connection selector, from the owner's inventory. Never paste it into shared logs. |
| device_fingerprint_sha256 | SHA256 of the exact fingerprint value under the selected source, without a newline. The owner independently verifies it. |
| fingerprint_source | CPUINFO_SERIAL uses the trimmed CPU serial; MACHINE_ID reads the existing machine-id; SDB_SERIAL hashes the exact local selector. Missing machine-id is refusal, not permission to invent one. |
| build_id | Exact observed release value from the image release metadata. Its digest must equal one side of the plan. |
| plan_sha256 | The item-list digest in the plan. |
| exchange_sha256 | SHA256 of the entire canonical block, printed by export. |
| allowed_test_types | Explicit subset of CPU_FEATURES, FILE_IDENTITY, LOADER_LIST, LOADER_RELOCATE. Do not enable unrelated types. |
| allow_target_resolver_code | Boolean, default false. LOADER_RELOCATE may execute IFUNC/IRELATIVE resolvers in target/dependency code and additionally requires true. LOADER_LIST does not request eager relocation. |
| device_root_allowlist | Narrow absolute directories that the owner approves for read-only size/hash inventory. No whole-root scan. Include the actual consumer/library locations. |
| loader_path | Actual image loader path, independently hashed and bound to the plan. Never substitute the target's own PT_INTERP or another loader. |
| per_test_timeout_seconds | Integer 1–60, covering each inventory/test operation. Termination escalates after two seconds. |
| total_timeout_minutes | Integer 1–30. Remaining tasks become unexecuted when exhausted. |
| expires_utc | Owner-selected timezone-aware UTC expiry; no long-lived default authorization. |
| signed_by | Exact OWNER role after owner approval. This is an accepted unsigned authorization ledger, not cryptographic attestation. |
| _field_help | Optional template explanations; no execution authority. |

The bound loader ELF class/machine establishes userland architecture. Kernel `uname` is recorded separately. Device, build, loader, UID and boot identity are rechecked by the protocol. No hash alone proves conversation consent, actual effective permissions or formal process supervision.

## 3. Admission and execution commands

Set SKILL to the extracted skill directory; use new private output directories. Replace placeholders locally, never commit their values.

```bash
chmod 600 owner.private.json
python3 "$SKILL/scripts/device_verify.py" admit \
  --plan plan-exchange.json --plan-sha256 COMPLETE_CANONICAL_BLOCK_SHA256 \
  --authorization owner.private.json --output NEW_PRIVATE_ADMISSION
python3 "$SKILL/scripts/device_verify.py" execute \
  --plan plan-exchange.json --plan-sha256 COMPLETE_CANONICAL_BLOCK_SHA256 \
  --authorization owner.private.json --output NEW_PRIVATE_OBSERVATION
```

Do not run execute until the owner has approved its exact types, resolver-code flag, target identity and scope. Loader operations clear LD_PRELOAD/LD_AUDIT/search variables, run as the bound non-root account from a non-writable working directory, and have a bounded timeout. No main/constructor execution is requested, but relocation resolvers remain code execution and need the extra approval.

## 4. Outcomes and return codes

Stdout is one canonical `device-results/1` block plus its SHA256; raw outputs, resolved paths and item evidence stay private. Exit 0 means all scheduled observations were obtained, including reproduced failures; it does not mean product compatibility. Exit 3 means blocked, not executed, inconclusive or an input/transport failure. Argument syntax errors use 2. Admission-only results intentionally retain NOT_EXECUTED items and therefore exit 3. When input validation fails before a result exists, stderr reports DEVICE_VERIFICATION_BLOCKED; do not fabricate a result file.

FEATURE_PRESENT/ABSENT apply to observed instruction classes, not undecoded code or reachability. IDENTITY_MATCH confirms only the sampled candidate bytes. Check identity_objects_sampled/deferred and each aggregate's sampled/total object counts; unsampled objects are not verified. Export-loss verdicts concern EXTERNAL_BASELINE_CONSUMERS; reproducing them needs a baseline-built consumer probe (Tier 2, DEFERRED_POST_DEMO). RESOLVED_ALL on unknown requirements is a scoped device non-reproduction; it never changes the static UNKNOWN. New-risk loader observations do not prove RELRO protection, TLS behavior or compiler correctness. Unrecognized text, unavailable auxv evidence, unsupported lazy behavior and timeouts stay inconclusive.

## 5. Return results to ClineSR

Copy only the canonical result block and its SHA256, or transfer its hash-verified small JSON file. Do not paste raw private logs, selectors, addresses, release values, paths or symbols. On the static host, retain the original report and use a new derived directory:

```bash
python3 "$SKILL/scripts/verification_plan.py" ingest-exchange \
  --report ORIGINAL_REPORT --exchange plan-exchange.json \
  --results device-results.json --output NEW_OBSERVATION_REPORT
```

If the plan was regenerated from an older report, add `--regenerate-exchange` on both export and ingestion. Keep the old report and block unchanged. Inspect unknown-requirement sampled/resolved/failed/inconclusive counts, per-feature CPU outcomes, static-precondition labels and the evidence trust label. Formal compatibility remains UNKNOWN. A repeated ingestion must preserve history and uses the existing 100-entry refusal boundary.

## 6. Rehearse without a board

First run the installed `demo/run_demo.sh NEW_DEMO_DIRECTORY`; then use its `exchange-demo/exported/plan-exchange.json`, printed plan-block digest and `exchange-demo/authorization.synthetic.json`. Those are fake identities and cannot attest a product image. The full CLI rehearsal never constructs SDB, looks up its executable, invokes a shell or contacts a device:

```bash
python3 "$SKILL/scripts/device_verify.py" execute --dry-run \
  --plan SYNTHETIC_PLAN_JSON --plan-sha256 SYNTHETIC_BLOCK_SHA256 \
  --authorization SYNTHETIC_AUTHORIZATION_JSON --output NEW_REHEARSAL_DIRECTORY
```

The dry-run flag is essential. Results must say SYNTHETIC and SYNTHETIC_ONLY. The simulator exercises schema, pins, admission framing, inventory, oracles, private evidence and ingestion; it proves nothing about a real board. Do not use its authorization or receipts for a real attempt.

## 7. Troubleshooting

| Reason or symptom | Safe response |
| --- | --- |
| IMAGE_MISMATCH | Stop; independently verify device fingerprint, release, loader SHA/class/machine, boot, non-root UID and capability framing. Never substitute a profile or image. |
| TARGET_NOT_ON_DEVICE | Check whether the exact analyzed consumer/library bytes are present in the approved directories. Do not deploy or change product files automatically. |
| TARGET_INVENTORY_INCOMPLETE / UNREADABLE counts | Inventory was not complete. Missing hashes cannot prove absence. Request a legitimate readable scope or retain NOT_VERIFIED. |
| TEST_TYPE_NOT_AUTHORIZED | Obtain a newly reviewed owner allowlist; do not edit authorization as an agent. |
| BASELINE_CONSUMER_PROBE_REQUIRED | Historical export-loss library tests cannot reproduce an external-consumer risk. Regenerate the plan; a real baseline-built probe is deferred. |
| AUTHORIZATION_EXPIRED | Stop and request fresh owner approval; do not extend the file yourself. |
| AUTHORIZATION_PLAN_MISMATCH | Compare both pins with the exact new block; old authorization cannot cover a new plan. |
| MACHINE_ID_UNAVAILABLE | Use an independently reviewed supported fingerprint source; never manufacture identity. |
| Userland mismatch | Compare loader ELF class/machine with the plan; a 64-bit kernel can host a 32-bit userland. Do not use uname alone. |
| TARGET_CODE_NONEXECUTION_UNPROVEN | Relocation may run resolvers. Keep NOT_EXECUTED unless the owner explicitly approves that code execution. |
| CPU_EVIDENCE_INCOMPLETE | Confirm the auxv reader ABI and required feature evidence. Missing evidence is not FEATURE_ABSENT. |
| TRANSPORT_TIMEOUT / TRANSPORT_ERROR / TOTAL_TIME_BUDGET | Stop expansion; preserve local evidence and item outcomes. Do not claim independent remote process cleanup from a controller response. |

## D1 priority update (supersedes the original DAY3 order)

Unknown-consumer items first cover UNVERSIONED_SYMBOL_NOT_IN_CLOSURE and inventory-incomplete reasons, then other reasons, then at most five ALSO_UNSATISFIED_IN_BASELINE samples. Twenty unknown-consumer items and the global forty-item/sixteen-KiB bounds still apply; deferred objects are not verified. Owner-relayed VD full-population counters show 16,057 of 16,412 unknown requirements are baseline-preexisting: 97.84%, approximately 98%. This is not the device sample proportion or candidate-own self-consistency. Regenerating the plan changes its digest and requires new owner authorization. B3 is cancelled for this release; it is not an additional execution step. No target execution was performed for this update.

Regenerate a plan from an existing immutable report into a new sibling directory; do not overwrite the saved plan or re-use its authorization:

```bash
python3 "$SKILL/scripts/verification_plan.py" export-exchange --report STATIC_REPORT --output NEW_EXCHANGE --regenerate-exchange
```

Review and authorize the newly printed block hash. Later import observations with `ingest-exchange --regenerate-exchange`, the same static report and a separate new output directory. The flag regenerates only the bounded exchange from existing evidence; it does not collect ELF data or contact a device. Without the flag, export deliberately preserves a report's saved historical plan.

## Accepted scheduling and release boundaries

D3 PARTIAL is accepted for 1.9.0: historical SR wall time was 3033.6 s against a 2700 s target; C12 Phase 2 consumed its 1800 s budget by design. No performance work before the demonstration. A native VD run may take about 60–70 minutes; schedule accordingly, retain all existing budgets, durability and resource guards, and report a guard stop as PARTIAL rather than silently extending a limit. Deferred objects remain explicitly unverified.

B3 is cancelled for this release. R16 remains Preview until an intranet native run confirms same-build listing equality, both metadata-loss classes, cleanup VERIFIED and SYSTEM_PRODUCT_DATA execution. Neither static content nor a synthetic result establishes these native conditions. No device contact or target execution is authorized by this candidate packaging task.

## Optional owner-enrolled zero-capability launch path

The default device admission still requires zero effective capabilities. It never
accepts a capability exception implicitly. If image tools acquire file
capabilities at exec, the owner may separately enroll a reviewed static launcher
using all three private authorization fields: `launch_policy` set to
`NO_NEW_PRIVS_ZERO_CAPS`, `launch_wrapper_path` set to its absolute canonical
location, and `launch_wrapper_sha256` set to its independently verified digest.
Partial enrollment is rejected. This is not automatic deployment authority.

The freestanding source is [zero_caps.c](../assets/device/zero_caps.c). Build it
only with an independently verified matching cross compiler and linker. For an
ARM EABI5, ARMv7-A, softfp target, an example reproducible compiler argument list
is below; COMPILER is the already verified host cross compiler. Keep its version,
SHA256, source SHA256 and complete argv in private build evidence. Rebuild twice
and compare bytes. Verify ELF class, machine, EABI, PCS and the absence of
PT_INTERP and DT_NEEDED before enrollment. Never run this target ELF on the host.

```bash
"$COMPILER" --no-default-config --target=armv7l-linux-gnueabi \
  -marm -march=armv7-a -mfloat-abi=softfp -mfpu=vfpv3 -Os \
  -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables \
  -fno-asynchronous-unwind-tables -nostdlib -static -fuse-ld=lld \
  -Wl,--build-id=none,-e,_start,-z,noexecstack zero_caps.c -o zero-caps
```

After explicit owner approval, use only an exclusive owner-controlled temporary
executable directory. Pin the directory identity, launcher digest and mode 0500
(or 0700); no symlinks. The transport rechecks the enrolled file before each
fixed operation and binds the operation to the same boot and non-root UID. The
launcher sets NoNewPrivs, clears ambient and all effective/permitted/inheritable
capabilities, verifies them with capget, then execs the fixed protocol shell with
a minimal environment. Admission checks all four zero sets and NoNewPrivs=1 in
that launch path. Any mismatch refuses inventory and execution. The bounding set
is recorded separately; it is not represented as zero. The separate Runtime
adapter's actual-process ARMED_IDENTITY check is unchanged.

An owner-approved image status reader can establish the actual launch context;
a synthetic receipt alone cannot. This does not establish independent target
supervision or product compatibility: results remain unsigned owner-authorized
observations. At the end verify the same temporary directory/file identities,
remove only that launcher with noninteractive `rm -f --`, remove its empty
directory and independently confirm absence. Do not use recursive cleanup or
alter image files, file capabilities, mounts or policies. Preserve failures and
stop if the exact owned resources cannot be accounted for.


### Owner-approved session identity boundary

The SDB session may be root or non-root; the measured inventory/test process
never is. Record SESSION_UID_CLASS without changing the SDB state. The pinned
launcher drops root identity irreversibly using setgroups, setresgid, then
setresuid, before clearing capabilities and enabling NoNewPrivs. The private
owner authorization may set unprivileged_identity; its default is 65534:65534.
Both numbers must be nonzero. A non-root caller with supplementary groups is
refused rather than elevated. Root with capabilities cleared is also refused.

Before each fixed device operation the launcher path and SHA256 are pinned and
the launched process is measured: real/effective/saved UID and GID nonzero,
no supplementary groups, four zero capability sets and NoNewPrivs=1. Failed or
missing measurements are not execution evidence. Keep the session identity
separate from that launched-process identity. No capability fallback is allowed.

The owner prepares `$HOME/.cache` with the required ownership and executable
mount; the tool writes only inside its exclusive scratch directory, never creates
or repairs the cache, never falls back elsewhere, and the launcher changes to
`/` before dropping identity so fixed post-drop operations need no scratch or
home-directory access.

The earlier owner-only 0500/0700 enrollment paragraph applies to non-root session
ownership. The session-root exception does not authorize root image probes,
changes to security policy, or independently trusted Runtime conclusions.


### Producer mitigation and pre-execution receipts

The inventory, admission, identity and launcher-PIN producers split a checksum
line with globbing disabled, then require exactly 64 lowercase hexadecimal
characters. Invalid inventory fields become UNREADABLE; incoming ENTRY fields
are never trimmed or repaired. An absolute nested shell avoids PATH selection.
Native operation-body echoes matched, but a context-admission stop prevented a
valid fixed-file replay: record MITIGATED_ROOT_CAUSE_UNREPRODUCED rather than
claiming the original cause resolved. The operation-byte verification helper is
used for the diagnostic echo gate, not a claim of authenticated normal transport.

Before any plan item dispatch, admission/inventory/PIN/identity/transport failures
remain NOT_EXECUTED with explicit reasons. The strict device-results schema is
unchanged. device-run-receipt.json separately binds the result SHA256, stage,
observed-operation and dispatch-attempt counts, session class and scratch cleanup
status. A dispatch attempt is not proof of execution; an observed result is not
compatibility. Missing results are DEVICE_RESULTS_RECEIPT_MISSING. External
scratch cleanup remains NOT_VERIFIED until independent scoped cleanup evidence
is supplied; a Controller assertion never upgrades that trust boundary.
