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
