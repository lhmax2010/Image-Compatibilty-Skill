# Finding-scoped verification plans

Static observations can generate device plans for ISA candidates, RELR, TEXTREL, IFUNC/resolver additions, COPY size changes, lost default versions and dynamic-loading imports. An import is a hint, not proof that a call executes. Every plan links original Finding IDs, a target object and SHA256 when observed, the static input identity, missing prerequisites and an unconfigured oracle. No unknown program is automatically deployed.

`verification-plans.json` is the small catalog. Full plans are verified content-addressed pages under `structure/`; `verification-plans.csv.gz` is independently usable without SQLite. The enhanced index stores plans and explicit Finding foreign-key relations. `run-summary.json` contains counts and status, not full plan payloads. COMPLETE describes plan generation only. All freshly generated plans are PLAN_ONLY / NOT_EXECUTED, with POTENTIAL_RISK recorded separately. A budget stop is PARTIAL with omitted counts; original findings remain intact.

```bash
python3 "$SKILL/scripts/verification_plan.py" show --report report
python3 "$SKILL/scripts/verification_plan.py" show --report report --plan-id PLAN_ID
```

## Controlled execution bridge

The default `run` command writes a NOT_EXECUTED observation without device access. Configuration cannot turn it into execution. Explicit `--admit` or `--execute` requires a reviewed plan binding, frozen artifact/bundle identity, matching declared target build and the existing `runtime_workflow.py` / SDB enrollment and per-run owner authorization. No SDK build or static reanalysis is performed by this bridge. A component path from a finding never becomes an arbitrary remote shell command.

```bash
python3 "$SKILL/scripts/verification_plan.py" run --report report \
  --plan-id PLAN_ID --config reviewed-runtime.json --output planned-attempt
```

Before authorizing device access, the owner must supply an exact plan binding, a matching frozen probe whose manifest includes the affected bytes, an attested build/Profile, an oracle and the existing authorization file. Missing image or artifact identities block access. Headed and headless identities are not substituted. No device execution is inferred from a successfully generated plan or compiled fixture.

## Observation import and trust boundary

`ingest` writes a new `verification-observation.json` and retains the bounded original receipt/review bytes in its own evidence directory. It does not change static findings, reasons, IDs, package verdicts or historical reports.

```bash
python3 "$SKILL/scripts/verification_plan.py" ingest --report report \
  --plan-id PLAN_ID --receipt runtime-receipt.json --review owner-review.json \
  --output reviewed-observation
```

An unreviewed receipt remains POTENTIAL_RISK. A controller claiming cleanup success is insufficient. Review must pin the exact receipt, plan, affected object, static image identity and independent supervisor payload, and explicitly document the oracle decision. Missing independent process proof, build/Profile mismatch, unverified deployment, remaining tasks or missing original object identity cannot produce REPRODUCED / NOT_REPRODUCED. The supervisor import contract binds attempt/environment/boot/artifact, PID/starttime, cgroup identity and running membership, disappearance, released scope and removed directory.

The current SDB observer does not by itself establish the formal independent target-process guarantee. Its existing NOT_VERIFIED boundary is retained. The new `tizen-reviewed-target-exit/1` format is an owner-reviewed import contract, not a new trusted producer, signature scheme or automatic proof of authenticity. Hashes prove data identity only. The owner must verify the independent evidence source; an agent must not manufacture an approval ledger from a controller's assertions.

REPRODUCED / NOT_REPRODUCED are explicitly reviewed observations within the recorded device build/Profile, not product compatibility states. Formal compatibility stays UNKNOWN, even after such an observation. No real device or target program is run by the synthetic protocol tests. Without an authorized target and independently trusted proof, plans remain NOT_EXECUTED or imported observations remain POTENTIAL_RISK.

## Split-host hash-only exchange

The static-analysis host and authorized work machine can exchange canonical blocks without component, package, symbol, version or path names. `plan-exchange/1` includes image/loader digests, at most forty bounded items and an overflow count. Compact text is bounded to sixteen KiB. Unknown identity remains null and blocks device admission. The item-list digest and complete block digest have different purposes: the external owner allowlist must pin both. Only schema literals contain a slash; remaining strings are strict codes, timestamps or hashes.

Static host:

```bash
python3 "$SKILL/scripts/verification_plan.py" export-exchange --report report --output exchange
```

Owner-authorized work machine, after separate conversation consent and a private owner-provided mode-0600 allowlist:

