# WP-10 release candidate report

## 1. Step 0

Started with clean main at b0c88af. The prompt and four decisions were
published first in a7f318d. The workspace-local backup passed verification.

## 2. Changes by step

| Step | Commits | Changes |
|---|---|---|
| 1 | f1d4915, 48d81cc, 2892213, 7c11bee | Image available-set requirements, per-side runtime closures, rootfs CLI and completeness controls |
| 2 | 2f35fa5 | Offline module metadata, import CRC and version magic comparisons |
| 3 | 8f103d6, 20bb2c5 | Per-side content reuse, per-path evidence and note-only exit handling |
| 4 | e52a348 | Distributed title and package version check |
| 5 | ab4d8db | User, schema, severity, dimension and limitation documentation |

## 3. Regression

The full suite ran 433 tests with 13 skips, zero failures and zero errors.
Seven new tests executed. Optional toolchain, ABI and extraction fixtures
account for the skips. Compileall and the Git whitespace check passed.

- test_t_img_availset
- test_t_img_rootfs_cli
- test_t_img_runtime_closure
- test_t_kmod_crc
- test_t_same_content
- test_optional_note_exit
- test_t_version_header

## 4. Repeated ELF diagnosis

On each system-image side 148 paths shared one digest. Across the two ARMv7
profiles, the repeated baseline content matched, and the repeated candidate
content matched. The following facts were read from retained bytes. All four
objects are little-endian ET_DYN with eight program headers and 27 section
headers.

| Repeated object | Class | Machine number | Section-name index | File bytes |
|---|---|---:|---:|---:|
| ARMv7 baseline | ELF32 | 40 | 26 | 589888 |
| ARMv7 candidate | ELF32 | 40 | 26 | 791852 |
| AArch64 baseline | ELF64 | 183 | 26 | 849992 |
| AArch64 candidate | ELF64 | 183 | 25 | 1029896 |

With host binutils 2.42 the note dump exited 1 with empty stderr. The ARMv7
baseline has a zero-length PT_NOTE and no SHT_NOTE section. The combined
command inherited that failure. Reading the interface tables without the note
option succeeded and all four export inventories reconciled. RC5 retains the
initial tool evidence, leaves the note observation unverified and requires a
successful independent interface read before granting coverage.

## 5. SR validation

The five distributions were independently counted from findings.csv. All
requirement counters also matched a replay against the final receipt gate.
The tables include before/after coverage, closure counts, per-kind obligations,
module CRCs and resource measurements. [Validation](VALIDATION.md)

## 6. Package

Step 6 validation commit `d108f0e2911f276d6d05c3931c69172eb46a568e`.
Step 7 package source commit `d09b176715be7e9dc65b18c81336cf40f0b13913`.
Two builds from the committed source produced identical archive bytes.
Archive SHA-256 `687b4ece9f91e0e78653f63e2dec5637ddf66b8307df3c048e51e20b4beed285`.

## 7. Deviations

The headed comparison used the retained manifests with content-verified
refreshes for 148 paths per side. Full headed recollection requires both
complete archives. Runtime execution falls outside these static results.

The first suite sandbox was too small for the report reserve, and its
read-only system paths prevented RPM fixture bookkeeping. The final suite
ran with workspace-backed writable scratch and fixture paths. All 433 tests
completed with 13 optional skips and zero failures or errors.
