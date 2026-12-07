# Native validation candidate rc2 acceptance

LOCAL ACCEPTANCE PASS; native vendor revalidation remains NOT_VERIFIED. VERSION is **1.8.0-rc2**, not final 1.8.0. No target binary ran and no system/bootstrap/input permissions were changed. All raw logs, copied test environments, images and reports remain private workspace-local data.

Implementation: 4475a15a97ff069944024b2f36909459b802d4f5. Fixed build commit: 03aa9c9e352988b4c2cb0b08d787bf11c87e7d58. The latter updates version-bearing documentation and removes one trailing blank line; production scripts retain the implementation commit bytes. RC2_VALIDATION.json lists changed-file hashes and machine-readable counts. Both include the committed T1 test fix.

## Complete regression and package acceptance

| Gate | Run | PASS | SKIP | Failures/errors | Seconds |
| --- | ---: | ---: | ---: | --- | ---: |
| Fixed-source full suite | 559 | 546 | 13 | 0 / 0 | 53.754 |
| First unpacked build, ordinary PATH | 544 | 531 | 13 | 0 / 0 | 53.709 |
| First unpacked build, no bubblewrap/LLVM on PATH | 544 | 526 | 18 | 0 / 0 | 51.439 |
| Second unpacked build, ordinary PATH | 544 | 531 | 13 | 0 / 0 | 52.742 |
| Second unpacked build, no bubblewrap/LLVM on PATH | 544 | 526 | 18 | 0 / 0 | 51.531 |
| Unpacked package, bubblewrap and real host LLVM available | 544 | 531 | 13 | 0 / 0 | 55.826 |
| Directed remediation controls | 41 | 41 | 0 | 0 / 0 | 8.909 |
| HQ-builder controls | 10 | 10 | 0 | 0 / 0 | 11.503 |

The source suite is `python3 -m unittest discover -s .agents/skills/tizen-image-compatibility/tests -v` from a fixed Git archive in the existing confined HQ environment. Python is 3.12.3 locally. The package excludes the existing fifteen administrative environment tests. The normal source/package thirteen optional-tool skips retain their prior reasons; matching ARM/Clang/libabigail and standard EROFS integrations remain unavailable or not opted in. Restricted PATH adds four named NativeKitTests skips and the existing EROFS command fixture's bubblewrap prerequisite. Trusted argv/state tests still execute through explicit fake tools. The actual legacy SquashFS round trip executes locally.

The additional available-LLVM run uses the existing real x86-64 LLVM 22.1.8 decoder in its read-only bootstrap, not a synthetic receipt. The package is directly unpacked with no test overlay. All internal checksums remain valid after that run. Host LLVM/fixture/extractor commands are distinct from forbidden target ELF execution.

Two independent builds from the fixed build commit are byte-identical: **a34228f35b17aca4d7f0bd3d8da3671aee02fa6d1ab9c1d89be1974cf8211904**, **552,750 bytes**, 187 files. Each passed 186 internal checksums, all 86 shipped script blobs equal to Git, disclosure/address/work-package-label guards, internal Markdown anchors, nine demos and T-MARKDOWN-CLEAN on ten generated Markdown reports. Independent archive inspection repeated checksum/script checks; all nine prior archive hashes, including rc1, remain unchanged. The full source copy's 605 files also remained unchanged after testing. Compileall, shell syntax, publication and Git whitespace checks pass.

GNU time measured source-suite wall time 54.06 s and maximum RSS 158,108 KiB; that is process/child high water, not a process-tree sample or a native full-image performance result. No full SQLite or full native image analysis was rerun here.

## Requirement evidence and limits

See RC2_REMEDIATION.md for the design and scope; key regression methods follow.

