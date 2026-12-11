# Report-scoped batch durability

The owner accepts the M1 stop and authorizes batch durability as the only M2
optimization. The observed entry is normalized Rootfs TAR, not repeated RPM
payload extraction. Effective workers remain two, Phase 1 remains 1,200 seconds,
VERSION remains 1.10.0-dev and all resource guards stay fixed. Local commits only;
no device contact or target execution. Historical outputs stay read-only.

## Publication invariant

The compressed-evidence CLI explicitly activates batch_evidence; existing Tools
callers keep immediate durability by default. It uses ArtifactBatch, a dict-compatible runtime
registry. Its serialized records, schema, gzip format and reader validation are
unchanged. Each evidence write still stages, closes, replaces and streams back
CRC, compressed/payload SHA-256 and lengths, with the existing one-rewrite rule.
Only its file/directory fsync is deferred. Standalone legacy writers retain
immediate durability and old reports remain readable/reusable.

Before deferred writes, a durable run-summary pointer to the not-yet-published
ledger marks this new batch as incomplete. Existing readers therefore reject a
crash-interrupted batch, while their deliberate no-ledger legacy compatibility
stays unchanged. The marker uses the existing pointer fields and no placeholder
ledger file. This costs three constant startup fsync calls, independent of file
count. The pending state is not a successful receipt.

A directory descriptor is held from before the deferred writes, preserving the
syncfs writeback-error observation window. Active writers prevent publication;
publication and a sealed registry prevent later writers. All ordinary collector
and report workers are joined before this boundary. Record paths are validated
through no-follow directory handles; special files, symlinks, changed output
identity and cross-filesystem artifacts fail closed.

Before publishing the ledger, syncfs flushes that output filesystem. If the
interface is absent or the kernel reports ENOSYS, the fallback fsyncs every
recorded artifact, each distinct ancestor directory deepest first, the output
root and its parent. I/O errors do not trigger a silent fallback. A successful
barrier is followed by the original durable ledger write (file fsync, replace,
root-directory fsync and streamed verification). The final summary references
that ledger's SHA-256. Runtime timing attributes are not serialized into it.

An I/O/barrier failure or interrupted publication is sticky for that registry: no ledger is emitted and a
failure handler cannot retry it into an apparent success. The CLI records exit 3,
FAILED/incomplete, not reusable, retaining the pending pointer so existing readers
also reject it. Reader code and compatibility classification are unchanged.
The fallback has file-proportional fsync calls as explicitly allowed; the syncfs
path has one bulk sync and two ledger fsyncs, plus the fixed startup marker cost.

## Controls and scope

The original code first failed the deferred-write test: twelve artifacts made
24 fsync calls instead of zero. Fifteen new synthetic controls cover byte-identical
legacy/batch evidence and ledgers, abrupt host Python exit, sync and fallback
failure, missing-ledger refusal, CRC/SHA checks and retry, constant fast-path
counts, complete fallback file/directory coverage, ENOSYS versus I/O failure,
symlink refusal, old-manifest CLI reuse, active/sealed writer refusal and the
prewrite descriptor lifetime. Together with the adjacent integrity controls,
22 targeted tests pass. No target binaries are executed by these controls.

Production changes are limited to compat/artifacts.py, report-scoped registry
selection in compat/core.py, and retaining the pending pointer in the CLI's
ledger-failure receipt. trusted_extractor.py and arm_smoke_admission/manage.py are
untouched. Full source/package gates and saved-input validation are separate
acceptance steps; this design document does not claim those results.
