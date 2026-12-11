# Original-layer scheduling repair

The PM accepts the earlier local tool-discovery and attribution work, retains
paired functions as PARTIAL, and classifies B1 as a pre-existing 1.9.0 scheduling
problem rather than a development regression. The native release run finished
its cheap phase before the deadline and is unaffected by the reproduced loss.

A host-only rootfs test first reproduced ANALYSIS_STAGE_TIMEOUT after a slow
interface collector advanced the original shared clock. The previous code gave
both original structural records PARTIAL. The saved fresh comparison separately
reproduced 216 missing UNKNOWN records, not resolved or compatible interfaces.

Use the PM-approved first design: inventory and hash both local rootfs inputs,
then collect structure, symtab, relocations and build evidence before interface
collection. Keep the one original 1,200-second phase allowance. Changed logical
path pairs precede unchanged pairs; union paths and pair submission are sorted.
Within each pair baseline precedes candidate. Workers, per-tool timeouts, RSS,
storage and codegen limits are not raised. Structural tool calls are additionally
bounded by remaining time. Repository payloads retain their per-archive scope.

A pair crossing the time/RSS boundary marks both members PARTIAL with the same
budget reason, preserving any successfully acquired detail/evidence. Unstarted
pairs receive explicit per-object reasons. Per-image content memoization never
changes completed aliases when a later pair times out. File hash and stat stamps
must still match at interface/alias attachment; changed or absent precollection
cannot gain completeness. Independent readelf/binary header-count reconciliation
is retained. Neither historical manifests nor inferred compatibility fill gaps.

Tests: StructureSchedulingTests.test_slow_interfaces_do_not_starve_precollected_layers
fails on the old code and passes after repair. Adjacent tests cover symmetric
pair deadline disposition, deterministic changed-first ordering, duplicate-path
isolation and changed-input refusal. Existing export/ABI and conservative codegen
controls must still pass. Final fresh counts and gates are recorded separately;
synthetic tests alone do not establish the full-input acceptance criterion.
