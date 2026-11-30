# WP-5 v1.5.3-rc3

## 1. Step 0

Local and remote `main` started at
`c34ec353eb7b10ffe5602293d1b441ca7eeff4ff`. The downloaded revision 8 kit
matched the expected SHA-256
`735ae9920d77605b8c0fd56c63bc2cb1a3bf36b2d35bdc1d56989f50b15c9057`.
The kit was published first at `65990ec7ca994e1a96d030ec9e0f9250c70c6b99`
with SHA-256 `2b7e11529940345f71476b7ec37fcec8714e2e0aeac7111935ff1b09f24b0263`.
The P0 commit followed independently. The RC2 acceptance and 600-package
VD results were recorded in `cced16d760e6b4e34765604ce9335ed2b4811ac2`.
[PM review](../WP-4/PM_REVIEW.md#rc2-acceptance-and-native-vd-evidence)

## 2. Changes by item

| Item | Commit and result |
| --- | --- |
| Revision 8 | `65990ec7ca994e1a96d030ec9e0f9250c70c6b99` publishes the kit and revision record. |
| DUP-CRASH P0 | `abce5c5a4ee24da3007164b963ba27daf3825785` consolidates duplicate check IDs with evidence, isolates an unexpectedly failed coverage unit, writes both manifests before analysis, and classifies post-validation internal errors as exit 3. VERSION remains RC2 in this commit. |
| RC2 decision | `cced16d760e6b4e34765604ce9335ed2b4811ac2` records PM acceptance, ClineSR Python 3.10.22 results and native measurements. |
| IDENT | RC3 commit containing this report. Rootfs collection SHA-256 covers the file bytes. RPM collection uses existing streamed payload file digests. The comparison records `BYTE_IDENTICAL_OBJECT` and retains independent coverage limitations. |
| REVIEW-GROUP | RC3 adds library decisions, full symbol detail, per-file SHA-256 and per-symbol overrides. The effective decision determines the existing Finding ID. |
| RPT-SIZE-4 | RC3 shares repeated text and structured field values, compresses repository coverage checks, retains a bounded HTML preview and adds per-field published symbol counters. |
| DUP-ID | RC3 includes three real ELF64 input fixtures and the corresponding lookup analysis. |
| Packaging | RC3 sets `VERSION` to `1.5.3-rc3` and updates the changelog and workflow. |

Use `git log -1 --format=%H -- docs/pm/work-packages/WP-5/REPORT.md` to locate
the RC3 commit containing this report.

## 3. Deviations

Revision 8 originally allowed any uppercase value of a matching length as
an extraction reason. A suitably named synthetic RPM could therefore
appear in shareable output. The published revision uses a fixed reason
allowlist and buckets unknown values. Kit digest changes follow the
delegated same-class privacy authority. The Addendum A text was archived
from the previously read PM copy after its Downloads file became unavailable.

To reach the full JSON budget, RC3 also stores multi-check repository coverage
details in `coverage-details.json.gz` and reduces the compact repository HTML
preview. Full check lists, limitations and evidence round-trip. Inline
configuration retains full Finding prose and structured values in CSV.
Use `report.requirement_rows: all` separately for pre-existing failures.
[Workflow reference](../../../../.agents/skills/tizen-image-compatibility/references/workflow.md)

## 4. Tests

| Check | Result |
| --- | --- |
| P0 pre-fix control | The duplicate export replay reproduced exit 2. The original PM full-repository failure receipt and metrics are recorded in Addendum A. |
| P0 after fix | 76 targeted and adjacent tests ran. 75 passed and one existing integration skipped. The duplicate check is UNKNOWN/PARTIAL with two occurrences, and the unrelated export remains COMPATIBLE. Unit failure retains a class-only counter and can re-raise in strict test mode. Internal error gives exit 3, preserves manifests and identifies the failed stage. Invalid input still gives exit 2. |
| RC3 full local suite | 401 run, 395 pass, six existing skips, zero failures, zero errors. The nine WP-5 tests passed. |
| Tool and format checks | `compileall`, `git diff --check` and shell syntax passed. Native SDK-backed tests enabled by the local WP-1 tool wrappers ran in the full suite. |
| Kit revision 8 | Legacy, RC1, redaction canary and RC3 detail jobs completed. RC3 detail showed 4,682 findings, 1,800 pending symbols and the end marker. New report filenames outside the kit's allowlist are combined in `other`. |
| Enhanced index | WP-3b rootfs, RC1 repository, RC2 repository and RC3 repository examples built with PASS validation. The RC3 repository browser indexed 61 package rows, 61 ELF rows and 4,560 symbol rows. Compact Rootfs Finding payloads and source immutability are covered by the general report tests. |

The six skips are the two opt-in real Clang and libabigail correctness tests,
the mixed-probe GCC/Clang matrix test, ARMv6/v7 VFP and hard/softfp ELF tests
that require a general Clang driver, and standard EROFS extraction requiring
local `mkfs.erofs` and `fsck.erofs`. No new tests were skipped in WP-5.

```bash
export COMPAT_RELEASE_CI=1 TIZEN_COMPAT_STRICT_INTERNAL=1
python3 -m unittest discover -s .agents/skills/tizen-image-compatibility/tests -v
python3 -m compileall -q .agents/skills/tizen-image-compatibility
git diff --check
bash -n docs/pm/clinesr/vd1_measure.sh
```

## 5. IDENT

The targeted injected duplicate pair yields one IDENTICAL Finding with
`BYTE_IDENTICAL_OBJECT`, and `incomplete_inventory: true`. Its collector
limitation survives in the manifest. Changing one byte disables this path
and retains the duplicate-inventory UNKNOWN. The rootfs fixture's manifest
hash matched the shared object's file bytes. All 122 RPM ELF hashes matched
the prepackaging ELF files.

| Synthetic 61 RPMs per side | RC2 | RC3 |
| --- | ---: | ---: |
| Findings | 4,683 | 4,682 |
| COMPATIBLE | 2,761 | 2,760 |
| IDENTICAL | 1 | 1 |
| UNKNOWN | 1,861 | 1,861 |
| INCOMPATIBLE | 60 | 60 |
| `BYTE_IDENTICAL_OBJECT` | — | 1 |
| Identical objects with incomplete inventory | — | 0 |
| Satisfied using `PROVIDER_BYTE_IDENTICAL` | — | 3,060 |

The shared provider's old generic IDENTICAL `TC-f8c1518319113a56` and
export-coverage COMPATIBLE `TC-71c48118447784d6` rows were replaced by byte
proof `TC-832c4d7c96a571f8`. Remaining 4,681 Finding IDs and statuses were
stable. A targeted provider test proves satisfaction when the
candidate inventory is incomplete and the provider bytes match. Adding
another provider with different bytes disables that direct proof.
Available-set satisfaction remains scoped to the repository.

## 6. REVIEW-GROUP

| Scenario | Groups | Pending groups | Symbols | Pending | Accepted | Rejected |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Targeted input before review | 1 | 1 | 2 | 2 | 0 | 0 |
| Group ACCEPT plus one symbol REJECT | 1 | 0 | 2 | 0 | 1 | 1 |
| Legacy per-symbol REJECT only | 1 | 1 | 2 | 1 | 0 | 1 |
| Report scale fixture | 60 | 60 | 1,800 | 1,800 | 0 | 0 |

The CLI accepted two flags and input bytes stayed unchanged. Both digests
were recorded. Full group and symbol lists are in CSV. HTML and Markdown
list pending groups by pending symbol count and retain the original rationale.

## 7. RPT-SIZE-4

The fixture uses 61 actual RPMs per side. It has 60 changing shared objects,
100 baseline exports and 150 imports per object, with 30 weak C++ removals
and 45 GLOBAL-to-WEAK export changes per object. One common provider supplies
50 imported symbols per consumer. Each consumer has 100 unsupported imports
and five function-code-size changes in the candidate. The generator builds
ELF and RPM bytes without running the ELF targets.
[Fixture generator](../../../../.agents/skills/tizen-image-compatibility/tests/wp5_report_scale.py)

Field attribution counts encoded value bytes or independently serialized
CSV cells. JSON keys, delimiters and headers account for the remaining
bytes in the file. The machine-readable measurements include every field.
[Synthetic metrics](SCALE_METRICS.json)

| Field or column | RC2 bytes | RC3 compact bytes |
| --- | ---: | ---: |
| results.json Finding ownership | 2,514,611 | 62,586 |
| results.json Finding prose totals | 795,046 | 4,682 in refs and 1,796 in the table |
| results.json Finding evidence | 1,123,404 | 62,825 |
| results.json Finding review | 1,225,500 | 862,530 |
| results.json Finding baseline | 390,144 | 277,354 |
| results.json Finding interface | 510,975 | 510,954 |
| results.json coverage field | 4,978,250 | 264,632 plus 101,057 compressed |
| findings.csv evidence column | 1,160,736 | 81,549 |
| findings.csv baseline column | 804,218 | 287,672 |
| findings.csv interface column | 501,729 | 501,710 |

The default symbol detail file wrote 4,560 rows. Of these, 2,700 CHANGED
rows contain `BINDING_CHANGED` and 1,860 rows are MISSING. The 300
code-size-only and 10,190 MATCHED observations remain counted. The default
requirements CSV omitted exactly 6,000 `ALSO_UNSATISFIED_IN_BASELINE`
rows. All remained represented in reason counts and aggregate examples.
The full-mode requirements CSV fixture contains only those 6,000 rows.

Reconciliation decoded every compact Finding and coverage unit against the
same RC3 inline control. All compact and inline CSV columns were checked
for every Finding, the requirements CSV was checked against the filtered
full-mode rows, and the other eight CSVs matched byte-for-byte. All 375
decompressed Evidence payloads matched their filename digests. Both
manifests and all RPM input digests matched the same-engine control.

| Budget | RC2 | RC3 | Result |
| --- | ---: | ---: | --- |
| Results JSON per Finding | 3,101.22 B | 1,056.29 B | PASS ≤ 1,200 B |
| Findings CSV per row | 858.59 B | 356.09 B | PASS ≤ 600 B |
| Entire report | 37.09 MB | 16.29 MB | PASS ≤ 50% of RC2 |

The synthetic results do not measure the 315 MB native VD sample budget
or the ≤ 3 GB full-repository target. GNU time measured about 6 s in both
versions on the synthetic workload.

| File | RC2 bytes | RC3 compact bytes |
| --- | ---: | ---: |
| `results.json` | 14,523,010 | 4,945,545 |
| `index.html` | 6,244,003 | 1,338,007 |
| `symbol-differences.csv` | 5,631,030 | 5,631,030 |
| `requirement-findings.csv` | 4,246,750 | 190 |
| `findings.csv` | 4,020,762 | 1,667,210 |
| `weak-export-review-details.csv` | — | 914,309 |
| `weak-export-review.csv` | 777,493 | 43,232 |
| `evidence` | 702,035 | 702,035 |
| `baseline-manifest.json.gz` | 288,534 | 288,534 |
| `candidate-manifest.json.gz` | 255,166 | 255,166 |
| `packages.csv` | 163,649 | 163,625 |
| `collection.log` | 131,505 | 131,505 |
| `coverage-details.json.gz` | — | 101,057 |
| `elf-symbol-summary.csv` | 55,686 | 55,686 |
| `summary.md` | 24,131 | 24,332 |
| `run-summary.json` | 10,798 | 11,333 |
| `package-symbol-summary.csv` | 10,864 | 10,864 |
| `rpm-repository.json` | 2,022 | 2,090 |
| `test-results.csv` | 176 | 176 |
| `extraction-errors.csv` | 58 | 58 |
| `.compat-run` | 46 | 46 |
| **Total** | **37,087,718** | **16,286,030** |

## 8. DUP-ID

GNU readelf and regular collection recognized export+export,
import+import and export+import fixtures. The collector continued to record
all three as incomplete. Same-name definitions can be ambiguous under
the loader's hash lookup. Undefined entries require separate import
analysis. No DUP-ID grading update is included.
[Fixture details and lookup limits](DUP_ID.md)

## 9. Backup and publication

Each publication has a verified workspace-local Git bundle, PM document
archive and SHA256SUMS. Step 0 is in `pm/20261130T034418Z`, P0 is in
`pm/20261130T034719Z`, and the RC2 decision is in `pm/20261130T034821Z`
under `.local-backups/`. `.local-backups/LATEST` identifies the final RC3
backup. Publication uses a normal `git push origin main` and a remote
`refs/heads/main` check.

## 10. Open risks

- ClineSR still needs to retry the full dry run on the P0 commit and measure
  RC3 on the 600-package sample and corresponding full repositories. Native
  wall time, memory and the report budget remain open. F-10 and larger
  MEM-SCALE changes remain deferred.
- Revision 8 summarizes its known fields. Read the actual grouped review
  CSV, symbol-detail CSV and coverage sidecar for new RC3 fields and sizes.
- Legacy consumers reading Finding prose directly need inline mode or the
  resolution helpers. Reused manifests without payload digests fall back to
  existing comparison.
- DUP-ID grading needs native duplicate-shape evidence and PM approval.
  Standard EROFS extraction still needs the real tools, and no product
  runtime execution was performed.

## 11. Recommended next step

ClineSR can repeat the full dry run on the isolated P0 commit and then
use RC3 for the same 600-package VD sample. Confirm manifest reuse,
measure report bytes against 315 MB, and review the duplicate origin
counts before starting formal VD-2 with the same inputs and release
candidate. Share the kit's fixed-label metrics and preserve the full
native reports on the VD host.
