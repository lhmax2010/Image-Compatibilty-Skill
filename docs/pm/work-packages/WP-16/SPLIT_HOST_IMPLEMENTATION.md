# Split-host item 2 implementation

Twelve new fake-transport and protocol controls pass; the full immutable source regression runs 769 tests, 756 PASS, 13 named optional skips, zero failures/errors. Existing staged-device admission and its Raspberry Pi tests stay green. No real transport, device discovery or target code runs.

New CLIs export/ingest a strict hash-only exchange and perform owner-gated read-only admission/identity/CPU observations. Export streams legacy CSV/manifests; new reports generate the exchange directly from collected objects. Every block has strict fields, code allowlists, bounded counts/size and canonical SHA256. The owner file pins the item-list hash and the complete block hash; the latter prevents unbound image-header substitution. Private file ownership/permissions, expiry, release/loader/fingerprint pins and explicit CLI phase are checked before transport creation. All raw text and resolution paths remain private. Three fingerprint sources and both target architectures have controls.

Conservative decisions for PM review:

- The supplied authorization schema has a role declaration but no signing key or signature verification contract. Implement it as a private external owner allowlist under the existing conversation-consent rule, not cryptographic authentication. Actual device work remains forbidden until the separate PM device prompt and owner file arrive.
- Eager loader trace is not proved free of resolver, audit or dependency execution. Actual LOADER_RESOLVE dispatch is safety-blocked with TARGET_CODE_NONEXECUTION_UNPROVEN. Each requested oracle is tested against fake/recorded text; this is not a real loading test. CPU and file identity use fixed readonly operations only.
- Hash-only returned observations are not independently authenticated target proof. Fake results stay SYNTHETIC_ONLY; live imported data stays UNATTESTED_DEVICE_OBSERVATION. Do not elevate it to DEVICE_REPRODUCED or a new incompatibility without a trustworthy review contract.
- Finding writeback is an immutable derived sidecar/report projection, joined by the original ID hash, with bounded history. Do not rewrite a multi-gigabyte historical static JSON/CSV merely to add observation fields. Static ID/status/reason/payload remain unchanged.

These choices keep T1-11 PARTIAL despite green tests. They are not silent omissions or a runtime pass. The owner-facing placeholder template documents every local field and cannot authorize access unchanged. Usage and exact three-host commands are in references/verification_plans.md. Raw negative/positive logs and snapshot hashes remain in private workspace evidence.

## Overnight evidence retention

Per-item evidence_sha256 hashes a retained mode-0600 private JSON proof file, which links admission/prior-operation hashes and the item's raw-operation hashes. Transport exceptions also retain their private class/message record. The returned block contains only the digest. Imported canonical input blocks remain beside the derived validation report; its local Finding join and evidence scope are escaped for HTML. A mismatched history plan, duplicate prior references or the history ceiling causes explicit rejection without altering historical input files. An empty/unauthorized request does not return success. The name-free exchange itself still carries no local Finding IDs, paths or raw evidence.
