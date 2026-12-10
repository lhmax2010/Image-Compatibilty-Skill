# rc7 B4: exact volume-summary listing reconciliation

Amendment C authorizes the VDFS summary parser and its count-only projections. It does not change the existing R16 error/timeout/cleanup gates, authorize another device session, or resolve the earlier Part-C STOP. VDFS remains Preview. No native vendor image or extractor was available for this implementation; all new acceptance inputs are fabricated host fixtures.

## Reproduction and minimal changes

Before production edits, the new eight-method fixture suite failed with two failures and six errors: required volume labels could not establish a complete listing. Raw red/green logs remain in the private workspace task directory. A ninth end-to-end fixture verifies collection, the small summary and the installed summary CLI. The separate repository kit rehearsal uses the same backend.

`compat/trusted_extractor.py:listing_counts` retains the default two-value return and existing JSON, legacy text and EROFS forms. Detailed volume summaries require one exact files counter and one exact folders counter, with an optional unique inode counter. Missing, duplicate, conflicting, malformed and ambiguous mixed file-count contracts fail closed. Informational folder/inode metadata alone never selects a new contract over explicit legacy regular-file counters. Bytes are NOT_PROVIDED. The inode total is informational only.

`inventory` now additionally observes directory paths including the root, non-directory paths and distinct non-directory inode identities. Regular hardlinks are counted by path for REGULAR_PATHS and by device/inode for the unique basis. Symlinks are inspected with lstat and never dereferenced for this count. Existing special-file refusal and hardlink confinement are unchanged; unsupported special nodes cannot be invented or ignored to make a listing match.

`match_vdfs_listing` tries REGULAR_PATHS, NON_DIRECTORY_PATHS and NON_DIRECTORY_UNIQUE_INODES in that order. It requires exact folders equality with the observed root-inclusive directory count, or exactly one less. Only a complete observed tree and both matching counters admit the summary. Byte checks remain enforced when a legacy listing provides bytes. A mismatch remains EXTRACTOR_LISTING_MISMATCH. The receipt retains the selected basis, ROOT_INCLUDED/ROOT_EXCLUDED rule and observed counts. No approximate equality or inode-only admission exists.

## Operator output

The native validator adds a fixed-key count-only listing projection to each partition line: counters, bytes status, inventory_match, count_basis_matched, folder_count_rule and observed counters. Program paths, native names, output text and unknown enum values are excluded.

Collection carries a count-only rollup from the prepared receipt into extraction_metadata in the small run summary. The summary kit exposes matched-basis and folder-rule distributions without loading native manifests or reports. Existing reports with no listing evidence show NOT_PROVIDED. The native validator wrapper and summary wrapper are paired revision 8; their SHA256 values are recorded with final gate evidence.

## Tests and boundaries

`test_rc7_vdfs_summary.VendorSummaryTests` covers all three bases, both root rules, root-count mismatch, absent/duplicate/conflicting/malformed labels, size-only and inode-only summaries, old accepted forms, OTHER errors and unverified cleanup, clean zero exit, name-free projection, and collection-to-summary-to-kit reconciliation. All nine methods pass in the targeted run. Existing R16 controls are rerun by the full suite; their established system-xattr error allowlist is unchanged.

Synthetic success is not a real extraction/listing equality proof. The next intranet run must establish actual inventory equality, permitted metadata losses, verified cleanup and the assembled scope. No /opt availability or Runtime compatibility is claimed here.

The independent inventory framing and ADMIT-result defects remain unresolved and preserved under the prior STOP. This change does not modify their modules, retry the device, seal a release or satisfy the conditional push gate by itself.
