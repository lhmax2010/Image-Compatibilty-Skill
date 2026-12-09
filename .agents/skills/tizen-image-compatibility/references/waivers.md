# Scoped waiver annotations

Waivers annotate findings for owner review. They never change a finding's ID, status, reason or severity, never remove findings, and never change compatibility, coverage or CI exit rules. An incompatible finding remains incompatible even when waived. Owner-review decisions and execution authorization are separate contracts.

Add an explicit `waivers.entries` array to the engine configuration. Every entry needs a narrow finding ID pattern, reason, approver, exact baseline/candidate input identities and a timezone-aware UTC expiry. Copy the `kind` and `sha256` for each side from `run-summary.json` → `provenance.inputs`. Input kinds must match exactly: an archive, a collected manifest and a reused manifest are different scopes. Changing representation requires a fresh reviewed scope; there is no automatic inheritance. A manifest identity binds that evidence, not an independently verified running image.

Synthetic example only:

```json
{
  "waivers": {
    "entries": [
      {
        "finding_id_pattern": "TC-0123456789abcdef",
        "reason_code": "EXPORT_REMOVED",
        "reason": "Synthetic bounded owner review",
        "approver": "SYNTHETIC_OWNER",
        "image_scope": {
          "baseline": {"kind": "archive_or_image", "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},
          "candidate": {"kind": "archive_or_image", "sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}
        },
        "expires_utc": "2099-01-01T00:00:00Z"
      }
    ]
  }
}
```

An exact ID has sixteen lowercase hexadecimal digits. A prefix may contain eight to sixteen hexadecimal digits followed by one trailing `*`; `*`, `TC-*`, question marks, embedded wildcards and shorter prefixes are refused. `reason_code` is optional; when present it must also match. Global scope, missing approver/reason, invalid dates and expired entries are refused before collection. At most 1,000 ledger entries are accepted; prefix matching is indexed.

JSON findings gain `waived` and `waiver_records` only on a current match. Summary Markdown/HTML and the compact run summary show waiver counts separately. `waived-findings.csv` has one row per matched ledger entry, so overlapping entries can yield several CSV rows for one unique waived finding. Original finding CSV columns and grades are unchanged. The owner ledger is unsigned metadata, not attestation or execution authority; it cannot close an UNKNOWN verification gap.
