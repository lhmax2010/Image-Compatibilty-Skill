# WP-12 HQ candidate acceptance

## 1. Changes with SHAs

| Commit | Contents |
|---|---|
| `54daed8` | Work package and both HQ delivery decisions |
| `fda7faf` | Builder, pinned source selection, cleaning and disclosure gates |
| `22c4a5a` | HQ guide, nine checked scenarios and generated examples |
| `e0f4d0a` | Private RPM fixture storage, stable CSV examples and post-test inventory check |
| `8d32404f71270f727fcedc1c99f09f86ec8c11b1` | Approved staging-only loopback representation and equivalence checks. This is the input commit for both builds. |
| `cbe83dd606edbe8b497d19197b506aa675fc85f0` | Candidate archive and outer checksum |

Verified workspace-local backups were taken after each commit. The repository skill scripts and VERSION match the starting tree.

## 2. Builder guards and cleaning list

The builder reads regular Git blobs from the selected commit, pins the tool version, normalizes archive ordering, owner, group and time, and runs gzip without timestamps. A fresh extraction must match the complete inner checksum inventory before testing and again after testing. The disclosure scan covers every shipped file and relative filename. Rejection tests exercise project identifiers, personal home paths, denylisted hosts and literal IPv4. An early candidate was correctly rejected for address literals in eight files.

Removed from the skill during staging:

- `references/implementation.md`, `examples/validation.txt`.
- `tests/wp*.py`, `tests/wp1-sdk-tool.sh`, `tests/measure_artifact_integrity.py`.
- `tests/review/*` except `benchmark_v12.py`.
- `scripts/arm_smoke_admission/`, `tests/test_arm_smoke_admission.py`, all bytecode cache directories.
- Previously checked-in `examples/package-report/`, `examples/synthetic-report/`, `examples/synthetic-images/` and their old index. The installed examples include fresh measured totals, object rows, owner review and decisions, HTML and JSON. Three configuration templates are retained. The demo rebuilds the full reports on demand.

Internal work-package headings in shipped Markdown were converted to version headings. The private denylist and build harness stay outside the archive. An independent check found no staging or personal paths in the examples. Paths in the synthetic object inventory identify files inside the example filesystem.

**HQ guide headings.** Package contents · Requirements · Quick start · Running on real inputs · Reading the results · Owner review · Feature status · Known limitations · More documentation and tests.

## 3. Demo scenarios

| Scenario | Observed pass line or field |
|---|---|
| 1. Doctor | Offline readelf available |
| 2. Synthetic static comparison | 6 incompatible findings |
| 3. Workflow | Completed report, PARTIAL coverage, exit 3 |
| 4. Owner decisions | 9 accepted, confirmed removal still present |
| 5. Test and executable scope | 1 test object, executable review pending |
| 6. Resource growth | Totals and Top-N show a paired increase of 65,536 bytes |
| 7. Candidate available set | 1 satisfied, 1 failed |
| 8. Kernel module | 1 changed import CRC, equal vermagic |
| 9. Plan, batch and resume | 1 reported, 1 blocked, 7 verified stage skips on repeat |

The same nine checks passed both during generation and on the freshly unpacked candidate in each build.

## 4. Package acceptance results

| Check | Build A | Build B |
|---|---:|---:|
| Unit suite discovered | 431 | 431 |
| Reported skips (including optional toolchain subtests) | 13 | 13 |
| Failures / errors | 0 / 0 | 0 / 0 |
| Unit suite elapsed seconds | 39.580 | 39.306 |
| Fresh-install demo passes | 9 | 9 |
| Inner checksum entries verified | 165 | 165 |
| Disclosure guard | PASS | PASS |

The conventional run-minus-skip count is 418 per build. Skips cover optional Clang and ARM fixtures, LLVM readelf, explicit Clang and libabigail integration and standard EROFS tools. The two build-harness tests passed separately. Actual loopback HTTP requests with the numeric or local Host succeeded for both implementations, and an unrelated Host received HTTP 403. Bind address, three printed URLs and the generated browser guide were checked for equality.

Reproduce from the repository root with two new output directories in the workspace.

```bash
builder=docs/pm/hq-package/build_hq_package.sh
src=8d32404f71270f727fcedc1c99f09f86ec8c11b1
bash "$builder" --commit "$src" --output .local-work/hq-a
bash "$builder" --commit "$src" --output .local-work/hq-b
cmp .local-work/hq-a/*.tar.gz .local-work/hq-b/*.tar.gz
```

## 5. Candidate archive SHA-256

`2a729ec5e874adbd495e287ca5e9ac65ac6aa62b4a7266abb7fef0aac60ccd11`
459,876 bytes. 166 regular files including the inner checksum list. The two archives matched byte for byte. Independent inspection verified the entry types, zero UID/GID and fixed mtime. The previous HQ reference passed its 253 internal checks and retained its prior archive digest.

## 6. Deviations

The PM-authorized HQ-only substitution uses the standard IPv4 loopback constant in two delivered modules. Six synthetic test modules use equivalent loopback handling or distinct local fixture endpoints. The strict disclosure gate remains active for all files.

The initial package test exposed an RPM database-only fixture failure on a read-only share. The builder now supplies a namespace-private writable share with read-only host entries. The complete suite passed in both fresh builds without changing the test or the engine.

Reproducibility was verified with the same Linux toolchain. Measured synthetic ELF sizes can vary across compilers. The native validation and authorization for the final 1.6.0 release remain separate PM decisions.