```bash
python3 "$SKILL/scripts/device_verify.py" admit --plan plan-exchange.json --plan-sha256 COMPLETE_BLOCK_SHA --authorization owner.private.json --output admission
python3 "$SKILL/scripts/device_verify.py" execute --plan plan-exchange.json --plan-sha256 COMPLETE_BLOCK_SHA --authorization owner.private.json --output observation
```

Static host after the owner returns the results:

```bash
python3 "$SKILL/scripts/verification_plan.py" ingest-exchange --report report --exchange exchange/plan-exchange.json --results device-results.json --output observed-report
```

Export/results stdout is exactly one canonical block and its SHA256. Device serials, paths and raw output stay in private local files; matching uses target size followed by SHA256, never a pasted path. Admission accepts the plan architecture and explicit fingerprint source without writable staging, a user manager or cgroup access. Legacy staged Runtime admission remains unchanged. Authorization here is an external owner allowlist, not a cryptographic signature or proof of conversation consent; agents must never create one to authorize themselves.

`CPU_FEATURES` and `FILE_IDENTITY` use fixed read-only operations; file-scoped observations check target identity first. The aggregated CPU item uses the separately bound device/loader identity and does not require an arbitrary library target. Missing, changed, inaccessible or ambiguous evidence never becomes a pass. The sidecar reports device observations separately from original static compatibility. Original report JSON/CSV, IDs and statuses remain byte-for-byte unchanged. The derived report attaches `verification_status`, bounded history and evidence scope by the hash of the original ID. Fake transport results are marked SYNTHETIC_ONLY. The explicitly owner-approved authorization file is the accepted unsigned trust root for this release. Actual authorized results carry OWNER_AUTHORIZED_UNSIGNED; sidecar evidence levels may become DEVICE_REPRODUCED or DEVICE_NOT_REPRODUCED. Synthetic results remain SYNTHETIC_ONLY; legacy unsigned results without the label stay untrusted. Hashes establish data identity only; formal Runtime supervision and compatibility verdicts do not change.

`LOADER_LIST` invokes only the admission-pinned image loader with --list. It clears preload/audit/search, eager relocation and warning variables. `LOADER_RELOCATE` uses trace/eager relocation semantics and may execute IFUNC/IRELATIVE resolvers; it requires both the allowed test type and allow_target_resolver_code=true. Without the extra flag it is NOT_EXECUTED / TARGET_CODE_NONEXECUTION_UNPROVEN. Legacy LOADER_RESOLVE imports use the stronger relocation gate. Variables apply to the loader, not its timeout supervisor. Both operations require the bound non-root user, boot identity, a non-writable working directory and bounded timeout. No main/constructor execution is requested; resolver execution is explicitly disclosed and separately authorized. No operation runs without fresh owner approval and admission.

Admission uses the bound loader ELF class and machine for userland architecture; uname records only kernel_machine. Unreadable inventory files are counted and skipped, never proof of target absence. Missing machine identity is an explicit admission refusal. All implementation acceptance here uses fake transport; no device contact is implied.


### Consumer-targeted plan revision 2

Current exports allocate CPU features, up to twenty unknown-requirement consumer groups spread across reasons, up to three candidate objects per new-risk reason, then one file-identity aggregate per export-loss rule. Both the forty-item and sixteen-KiB ceilings apply; category deferrals are explicit. File-identity success establishes only an observed byte-identity precondition for EXTERNAL_BASELINE_CONSUMERS. A baseline-built external consumer probe is DEFERRED_POST_DEMO. A loader-list success is not proof that RELRO, flags or TLS behavior is safe.

Requirement samples are observations of the actual candidate loader context. Their resolved/failed/inconclusive counts never regrade static UNKNOWN records. Aggregate CPU results include per-feature outcomes and a reproducible mapping to candidate ISA rows; only observed supported features are covered, and undecoded code stays outside that proof. Missing ARM half-precision evidence stays UNKNOWN. A synthetic CPU outcome never becomes supported-on-device evidence.

The header binds source Finding ID/status/reason tuples and image identity. Item and complete-block pins change with the plan: owners must authorize the new exact digests. Empty expected.oracles in revision 2 means the fixed test-type registry classifies observations; it is not a predicted pass. Old plans and receipts retain their original strict validation and history rules. Use --regenerate-exchange to derive a new plan from old immutable reports, and supply the same option on ingestion; existing plans are otherwise retained.

See the [owner device runbook](device_runbook.md) and its local placeholder authorization template. The --dry-run option executes the complete CLI with an in-process simulator, never searches for SDB and never contacts a device. Its receipts are SYNTHETIC_ONLY. A real attempt still requires fresh owner consent, the external private authorization and successful admission.
