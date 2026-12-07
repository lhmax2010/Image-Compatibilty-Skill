# VDFS security-xattr-only extraction outcome

R15 implementation is separate from native acceptance. The PM reports that both rc2 inputs extract their content but the trusted host VDFS tool exits 255 after about 11,760 security-label EPERM lines. Its listing exits zero; its no-argument version probe exits 122. These are PM-supplied observations, not a local vendor extraction result.

The existing production path rejected every nonzero extraction before inventory inspection. A synthetic counterpart reproduced that rejection; another control showed that a zero exit incorrectly ignored an explicit extractor error line. The new classifier inspects bounded stdout and stderr, counts the exact security-xattr EPERM grammar as XATTR_SECURITY_UNSET and every other marked error as OTHER. Raw output remains in private evidence; public aggregates retain counts and label classes only.

Metadata-loss acceptance requires at least one classified security-xattr error, no OTHER error, a completed independent listing and matching extracted regular-file path count/logical byte total. Existing entry counts still include directories and symlinks; the new regular_files counter excludes both. Hardlinked regular paths each contribute their logical file size. Missing/conflicting listing counters cannot prove a match. A supplied complete VDFS listing mismatch blocks clean-zero and metadata-loss extraction alike. A clean zero result without a listing retains the prior successful path.

Timeout, output-capture failure, live resource stop, incomplete access inventory, unsafe output and unverified process cleanup remain blocking. A nonzero result without the specifically classified errors remains a failure. No keep-going option is enabled. The source image and trusted program are rehashed before acceptance. The writable input copy is removed only on the accepted path; failures retain it as before.

Accepted partitions carry EXTRACTED_WITH_METADATA_LOSS and metadata_loss with security_xattrs_unset and counted xattr_names. Assembly, the system-only prepared view, resume, collected manifests, native validator output and run-summary.json preserve the outcome. Security xattrs, Smack and file capabilities remain NOT_RESTORED, including when an input-scope declaration claims them complete. UID/GID remain unavailable. Original mode handling is unchanged. This enables content analysis, never a security-label or runtime compatibility claim.

## Permanent controls

The twelve VdfsMetadataLossTests in test_rc3_validation.py cover: matching nonzero extraction; OTHER errors; mismatched listing; clean zero; zero-exit error; missing listing; timeout/output cap/cleanup; nonzero without errors; live guard; conflicting counters; exact grammar/counts; assembly, metadata, scope, summary, resume and retained-output mutation.

NativeKitTests.test_real_host_vdfs_metadata_loss_preserves_listing_and_scope compiles and executes only a reviewed host fixture in actual bubblewrap confinement. It exercises nonzero usage/version probing, independent listing, an exit-255 xattr error, output assembly, metadata scope, writable-copy removal, source immutability and resume. It does not execute an image program or validate the vendor filesystem implementation.

## Measured local regression

Full source: 572 run, 559 PASS, 13 optional SKIP, zero failures/errors, versus the rc2 baseline of 559 run. The thirteen additions are twelve new classifier/propagation controls and one real host-only sandbox integration. Wall time 51.72 seconds; time-command peak RSS 159,316 KiB. All 611 copied source files remain byte-identical after the suite. The focused classifier suite passes 12/12, the existing trusted-preparation suite 27/27 and native-validation suite 6/6. Compileall, publication and whitespace checks pass.

The thirteen skips retain named prerequisites: real libabigail opt-in; semantic Clang/ARM opt-in; matching GCC/Clang probe tools; Clang ARM ISA fixtures; standard EROFS tools; Clang PCS fixtures; LLVM readelf; Clang x86 fixtures; separate matching ARM GCC and Clang subcases; matching ARM package fixture; and the two Clang/ASAN controls. None of these represents a vendor VDFS extraction success. Tests run in a network-isolated sandbox whose host writes stay inside private workspace-local storage.

## Pending delivery dependencies

R12, R13 and R14 were referenced by title in the rc3 request but their detailed requirements were not present in the repository or supplied messages. Clarification was requested before changing their gates or attribution semantics. This document does not claim those three items closed. Do not declare the combined rc3 release complete or replace an accepted archive before their requirements and regressions are available.
