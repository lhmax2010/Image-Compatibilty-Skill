# Snapshot repository directory-link correction

Local-only maintenance from clean main at ad21f11, retaining 1.11.0-dev. Production correction: da930c2. No package, push, target execution or device contact.

## Reproduction and boundary

Before the fix, four new loopback regressions ran with two expected errors: percent-encoded-colon and dot-prefixed-colon directory entries both produced REPOSITORY_ROOT_NOT_FOUND. After the correction, all 29 repository-admission tests pass, including the four new tests below.

Normalize directory-listing child names only: strip one leading dot-slash, decode percent escapes once, require a single component accepted by the unchanged client.component, and retain the existing debug filter and set-based deduplication. URL concatenation uses the decoded original name, so equivalent listing spellings produce one candidate. Decoded separators, residual percent escapes from double encoding, traversal, absolute paths, authority/remote URLs, controls, query and fragment remain rejected. The single-prefix rule is tested by rejecting a repeated dot-slash prefix.

User-supplied URL paths still accept literal spellings only: the existing test_noncanonical_or_leading_colon_url_is_rejected_before_requests still rejects bad%3Aproject/ and is byte-unchanged. Metadata href restrictions, same-origin discovery, redirect rejection, three-level and 64-entry bounds, metadata/package byte limits, checksums, configured-key signatures, cache naming and TLS downgrade prevention are unchanged.

## New tests

- `test_listing_percent_colon_discovers_unique_repository`
- `test_listing_dot_prefix_colon_discovers_unique_repository`
- `test_listing_decoded_unsafe_links_are_not_children`
- `test_listing_equivalent_encodings_count_as_one_candidate`

## Full regression

- normal: 1,128 run, 1,113 PASS, 15 SKIP, zero failures/errors.
- restricted: 1,128 run, 1,101 PASS, 27 SKIP, zero failures/errors.

Four new tests above the 1,124 baseline. Source is bound read-only for both modes, with optional tools restricted only by the existing harness. Compileall and whitespace/publication checks pass. Existing privacy scanner and whitelist give zero hits.

## Saved-input SR replay

Reuse-to-reuse comparison with the preceding accepted review report: 114,043 Findings, 573 INCOMPATIBLE (572 EXPORT_REMOVED and 1 DATA_SIZE_INCREASED), and 91 confirmed-risk. All 70 existing CSVs, both compressed manifests and the complete ID/status/reason/component sets are unchanged; protected quantitative summary sections match and original control inputs are unchanged.

Independent validation passes all 26,398 compressed ledger artifacts (SHA-256, lengths and CRC) and 24 plain artifacts, plus all 20 Finding CSV columns against streamed results JSON and unique IDs. The ledger pointer is verified.

This is manifest reuse without fresh extraction. DWARF ABI remains DIMENSION_NOT_EXECUTED under the existing reuse contract; old per-object DWARF UNKNOWNs are not reclassified as resolved. Native external HTTP servers and target Runtime were not exercised. Kits, VERSION, blocking conditions and resource limits are unchanged. Raw logs, resource observations, control identities and verification evidence remain workspace-local.