| Requirement | Permanent evidence |
| --- | --- |
| R1 shared bounded CSV input | test_rc2_validation: test_large_legacy_reference_csv_is_streamed; test_shared_reader_accepts_large_fields_and_keeps_a_finite_limit; test_all_tool_csv_readers_use_the_shared_factory; test_review_and_runtime_summary_accept_large_csv_fields |
| R2 optional reference | test_unreadable_reference_is_optional; NativeKitTests.test_two_partition_bootstrap_without_tmp_and_unavailable_reference |
| R3 durable attempt outcome | test_early_invalid_configuration_writes_exit_receipt; test_input_failure_and_interrupt_keep_independent_receipts; actual successful/partial host-kit receipts |
| R4 missing optional input | TrustedExtractorTests.test_absent_optional_partition_is_not_provided_not_incomplete; test_partial_partition_preserves_other_results_and_blocks_analysis; actual two-partition kit test |
| R6/R6+ unchanged bootstrap | test_exact_sandbox_argv_has_only_one_writable_bind; test_top_level_symlinks_are_recreated_not_followed_on_host; test_root_overlap_has_distinct_code_without_execution; actual host bootstrap missing tmp/proc/dev |
| R7 mount provenance | test_mount_mapping_is_exact_and_does_not_guess_opaque_devices checks both image sources/hashes; actual two-partition kit test checks OPERATOR_DECLARED /opt, layout-file hash and unproven notice in both report scopes |
| R8 direct failure diagnostics | test_stderr_preview_is_bounded_and_redacts_outside_paths; test_failure_diagnostics_keep_each_phase_and_cleanup_boundary; NativeKitTests.test_extractor_failure_log_has_sanitized_stderr_stage_and_receipt |
| R9 unreadable entries | test_unreadable_modes_survive_extraction_inventory_merge_and_collection; test_copy_entry_failure_is_counted_without_aborting_other_partitions; test_real_squashfs_unreadable_modes_remain_metadata_not_physical_barriers; actual host kit emits mode-000 files/directories and mode-0200 files |
| R10 optional VDFS probe/argv | test_vdfs_usage_version_is_informational_and_default_argv_omits_unverified_g; test_explicitly_disabled_version_probe_never_dispatches; verified-cleanup timeout control |
| R11 every failure stage | test_each_validator_stage_logs_class_message_and_persists_receipt injects shutil.Error at ten stages; early input/configuration, interrupt, partial-result and actual extractor failures are independently covered |

The original CSV counterexample failed under Python's 131,072-character default. The first four red recovery controls failed before implementation. The initial simple mount below a read-only bootstrap failed with a read-only-directory error and was rejected. The shipped route explicitly starts with a tmpfs root; no bootstrap mkdir is required. The real host test refuses writes at the namespace root and confirms runtime directories are not created in the bootstrap.

Mode normalization is confined to private extracted entries: snapshot original mode first, add owner read/search only, never chown or add group/other bits, and reject external hardlinks before changing files. New assembly directories are private owner-writable staging nodes; original metadata remains authoritative. Individual copy/access failures are counted and block complete analysis while retaining other data. Mode restoration, ownership and security evidence remain separate.

Optional references are not part of extraction resume identity; their observed hashes/status are retained per attempt. Unreadable references supply UNAVAILABLE with a reason and never a zero delta. Safely admitted work receives initial/final retained receipts; unsafe/unowned paths and lock conflicts are refused without writing to someone else's output. Unwritable storage cannot be bypassed. A hard-killed process may retain RUNNING rather than a fabricated completed outcome.

## PM decision and remaining native verification

The PM explicitly accepts rc2 default **-o DIR image_name**, without -g, with VDFS UID/GID unavailable. Do not block this candidate on the missing -g description. If subsequent vendor help proves ownership preservation, it becomes a later opt-in argument with its own test. Nonzero usage probes record VERSION_UNPARSED and a recognized version line; cleanup uncertainty or interruption still stops safely. The local version test models the PM-supplied usage/version shape; the matching vendor binary was not available here.

Actual vendor EROFS/VDFS extraction with this code, the supplied G9 full-coverage/removal targets, full native size/performance and independent agent acceptance still require the server run. Product Runtime, external consumers and full SQLite retain their existing independent status. OPERATOR_DECLARED mounts remain explicitly not proven from the image. Optional NOT_PROVIDED inputs are outside the compared provided-partition set, not proof of complete product coverage. No new compatibility algorithm or mass UNKNOWN promotion is introduced.

## Reproduction and operator handoff

```bash
bash docs/pm/hq-package/build_hq_package.sh --commit 03aa9c9e352988b4c2cb0b08d787bf11c87e7d58 --output .local-work/rc2-build-a
bash docs/pm/hq-package/build_hq_package.sh --commit 03aa9c9e352988b4c2cb0b08d787bf11c87e7d58 --output .local-work/rc2-build-b
cmp .local-work/rc2-build-a/tizen-image-compatibility-1.8.0-rc2.tar.gz .local-work/rc2-build-b/tizen-image-compatibility-1.8.0-rc2.tar.gz
```

Use the new extracted rc2 engine with `docs/pm/clinesr/wp15_vd_validate.sh` (0755), SHA256 **3c9ae4bcc2db7ad9cf4140b756ade44b21cb3e7e896db22c908ee35dbef01db2**. The shipped wrapper has identical bytes. Replacing only the wrapper while retaining an old engine does not install the fixes.

Create a fresh rc2 work directory below the server workspace's private local-work folder. Keep the bootstrap unchanged. Supply the reviewed operator layout file, for example the USER_GUIDE's data-partition /opt map, and optionally the older system report. Inspect the printed `receipts/ATTEMPT.json` relative to --work or validation-receipt.json; it records exit, last stage, reason, sanitized failure detail and wall time. Rootfs preparation/comparison can finish with partial optional verification; read each scope and the requested-check statuses. Retain old native attempts for audit. Stop at this candidate; final 1.8.0 is not authorized by this delivery.
