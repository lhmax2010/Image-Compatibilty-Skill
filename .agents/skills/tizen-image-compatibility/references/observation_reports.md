# Additional observation reports

These streamed CSVs are independent of Findings, compatibility/coverage gates and Runtime certification. Summary links and compact counts are available without SQLite. CSV-disabled reports retain aggregate observation counts only.

## Specialist referrals

external-referrals.csv marks pure performance, security-specialist, endurance and product-system requests EXTERNAL_REFERRAL with specialist_result NOT_VERIFIED, including requests carrying a success-like receipt. Original static facts and Finding status remain unchanged; they do not establish a specialist test PASS. Ordinary ABI probes are not converted to specialist certification.

## Owner exception file

Set `observation_review.waiver_file` to a local JSON file (relative to the configuration file). Default is empty. Existing `waivers.entries` semantics remain unchanged. The new file is at most 1 MiB and 1000 entries. Schema is `tizen-compat-exceptions/1` with an `entries` array. Every entry requires: `id`, `scope`, `reason`, `approver`, `approval_record`, `image_scope`, `expires_utc`, and `invalidation`.

`scope` has exact `rules` and/or `objects` arrays; both present means intersection. Empty scopes, global selectors, wildcard syntax, duplicate selectors and unsupported fields are rejected. Copy baseline/candidate `kind` and full input SHA256 from provenance.inputs into image_scope. Both identities must match. Invalidation is explicitly `INPUT_IDENTITY_OR_EXPIRY`: UTC expires_utc and any input-identity change invalidate approval. Other conditions are rejected rather than assumed evaluated.

waiver-observations.csv records APPROVED_EXCEPTION with the original Finding ID/status/reason, approver, approval record, scope and file/entry digests. Original Findings and all CI/compatibility gates remain unchanged. This unsigned ledger is an owner annotation, not verified identity, target evidence or execution authorization. EXPIRED, UNMATCHED and REJECTED rows expose old, unmatched, changed, malformed or unavailable records instead of ignoring them. CSV-disabled reports retain counts only.

## Separate symbol views

export-compatibility-observations.csv projects existing public ABI Findings with original status/reason/ID. It does not grant compatibility to unflagged or uncovered objects. import-requirements.csv lists observed import contracts, strength, version requirement file and copy-satisfied-in-object evidence; provider resolution is NOT_REEVALUATED, with existing requirement-findings.csv as the resolution view.

internal-symbol-differences.csv compares named internal rows only when both inventories are COMPLETE. Exact-name correlation is observational, not identity equivalence. Duplicate names, unnamed rows, stripped/missing and incomplete tables remain explicit UNKNOWNs, never false removals. symbol-type-statistics.csv reuses the A-group type counts including FUNC/OBJECT/TLS; unknown unmeasured counts are null, not zero. symbol-view-gaps.csv lists missing inventories independently. Existing A tables and all Finding/CI rules remain unchanged.

## Three-level resources

resource-level-deltas.csv separates ELF, package and declared-input image axes with absolute_delta and percent_delta. Baseline zero gives ratio_status N_A_ZERO_BASELINE and a null ratio. Unknown measurements are not zero. Totals are measured subtotals with measured/unmeasured counts and path-scope flags. Section/file and LOAD ranges use interval unions; NOBITS adds no file extent. Axes and levels must not be summed together.

A bounded, verified file_facts companion records collection-time inode identities and original TAR hard link groups, without changing legacy filesystem rows. Identical content hashes never establish shared physical identity. ELF path rows remain per-object facts; only evidenced unique-file contributions enter package/image aggregate extents. Physical sharing is charged deterministically to the first observed representative, not asserted to be exclusive package ownership. Missing identities keep aggregate bytes UNKNOWN. These are unique logical source-file extents, not allocated filesystem/container bytes, runtime mappings or RSS. RPM header sizes are a separate declared scope. Legacy/incomplete identities, geometry and ownership keep PARTIAL boundaries.


