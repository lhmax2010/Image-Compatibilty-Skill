# Final development candidate design

The accepted 1.7.0 remains the fallback. This work targets 1.8.0-rc1; no final 1.8.0 authorization is inferred. Sources, images, historical reports and prior packages remain immutable. Native validation and all large artifacts stay workspace-local.

## Trusted extraction and assembly

Add an opt-in preparation.trusted_extractor specification with a bootstrap root and separate format programs, argument templates and optional listing/metadata interfaces. Never distribute vendor programs. Check the resolved program stays inside the root, is a regular executable without privileged bits, and has the actual host ELF machine before any version or extraction invocation. Refuse target ELFs and launcher substitutions. Record hash, bytes, virtual program path, version and bounded raw evidence.

Reuse Tools.capture_bounded for timeout, output bounds and local process-group cleanup. Bubblewrap unshares all namespaces, drops capabilities, mounts the trusted bootstrap read-only, and exposes only a private work directory as the writable bind. Use its existing temporary-directory mount point, a fresh proc and the null device. Read-only image binds live inside that work mount; VDFS instead sees an independently hashed writable copy. Check free space before copying, try a reflink without shell invocation, otherwise copy normally. Remove the copy only after success. Listings, when supported, provide a preflight budget; a live directory/free-space guard and a final bounded walk enforce byte/file limits regardless of listing support.

Preserve raw EROFS flags and let an admitted trusted extractor determine supported features. The standard host EROFS path retains its existing refusal rules. No new filesystem parser is introduced.

Expose assembly through prepare_image and Image, reusing existing GPT boundary checks and XZ limits. Extract partitions separately, retain every outcome, and assemble only validated mount mappings. The selected system partition's fstab/mount units or an explicit partition_layout supply mounts; opaque device references are not guessed. Record UNMAPPED and excluded partitions. Overlay and calibration partitions need explicit layout consent. Detect path/type conflicts, unsafe mount ancestry and attempts to traverse symlinks while merging. An incomplete required assembly remains PARTIAL and cannot supply confirmation of absence.

The preparation metadata records original permissions only where the trusted tool actually preserves or supplies them. Ordinary host extraction ownership does not prove original UID/GID. Keep UID/GID/mode, xattrs, ACL, Smack, capabilities, hardlinks and special-file fidelity separate. Missing original metadata remains unavailable; never promote all security evidence from readable ELF bytes.

## Agent and runtime boundaries

Bound and strip controls from image-derived names in compact JSON and Markdown presentation only. Mark name collections as image data. Keep raw Findings, IDs, CSVs, manifests and Evidence intact. Add explicit conversation-consent instructions for any device/runtime execution. Reproduce and close config-only execution routes by requiring an external authorization record; preserve the existing independently enrolled frozen/SDB paths. All tests use host synthetic programs/receipts, never target programs.

## Demangler fallback

Retain the selected-tool order and override. Retry only unchanged encoded names with the other available implementation. Record both tool identities and per-pass/residual counts. The review CSV consumes the same decoder. Compatibility status, reason and Finding ID remain unchanged. Measure the effect on review priority and tags rather than assuming improved decoding cannot affect tiers; investigate any difference against the requested C3 baseline before acceptance.

## Durable workflow handoff

Add a shared atomic finalization receipt used by run and both local/snapshot batch paths, including failures/interruption. Store exit.code/meaning, end state and monotonic wall time; status reads the receipt once complete. Do not replace the ownership lock with an unverified completion signal. Keep the existing 0/1/3 policy. Add incompatible-by-reason/importer and review-kind counts, plus requested partial-check reason-code counts. Empty Header targets are NOT_APPLICABLE only with complete scoped path evidence. The supplied server follow-up makes image Header completion explicitly requested and keeps found headers informational. The later structural diagnosis is recorded separately in ADDENDUM_G.md.

Long-run guidance uses an output-local log with a pre-existing safe log-only directory; the workflow must distinguish that from an occupied report. Keep all receipt writes atomic and preserve gzip integrity ledgers. A detached terminal must not be needed to recover the exit code.

## Native kit and acceptance

The count-only shell kit delegates preparation and comparison to shipped Skill entrypoints. Validate the work directory is below the explicit/default workspace's .local-work before any writes. Put HOME, TMPDIR, caches and raw logs there. It accepts pre-existing bootstrap/image/tool directories, performs no network operations and never executes image programs. Pin inputs/configuration/extractor identities in resumable preparation receipts; a second run verifies finished extraction before reuse. Unmapped or failed required partitions produce a clear incomplete result rather than a fabricated full comparison.

Test hostile ELF identities, sandbox argv, writable copies, pre/post/live limits, timeout and retained partial partitions; fstab/layout resolution; presentation injection; authorization; fallback selection; receipt/headline/reason integrity and detachment; and the kit's host-only synthetic workflow. Run full regression and double reproducible HQ builds. Revalidate the three cached SR system comparisons with zero archive download bytes. Publish only aggregate evidence.

Record deferred work and evidence-linked issue closures. The real VD extraction remains native-server validation: the PM supplied prior successful tool facts, but this host cannot independently validate the vendor images. Documentation must distinguish that fact from the new adapter's synthetic acceptance.
