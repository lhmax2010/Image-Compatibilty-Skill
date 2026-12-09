# Scoped owner-waiver annotations

Waivers require narrow finding-ID patterns, reason, approver, exact input kind/SHA256 identities for both sides, and UTC expiry. Optional reason-code matching further narrows scope. Global wildcards and expired or incomplete entries are refused. Prefix lookup is indexed, avoiding a finding-count times entry-count scan. Scope mismatches and unmatched entries remain visible.

A matched finding gains annotations only. Its original ID, status, reason, severity and evidence remain intact; report status, compatibility counts, coverage and CLI/CI rules do not use the waiver flag. Multiple ledger entries are preserved while waived-finding counts remain distinct. The unsigned ledger is not execution authority. A manifest scope binds the supplied evidence, not product Runtime behavior.

Five new red controls failed before implementation. Final full isolated source suite: 867 run, 853 pass, 14 skips, zero failures/errors. Negative controls cover broad wildcard forms, missing reviewer, expired or naive dates, image mismatch and reason mismatch; report controls cover Markdown, HTML, JSON and CSV.

Additional actual host-compiled synthetic-library CLI acceptance retained the same incompatible finding ID/status/reason and exit code 1 before and after a scoped waiver on a reused manifest. The annotated run summary reports exactly one waived finding and remains INCOMPATIBLE. No target code executed. All raw fixtures and logs stay private.
