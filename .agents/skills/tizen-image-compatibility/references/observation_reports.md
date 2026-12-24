# Additional observation reports

These streamed CSVs are independent of Findings, compatibility/coverage gates and Runtime certification. Summary links and compact counts are available without SQLite. CSV-disabled reports retain aggregate observation counts only.

## Specialist referrals

external-referrals.csv marks pure performance, security-specialist, endurance and product-system requests EXTERNAL_REFERRAL with specialist_result NOT_VERIFIED, including requests carrying a success-like receipt. Original static facts and Finding status remain unchanged; they do not establish a specialist test PASS. Ordinary ABI probes are not converted to specialist certification.

## Owner exception file

Set `observation_review.waiver_file` to a local JSON file (relative to the configuration file). Default is empty. Existing `waivers.entries` semantics remain unchanged. The new file is at most 1 MiB and 1000 entries. Schema is `tizen-compat-exceptions/1` with an `entries` array. Every entry requires: `id`, `scope`, `reason`, `approver`, `approval_record`, `image_scope`, `expires_utc`, and `invalidation`.

`scope` has exact `rules` and/or `objects` arrays; both present means intersection. Empty scopes, global selectors, wildcard syntax, duplicate selectors and unsupported fields are rejected. Copy baseline/candidate `kind` and full input SHA256 from provenance.inputs into image_scope. Both identities must match. Invalidation is explicitly `INPUT_IDENTITY_OR_EXPIRY`: UTC expires_utc and any input-identity change invalidate approval. Other conditions are rejected rather than assumed evaluated.

waiver-observations.csv records APPROVED_EXCEPTION with the original Finding ID/status/reason, approver, approval record, scope and file/entry digests. Original Findings and all CI/compatibility gates remain unchanged. This unsigned ledger is an owner annotation, not verified identity, target evidence or execution authorization. EXPIRED, UNMATCHED and REJECTED rows expose old, unmatched, changed, malformed or unavailable records instead of ignoring them. CSV-disabled reports retain counts only.
