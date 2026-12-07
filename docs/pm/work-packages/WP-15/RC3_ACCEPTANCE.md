# Native validation candidate rc3 acceptance

LOCAL ACCEPTANCE PASS for R12–R15. VERSION is **1.8.0-rc3**; final 1.8.0 is not authorized. No target binary ran. Native vendor revalidation of this candidate remains NOT_VERIFIED. The PM-supplied rc2 counts are recorded separately from local synthetic measurements.

## Fixed commits and distribution

| Step | Commit |
| --- | --- |
| Accepted R15 baseline | 07dfc7177b7640aebf6fed26b2957a926147baad |
| First scope/backup commit | 3578a6fa6446656636a1974fdacc73200f179181 |
| R12/R13 correctness and reason attribution | 3167d4da387c135663750f4b0c642867266555bc |
| R14 validator, kit and blocked-summary reasons | f08ebd24a0418c3151f2fdc4afe09db683992561 |
| Version and candidate documentation | e859dfcbdcee870bc7d479f363503007a26a253e |
| Historical-reason reconciliation and conflicting-ID control | 824bc43048a317fba34cd6977e19e609efc80299 |
| Final fixed build and test commit | 9be18c0f16c103fbe5f12682273d75f7437ccde7 |

Package: **ad6056084bee90f86376d4b6ba60eda70bc4335115b4250f83c8e2fe83e672ee**, **567,312 bytes**. Both independent builds are byte-identical. All 190 internal checksums, 191 files and 87 shipped scripts pass independent verification; scripts equal the fixed Git blobs. The distribution gzip CRC passes. All nine older archives retain their original hashes. The extra real-host-decoder test used the original unpacked package without overlays; all internal bytes remain unchanged.

Kit: [wp15_vd_validate.sh](../../clinesr/wp15_vd_validate.sh), SHA256 **a3b93a21de49e8c6a8a488542b34486dd3c38aecc38125eeae68ced8db821f3c**. Its shipped and PM copies are byte-identical executable scripts. Use the matching rc3 engine, not a prior extracted package. The wrapper retains the existing arguments; the engine supplies the new guard, reason and reference-attribution output.

## Measured regressions

| Environment | Run | PASS | SKIP | Failure / error |
| --- | ---: | ---: | ---: | ---: |
| Fixed source, isolated host filesystem/network | 595 | 582 | 13 | 0 / 0 |
| Build A, unpacked ordinary PATH | 580 | 567 | 13 | 0 / 0 |
| Build A, no bubblewrap/LLVM demangler on PATH | 580 | 561 | 19 | 0 / 0 |
| Build B, unpacked ordinary PATH | 580 | 567 | 13 | 0 / 0 |
| Build B, no bubblewrap/LLVM demangler on PATH | 580 | 561 | 19 | 0 / 0 |
| Original unpacked package with actual host LLVM decoder available | 580 | 567 | 13 | 0 / 0 |
| Builder guards and acceptance controls | 10 | 10 | 0 | 0 / 0 |
| R12/R13 directed controls | 16 | 16 | 0 | 0 / 0 |
| R14 directed controls | 7 | 7 | 0 | 0 / 0 |
| Host-only native-kit integrations/reference counter | 6 | 6 | 0 | 0 / 0 |

Source wall time 54.99 seconds; time-command peak RSS 158,372 KiB. All 617 copied source files remain unchanged. Local source Python is 3.12.3; no new native Python 3.10 result is claimed. Compileall, shell syntax, publication and whitespace checks pass. Each build passes nine demo scenarios, T-MARKDOWN-CLEAN on ten Markdown reports, internal anchors, disclosure/IP/work-package guards and installed-file immutability.

The source baseline for this continuation was 572 tests after R15; the 23 additions are the 16 correctness/reason and seven reference controls. Relative to rc2, 36 tests were added, including R15's thirteen controls. Three historical assertions were updated for the authorized UNKNOWN reason/status, preserving their observed importer contexts and lossless report checks. The first full run exposed the old removal-reason selector; its fix is explicit in the commit table. There are no unexplained final failures.

Thirteen ordinary skips retain named optional requirements: real libabigail and semantic Clang opt-ins; matching Clang/GCC matrix, ARM and PCS fixtures; LLVM readelf; standard EROFS utilities; and the matching ARM/Clang/ASAN cases. The two ARM compiler subcases are separately reported. Minimal PATH adds five NativeKitTests and one existing confined EROFS command fixture because real bubblewrap is unavailable. All argv-only trusted-extractor and fake-demangler tests still execute. The fifteen historical host-admin tests remain repository-only, explaining the source/package count difference.

## Findings and boundaries

| Item | Result and permanent evidence |
| --- | --- |
| R12 | PASS: garbled readelf baseline, partial candidate attributes/default/version loss, complete controls, independent target ABI, weak-review exclusion and both top answers. `test_rc3_correctness.ExportInventoryGuardTests`; guarded observations retain original IDs, would-be reason and evidence. |
| R13 | PASS: actual receipt causes, ABI/layout and loader coverage, no-applicable/blocked paths, independent scoped siblings, virtual exclusions, malformed ELF and Markdown/HTML/JSON consistency. `test_rc3_correctness.PartialReasonTests`. |
| R14 | PASS: both directions, absent versus present-not-incompatible, large fields, missing/corrupt evidence, duplicate/conflicting IDs, changed inputs and new objects. `test_rc3_reference.ReferenceAttributionTests`; the six-object/96-row fixture reconciles exactly without publishing names or IDs. Actual host-kit resume/reference integration also passes. |
| R15 | PASS locally and accepted by PM at the baseline: bounded xattr-only classification, independent listing reconciliation, metadata loss and blocking controls, assembly/resume propagation and actual host-only sandbox I/O. Matching vendor execution of rc3 is still separate. |
| Frozen report contract | PASS: original Finding payloads/IDs round-trip through JSON, CSV and synthetic enhanced SQLite; package membership, browsing, evidence and source immutability remain checked by the existing pipeline test. |

See [scope](RC3_SCOPE.md), [root causes and migration](RC3_REMEDIATION.md), [machine validation](RC3_VALIDATION.json) and [package checksum](../../hq-package/v1.8.0-rc3/SHA256SUMS).

The precise contribution of each cause to the native rc2 PARTIAL aggregate cannot be independently established without its raw receipts/coverage units. The missing-RPM-reason shape and inappropriate malformed-ELF obligation were reproduced locally; the new native output exposes both source maps. PM-reported native coverage and the 96 removed observations are not relabeled as a local rc3 run. Security metadata lost during VDFS extraction remains unavailable even when content is analyzable. Operator mounts remain unproven from the image. Formal Runtime, external consumers, native extraction/performance and the separate full enhanced SQLite acceptance remain independent gates.

## Reproduction

```bash
bash docs/pm/hq-package/build_hq_package.sh \
  --commit 9be18c0f16c103fbe5f12682273d75f7437ccde7 \
  --output .local-work/rc3-build-a
bash docs/pm/hq-package/build_hq_package.sh \
  --commit 9be18c0f16c103fbe5f12682273d75f7437ccde7 \
  --output .local-work/rc3-build-b
cmp .local-work/rc3-build-a/tizen-image-compatibility-1.8.0-rc3.tar.gz \
    .local-work/rc3-build-b/tizen-image-compatibility-1.8.0-rc3.tar.gz
```

Use new directories. Raw logs, test work, source snapshots and verified per-step backups remain local; their reviewed hashes and count summaries are recorded in RC3_VALIDATION.json. Publication is an ordinary main push only, without branches, tags, Actions, Releases or API operations. Stop after candidate delivery and await PM/native acceptance.