## C03-03

Separate original mode, owner, special-bit, virtual-target and original link-topology observations in filesystem-metadata-observations.csv and hardlink-groups.csv. Resolve symlinks inside the image inventory only; incomplete/excluded scopes and lost ownership/link metadata remain UNKNOWN. Existing Findings and permissions are unchanged; access-policy and runtime behavior remain unverified.


## C09-06

Add both available-set dependency graphs, edge changes, missing/ambiguous records and cycle-safe direct/transitive potential impacts in four separate CSVs. Preserve all provider candidates and existing linking Finding references. Search order, cache, namespace, secure execution and dynamic loading are explicitly unverified; graph reachability is not observed Runtime binding. Existing output and grading remain unchanged.


## C02-03

Expose RPM header Provides/Requires, versions, file/capability/rich expressions, Conflicts/Obsoletes and weak declarations in rpm-contract-declarations.csv and rpm-contract-differences.csv. Preserve numeric flags and distinguish runtime/script phases using recorded RPM flags; missing headers, unknown flags and parallel-version pairing remain UNKNOWN. Archive provenance is AVAILABLE, never installation proof. Existing package grading and script execution remain unchanged; dependency solving is not claimed.


## C03-05

Add nonelf-change-observations.csv for configuration, script, systemd, IPC, firmware, loader and plugin candidates and potential startup/permission/search/load impact. Reuse existing four-byte reads and verified content hashes without new source I/O. Missing magic, content or inventories remain UNKNOWN; path-only classes are candidates, not format or Runtime assertions. Original filesystem Findings and CSVs remain unchanged.


## C14-01

Add static-toolchain-edges.csv and static-toolchain-matrix.csv: four side contexts and four observed GCC/LLVM compiler-marker cells plus UNKNOWN, distinct related Finding counts and explicit evidence grades. Linker-only/image labels/conflicting or missing compiler markers never determine a toolchain. All edges remain available-set candidates, ABI is not regraded and Runtime is NOT_VERIFIED. Authenticated complete provenance and dynamic binding remain outside this PARTIAL scope.

C03-03 scope clarification: absent installed-tree metadata is an explicit UNKNOWN observation. Available archives are never assembled into a pseudo-rootfs for metadata comparison; a proven empty non-repository filesystem is NOT_APPLICABLE. Payload namespace pairing and unrecorded original metadata remain outside this PARTIAL tree view.

Additive CSV integrity integration: all nineteen exact observation filenames join the existing plain-artifact families for SHA/length verification on reuse. No arbitrary paths or weaker acceptance are introduced. Tests: tests/test_observation_integrity.py::ObservationIntegrityTests.test_every_additional_csv_is_verified_on_reuse_and_tampering_is_rejected and test_old_report_without_observation_artifacts_still_reuses. Existing schemas, compatibility grading and legacy report reuse remain unchanged.

C03-05 archive boundary: different archive namespaces are UNPAIRED_ARCHIVE_MEMBER / UNKNOWN, never installed-file additions/removals. Keep archive members separate, report RPM_AVAILABLE_ARCHIVES scope, and leave stable cross-archive non-ELF namespace pairing outside this PARTIAL view. A pre-fix replay was interrupted during REPORT and retained privately; no partial report is accepted as validation. Regression: tests/test_nonelf_views.py::NonelfTests.test_unpaired_archive_members_do_not_claim_installed_file_addition_or_removal.

## Optional writer failure

Every writer has its own pending artifact registrations. Success publishes those registrations; an exception discards all CSVs owned by that item, including earlier complete tables and the current partial table. The item is FAILED with OBSERVATION_WRITER_FAILED and exception_class, without relaying exception messages. Other writers and original Findings, report completion and CI/exit rules remain unchanged. Cleanup failures are explicitly NOT_VERIFIED and never create trusted artifact entries. Interrupts are not converted to optional failures.
