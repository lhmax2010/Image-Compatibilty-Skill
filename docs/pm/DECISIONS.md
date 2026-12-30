# Decisions

All entries below were recorded on 2026-11-26.

| Decision | Effect |
| --- | --- |
| Technical PM handover to Claude | Claude reviews Codex commits and test evidence |
| v1.5.2 delivery scope | Static developer tool. Authorized Runtime remains optional and experimental |
| Minimal controller | WP-5 specifies run-summary.json and compat_run.py doctor/run. Legacy CLI semantics are retained |
| Temporary public GitHub repository | The owner will make it private after the work. Normal Git push and pull only. No GitHub Releases |
| Continuity copies | Push the reviewed main branch at the requested backup points |
| Local Git | Local commits on main are allowed |
| VD workstation | ClineSR runs VD-1 and VD-2 |
| SR SDK | Existing trusted ARMv7 SDKs may be used for fixture compilation if feasible |

## 2026-11-27

- The PM provisionally accepts the workflow controller, run summary, short Skill instructions and demo materials from pre-handover commit 6991426. Full review continues. WP-5 becomes a review and gap-closing package. Record any work started outside an assigned package in CODEX_STATE.md before committing it.
- Local tag v1.5.2 remains on 6991426 and must neither move nor be pushed. The next deliverable is v1.5.3. WP-2 source will identify its collector as 1.5.3-dev.
- Back up through ordinary Git pushes to main. GitHub Releases remain prohibited.

## ClineSR owner rules

1. ClineSR is the Native Server AI. It may download from GitHub but must **never** push, commit or upload anything to GitHub. No prompt may ask it to.
2. ClineSR receives prompts only by the owner's copy-and-paste. Any script or file it needs must be committed to `main` by Codex; ClineSR then downloads it from GitHub.
3. ClineSR's workspace is `<codex-workdir>/Toolchain/Tools/Image-Compatibilty-Skill`, an existing clone of this repository. It must not create any file outside that workspace. Its scratch area is `<workspace>/.local-work/`.
4. `<codex-workdir>/Downloads` exists only on Codex's PC.
5. The owner relays ClineSR results to the PM.
6. ClineSR's clone currently holds two unpushed local documentation commits made by mistake. Nobody should push or replay them. ClineSR uses `git fetch` plus `git show`/`git archive` only, never `pull` or `merge`.

The published VD-1 revision 4.2 incorporates the delegated Addendum A fixes. It requires the canonical WORK path, creates private scratch files and fresh run logs, disables inherited Python bytecode output, and keeps raw selection and tool output local. The downloaded and published hashes are recorded below.

- Downloaded script SHA256 `b851c0937e044009da961257fe3c1a2b78668eeb3d370fb91fccad78a49f9068`
- Published script SHA256 `ee9b0b6c109f67b9dd27bb70bce053b542364cc7a8f27017382be9a6cdb49a1a`

## WP-2 independent evidence

The PM verified `323e0e1` on x86-64 with binutils 2.42 and Python 3.13 (365 run, 28 skipped). The tests confirmed repository library loss and relocation with a missing symbol, AVAILABLE_SET emitted two VERSIONED_SYMBOL_UNAVAILABLE findings and VERSION_NODE_UNAVAILABLE. Missing libc on both sides was only ALSO_UNSATISFIED_IN_BASELINE (UNKNOWN LOW). Plain GCC versus Clang ASan produced CONFOUNDED, an UNKNOWN MEDIUM size observation and an INCOMPATIBLE removed function. Rootfs instrumentation and repository requirement volume remain WP-3 items.

ClineSR independently ran the WP-2 checks on a second Linux host. Python 3.11.18 ran 365 tests (354 passed, 10 skipped, one error) because Bubblewrap 0.6.1 rejects the EROFS `--size` option. Python 3.10 had 15 errors traced to `hashlib.file_digest` in ARM smoke admission. With 1,001 RPMs and 1,501 ELF objects per side, wall time was 148.21 s, peak RSS 504 MB and report size 390.8 MB. OPS-3 passed 200/200 iterations. The two local ClineSR documentation commits were left on that workstation.

## WP-3 Addendum A acceptance

The PM reviewed and accepted `d9aa0803a3465f83b5d93cd2c15706c329b6cf4c`, including the delegated changes to VD-1 revision 4.2. The accepted script SHA256 is `ee9b0b6c109f67b9dd27bb70bce053b542364cc7a8f27017382be9a6cdb49a1a`. WP-3 starts from that documentation-only child of `323e0e1`.

## WP-3 acceptance and VD-1 measurement

The technical PM accepted WP-3 at `853cadc` and `0c40d40`. [Independent PM checks](work-packages/WP-3/PM_REVIEW.md)

ClineSR ran revision 4.2 on 150 common ARM ELF32 package names per side. Baseline GCC was 214 MB, candidate LLVM 191 MB. Both sides contained 243 ELF objects and ran static payload analysis.

| Measurement | v1.5.1 2d43c58 | WP-2 323e0e1 |
| --- | --- | --- |
| Wall time and peak RSS | 54.4 s / 360 MB | 54.3 s / 380 MB |
| Report size | 467.8 MB | 535.6 MB |
| ELF complete, baseline / candidate | 242 / 242 | 243 / 243 |
| Export inventories complete | 228 / 240 | 230 / 242 |
| Unknown exports without reason | 14 / 2 | 13 / 1 |
| Findings / INCOMPATIBLE / UNKNOWN | 13,605 / 4,849 / 7,739 | 14,657 / 4,924 / 8,609 |
| SYMBOL_BINDING_CHANGED, UNKNOWN HIGH | — | 6,939 |
| EXPORT MISSING / CHANGED / ADDED | — | 4,828 / 29,218 / 826 |
| Candidate failures among baseline-satisfied requirements | — | 0 / 14,668 |
| Baseline-unsatisfied requirements | — | 26,198 |
| Comparison validity and ASan counts | — | COMPARABLE, 0 / 0 |

1. **D-WP3b-1** keeps F-10 after the release candidate, subject to the full-repository projection from VD-1 detail.
2. **D-WP3b-2** prioritizes report size. VD data reached about 3.6 MB per sampled RPM. SR reports reached 1.24 GB without a profile and 5.5 GB with partial profiles, with 6.5 GB peak RSS.
3. **D-WP3b-3** freezes removal and binding statuses and severities for WP-3b. All 4,924 confirmed findings lacked a reason code in VD-1, nearly all were removed exports, and none of 14,668 baseline-satisfied sampled requirements broke. WP-4 policy review depends on the ClineSR detail breakdown.
4. **D-WP3b-4** records COMPARABLE and zero observed ASan objects. The two import totals were 40,616 and 40,427. VD-2 owns real ASan positive validation.

## WP-3b acceptance and WP-4 decisions (2026-11-27)

The PM accepted WP-3b at `2633672`, including all 381 tests on the PM host, the published kit revision 5 privacy changes and end-to-end retest, zero missing reason codes and the removal context. The 10,000 Linking target conflicted with retaining individual DT_NEEDED checks. PERF-LINK is P2.

VD-1b measured 324.9 MB at WP-3b on 150 ARM packages per side. The PM projects about 40 minutes and 15.5 GB for 5,693 RPMs per side (about 10.2 GB of inputs each), making RPT-SIZE-3 a VD-2 blocker. The owner confirmed the candidate QuickBuild name contains ASAN but the build uses no ASan. VD-ASAN closes with fixture-only detection evidence.

D-POL-WEAK sends qualifying unreferenced weak C++ removals to UNKNOWN LOW owner review. D-POL-BINDING treats defined GLOBAL and WEAK exports as equivalent under default glibc lookup, with an exception for LD_DYNAMIC_WEAK. UNIQUE to WEAK retains the GNU unique loss risk. [Full VD-1b counts and PM evidence](work-packages/WP-3b/PM_REVIEW.md)

## WP-4 recorded outcomes

The RC implementation at `8b948dd0fa98bf74fbae6dbda04a922b8696d1d5` passed
391 tests on this host with six existing skips. The scale report reached
39.76% of its WP-3b size. The SR run reached 82,992 Linking findings and
59.31% of the original report size. Both SR targets remain open. The
SR output contains 10,011 owner-review rows under D-POL-WEAK. Two other
previously reported export removals are versioned copy relocations.
[WP-4 verification and unresolved gates](work-packages/WP-4/REPORT.md)

## WP-4 RC1 acceptance and VD-1c

The PM accepted RC1 at `da37925`. The PM suite ran 391 tests with 29 tool-dependent skips. The SR Linking and size deviations were accepted for RC1. The native VD measurement determines RPT-SIZE-3. [PM verification](work-packages/WP-4/PM_REVIEW.md)

VD-1c covers 600 packages per side (1.8 GB each) with tool `2633672`:

| Metric | 150 packages | 600 packages | Linear projection to 5,693 |
|---|---:|---:|---:|
| Wall time | 50 s | 223 s | ≈ 35 min |
| Peak RSS | 424 MB | 1,535 MB | **≈ 14 GB** |
| Report | 325 MB | 1,315 MB | **≈ 12.5 GB** |

- **600-package report breakdown:** evidence 318 MB, `symbol-differences.csv` 281 MB, `results.json` 254 MB, manifests 318 MB, `findings.csv` 78 MB, `requirement-findings.csv` 51 MB.
- **Removed exports and binding changes:** 23,251 removed exports, of which 21,380 are weak (92%). 958 are imported somewhere: 658 GLOBAL and 300 WEAK. Binding changes: GLOBAL→WEAK 25,512, UNIQUE→WEAK 729. Also 6 `DEFAULT_VERSION_LOOKUP_LOST`.
- **Export-incomplete objects:** 463 in the baseline and 365 in the candidate.
  - 341 per side are `DUPLICATE_DYNSYM_IDENTITY`. 352 per side are `object_incomplete` with about 12,200 readelf warnings each side.
  - This symmetric group is **unexplained**. It is not split debug files in the PM's x86 reproduction. Kit revision 7 will classify its shape. Do not change classification for it yet.
- **Extraction errors:** `extraction-errors.csv` is 2.3 MB, cause unknown. Revision 7 counts it.

The unexplained symmetric export-inventory group and extraction failures remain under observation.

## WP-4 Addendum B priority update

The PM reports that ClineSR ran `run_suite.sh` on `da3792506c99e2b437957cf883c04480f65a5ace` with Python 3.10.22. The receipt was `run=391 failures=0 errors=0 skips=13` and `SUITE OK`. PORT-310 and the Python 3.10 gate are closed on this RC1 evidence.

The VD-2 server has 94 GB RAM, 72 GB available RAM, 32 cores, and 146 GB free disk. The approximately 14 GB peak RSS projected from VD-1c fits the available memory. The PM lowered MEM-SCALE to P2 and removed it from the RC2 gates. Native peak RSS remains a measurement. RPT-SIZE-3 still needs native report sizing.

B1 kit revision 7 and B3 REV-HEAD remain required and were delivered. RC2 passed the local 392-test suite. The reconciled compact symbol storage reduced the synthetic RSS slope from 1,079.52 to 310.50 KiB per package per side. Larger memory changes are deferred. If native profiling identifies coverage assembly as a bottleneck, evaluate streaming coverage rows with exact JSON, CSV, finding ID, and evidence reconciliation. [Addendum B verification](work-packages/WP-4/ADDENDUM_B_REPORT.md)

## WP-5 Addendum A DUP-CRASH

The PM reported 5,689 common RPMs per side in the RC2 full VD-2 dry run.
After 1,620 seconds at a peak of 9,629 MB RSS, the tool returned exit 2 on
a duplicate required check ID. Evidence, the requirements CSV and the failed
run summary were available. There were no reusable collection manifests.
The local duplicate-export replay reproduced exit 2 before the fix.

DUP-CRASH is P0. Merge duplicate required checks conservatively, isolate an
unexpected coverage unit failure, and checkpoint the collected manifests
before analysis. Internal ValueError after input validation uses exit 3.
[PM instructions](work-packages/WP-5/ADDENDUM_A.md)

## WP-5 RC2 acceptance and VD-2

The PM accepted RC2 `fe5b1b3`, including 392 tests, the pending review headline and kit revision 7. ClineSR independently ran the RC2 suite on Python 3.10.22 with 392 tests, 13 skips, zero errors and zero failures.

The 600-package sample measured 248 seconds, 926 MB peak RSS, and a 620 MB report. There were 1,386 incompatible findings, 21,078 pending owner reviews and zero failures among 51,387 satisfiable requirements. Full repository report size projects to about 5.9 GB. Formal VD-2 uses RC3. The symmetric duplicate-inventory and extraction findings remain under investigation. [Full PM evidence](work-packages/WP-4/PM_REVIEW.md#rc2-acceptance-and-native-vd-evidence)

## WP-5 RC3 delivery

Local DUP-CRASH controls pass at `abce5c5a4ee24da3007164b963ba27daf3825785`.
The full VD dry run still needs ClineSR's independent replay. RC3 adds
byte-identity proof, grouped weak-export decisions and compact reports.
All three report size budgets passed on the reconciled synthetic RPM
fixture. Native volume and duplicate-origin data remain pending. [WP-5 report](work-packages/WP-5/REPORT.md)

## WP-5 RC3 acceptance and first complete native full-repository run

The PM verified and accepted v1.5.3-rc3 at
`5c47feffd45815db0660a1d2b22376af5d3b408e`. On ClineSR with Python 3.10.22,
the suite receipt reports 401 tests run and zero failures.

This was the first complete full-repository VD run. Each side contained
5,689 common RPMs. Exit was 1 after 2,111 seconds with 9,800 MB peak RSS.
The complete report measured 2,674,646,899 bytes. The result closes
**RPT-SIZE-4** and **DUP-CRASH** on native data. The report is within the
3 GB target and the comparison reached a compatibility verdict.

The native run summary reported 610,656 satisfied consumer requirements
and zero failed. Incompatible findings included 19,022 `EXPORT_REMOVED`
and 1,257 `DEFAULT_VERSION_LOOKUP_LOST`. Owner review covers 146,072 weak
C++ removals in 698 groups. The duplicate-identity triage input is 343
objects per side, as reported by the PM.

KIT-9 is a separate P1 defect in the offline measurement kit. Revision 8
stopped in both readers without a Python traceback in the private logs.
Its whole-report and whole-manifest loads are consistent with memory
pressure. The native process termination cause is unconfirmed. The updated
revision 9 reads the aggregate receipt, streams detail inputs and reports
name-free triage. [Kit verification](clinesr/VD-1_PROMPT.md#revision-9-full-repository-triage)


## RC4 P0 ART-INTEGRITY

The PM reported a full-length RC3 baseline gzip manifest (115 MB) that
failed a CRC check at the completed native run. Kit revision 9 stopped
on the artifact. The original native file was unavailable for local
inspection. A one-byte CRC change in a synthetic report reproduced the
failure and RC3 classified it as input error, exit 2.

RC4 verifies durable gzip publication and records per-artifact SHA-256 and
lengths. Persistent write corruption or corruption in a reused report
returns exit 3 with the artifact kind. Kit revision 10 reports corruption
and continues reading healthy sections. [Reproduction and verification](work-packages/WP-5/RC4_ARTIFACT_INTEGRITY.md)

## WP-6 Step 0 and native RC4 acceptance

The PM accepted `d7a5436840f88e4ac35420d2393b67e36cc25a3b`. The suite
passed, a flipped baseline gzip byte produced exit 3 with
`ARTIFACT_INTEGRITY_FAILED: baseline_manifest`, and kit 10 reported
`unreadable baseline_manifest BadGzipFile` while completing the other
sections. The report included `artifact_integrity`.

The full native run covered 5,689 common RPMs per side. It completed with
exit 1 in 1,951.7 s at 9,776 MB peak RSS, producing 2,689,105,182 bytes.
Both manifests, the coverage sidecar and all 49,155 evidence files passed
integrity checks. Finding counts matched RC3. ClineSR Python 3.10.22 ran
407 tests with zero failures. ART-INTEGRITY closes on native evidence.

For the original RC3 artifact the complete deflate stream decoded to
1,266,758,719 bytes, matching the recorded length. Its computed CRC was
`0x2963c9a3` and the stored CRC was `0x1098398d`. The PM could not
reproduce the failure and considers a transient host fault most likely.
RC4's write verification is the mitigation.

Native triage found 19,022 `EXPORT_REMOVED` findings across 1,584 objects
and 1,084 packages. The top 50 objects held 57%. The rows below are
mutually exclusive, in attribution order.

| Bucket | Findings |
| --- | ---: |
| Test paths | 9,319, of which 9,301 were in executables |
| Versioned shared-library exports | 1,232, including 1,045 in one object that lost versioning |
| GNU unique C++ without observed importers | 1,683 |
| Executable exports without observed importers | 2,310 |
| Executable exports with observed importers | 556 |
| Shared-library global C++ typeinfo, typeinfo name, vtable, guard or template without importers | 2,482 |
| Shared-library global C or other without importers | 1,050 |
| Shared-library weak C or imported exports | 390 |

The 1,257 `DEFAULT_VERSION_LOOKUP_LOST` findings covered 13 objects and 10
packages. The top ten objects held 99.4%, and 126 findings were in test
paths. Each side had 343 duplicate-identity objects, of which 341 were
import+import and two export+export. There were about 12,200 readelf
diagnostics per side for local symbols beyond dynsym sh_info. Bytes differed
across the builds for 342 duplicate-identity objects per side.

The owner decided on November 30 to report test binaries outside gating
and route unimported GNU unique C++ and executable removals to owner
review. The PM approved the bounded import-duplicate exception.
[Work package](work-packages/WP-6/PROMPT.md)

## WP-7 native RC5 acceptance and duplicate-import follow-up

The PM verified and accepted v1.5.3-rc5 (`8c627ec`). The full ClineSR
run completed with exit 1 in 1,886 s at 9,620 MB peak RSS and produced a
2.61 GB report. On ClineSR, Python 3.10.22 ran 414 tests with zero failures.

| Native RC5 observation | Count |
| --- | ---: |
| INCOMPATIBLE | 6,889 |
| `EXPORT_REMOVED` | 5,756 |
| `DEFAULT_VERSION_LOOKUP_LOST` | 1,131 |
| `DATA_SIZE_DECREASED` | 1 |
| `VERSION_DEFINITION_REMOVED` | 1 |
| Review symbols | 87,725 |
| Review groups | 756 |
| `WEAK_CXX` review symbols | 83,779 |
| `UNIQUE_CXX` review symbols | 1,683 |
| `EXECUTABLE_EXPORT` review symbols | 2,263 |
| Test-scope objects | 1,166 |

`informational_inventory_diagnostics` was empty. Each side still had
343 duplicate-dynsym objects, with 341 import+import and two export+export.
The previous kit observed about 12,200 local-symbol-beyond-`sh_info`
warning lines per side and a small number of section metadata and other
diagnostics on other objects. Warning-line counts cannot identify which
RC5 condition failed for each object. WP-7 is P2 and keeps the RC5
decision in force while Kit 12 collects the native blocker counts.
[Replay procedure](work-packages/WP-7/DUP_IMPORT_DIAGNOSTICS.md)

### Native Kit 12 results and D-LOCAL-ROWS (RC6)

Kit revision 12 read the saved native RC5 report collected with GNU
Binutils for Ubuntu 2.38. Results were identical per side. All 343
objects were blocked. For 341 the only blocker was `ROWS_INCONSISTENT`
with `UNNAMED_NONZERO_LOCAL_ROW`. Two had
`DUPLICATE_DEFINED_ENTRY+SH_INFO_WARNING_MISSING`. There were no unmatched
warning templates.

The PM approved treating nameless LOCAL SECTION or NOTYPE rows with a
valid defined section index as relocation anchors. RC6 exempts those
rows from interface-name checks, keeps physical table reconciliation
and records the anchor count. The import-only exception can apply when
all its remaining checks pass. Export+export remains UNKNOWN. The Kit 12
native breakdown did not retain the unnamed rows' section indices, so
the actual RC6 applied count still needs native verification.

## WP-8 Step 0 and native RC6 acceptance

The PM accepted v1.5.3-rc6 (`7d5259dbcfd189497e850c926d78c499a4af755e`).
The suite passed, production changes were limited to the ELF collector
and two report modules, and Kit 13's SHA-256 matched
`e5e5d5026efdb04c095a440e5d6f8afa6e3ca5176c9af003e36966978e2ac5b3`.
The full ClineSR run used 5,689 common RPMs per side.

| Native RC6 measure | Result |
| --- | --- |
| Python 3.10.22 suite | 415 run, 0 failures, 0 errors, 13 skips |
| Run | Exit 1, 1,826.6 s, 9,620 MB peak RSS, 2,609,116,499 report bytes |
| Integrity | Both manifests, coverage sidecar and all 49,155 evidence files passed |
| INCOMPATIBLE | 6,889, unchanged from RC5 |
| Incompatible reasons | 5,756 `EXPORT_REMOVED`, 1,131 `DEFAULT_VERSION_LOOKUP_LOST`, 2 others |
| Failed requirements | 0 |
| Pending review | 87,725 symbols in 756 groups, with 83,779 `WEAK_CXX`, 1,683 `UNIQUE_CXX`, 2,263 `EXECUTABLE_EXPORT` |
| Test scope | 1,166 objects |

Kit 13 counted zero `local_anchor_rows` on either side. All 341
import+import objects per side still had `ROWS_INCONSISTENT` because
each contained unnamed nonzero LOCAL `UND` rows. Kit 13 reported no
numeric-section anchor shape, other unnamed LOCAL shape, index,
count or field mismatch on these objects. The PM's RC6 design
targeted a different row shape. The RC6 anchor rule remains valid
and tested. Both export+export objects per side stayed blocked.

The PM approved D-LOCAL-UND for structurally valid nameless LOCAL
`UND` rows beyond index zero. The loader looks up named GLOBAL,
WEAK or GNU unique definitions. These placeholders supply neither
a definition nor a named import, so they cannot hide a removed
export or an unsatisfied import. A linker can leave such a slot
after localizing a previously allocated dynamic symbol, for example
through a version script or hidden visibility. The observed readelf
`sh_info` warning is consistent with that shape. The diagnosis
establishes the row shape and leaves the exact linker transformation
unverified. [WP-8 specification](work-packages/WP-8/PROMPT.md)

## Native RC7 acceptance (final release candidate)

The PM accepted v1.5.3-rc7 (`e336c6b1f396bab653dd34a60e9690d2fe0637be`)
after the full native comparison measured with Kit revision 14.

| Native RC7 measure | Result |
| --- | --- |
| Python 3.10.22 suite | 417 run, 0 failures, 13 skips |
| Full comparison | Exit 1, 1,892.2 s, 9,629 MB peak RSS, 2,599,057,351 report bytes |
| Artifact integrity | All checks passed |
| D-LOCAL-UND | The import-only duplicate exception applied to 341 objects per side. The two export+export objects per side stayed blocked. |
| Placeholder rows | 5,905 baseline and 5,903 candidate across 351 objects per side |
| Export coverage | Baseline 94.21% → 99.21%, candidate 94.41% → 99.41% |
| readelf extraction errors | 718 → 36 |
| INCOMPATIBLE | 6,889 → 6,901 |
| `EXPORT_REMOVED` | 5,756 → 5,768, with 12 additional unimported GLOBAL C++ removals in three more objects |
| Requirements | 613,707 satisfied, 0 failed |
| Pending review | Unchanged at 87,725 symbols in 756 groups |

`D-DUP-IMPORT` and `D-LOCAL-UND` are closed on native RC7 evidence.
Kit 14 has a known cosmetic issue. Its `export_incomplete` line still
counts the informational objects under shape `OTHER`. The tool's
`export_incomplete_by_reason` is correct. The kit display issue
remains open.

## WP-9 decisions for v1.6.0-rc1

| Decision | Scope |
| --- | --- |
| D-RES-SEP | An ELF size increase measures resource use. It contributes no compatibility finding and can fail CI only through an explicitly enabled resource budget gate. The legacy performance settings map to the object growth budget. |
| D-RES-REPORT | Retain ELF section and load-segment size observations, RPM header sizes and known partition sizes. Report both sides, deltas, scope and optional budgets. Preserve missing measurements on manifest reuse. |
| D-PKG-FIELDS | Preserve RPM weak dependencies and hashes and interpreter identities for scriptlets and triggers. Report their changes without executing scripts. Missing historical fields limit coverage. |
| D-RT-SUMMARY | Summarize compiler-runtime DT_NEEDED families and transitions. Flag mixed runtime families only in a verified provider closure. Missing closure evidence limits coverage. |

RC7 remains the final 1.5.3 release candidate for the Dec 10 decision.
The existing HQ package and RC7 commit remain the reference for that
decision. [WP-9 specification](work-packages/WP-9/PROMPT.md)

### D-RES-TOTALS (v1.6.0-rc3)

The native RC2 run compared 5,689 RPMs per side and matched RC7's
compatibility results. Around 15 objects per side had readelf errors.
One missing measurement erased the aggregate for each load and section
metric even when other objects had valid values.

- Sum measured bytes per side and report `measured_objects` and
  `unmeasured_objects` beside each metric. A populated side with zero
  measurements remains unrecorded.
- `delta` remains readable by Kit 15 and equals `paired_delta`, the
  sum of changes across pairs measured on both sides. `paired_objects`
  records the number of contributing pairs. Sum measured additions and
  removals separately in `added_bytes` and `removed_bytes`.
- Apply the same accounting to scope, ownership and directory
  aggregates and to RPM size totals. Pairs that change groups retain
  their per-side measurements. A move is not a physical addition or removal.
  Parallel RPM versions pair by unique exact identity. A single
  name/architecture pair can represent an upgrade.
- Growth budgets and rankings use matched measurements plus measured
  additions and removals. Missing measurements on a present peer
  contribute no growth.

## Native v1.6.0-rc3 acceptance

The PM accepted native RC3 (`984aebd961c21b9d0b593ca8bf6e9c53608227f3`)
with Kit 15 and a passing 424-test suite. The full run took 1,910.3 s
at 9,650 MB peak RSS.

The compatibility decision matched RC7. There were 6,901 INCOMPATIBLE
Findings and zero failed requirements. Review remained at 756 groups
and 87,725 symbols. The seven additional UNKNOWN Findings were all
`SCRIPTLET_CHANGED`.

| Compiler-runtime metric | Native RC3 result |
| --- | --- |
| `libstdcxx` dependent objects | 3,558 → 3,613 |
| `libcxx` dependent objects | 37 → 37 |
| Mixed C++ runtime | 0 |
| Mixed unwinder | 0 |

| Runtime ELF metric | Paired delta (bytes) |
| --- | ---: |
| `text` | −57,954,052 |
| `rodata` | −10,296,841 |
| `load_mem_bytes` | −58,984,912 |
| `eh` | +8,618,614 |
| `symtab` | +39,532,796 |
| `other` | +14,955,793 |
| `file_bytes` | −3,849,452 |

**Open.** Package installed size grew by 610,959,380 bytes (+3.4%).
The `rpm_bytes` total decreased by 135,328,570 bytes. The corrected
repository breakdown follows in the RC4 PM acceptance record.

**Fixed.** RC1 had two suite errors when readelf results lacked
`stderr_truncated`. RC2 fixed the lookup. RC2 also produced null
aggregate load and section totals when some individual measurements
were missing. RC3 fixed this under `D-RES-TOTALS`, and the native run
returned numeric totals.

### D-RES-CSV (v1.6.0-rc4)

Serialize Python integers and floats directly as CSV numbers. Keep the
existing formula guard for text, including numeric-looking strings.
RC3 applied the guard after stringifying all values, which caused
negative resource deltas to be read as text. The v2 breakdown script
can also read guarded negative values from older reports.

The native RC3 breakdown measured net installed growth of 611 MB.
One package contributed 567 MB with no change in ELF file bytes.
The `-devel` and `-static` categories grew by 155 MB and 90 MB,
respectively, in non-ELF content.

## v1.6.0-rc4 PM acceptance and corrected native RC3 size breakdown

The PM accepted RC4 (`a072a926118cee1b4e66a6ca72e06c3cbcd2cbbe`)
with the 426-test suite passing.

The corrected native RC3 repository breakdown measured **+611.0 MB**
net installed growth. Three build-only packages accounted for +813 MB:
one image-build bootstrap tool, one `-devel` package and one `-static`
package. The remaining 5,686 packages shrank by about 202 MB net.
Of those, 2,300 shrank, 1,457 grew and 1,929 were unchanged.

Repository installed size sums sizes across the compared package
repositories. The next measurement will use the image `.packages`
lists to split growth by image membership and establish the
image-scope package delta.

## D-IMG-PAIR-V2

Image-pair comparisons read each build's product repository index
at `repos/product/<arch>/packages/`, including the `armv7l/` and
`noarch/` subfolders. The script uses the build's own base repository
when the build data identifies one. Otherwise it uses the shared `latest`
repository and flags the fallback. Only packages listed in the image's
`.packages` list enter the comparison.

Version 1 missed the `armv7l/` and `noarch/` subfolders.

## WP-10 image validation decisions

- D-IMG-AVAILSET applies available-set requirements and compiler-runtime closure analysis when path-based loader configuration is absent.
- D-KMOD-CRC compares module version magic and imported CRCs offline. A difference requires review of kernel and module build pairing.
- D-SAME-CONTENT collects identical ELF bytes once per side and retains each path and its evidence. Investigate the repeated incomplete object before changing its classification.
- D-VERSION-HEADER keeps the distributed skill title synchronized with VERSION and preserves the archived HQ package.

## PM acceptance WP-10 (rc5)

The PM accepted the functional scope of package d09b176715be7e9dc65b18c81336cf40f0b13913
on main 98c45ed. The PM suite ran 433 tests successfully. All three system
comparisons had zero failed requirements across measured kinds and zero mixed
closures. Module CRC counts reproduced. Export coverage reached about 99.7%.
The PM accepted the headed replay.

Two conditions carry into rc6. D-SAME-CONTENT-MEM requires a measured
explanation for peak RSS growth and a four-pair ceiling of 115% of rc4 with
identical findings. Addendum A requires D-TWO-ANSWERS (separate prebuilt and
candidate verdicts), D-COVERAGE-TWO-WAYS (paths and content), D-BOOT-SCOPE
(partition-specific evidence) and D-PROVENANCE (tool, input and configuration
identities and execution environment). WP-11 targets rc7 after both gates pass.

## WP-11, release target 1.6.0-rc7

- D-PREP-PLAN. Inventory both release sources before extraction, including one-sided profiles, checksum evidence, partition capability, required tools and the available space.
- D-PREP-RESUME. Record the verified inputs and outputs of archive, partition, filesystem and inventory stages. A changed or damaged stage invalidates its successors.
- D-BATCH. Compare pairs serially by default. Preserve each failure and expose the outcomes, outstanding checks, scope and provenance in one index.
- D-REVIEW-PRIORITY. Preserve owner decisions and the full queue. Prioritize public interfaces, distinguishing lost names from demonstrated alternative encodings with the same demangled name.
- D-STATUS-WORDING. Track the completion of report writing separately from the coverage of compatibility checks.

The SR set previously required manual pairing and indexing. Missing archives, storage stalls, device restrictions and limited scratch space affected preparation. Five partial coverage labels obscured report completion. The largest queue held 36,002 symbols in 494 groups.

## WP-12 HQ delivery candidate

- D-HQ-BUILDER. Build the HQ distribution from a pinned Git tree with a reproducible archive, verified examples, cleaning rules, disclosure guards and fresh-install acceptance. Earlier HQ candidates were assembled manually.
- D-HQ-V160. Prepare a guide and nine synthetic demonstrations covering the current candidate for the December 10 decision. Keep the engine and version frozen during native validation. Final release requires a separate PM instruction.
- PM correction before acceptance. The staging-only loopback substitution in the first candidate was not PM-approved. Remove that substitution. Compare the complete shipped script inventory and bytes against the build commit. Apply the published loopback and unspecified-address exceptions to the disclosure scan. Synthetic address fixtures use loopback endpoints in the source tests themselves.

## Native v1.6.0-rc7 acceptance and the installed image pair

PM reports kit 15 and 446 tests OK on Python 3.10. The full comparison covered 5,689 RPMs per side. Findings matched earlier runs, with 6,901 INCOMPATIBLE, zero failed requirements and 756 review groups. Peak RSS fell from 9,650 MB to 6,024.7 MB. Wall time was 1,970.6 s. Provenance and COMPLETE report status were present.

The image-pair v2 comparison restricted the input by installed-package lists and selected 2,348 / 2,346 RPMs. The 5,287 INCOMPATIBLE observations comprise 4,195 EXPORT_REMOVED, 1,091 DEFAULT_VERSION_LOOKUP_LOST and one VERSION_DEFINITION_REMOVED. Of these, 172 had observed baseline importers. The review queue contained 504 groups and 69,001 symbols. Candidate self-consistency counted 0 failed, 592,753 satisfied and 15,536 unknown. Paired installed size fell by 29.2 MB, text by 38.9 MB and load memory by 38.3 MB. Mixed runtimes counted zero.

Both sides used the shared-latest base fallback and the builds were two months apart. The negative missing-package counters (−5 / −4) indicate possible excess selections during normalization. Reconcile list membership in image-pair v3.

D-VERDICT-RENDER. Present both existing verdicts as readable answers in human-facing reports. Preserve the underlying fields, status values and counting rules.

## Owner decision on GitHub access

Use ordinary `git push` and `git pull` on `main` only. Read-only `git fetch` is permitted. The owner prohibits tags, GitHub Releases, GitHub Actions, workflow runs and dispatches, the GitHub CLI and GitHub API calls. Run compilation, regression tests and whitespace checks locally before pushing.

PM accepted the corrected v1.6.0-rc7 HQ candidate with SHA-256 `f77d79990cf6791e0b3d85486f46afb8446924f9cf8c66a3c77cad517adce319`. All 76 shipped scripts matched Git byte for byte. The work-package disclosure gate passed for non-test files, and the guide listed standard EROFS extraction as Preview.

## HQ verification and rc9 rendering

The PM verified the rc8 candidate digest, all 76 shipped scripts, disclosure checks, the 433-test package suite and all nine demo scenarios. The restored repository contained 147 commits on its sole branch at `1317bb7`.

For rc9, present the compiler-runtime counts and closure coverage separately for each side and label the evidence scope. Keep machine-readable records and explicitly labelled original evidence available. Exercise all demo-generated Markdown reports as a package acceptance check.

## PM authorized 1.6.0

The PM verified the rc9 HQ candidate and authorized version 1.6.0. Build the final HQ archive twice from a pinned commit and require byte identity, internal checksums, shipped-script equality, disclosure guards, the unpacked test suite, nine demos and T-MARKDOWN-CLEAN. Preserve the earlier archives.

## WP-13 maintenance decisions

D-MANGLE-LOOSE. Preserve exact demangled matching and label it exact. Permit a separate template_args observation after removing only the function's own balanced template arguments. Retain overload parameter types, qualified class identity and qualifiers. These observations change review evidence and priority only.

D-STATIC-EXEC. A demonstrated static ET_EXEC without interpreter, dynamic segment, dynamic section, needed libraries or dynamic symbol table has no applicable dynamic exports. Preserve the object and its static role in detail output. Missing collection evidence cannot establish this classification.

D-SELF-WORDING. When no candidate requirement has failed and some remain unresolved, begin the human answer with No failures found and state the unresolved count and coverage. Machine-readable status values retain their existing meaning.

WP-13 real validation used the retained LLVM 22.1.8 demangler after older GNU tools left a constrained candidate encoded. Exact matching remains first. The designated finding gained a MANGLING_CHANGED observation with replacement evidence and match exact because that demangler produced equal signatures. The requested template_args-specific expectation remains a validation qualification. Strict Finding identity was verified against a 1.6.0 --reuse control; the pre-existing difference between collection and reuse is itemized in the maintenance report.

## D-DEMANGLER

PM verified the first 1.6.1 candidate checksums, shipped scripts, installed tests, demos and static-executable coverage. The reuse-to-reuse CSV comparison is accepted. The candidate remains pending acceptance.

Prefer llvm-cxxfilt, then its numbered variants in descending version order, then c++filt. Preserve explicit configuration overrides. Record the selected executable and version with review-priority observations and run provenance. Count unchanged candidate and removed names and warn that mangling-change coverage is incomplete when names remain encoded. Verify both forced tool selections on the retained system manifests.

## PM acceptance of 1.6.1

PM accepted main `fc95b6899dbb2117c200d6423a20237801ca35d6` and archive SHA-256 `b38f3d4b4613d3e30cd16677bca8a1a9ae5d21e46f553e1a32cbb01963cb0eb5`. Package checksums, script identity, the 444-test installed suite and four demangler tests passed. The synthetic real-tool check verified automatic LLVM selection, the GNU 2.42 partial-coverage warning and forced LLVM decoding. Full evidence is recorded in work-packages/WP-13/PM_ACCEPTANCE.md. Per-name fallback and shared weak-review demangling are deferred to v1.7 in ISSUE_REGISTER.md.

## WP-14 snapshot directory input

D-SNAPSHOT-OPT-IN. Snapshot URLs explicitly authorize plan/batch network reads. Journal every request and retain snapshot identities and checksums in report provenance.
D-SNAPSHOT-HOST. Default to the public snapshot host, rewrite its HTTP links to verified HTTPS, refuse cross-host redirects, honor credential-free environment proxies and use standard-library urllib.
D-SNAPSHOT-DISCOVERY. Use the standard-profile listing for names, required SHA256SUMS for exact archive identity, optional manifest metadata and HEAD for exact archive bytes.
D-SNAPSHOT-PAIRING. Pair exact profile names and retain explicit one-sided, absent-archive, checksum, unsafe-name and HTTP outcomes. Support profile selection and one-side inventory.
D-SNAPSHOT-PLAN. Fetch metadata and archive headers only. Report exact inventory, paired download, cache and free-space bytes. Optional package-list counts are deferred.
D-SNAPSHOT-DOWNLOAD. Download serially into content-addressed storage with validators, bounded retries, interruption-safe partials, checksum verification and isolated pair failures.
D-SNAPSHOT-HANDOFF. Export ordinary sources and use existing release planning, preparation and reporting after download verification.
D-SNAPSHOT-SCOPE. Preserve the existing coverage boundaries for boot, FAT and HAL content. Trusted vendor filesystem extraction remains a separate future task.

## WP-14 real snapshot acceptance

The specified public snapshot roots produced five exact paired profiles and one candidate NO_ARCHIVE. The metadata-only plan logged 37 requests, including 12 archive HEAD requests and no archive GET. Paired archives totaled 2,509,243,603 bytes. One interrupted transfer retained 1,048,576 bytes and resumed with Range/If-Range and HTTP 206; all ten archives passed SHA-256 verification. Subsequent cache runs downloaded zero bytes. The unchanged-code resume skipped all 35 stages and preserved all 25 checked report-file digests.

The three system comparisons matched the accepted 1.6.1 GNU-demangler validation in incompatible reasons, review groups, symbols, tiers, export coverage and candidate requirement counts. The two boot comparisons retained BOOT_PACKAGE and NOT_EXECUTED user-space self-consistency. The snapshot batch exits 3 for the expected missing archive while retaining all five completed comparisons. Source regression: 471 run, 458 PASS, 13 optional-tool/fixture SKIP, zero failures or errors. Count-only evidence is committed under work-packages/WP-14; images and complete reports stay local.

VERSION is 1.7.0-rc1. No HQ archive is built for this candidate. The vendor trusted EROFS/VDFS extractor work previously numbered WP-14 is explicitly renumbered WP-15 and remains outside this delivery.

## PM acceptance of WP-14 and revised WP-13b

PM accepted 1.7.0-rc1 at 22c3a97: 471 source tests with no failures, metadata-only planning, interrupted transfer/resume, cache reuse and the 1.6.1 comparison. Exit 3 for NO_ARCHIVE is accepted. The revised hardening package supersedes the earlier numbering and targets 1.7.0-rc2 on main. No final 1.7.0 version commit is authorized yet.

D-EXTERNAL-HARDENING. Reproduce each review item before changing its production implementation. Keep compatibility findings and broad coverage distinct from requested-work completion. Retain legacy inline integrity ledgers, while new summaries reference a verified external ledger. Isolate pair exceptions and preserve final indexes, strictly bound remote bodies and archive metadata/listings, authenticate the loopback browser and remove current-tree personal paths without rewriting history. No-config import was already lazy, but the subsequent full JSON-config probe reproduced an unconditional YAML parser dependency. JSON configuration now uses the standard-library parser; only YAML configuration imports PyYAML. Retain the blocked-import plan/batch regression.

C1 real-data qualification. All three system-image pairs have zero runtime Header targets and zero collected declarations on both sides, while the legacy global header completeness flag is false. That flag also reflects unrelated collection limitations and cannot establish that a Header task is applicable. Use observed scoped Header paths (or collected headers) to determine applicability. Zero targets with complete scoped path inventory are NOT_APPLICABLE; observed but failed Header targets remain PARTIAL. Preserve the original completeness flags and all ABI/API findings. The intermediate over-conservative completion result is retained as a negative control before the corrected real replay.

## Revised WP-13b candidate implementation and observed acceptance

VERSION remains 1.7.0-rc2. All 18 review items are reproduced and documented with retained controls and fix commits in work-packages/WP-13b/FINDINGS.md. Final current-tree regression: 490 run, 477 PASS, 13 optional SKIP, zero failures/errors. Each independently built unpacked candidate ran 475 tests, 462 PASS and the same 13 skips; eight repository HQ-builder tests passed. Both builds passed all nine demos, Markdown cleanliness, internal anchors, checksums, disclosure guards and byte-equality of all 79 shipped scripts. Archive SHA-256 is d5dfd2a71480b16e514875e627eaca9c9e9311e2dfe9e123533bdcde2ec5194d, 492,670 bytes, pinned to acff767f211d8d90136a51f3ba6124b7a971200c.

Real snapshot validation completed five comparisons with unchanged compatibility verdicts, review tiers, export coverage and boot counters. All-profile exit 3 reflects the accepted NO_ARCHIVE; five pairable profiles exit 1, with all 35 stages verified and skipped on resume. Ten cached archives were reused and zero archive bytes downloaded. Separate legacy-manifest replays reduced the three summaries from 3,473,831 / 1,442,651 / 2,554,178 bytes to 43,848 / 43,442 / 43,422 bytes, preserving the selected findings, review and coverage counts. All 24,954 indexed artifacts verified with zero failures. Historical input hashes and legacy integrity families were independently rechecked after replay; no originals changed.

The C1 requested-work list and its zero-Header-target qualification are explicit candidate policy for PM review, not a promotion of UNKNOWN compatibility evidence. Failed applicable collectors, failed observed Headers, recorded incomplete loader profiles, strict mode and minimum-coverage requirements remain blocking. REPORT-PAGING and the remaining F-16 cache-trust issue remain backlog. Historical raw review evidence is preserved in verified local backup and Git history; current-tree personal paths have been removed without rewriting history. No target Runtime execution or final 1.7.0 version commit is part of this work.

## PM acceptance of 1.7.0-rc2 and authorization of 1.7.0

PM accepted main 7535f52 and archive d5dfd2a71480b16e514875e627eaca9c9e9311e2dfe9e123533bdcde2ec5194d after verifying checksums, unchanged script bytes, zero unpacked-suite failures, demos, publication checks and the A1-F5 review table. The C1 NOT_REQUESTED list is accepted. The owner authorizes version 1.7.0 with version/status documentation updates only, two byte-identical HQ builds and repeated installed-package acceptance. No production logic or tests change. Detailed PM checks and measured release-package evidence are recorded in work-packages/WP-13b/PM_ACCEPTANCE.md. Keep older package folders unchanged and use only ordinary main push, without tags or external release operations.

## 1.7.0 reproducible HQ delivery

The PM-authorized release source is fb7e4f58ec9647ef5253f82729e1fc1f134cb753. Two independent HQ builds are byte-identical: SHA-256 8fcabdbab18a069ac348a5c537fb97775837ee47fc5678a0f19ae0f4379be61e, 492,653 bytes. Each unpacked build passed 475 tests (462 PASS, 13 optional SKIP, zero failures/errors), all nine demos and Markdown cleanliness on ten generated reports. Independent verification passed all 174 internal checksums, all 79 script blobs, anchors and disclosure controls; earlier tracked package hashes remain unchanged. Source regression passed 490 tests (477 PASS, 13 SKIP); all eight HQ builder tests passed. Compileall and publication/whitespace checks passed. The current archive and checksum are in hq-package/v1.7.0/, and the PM checks and release evidence are in work-packages/WP-13b/PM_ACCEPTANCE.md. Production scripts and tests retain their accepted rc2 bytes. Publish through ordinary main push only.

## Final development — shared demangler fallback

MANGLE-FALLBACK and REVIEW-DEMANGLER: keep primary selection/overrides and retry only still-encoded names with the other available implementation. Preserve successful primary observations if the fallback fails. Record both tools, per-pass counts and residual coverage; the review CSV uses the same decoder. Four new synthetic counterexamples failed before the change; the four new and four existing demangler tests pass after the change. No status, reason-code or Finding-ID grading is changed. The cached real review-tier comparison remains an acceptance obligation, not an assumed invariant.

## Agent-drill handoff and bounded presentation

The PM reports a real agent drill with 1.7.0: comparison results equal the earlier baseline, wall time 640 seconds and compact summary 47,993 bytes. This is drill evidence, not closure of the remaining agent acceptance.

F-23 presentation and Part G: bound/control-strip image strings in compact JSON and Markdown, mark them as untrusted data, and preserve original Findings/IDs/CSV/manifests/Evidence. Add count-only incompatible-reason/importer and review-kind headlines and requested partial-check reason counts. Empty Header targets with complete path evidence remain NOT_APPLICABLE. The server-specific Header reason is pending PM evidence and is not invented locally.

Workflow run and local/snapshot batch now persist atomic exit/end-state/wall-time receipts bound to the compact summary. Keep output ownership separate from completion and coordinate concurrent writers; allow only a validated log-only new run directory. Synthetic detached-terminal, failure/partial, stale-receipt and batch cases plus existing hardening/workflow regressions passed: 38 run, zero failures/errors. Device-consent instructions are explicit, but F-18 stays unclosed until the config-only legacy route receives its separate authorization-file gate and regression proof.

## Agent-drill reason and population follow-up

G6: incomplete collector views carry nonempty reason text and reason-code counts. Readelf export-gap path counts are labeled separately from collector error counts. Raw collector and parser evidence remains intact.

G7: RUNTIME_ROOTFS lexical Header completion is NOT_REQUESTED by default; incidental Header files are informational counts. analysis.header_checks=true or an explicit semantic request enables the obligation. Proven empty requested inputs remain NOT_APPLICABLE. Existing lexical observations are retained; this changes the requested-work policy, not their original grading. The existing failed-Header control now explicitly requests the check.

G8: retain the legacy all-removal importer counter, label its population (excluding default-lookup duplicates), and display the confirmed non-test prebuilt-risk subset separately. Shared selection preserves the existing verdict policy. The server's 203 versus 202 is not forced into equality or attributed to an invented Finding. G9 parser changes remain prohibited pending structural evidence; the supplied aggregate gaps are retained in the addendum. G10 requires both system-only and assembled requirement distributions in the native kit. The three new counterexamples and existing hardening, execution-integrity and verdict regressions passed: 44 tests, zero failures/errors.

## Trusted extraction primitives

D-TRUSTED-EXTRACTOR: opt-in host-ELF admission precedes version, listing and extraction. A read-only bootstrap, fresh proc/device namespace, dropped capabilities and one private writable bind confine the extractor. VDFS receives a space-checked reflink/copy; the original stays unchanged. Listing, live and final limits are independent. Original ownership needs input-bound metadata; extracted host ownership is not proof. Eight synthetic admission, confinement, copy, limit, timeout and metadata tests pass. Assembly and native validation remain separate obligations; no vendor-image success is inferred.

## Scoped assembly and Runtime authorization

D-VD-ASSEMBLY: validated GPT ranges and bounded XZ decoding feed separate partition extractions. Select the system partition explicitly; exact fstab/mount-unit identities or an explicit layout define mounts. UNMAPPED and failed partitions stay recorded and cannot establish complete-rootfs absence. Overlay/calibration roles require explicit layout consent. Retain raw EROFS flags and let only the admitted trusted tool handle its supported features; builtin refusal rules remain unchanged. Preserve per-entry mode/ownership availability independently from security attributes. Original TAR identity survives nested-container assembly and partial failure. Guard bootstrap/output overlap and confined hardlinks before mutation.

F-18: the legacy matrix now requires an owner-provided private authorization file pinning exact environment, artifact, companion and argv identities. Config flags alone never dispatch the Controller. Existing frozen/SDB enrollment gates remain intact. Conversation confirmation remains mandatory and cannot be inferred from a file; agents must not create consent. Regression fixtures explicitly create synthetic allowlists before simulated Controller calls. No target binary is executed.

The intermediate full suite passed 525 tests (512 PASS, 13 optional SKIP, zero failures/errors). Additional adjacent extraction controls and final packaging/version checks remain to run after the source freeze. Readelf/parser grading is unchanged; the new server structural evidence remains pending.

## Offline native validation kit

Part F/G10: publish the count-only wrapper at clinesr/wp15_vd_validate.sh, also shipped byte-identically in the Skill. The wrapper SHA256 is 4c2197b1f54ade1d0ecd29a1b27ebf7164fd12e028facf4d0ca755202a929dba. It accepts the existing trusted bootstraps, image folders and extracted candidate; outputs are confined below the declared workspace's private local-work directory. Host-ELF admission and network/write confinement apply. Reports compare explicit system-only and assembled scopes and print requirement by_kind/by_reason, including the baseline-unsatisfied counter, alongside other count-only metrics. It never executes image binaries.

Real host synthetic extraction proved both scopes, the additional data-partition provider effect, immutable inputs and verified reuse. Negative controls reject outside/symlink work paths and changed identities. Resume binds full engine configuration, tool version/scripts, bootstrap, source, assembled root and retained partition trees/metadata; reject changes before overwriting configuration. The two actual kit tests plus 17 trusted-extraction controls passed (19 tests, zero failures/errors). This is synthetic host integration, not native VD acceptance. Final source/package suites and cached SR reconciliation remain the release-candidate gates.

## G9 structural decisions supplied by PM

D-OS-BINDING: normalize multi-token OS/processor bindings; numeric 10 follows GNU_UNIQUE policy, other values retain unknown semantics. D-COPY-VERSION: required-version defined symbols follow one import/copy path independent of binding and retain the requirement-file identity. D-READELF-OPTIONAL-EXIT: clean exit-1 optional-attribute retries may recover interfaces while omitted attributes/notes remain NOT_VERIFIED; warnings and truncation are never suppressed. D-MALFORMED-ELF: prove invalid raw geometry before classifying an object outside export applicability; retain diagnostics, count it and keep byte identity distinct from validity.

The PM diagnosis and native expected counts are recorded in ADDENDUM_G.md. Implement synthetic positive/negative controls before declaring closure. Earlier local archive builds from 65ee219 are intermediate, not the delivered candidate; no archive has been published. Keep the same rc1 version, regenerate the candidate after the addendum and retain the original evidence.

## Supplied structural inventory fixes — candidate implementation

G9a D-OS-BINDING, G9b D-COPY-VERSION, G9c D-READELF-OPTIONAL-EXIT and G9d D-MALFORMED-ELF are implemented with anonymized readelf-shaped tests in test_wp15_inventory.NativeInventoryTests. The original seven-method red run produced six failures and one error; eight final methods now pass, including combined collector/export-completion and real-removal controls. The adjacent targeted run passed 77 tests with zero failures/errors. Multi-token binding 10 follows the existing GNU unique review policy, unknown values retain unknown semantics, and ordinary UNIQUE payloads stay unchanged. Both defined binding classes use the existing COPY channel without duplicate ordinary requirements. Optional retry failures preserve their original reason codes and Evidence. Proved malformed files are classified, not counted as successful ELF parses.

The offline native kit now exposes path and unique-content coverage, malformed counts and requested-check completion. An optional read-only reference report supplies count-only incompatible-reason deltas; it does not establish component attribution. Native unique-content coverage, removal deltas and restriction of new observations to the diagnosed group remain NOT_VERIFIED until the server run. Cached manifest replay cannot test newly collected readelf rows. No vendor data or target execution is introduced by this change. Final full-suite and reproducible package acceptance follow this source freeze.

## Structural-fix regression fixture alignment

The first installed-package regression exposed two historical fixture assumptions: the optional-note mock returned success on its second call regardless of flags, and the raw-header assertion forbade additional geometry fields. Update the mock to fail specifically while notes remain requested, require all three attempts and both NOT_VERIFIED statuses, and require the new header evidence explicitly. This changes tests only, not parser gates. The two original failures are retained locally; the updated historical controls and eight structural tests pass together (15 tests, zero failures/errors). An in-progress source run was deliberately interrupted after the package failure to avoid redundant work. No failed build is published. Restart all final acceptance from the corrected committed tree.

## Final development candidate observed acceptance

Keep VERSION 1.8.0-rc1; no final 1.8.0 authorization. Fixed source is 051efa3d441d5b6dae5aa87818d543357616f370; production scripts equal 3cc8fc164912f30c44437950f9cd90d79f4bef3d. The full isolated fixed-source suite passed 537 tests (524 PASS, 13 optional SKIP, zero failures/errors); both independent unpacked builds passed 522 (509 PASS, the same 13 SKIP, zero failures/errors). Eight builder controls, compileall, shell syntax, anchors, publication/whitespace, all nine demos and Markdown cleanliness on ten generated reports passed. All 595 copied source files remained byte-identical after regression. Two earlier isolation attempts exposed RPM temporary-path/free-space requirements; the established private-share/tmp sandbox resolved those environmental failures without production changes or threshold reductions.

Three same-manifest cached comparisons against the accepted 1.7.0 reuse control preserved the ID/status/reason sequence, all status counts, incompatible reasons, review counts/tiers and semantic verdicts. No archive bytes were downloaded and original input hashes are unchanged. Per-name fallback reduced undecoded names from 1,329 / 322 / 323 to zero. Fresh-to-reuse DWARF scope differences were reproduced with the accepted control and are documented separately. C3_COUNTS.json and ACCEPTANCE.md contain count-only reconciliation; raw evidence stays local.

Two final HQ builds are byte-identical: d620d0a7ae52ea74e6640397b504ce4709ba99d510b554e82224fa1da0a957a3, 540,578 bytes, 186 files, 185 internal checksums and 86 scripts equal to the fixed Git blobs. All eight older archive hashes remain unchanged. The kit wrapper remains 4c2197b1f54ade1d0ecd29a1b27ebf7164fd12e028facf4d0ca755202a929dba. The native server still must measure assembly, metadata fidelity, the supplied G9 coverage/removal targets and independent AGT-2 acceptance. No target binary ran and no desired native percentage is assumed. Publish only ordinary main commits; no final-version step or new development phase follows.

## PM candidate review and T1 test hermeticity

The PM verified candidate d620d0a7 and kit 4c2197b1: checksums, unchanged shipped scripts, publication hygiene, Skill safety/handoff text and structural tests. Native acceptance is still separate. Preserve VERSION 1.8.0-rc1 and the accepted archive bytes; rebuilding the final package waits for server validation and PM authorization.

T1 reproduced exactly eight failures and four errors across 21 targeted tests with absent default bubblewrap discovery and an ambient synthetic LLVM decoder. Eleven trusted-preparation cases simulated process capture but still discovered host bubblewrap; a primary-only decoder fixture inadvertently enabled host fallback. Pin a fail-closed, nonexecuted argv fixture for those unit tests and explicitly disable fallback in primary-only fixtures. Actual sandbox integration still has named tool prerequisites; missing real bubblewrap remains refused by production code. Two added regressions cover that refusal and forbidden ambient discovery. All 23 targeted tests pass after the change.

The HQ acceptance now additionally runs the full unpacked suite with a curated PATH omitting bubblewrap and all LLVM-demangler variants, asserting their absence before discovery. Builder controls verify command precedence, exclusions and failed-suite propagation. No Actions/workflows are added. Next, measure full normal/restricted suites against the same extracted rc1 with only the two test files overlaid; do not rebuild or replace its archive. No compatibility or Runtime rule changes.

## T1 full-environment verification

Fix 025a80a passed the full source suite: 539 run, 526 PASS, 13 optional SKIP, zero failures/errors. The accepted rc1 was unpacked without rebuilding and only its two fixed test modules overlaid. With bubblewrap and real host LLVM 22.1.8 discovery: 524 run, 511 PASS, 13 SKIP; with both optional tool families removed from PATH: 524 run, 508 PASS, 16 SKIP. Both have zero failures/errors. The three additional skips are the two native-kit integrations and the existing confined EROFS command fixture, each with a named bubblewrap prerequisite. All 23 trusted-preparation/demangler unit controls still run. Ten builder tests, compileall, publication and whitespace pass.

All 185 original unpacked checksums were verified before overlay; every file except the two named test modules remains unchanged afterwards. Preserve distributed archive d620d0a7 and kit 4c2197b1, unchanged VERSION and production scripts. Detailed count-only proof is in work-packages/WP-15/T1_HERMETICITY.md and its JSON receipt. No target program executed, no package was rebuilt, and the native acceptance/final 1.8.0 gate is unchanged.

## Native rc2 unblock decisions and implementation

The PM reports rc1 stopped on an older reference CSV field limit, then on bootstrap mount-point assumptions, and later on unreadable private extraction modes. Implement R1–R4 and R6–R11 in the next rc2; keep the accepted rc1 archive and T1 evidence. A shared bounded reader replaces every tool-written CSV reader. Optional reference failure cannot block extraction. Safe work admission precedes fallible work and retains per-attempt exit/stage/reason/wall receipts. Missing designated optional inputs are NOT_PROVIDED; provided failures still block.

The extractor now builds an explicit tmpfs root with read-only bootstrap top entries and private runtime mount points; no bootstrap edits are needed. Logs include sanitized, bounded phase stderr and exception details. Operator mounts carry explicit unproven status and source hashes. Private readability normalization preserves original modes, rejects external hardlinks before file changes and records per-entry copy/access failures as partial evidence. VDFS usage/nonzero probe is informational; independent cleanup failure remains blocking. Default VDFS argv follows -o DIR image_name, without unverified -g or claimed ownership restoration. The PM usage line is synthetic test input; matching vendor -g help remains unavailable locally and is not relied upon.

All 41 directed controls pass, including actual host extraction without tmp/proc/dev, two supplied partitions, invalid optional reference, restrictive modes, a real SquashFS round trip and injected stage/copy failures. No target program, internal download, privileged mount or system configuration change occurred. Full fixed-source/installed suites and reproducible rc2 packaging follow. Detailed implementation and remaining native boundaries are in work-packages/WP-15/RC2_REMEDIATION.md.

## PM no-g decision and observed rc2 delivery

The PM accepts the default -o DIR image_name without -g, with VDFS UID/GID unavailable, and directs that this does not block rc2. The vendor -g description is still being collected. A later ownership-preserving option requires a separate opt-in change and regression; it is not inferred here.

Fixed rc2 source 03aa9c9e352988b4c2cb0b08d787bf11c87e7d58 passes 559 tests (546 PASS, 13 optional SKIP, zero failures/errors). Both independent unpacked builds pass 544 ordinary tests (531 PASS, 13 SKIP) and 544 restricted-PATH tests (526 PASS, 18 SKIP). The added five restricted skips are the four named native-kit integrations plus the existing EROFS command fixture. Real host LLVM discovery also passes 544 (531 PASS, 13 SKIP). All 41 directed controls and ten builder tests pass. Compileall, shell syntax, whitespace, publication, nine demos, Markdown cleanliness and anchors pass. All 605 copied source files and all nine older archives remain unchanged.

Double-build archive: a34228f35b17aca4d7f0bd3d8da3671aee02fa6d1ab9c1d89be1974cf8211904, 552,750 bytes, 187 files, 186 internal checksums and 86 scripts equal to the fixed Git blobs. Kit wrapper: 3c9ae4bcc2db7ad9cf4140b756ade44b21cb3e7e896db22c908ee35dbef01db2. Detailed count-only evidence is in work-packages/WP-15/RC2_ACCEPTANCE.md and RC2_VALIDATION.json. Raw native inputs/logs are not committed. Vendor revalidation, G9 native targets and final 1.8.0 authorization remain pending. No target binary executed or old output overwritten.

## PM rc2 distribution check and confirmed VDFS flags

PM checked package a34228f35b17aca4d7f0bd3d8da3671aee02fa6d1ab9c1d89be1974cf8211904 and kit 3c9ae4bcc2db7ad9cf4140b756ade44b21cb3e7e896db22c908ee35dbef01db2: checksums, script-byte equality, publication hygiene, successful unpacked suite without bubblewrap and the tmpfs sandbox. These are distribution/code checks; the native rc2 run remains pending.

The supplied unpack.vdfs4 1.70 usage resolves the earlier uncertainty: -g / --keep-going continues on unpack error and provides an error summary on exit. It is unrelated to ownership. Keep it OFF so an unpack error fails that partition; VDFS UID/GID stay unavailable. This supersedes the earlier conditional speculation about a possible ownership-preserving -g option; no such option will be added on that premise. The USER_GUIDE VD section records the confirmed meaning.

The PM also reports that -c file lists entries with type. Evaluate it only as a post-1.8.0 listing pre-check with separate bounded parsing/completeness tests, recorded in ISSUE_REGISTER.md. This update changes documentation only: no code, VERSION, kit or candidate archive changes, no package rebuild or new validation run. Wait for the native rc2 results before further work.

## R15 bounded metadata-loss admission

The PM's native rc2 evidence identifies nonzero VDFS extraction caused by security-xattr EPERM diagnostics, with successful listing and an informational nonzero version probe. Implement a narrowly classified EXTRACTED_WITH_METADATA_LOSS outcome only when every marked error has the exact approved grammar and an independent listing matches regular-file count and bytes. OTHER errors, listing mismatch, timeout, output limit, resource stop and cleanup uncertainty remain failures. Keep -g OFF; ownership remains unavailable. Accepted writable copies may be removed; failed copies retain current behavior.

Preserve metadata-loss counters through assembly, scoped views, resume, collected manifests, validator and run summary. Mark security xattrs, Smack and capabilities NOT_RESTORED; configuration declarations cannot restore known-lost metadata. File-content completeness does not establish security or Runtime compatibility. Synthetic host-only evidence and implementation are recorded in work-packages/WP-15/R15_REMEDIATION.md. Native vendor revalidation remains separate.

R15 local regression: 572 tests, 559 PASS, 13 optional SKIP, no failures/errors. All thirteen added controls pass, including actual host-only bubblewrap I/O. The final run takes 51.72 seconds with peak RSS 159,316 KiB and preserves all 611 copied source files. Existing trusted-preparation controls, compileall, publication and whitespace checks also pass.

The combined rc3 request also names R12 export-inventory guard, R13 reason completeness and R14 per-object reference attribution. Their detailed instructions were not present locally; clarification was requested rather than guessing their scope. VERSION, kit and accepted archives remain unchanged until combined candidate delivery can be verified.

## PM rc3 scope and native rc2 system observations

The PM accepts R15 at 07dfc7177b7640aebf6fed26b2957a926147baad and supplies R12–R14 in work-packages/WP-15/RC3_SCOPE.md. Native system-only export coverage is 100% at 4,603 / 4,601 unique contents, with collectors and export inventory complete; requirements failed 0, unknown 15,924. Removed exports changed 4,218 to 4,122. PM Finding-ID attribution places all 96 absent prior observations in six baseline objects whose old inventories were incomplete: row inconsistency contributes 43, 25 and 4; version inconsistency contributes 22, 1 and 1. These are supplied native observations, not a new local native run.

R12: incomplete baseline or candidate export evidence cannot confirm export-derived removal, binding/type/data-size/version/default/version-definition loss. Preserve the would-be reason, ID and evidence as UNKNOWN / EXPORT_INVENTORY_INCOMPLETE; count guarded findings and incomplete objects. NOT_APPLICABLE is not an incomplete export inventory. R13: execution and coverage need independent counted causes whenever incomplete. Reproduce the omitted package receipt reason, expose mandatory coverage obligations, and exclude proved malformed ELF from generic ELF applicability. Do not relax actual ABI, loader or CI requirements. Detailed synthetic reproduction and migration boundaries are in RC3_REMEDIATION.md.

R14: compare optional reference/current CSV Finding IDs in both directions through the shared bounded reader and a private disk-backed identity join. Stream object inventories; expose anonymous indices, reason counts, ABSENT/not-incompatible transitions and recorded reference/current status/reason only. VERIFIED requires complete object attribution and immutable observed inputs; missing or corrupt evidence, duplicate identities and unavailable references remain PARTIAL. Five synthetic controls and the actual host-only kit resume/reference path pass. This join does not replace the deferred full enhanced SQLite acceptance. The rc3 wrapper requires its matching engine and retains safe-work admission, receipts and explicit optional references.

## Observed rc3 candidate delivery

Fixed source/build 9be18c0f16c103fbe5f12682273d75f7437ccde7 passes 595 tests: 582 PASS, 13 optional SKIP, zero failures/errors. Both independent unpacked builds pass 580 ordinary tests (567 PASS, 13 SKIP) and 580 minimal-PATH tests (561 PASS, 19 SKIP). An unchanged unpacked package with actual host LLVM discovery also passes 580 (567 PASS, 13 SKIP). All sixteen R12/R13 and seven R14 directed controls, ten builder controls, six host-only kit/reference cases, compileall, shell syntax, publication and whitespace pass. The thirteen R15 controls remain covered. The additional six minimal-PATH skips are the five native-kit integrations and one existing confined EROFS command fixture; synthetic argv/demangler controls still run.

Reproducible archive: ad6056084bee90f86376d4b6ba60eda70bc4335115b4250f83c8e2fe83e672ee, 567,312 bytes, 191 files, 190 internal checksums, 87 scripts equal to the fixed Git blobs. Kit: a3b93a21de49e8c6a8a488542b34486dd3c38aecc38125eeae68ced8db821f3c. Both builds pass nine demos, ten-report Markdown cleanliness, anchors and disclosure guards. All 617 copied source files and nine older archives remain unchanged; no test overlays or target execution occurred. Per-step history/PM backups are verified locally.

R12–R15 are locally accepted for the rc3 candidate. PM-supplied native rc2 aggregates remain separately labeled; actual rc3 vendor revalidation, the precise native aggregate cause breakdown and final 1.8.0 acceptance are not fabricated. Formal Runtime and full enhanced SQLite remain independent. Details and source/log hashes are in work-packages/WP-15/RC3_ACCEPTANCE.md and RC3_VALIDATION.json. No final 1.8.0 version commit, tag, Release, workflow or API action is authorized or performed.

## Native rc3 system observations and R17/R18 scope

The PM reports native rc3 system-only export coverage 100% on both sides and fully VERIFIED Finding-ID attribution: 96 no-longer-incompatible observations, all attributed, zero new. Supplied incompatible counters are 4,122 / 1,104 / 1. The data partition remains FAILED / TRUSTED_EXTRACTION_FAILED with null metadata_loss; its R16 classification evidence is pending. Do not call this full assembled-image acceptance.

R17 corrects coverage reasons: 62,004 other unknown ABI observations were mislabeled as incomplete inventories despite 4,647 / 4,644 complete path inventories. Report actual observation causes, reserve the R12 guard counter and never leave an incomplete dimension without a counted explanation. R18 makes proved database absence informational/inapplicable only when rootfs installed inventory is not requested, preserving genuine database queries and failures. Scope is recorded in R17_R18_SCOPE.md. Implement and test these two now; VERSION, kit and archived rc3 remain unchanged. Do not build rc4 or guess R16 until the PM supplies it.

R17 reproduction: a complete-inventory fixture with owner-review and test-scoped unknown observations received a false export-inventory cause. The ABI fallback discarded original Finding reasons. Preserve real unknown reasons in required checks; use a temporary Finding-ID/reason lookup for unknown observations outside those checks. Unperformed obligations use specific evidence causes, never the R12 guard code. Legacy unguarded collection observations are presented as EXPORT_COLLECTION_INCOMPLETE without changing their original Finding payloads. An incomplete aggregate with unavailable unit detail is explicitly COVERAGE_DETAIL_UNAVAILABLE. Five positive/negative controls pass, covering the four reported dimensions, scoped tests, review, true R12 guards, complete/inapplicable work and missing detail. Counts refer to observations within required checks or missing checks, not a unique global Finding count. No detector status, reason or ID is changed by this reporting fix.

R18 implements the owner's narrower applicability rule, superseding the earlier decision to retain bare unrequested RPM absence as an execution gap. A shared requested-inventory predicate now drives both completion and execution. Only proved rootfs/image absence, complete scoped paths, no requested installed inventory and no archive/query failure qualify for a derived NOT_APPLICABLE/informational slot. Original manifest receipts remain unchanged and the recorded status is retained. The compact summary exposes informational collectors; installed count stays UNKNOWN/null, never invented zero. A present database on either side requests inventory; missing evidence, disabled tools, failures and repository/archive scopes retain their gates.

Five R18 controls pass, including an actual host RPM database initialized under the private data-mount tree and queried through a virtual alias without changing source bytes. The empty database's measured installed count is zero; absence remains null. Historical R13 assertions are updated only for the newly authorized inapplicable-absence case; the underlying missing/failed-collector regressions remain. This does not install an RPM or execute a target program. No VERSION, kit or candidate archive change is made before R16.

R17's final reconciliation also preserves unit-level unknown observations beside missing checks, including version-node observations not attached to a symbol check. Six reason controls and five RPM controls now pass. Fixed source 6dfcd6c6aec6a01169fc6d5d34702ca1babbc65c passes 606 tests: 593 PASS, 13 optional SKIP, zero failures/errors. Nine demos, ten-report Markdown cleanliness, ten independently checked compact summaries, compileall, publication and whitespace pass. All 624 copied source files and eleven recursively checked tracked HQ archives remain unchanged. Native totals are not fabricated from these synthetic checks; see R17_R18_ACCEPTANCE.md and R17_R18_VALIDATION.json. VERSION remains rc3, kit/archive bytes stay fixed, and rc4 packaging waits for R16.

Additional minimal-PATH source validation (without bubblewrap/LLVM demanglers) passes 606: 587 PASS, 19 SKIP, zero failures/errors. The six additional skips retain their named sandbox prerequisites; the private RPM database test still runs. This is a source-environment test, not a new package build.

## PM acceptance R17/R18 and rc4 packaging authorization

The PM accepts R17/R18 at c5575f391ae634eecfa19382dbd9cbe59cfe5692 and reports zero suite failures on a host without bubblewrap. The PM now authorizes rc4 packaging immediately, superseding the earlier wait-for-R16 condition. Preserve the accepted source behavior, build twice, refresh the matching kit and repeat unpacked ordinary/minimal-PATH acceptance. R16 is deferred to final 1.8.0; neither its implementation nor the final version is authorized in this task.

Required feature distinction: the VD system partition (EROFS) through a matched trusted extractor is Available, validated on the real VD images. The data partition (VDFS) is Preview: the observed unpack errors in an unprivileged sandbox still make the partition FAILED. Native validation continues with its independently scoped system-only report and records the failure; full assembly remains incomplete. Change VDFS to Available only after native success. Scope is preserved in RC4_SCOPE.md. No target program or new vendor extraction is run locally for this distribution task.

## Observed rc4 distribution acceptance

Fixed source/build 981dd457af4726ea5fc043849efca4ceb6421d57 passes 606 tests: 593 PASS, 13 optional SKIP, zero failures/errors. Both independent original unpacked builds pass 591 ordinary tests (578 PASS, 13 SKIP) and 591 minimal-PATH tests (572 PASS, 19 SKIP). Actual host LLVM discovery also passes 591 (578 PASS, 13 SKIP). Ten builder controls, nine demos, ten-report Markdown cleanliness, checksums, CRC, anchors, disclosure, compileall, shell syntax and whitespace pass. No package overlay or target execution occurred.

Archive e0a2f9232b6e25232723909b41881cdae85a882545e1c7073906ac43347b51eb is 570,717 bytes, byte-identical across both builds, with 192 files, 191 internal checksums and 87 scripts equal to Git. Kit eac983ecdc97ee32f38fea15bd4e550d40a76d3ff039dec640ffc6ed482c573d matches its shipped executable copy. All 627 copied source files and eleven older tracked HQ archives remain unchanged. Actual archive README/USER_GUIDE status wording is verified. No classifier or detector logic changed from accepted R17/R18; the wrapper changes only its version comment.

Rc4 server confirmation remains pending. Matched trusted EROFS system extraction is Available based on the PM's native evidence; VDFS remains Preview/FAILED on the reported inputs, with independent system-only scope. R16 and final 1.8.0 are deferred, with no premature VDFS Available claim. Evidence and log hashes are in RC4_ACCEPTANCE.md and RC4_VALIDATION.json. Per-step backups are local; only reviewed source, kit, documentation and the small candidate archive are published through normal main pushes.

## PM local authorization: 1.8.0 final (publication held)

The PM relayed native system-only acceptance: 5227 INCOMPATIBLE, zero failed requirements, 100% unique-content export coverage on both sides, 96 attributed former incompatibilities and zero new. R17/R18 are accepted. The validator remains PARTIAL / ROOTFS_INCOMPLETE because product-data extraction failed; requirements count attribution is pending. See the count-only final acceptance record.

A1 backports only subprocess debuginfod isolation. A2 declares the absent later-version analysis/verification layers and Preview VDFS metadata restoration in the release documentation and report limitations. The owner authorizes local 1.8.0 sealing only. No remote operation is authorized until PUSH 1.8.0 APPROVED is relayed. The separate later-version development clone is preserved and must be re-sealed after any future approved rebase.

## 2026-12-09 1.8.0 final published

1.8.0 final published after PM independent verification; D3 PARTIAL accepted for 1.9.0 (see R190_RC6 Part D); B3 cancelled for this release. The PM rebuilt the fixed final source twice with identical archive SHA256 703edad20d89c532b199793cf62bcf994d6f54641866c1c1a19ca419e021ba57. The installed suite passed 593 tests with 19 skips under no-bwrap PATH and inherited DEBUGINFOD_URLS. Requirement populations are distinct, not drift: candidate-own 571639 satisfied / 15924 unknown; baseline consumers in the candidate available set 583953 / 16412 (16057 baseline-preexisting). Both populations are unchanged rc3 to rc4 on identical inputs; grading is unchanged. R16 remains Preview pending the required native scope, listing, metadata-loss and cleanup proof. No device contact or target execution is authorized by publication.

## Maintenance design admission and initial structure implementation

The owner instructed development from the supplied maintenance prompt and normative design at baseline 6c17cc4. Preserve the two original documents byte-for-byte in the first local development commit (637ca2ed0e87b62b1a56f3f6325059f269463afe). Their original two whitespace-only lines are retained; this is a source-document preservation exception, not a code whitespace exception. The root handover and mandatory reference remain untracked and untouched.

Development uses a workspace-local main clone. Full-reference, index, patches and untracked-input backups were verified before its origin was changed to the already authorized destination. A shared object store was used after the initial byte-copy clone stalled on disk I/O; standalone verified bundles preserve independent recovery. Do not push these unpublished maintenance commits until final 1.8.0 is on origin/main. The original checkout remains at its accepted release-candidate commit. Do not infer permission for device execution, server deployment or final VERSION changes.

Initial implementation reads bounded ELF geometry, keeps sectionless PT_DYNAMIC information, decodes RELR, classifies executable kinds conservatively and publishes verified content-addressed structure detail. New detail is included in CRC/SHA verification and copied safely on manifest reuse. Export completeness, original readelf evidence and compatibility rules are not upgraded by successful structural parsing. Add report_schema 1.4 alongside the unchanged manifest schema_version 1.2; increment the ELF inventory revision to 15. Add D/A/P/F and three explicit coverage ratios without changing existing denominators.

Nondeterministic stage measurements belong in the run summary, not in cacheable manifests. Four existing cache equality controls first caught this error; after moving measurements to run metadata, the source suite ran 627 tests with 614 passes, 13 named optional skips and zero failures/errors. The measured process peak was 161,028 KiB, elapsed 59.06 seconds. These are local synthetic tests, not the native resource acceptance. Structure, reuse and coverage controls comprise 21 tests. Remaining structure comparison/SQLite, relocation, symbol, paging and later workstreams are not claimed complete by this initial checkpoint.

The C12 stripped-Thumb spike was actually built and inspected with the retained LLVM 22.1.8 SDK host tools. Default disassembly misdecodes the two proved Thumb functions after stripping; explicit Thumb mode over their bounded function ranges correctly decodes both. Production codegen must use proved mode/range batches and keep unknown/data regions separate. No target code ran. The synthetic source, tool/artifact hashes and reproduction are in C12_SPIKE.md; native paths and full logs stay private.

## Revised demo priority and additive-finding acceptance

The owner directed immediate reading of ADDENDUM_A.md. Its exact bytes are preserved in local commit cb1f6b0222add7b7737b6ce73be5e299f064337f (SHA256 f4e99303f71620e33d9321d963db9944681c0cfc7293eb70528b2dceae8a644d). It supersedes the original priority labels and rc contents, not the safety, schema, resource or publication rules. Finish Tier 1 before starting additional Tier 2 work. The first revised rc covers segments, sections, relocations, dynamic flags, ARM/runtime attributes, IR/archive inventory, engineering and the completed Thumb spike.

D16-COUNT-ADD: the owner explicitly permits attributable new findings while preserving existing finding IDs, statuses and reason codes. New INCOMPATIBLE results remain restricted to the normative design's five enumerated rules. The earlier requirement to keep the total count identical is superseded by this clarification. Reconcile retained records and newly introduced observations separately; do not erase old risks or treat unknown evidence as compatible.

Already implemented read-only helpers may remain only while their controls are green: internal-symbol inventory needed for the function source, alias/clone candidates, conservative executable-role classification and GNU property observation. They do not establish alias/ICF equivalence or runtime enforcement. Internal-symbol diff, general lifecycle/waivers/attribution, instruction statistics and other expanded Tier 2 scope are deferred after the demo. Matrix entries must state this explicitly.

The root checkout stays on the accepted release candidate. Maintenance commits remain in the local main clone and are not pushed before final 1.8.0 is present on origin/main. No device execution or final version instruction is inferred from the priority change or this count clarification.

## Target-page congruence clarification

D16-PAGE-CONGRUENCE: the owner approved replacing the small-p_align confirmation rule in DESIGN C06-02 / section 5 with actual target-page address/file-offset congruence. A synthetic complete ELF with alignment 512, offset 0 and address 4096 is congruent on a 4096-byte target page and must not be confirmed incompatible. Small alignment alone remains UNKNOWN. Complete geometry and a known target page with a nonzero address-minus-offset remainder can confirm the new structured-stage failure; absent target or incomplete geometry cannot. This follows glibc dl-load.c's mapping check. Preserve original findings and add attributed observations; do not edit historical reports or the sealed earlier candidate.

## Demo-tier plans and conservative evidence integration

Finding-derived verification plans remain default-off and preserve original static findings. The existing owner-authorized frozen-bundle workflow is the only device dispatch bridge; explicit review binds the object, release and artifact. Separate result writeback needs reviewed independent process evidence and never changes formal compatibility from UNKNOWN. No device or target dispatch occurred. Declared image identity is not environment attestation.

The three permitted confirmed structural-contract failures now appear separately in the prebuilt-risk headline; export and observed-importer populations keep their original meaning. Synthetic negative evidence reproduced the earlier export-only summary omission. Original cases retain their fields and values. Broader ARM decoding is solely an instruction-reading profile, never hardware evidence. Cache revision 3 invalidates earlier collector outputs after these changes; original inventory/report schema contracts remain additive.

Twelve reproducible local demos include three new structural, toolchain and explicitly synthetic ISA/plan cases. Native/runtime budgets and product compatibility remain unverified. Publication is still held for the separately authorized final baseline. The full mandatory matrix records all 114 identifiers with concrete test/deferred boundaries; no deferred item is claimed complete.

## Observed local third-candidate acceptance

Fixed build c97b0f34602d053c0b7125675fe886e6847e1a8e produces two byte-identical local candidates, SHA256 78cb96c3e758429b6dbabf8b05ca37089666f6adc84af18d1b7e34e785fb8ab5, 675775 bytes, 233 files and 104 scripts equal to Git. Source passes 757 tests with 13 normal or 19 restricted-PATH skips; installed packages pass 742 with the same skip counts and zero failures/errors in both builds. Twelve scenarios, fourteen clean Markdown surfaces, disclosure/anchors/checksums, thirteen JSON/CSV reconciliations and 558 gzip CRC streams pass. Maximum demo entry index is 196374 bytes.

All original record tuples and exits survive eight same-input old-report replays. Fresh collection retains originals and adds seven UNKNOWN observations, no new incompatibilities. Source reports remain unchanged. The counter-only kit includes every demo-tier layer and both risk populations without raw names/paths. Detailed source, package, skip, size and mapping evidence is retained in RC3_DELIVERY.md and the candidate acceptance record.

These are local synthetic results only. Native loader/requirement reductions, full-scale budgets/indexing and independent target execution remain unverified; no original linking UNKNOWN is upgraded. Keep all plans NOT_EXECUTED without external admission. Final baseline authorization, safe integration and fresh rebuild acceptance still precede any push. No final version instruction is inferred.

## Overnight local demo-tier candidate

The fixed build 15f22c35b3db4b2d0e0ce036bfc21906abb85b5d passes 778 source tests (13 normal / 19 restricted-PATH skips), and both byte-identical candidates pass 763 installed tests with the same skip counts and zero failures/errors. Both repeat twelve synthetic scenarios and sixteen clean Markdown surfaces. All 110 scripts equal Git. Archive SHA256 dddbe59d38cd1ecb335b105c29e70023b86b2da302edc72b2ef8d1597d4280be, 703231 bytes and 245 files. Preserve the earlier candidate unchanged; the new held candidate is in the overnight subdirectory.

The native same-input run retains all 40934 original ID/status/reason/component tuples, adding 10145 UNKNOWN observations. Confirmed count stays 231. New engine wall 2146.027 seconds and sampled tree RSS 2103537664 bytes; narrower old engine 361.944 seconds and 1453666304 bytes. The thirty-minute added-stage budget leaves explicit candidate gaps, not compatibility success. Readable input hashes/metadata remain unchanged; seven unreadable files per side prevent all-byte verification. Detector files and plan-generation functions remain unchanged between the native checkpoint and package build. Counts-only evidence and the precise limits are in the overnight records.

No real device, target program or network download was used in the accepted run. An earlier unqualified attempt inherited debug-network settings and was stopped; external requests remain UNKNOWN. Failed sandbox admissions and the publication-guard syntax failure are preserved as non-acceptance evidence. No guard was weakened. Hash-only fake-device observations never become independently trusted product evidence; loader dispatch remains blocked without proof of target-code nonexecution.

Publication remains held: no push, final-version instruction, remote operation or target authorization is inferred. The root checkout and prior archives remain unchanged. Morning integration onto the separately authorized final baseline requires backup, review, fresh regression and a new fixed-commit package before any ordinary push.

## Day-three protocol scope and local release separation

The separately authorized final static release is locally sealed on the main checkout and held before push. The development clone is not pulled/rebased until explicit publication approval; every later candidate must be re-sealed after that eventual rebase. Day-three work preserves the original static tuples, adds bounded consumer-context/CPU/identity observations and a fake-only CLI rehearsal, and keeps B3 deferred. VDFS R16 is confined to the later candidate and stays Preview pending native acceptance. No device contact or remote operation is performed.


## Day-three local candidate scope

Prepare 1.9.0-rc5 locally. The independent root 1.8.0 final remains held before publication; no remote operation is authorized until the owner relays the explicit approval. A future baseline rebase requires a new seal. D1/D2/D4 and R16 are in scope; B3 remains deferred. D3 may remain PARTIAL under the accepted fallback, with unchanged budgets and measured evidence rather than a weakened durability or resource gate. No device contact or target execution is authorized.

## Day-three D1 priority and B3 cancellation

Owner clarification supersedes the earlier B3 deferral for this release: B3 is cancelled, not scheduled. Owner-relayed VD counters are 16,057 baseline-preexisting of 16,412 unknown requirements (97.84%, approximately 98%); closure-symbol gaps account for 327. The remaining 28 are not classified further without evidence. Prioritize closure-symbol and inventory-incomplete consumer items, then other reasons, then at most five baseline-preexisting samples. Keep the twenty/forty-item and sixteen-KiB bounds and counted deferrals. No static grading, historical findings or device trust gate changes. Full-population reporting must not use bounded examples or sample counts. See DAY3_D1_NOTE.md and its regression evidence. No device or publication authorization is inferred.

## 2026-12-09 rc6 acceptance boundaries

D3 PARTIAL is accepted for 1.9.0: 3033.6 s SR wall against 2700 s target, with Phase 2 budget-saturated at 1800 s. No performance work before Friday; do not change budgets, durability or resource guards. Native VD scheduling may require about 60–70 minutes. B3 is cancelled for this release. R16 stays Preview until same-build native listing equality, both metadata-loss classes, cleanup VERIFIED and SYSTEM_PRODUCT_DATA execution are confirmed. The rc5 archive directory is preserved byte-for-byte; rc6 will mark it superseded only in its own records. Remote candidate publication is conditional on G1–G5 and fast-forward/disclosure checks. No device contact or target execution is authorized.


## Owner ruling: session identity and measured process boundary

Amendment E supersedes the former session-UID restriction. An authorized SDB
session may be ROOT or NON_ROOT; the agent must not change that state. The
measured inventory/loader/test process must have nonzero real/effective/saved
UID/GID, no supplementary groups, four zero capability sets and NoNewPrivs=1.
The launcher must irreversibly drop root identity before execution, with no
capability fallback. The private owner identity defaults to a nonzero anonymous
identity. All writes/removal remain restricted to the enrolled scratch; missing
or inaccessible parents require owner preparation, never automatic permission
changes. Existing unsigned-evidence and formal-compatibility boundaries remain.

Six synthetic cases were reproduced before the patch and pass after it. Two
static ARM launcher builds are byte-identical; target bytes were never run on
the host. Actual device diagnosis is blocked before deployment: the root
session cache is absent and the home mode is 0550. No scratch was created; no
image target or launcher was executed in this attempt. D1 shell diagnosis is
NOT_EXECUTED, its hypothesis remains untested, and the D1 production correction
must not be applied blind. This is an environment admission stop, not Runtime
success. Candidate seal and publication are pending the remaining gates.


## Owner ruling: revised session-cache precondition

The owner prepares `$HOME/.cache`; the tool rechecks its existing canonical,
non-symlink, session-owned, writable/searchable and executable-mount properties
and writes only inside its exclusive scratch directory, with no fallback or
parent/cache permission changes and with launcher chdir to `/` before dropping
identity (superseding the earlier parent-traversal interpretation).


## Amendment H: actual transport diagnosis and bounded mitigation

Both INVENTORY and ADMIT operation-body echoes matched (786/786 and 1472/1472
bytes after the existing CRLF normalization); zero changed bytes or character
classes were observed. A post-drop IMAGE_MISMATCH with missing BOOT/UID prevented
valid metadata and producer replay, so the original and three variants are not
native PASS evidence. Apply only the authorized producer mitigation and strict
pre-execution receipt correction. Status is MITIGATED_ROOT_CAUSE_UNREPRODUCED,
not resolved. No transport encoding change or trust relaxation is justified by
these echoes. Do not fix this further device-flow blocker in the remaining
session; record it and keep Runtime UNKNOWN with zero executed plan items if
admission remains blocked. Final publication still requires all release gates.

The preserved native malformed replies, replayed offline under their historical
wire contract, now yield valid all-NOT_EXECUTED receipts in both phases with
ADMISSION_INVENTORY_PROTOCOL (28 items each) and zero executions. They are marked
SYNTHETIC_ONLY and earn no current launch-policy or device-execution credit.
The maximum rendered request using preserved authorization lengths is 1831
bytes; the 1900-byte limit is unchanged. Original report/response evidence stays
read-only and private.


The package disclosure guard correctly blocked an address-like regex delimiter
in the newly added GID validator. An equivalent capturing form removes that
syntactic false positive, without changing any grading, identity rule or guard.
The failing and passing guard probes plus 2401-case equivalence regression are
preserved. This is a local publication correction, not a repair of the further
native context blocker. Final code/package/static gates are rerun on the new
commit; no earlier failed package is accepted or published.


## Final scoped enrollment and candidate seal

G1-G4 pass on the fixed device-repair build; both package builds are byte-identical. The last scoped enrollment check stopped with AUTHORIZED_TARGET_NOT_LISTED before selecting any board, creating scratch or dispatching ADMIT. Session 2 was not consumed; zero plan items executed and Runtime remains UNKNOWN. Do not reconnect, select another device or apply another device-flow fix. G5 revision 8 synthetic and saved-native/legacy rehearsals passed. Under amendment D/H, proceed with the conditional static candidate seal/publication. The build-time H1 missing-context diagnostic and the final connection-state observation remain distinct; no later receipt or Runtime success is fabricated. The archived package is kept byte-identical to the accepted local build, with final outcome in the seal and repository release notes.


## Owner-authorized 1.9.0 formal static release

Release from the pushed rc7 baseline with version/documentation changes only.
Do not change functionality, tests or revision 8 kits, import local next-stage
work, contact devices or replay static analysis. Preserve earlier packages.
The native counts in the release documents are PM-reported intranet rc7 data,
identical to rc6 with VERIFIED attribution; this task does not claim a new run.
Runtime remains UNKNOWN with zero plan items executed; the separately measured
zero-capability launch path is process-admission evidence only. ENTRY remains
MITIGATED_ROOT_CAUSE_UNREPRODUCED. VDFS product-data extraction is unsupported
in the validated scope and stays Preview after EXTRACTOR_LISTING_MISMATCH.
Document manifest-reuse DWARF omission, candidate-only decode scope, 1,800-second
budget/61 timeouts and missing selected-tool version in summary as follow-ups.
Publication is authorized only after G1-G5 and disclosure checks pass, by normal
fast-forward main push with no branches, PRs, tags, Releases, Actions or API.

The owner additionally authorizes documentation-only synchronization of the Skill version title, HQ README template and packaged User Guide, limited to version and the six release scope/limitation topics. Functional scripts, tests and revision 8 kits remain frozen. Next-stage local development begins only after the release outcome is recorded and is not pushed.

## Overnight local development baseline and original-layer regression

Rebased seven development commits onto the published 1.9.0 seal, dropping two
already-ported device commits; device implementations remain byte-identical.
The first source run had 914 tests, one documentation-family assertion failure,
15 skips and no errors. The stale family marker is corrected locally.
The independently reproduced 216 missing structure UNKNOWNs are deadline-gated,
not resolved. Keep the shared budgets and the fresh zero-loss gate; further
validation must distinguish a proved fix from a timing-dependent replay.

## Overnight development: decoder identity, paired scheduling and host admission

Keep all development changes local on the released baseline. The count-only
kit is revision 9 and exposes a checked decoder version, DEFAULT/DISCOVERED/
EXPLICIT source and rejected counts without host paths. Changed safe object
pairs share the existing codegen deadline and decode both members in risk
order; identical content is SAME_CONTENT byte evidence only. Deferred pairs
remain counted. No export or Runtime judgment is relaxed.

Demanglers must be host ELF before any invocation. Check bounded versions and
binary identity; reject an invalid explicit primary without fallback. LLVM
requires at least 14, while GNU keeps its separate parseable version family.
Source attribution has been checked over both full saved A2 manifests and all
116,662 saved findings, with assigned/unassigned/conflicting counts recorded.
Original fresh structure coverage remains a separate unresolved deadline gate;
synthetic phase-retention tests do not establish native zero loss.

The permanent release builder intentionally rejects development suffixes.
For the required local 1.10.0-dev packages only, a private wrapper admits that
one fixed development version and confines output to the private work area.
All content, script equality, disclosure and installed acceptance checks remain
active. Neither the wrapper nor a development package is published. This does
not authorize a development version as a release or change the release guard.


### Overnight-3 local development disposition

The 1.9.0 seal was published once; subsequent development is local only at
1.10.0-dev. Source suites: 925 each mode, zero failure/error; installed suites:
910 each mode per identical build, zero failure/error. Reuse core reconciliation
is 113,620 versus 113,620 with zero ID/status/reason/component differences. B1
remains unresolved: the preserved 216-record loss was reproduced; the shared
cheap-phase deadline has not received a deterministic fix, and development
still lacks 974 original UNKNOWN observations against the frozen fresh report.
The new fresh release control has no lost COMPLETE structure objects against
development, but its own substantial timing-related loss means this does not
close B1. Local acceptance is NOT_READY; neither byte identity nor partial
function matching is Runtime compatibility. No development push is authorized
or performed. See the count-only Overnight-3 acceptance and its decision list.


### WP-17 W1: preserve original structural evidence before interface work

The PM accepts B0/B2/B4/B5 as local results and B3 as PARTIAL, and rules that B1
is a pre-existing scheduling starvation problem. The approved repair orders
both sides' original ELF structural layers before interface/DWARF work inside
the unchanged cheap-phase budget, using deterministic changed-first pairs and
symmetric per-object timeout disposition. No resource limit increase, historical
record copying or compatibility inference is allowed. Two new saved-input fresh
runs and the existing gates are required before closing B1. Development remains
local only at 1.10.0-dev; no device contact or target execution is authorized.


### WP-17 W2: queued documentation correction

The local release-notes title identifies 1.10.0-dev without the stale release-
candidate suffix and now explicitly names the published 1.9.0 final baseline.
The root and shipped user guides explain zero remaining cheap-phase time,
per-object ANALYSIS_STAGE_TIMEOUT and the need to inspect coverage gaps. These
documentation updates wait for a future authorized push; this task does not
change the published release clone, archive or kits.


### WP-17 W1 real-input mandatory STOP

The first fresh structural precollection exhausted the unchanged 1,200-second
allowance (1,200.421759 seconds observed). Both sides had 2,496 COMPLETE and 543
PARTIAL structure objects, plus two parse errors. Compared with the frozen
reference, original COMPLETE structure losses were 543 / 540. The private
acceptance guard stopped before comparison; the second fresh run and further
replay/kit gates were not executed. B1 remains NOT_READY. Source and installed
dual-mode suites passed, but neither green synthetic tests nor symmetric partial
coverage closes real acceptance. All changes and evidence remain local, with no
limit increase, device contact, target execution or push. See the W1 acceptance
for counts and PM_DECISIONS_NEEDED.


### WP-17 W3: measure before optimizing structural precollection

The PM accepts the previous STOP and authorizes bounded efficiency measurement,
then only evidence-supported optimization if the M1 projection permits it. The
1,200-second allowance, RSS/storage caps, validation and default workers are
unchanged. A deterministic 500-pair two/four-worker comparison is reference
only. Runtime format and extraction counts must verify the repository/payload
hypothesis instead of assuming it. No product logic changes during M1; stop
before M2 when optimistic removal of identified repeats still exceeds the
allowance. All work remains local and no target/device execution is authorized.

## WP-17 B1-W3 measured stop before optimization

Count-only M1 observed durable evidence I/O as the dominant structural cost;
the saved entry used normalized Rootfs TARs, each extracted once, with zero
Phase 1 archive extractions. Full Phase 1 was 1,768.410 seconds with structural
precollection budget-exhausted. Full completion projects to 1,935.917 seconds;
optimistically deleting all identified repeat worker seconds still projects to
1,645.198 seconds, above the unchanged 1,200-second allowance. The prescribed
M1 STOP applies: no M2, no two-fresh acceptance, no compatibility success claim.
The first 500 pairs took 153.840 / 125.040 seconds with two / four reference
workers; the default stays two. W1/W2 remain preserved and B1 remains open for
PM decisions. No product logic, version, kit or resource limit changed; no push,
device contact or target execution. See WP-17/W3_M1_ACCEPTANCE.md and
W3_M1_COUNTS.json for counts, uncertainty, provenance and gate status.

## WP-17 B1-W4 authorized batch durability

The PM accepts M1 and the absence of repeated Phase 1 archive extraction. Batch
durability is the only M2 change: defer report evidence fsync until a successful
syncfs barrier (or explicit per-file/unique-directory fallback), then durably
publish the byte-compatible integrity ledger. Preserve streamed CRC/SHA/length
checks and the rewrite rule. A durable pending pointer makes a pre-ledger crash
fail closed through unchanged readers; barrier failure cannot publish a ledger
or be retried into success by the failure receipt. Fifteen new synthetic
controls and seven adjacent integrity tests pass. No compatibility policy,
worker configuration, budget, VERSION, kit or extractor/ARM-management fsync
changes are authorized. Validate two fresh saved-input runs and G1–G5; stop on
any prescribed loss, incompatible-set difference or budget excess. Local only.

## WP-17 B1-W4 mandatory native stop

Batch durability source controls pass (946 tests per mode, 15/21 skips, zero
failures/errors). Saved-input precollection took 233.685 seconds with zero
per-evidence fsync; the diagnostic engine used five boundary/ledger fsyncs and
one syncfs, with a 0.762-second bulk flush. The native original-COMPLETE guard
then found one structure and one build-evidence loss per side. Read-only
attribution shows W1's unchanged broad ANALYSIS_ pair rule propagating a
pre-existing 128-MiB relocation-detail gap into unrelated layer summaries;
the persisted COMPLETE geometry/build details equal the frozen bytes. The
clock/RSS limits were not exhausted. Stop applies: no further W1 fix, cap
increase, two-fresh comparison, package/replay/kit gate or push. M2 is preserved
locally; B1 remains NOT READY pending a separately authorized W1 correction.
See WP-17/W4_ACCEPTANCE.md and W4_ACCEPTANCE_COUNTS.json for precise scope,
costs, historical test failures and evidence hashes.

## WP-17 B1-W5 explicit shared-stop whitelist

PM accepts W4 M2 and authorizes correction of W1's broad ANALYSIS_ propagation.
Pair symmetry is restricted to ANALYSIS_STAGE_TIMEOUT and
ANALYSIS_RSS_BUDGET_EXCEEDED. Detail caps and other local parse/collection
reasons stay on their own layer/side; all ceilings and the batch durability
contract remain fixed. Four synthetic regressions accompany the change.
Complete B1 saved-input and G1–G5 acceptance before beginning B6; local commits
only, VERSION 1.10.0-dev, no target/device execution or push.


## WP-17 B1-W5 local acceptance

W5 is PASS after two fresh runs: 117083 identical core records, 573 unchanged INCOMPATIBLE, all 216 frozen observations restored, no old core records or original COMPLETE objects lost. Phase 1 is 459.487/922.686 seconds within the unchanged 1200-second budget; G1–G5 pass. Phase 2 remains PARTIAL and supplies no runtime conclusion. Evidence: `work-packages/WP-17/W5_ACCEPTANCE.md` and `W5_ACCEPTANCE.json`. B6 starts only after this separate acceptance commit; no push is authorized.


## WP-17 B6 — explicit VDFS content-only suppression

After the separate B1-W5 acceptance, implement the owner-approved `xattr_restore: suppress` option only for trusted VDFS extraction. The sealed in-memory BPF filter applies only to extraction, with architecture/x32 rejection and success-without-execution for xattr setters; default VDFS and all other formats retain their previous behavior. A suppressed extraction requires clean exit zero, no VDFS error lines, exact regular-file/folder listing and existing integrity/resource/cleanup guards. Mark all affected security metadata NOT_RESTORED, preserve the marker through every report path, and never invent syscall counts. Keep VERSION at 1.10.0-dev, the kit unchanged, and all commits local; no rc package, device contact or target execution.


## WP-17 B6 local host acceptance

B6 passes scoped host validation at `d5c095e4247719363d4f280f599f3cfaf5c2888a`: 18 new tests, full suite 968 in each mode with zero failures/errors; real bwrap fixture exits 255 with zero files by default and exits zero with three files under suppression, cleanup VERIFIED. Metadata-loss propagation and both entry points pass. DEFAULTS and the kit remain unchanged; native VDFS remains Preview. See `work-packages/WP-17/B6_ACCEPTANCE.md` and JSON for evidence, limits and recorded process deviations. All commits remain local, with no device contact, target execution or package build.


## 1.10.0-rc1 candidate packaging and authorized fast-forward publication

The PM accepts B1-W5 and closes B1. Independent B6 rerun is 18/18 and its BPF rule table is accepted; VDFS remains Preview pending native validation. The previous read-only public-source lookup deviation is accepted; future external access must be raised in the report first. The owner authorizes this candidate-only fast-forward push to main after G1–G5 and privacy checks, with no branch/tag/Release/PR/API/force push. Freeze functionality, tests, limits and both kits at the accepted development source; change only version and documentation. Clarify that formats replaces the complete default map and program paths must match the selected bootstrap, including the /usr/sbin EROFS layout. Preserve all earlier packages.


## 1.10.0-rc1 packaging STOP at G5

G1–G4 pass; two fixed-commit archives are byte-identical and all source/installed tests pass. G5 stops because the private rehearsal harness supplied a nonexistent packaged example report path, yielding exit 3 / LAYER_SUMMARY_UNAVAILABLE FileNotFoundError. Packaged examples contain no run-summary.json. This is an acceptance-input error; no production defect is established. Follow the owner stop rule: retain the local unaccepted candidate and evidence, perform no retry and no push. See hq-package/v1.10.0-rc1/ACCEPTANCE.md.


## 1.10.0-rc1 authorized G5 completion

The PM accepts the previous missing-report-path stop as an acceptance-input error. In the separately authorized continuation, retain the exact original rc1 archive and build commit, freshly unpack it and run its demo to generate a real full report before the kit call. G5 passes: 12 demo scenarios / 16 Markdown surfaces; summary revision 9 exits zero with matching canonical plan SHA and 82 unchanged report files; native revision 8 host-only fresh and resume runs exit zero with both scopes COMPLETE, and changed input is rejected with exit 3 at RESUME_VALIDATION. Reference and prepared-output hashes are preserved on resume. G1–G4 are retained; the package is not rebuilt and both kit hashes remain unchanged. G1–G5 PASS supports the owner-authorized ordinary fast-forward push after privacy and remote-head checks. VDFS remains Preview pending native intranet validation; no device or target execution. Evidence: hq-package/v1.10.0-rc1/ACCEPTANCE.md and workspace-local G5_FINAL.json (SHA-256 `1df1a2036c6eec3cee03da6bce05f91c38066b3dd6c2b1f07fd94d01d2bca929`).


## B6b stop on directed-test failure

The real namespace measurement proves only DAC_OVERRIDE (CapEff 2), NoNewPrivs 1, private 0644-directory creation and read-only denial, without a selected UID override. The draft then fails its host-side canary readback because owner traversal is restored only in the later cleanup block. Directed results are 24 run / 21 PASS / 1 FAIL / 2 ERROR. Follow the owner stop rule: retain the draft and evidence locally; do not apply the proposed probe-directory readback correction, retry, bump rc2, build or push. No additional capability or EROFS/non-suppressed change is justified. See work-packages/WP-17/B6B_STOP.md.


## B6b authorized probe-readback correction

The PM accepts host namespace evidence for DAC_OVERRIDE alone (CapEff 2), NoNewPrivs 1 and read-only EROFS denial without a UID override. Apply only the newly created private probe directory chmod 0700 after VERIFIED process cleanup and before canary readback. Preserve the earlier STOP record and failure counts. Directed tests pass in both modes: 25/25 normal; 21 PASS and 4 named SKIP without optional tools. Record live unreadable-entry observations for suppressed extraction; inaccessible content is excluded from live totals and remains subject to unchanged final inventory limits. No device, target execution, other-format change or increased limit is authorized.


## 1.10.0-rc2 candidate preparation

The owner authorizes rc2 packaging and ordinary fast-forward main publication only after G1–G5, fixed-commit reproducibility, privacy checks and the unchanged remote-main precondition pass. VDFS remains Preview pending native validation. Keep both kits and earlier archives unchanged. EROFS and non-suppressed sandbox arguments retain their previous behavior; no UID override, namespace-map change, additional capability or limit increase is used. G5 must consume a newly generated full demo report from the freshly unpacked rc2 package.


## 1.10.0-rc2 accepted local gates and conditional publication

G1–G5 PASS from fixed build `60b0897e80c0210a152ae9a2c54f5eea20967233`. Source: 975 tests per mode, normal 960 PASS / 15 SKIP and restricted 950 PASS / 25 SKIP. Installed: 960 tests per mode in each of two identical builds, 945 PASS / 15 SKIP and 935 PASS / 25 SKIP. Zero failures/errors in this authorized continuation. Directed 25/25 normal and 21 PASS / 4 named SKIP restricted. Archive SHA-256 `5b2628b135b39320392cb9d54bb2b9bb271fceef57b34398f220cd3b665075d0`, 816710 bytes, 296 files; 295 inner checksums pass and 124 scripts equal the fixed source.

G5 uses a newly generated full static report from the freshly unpacked rc2 demo, confirmed COMPLETE before the kit call. Summary revision 9 exits zero and preserves 82 report-file hashes; native revision 8 host-only fresh/resume exits 0/0 and changed input is refused with 3 at RESUME_VALIDATION. Both kit hashes are unchanged. Preserve the original B6B_STOP.md record and its authorized continuation. The minimal probe-directory readback fix and final-limit control close the local stop; vendor VDFS stays Preview pending intranet validation. Final privacy/disclosure checks and unchanged remote-main identity remain mandatory before the owner-authorized ordinary fast-forward push. No device, target program, other-format behavior, UID map, additional capability or analysis limit is changed.


## B6c — exact VDFS volume-summary path counts

PM native evidence for both sides shows exit zero, no VDFS errors and verified suppression/capability admission; the volume files counter includes regular files and symlinks, including links to directories. The previous strict regular-only rule rejects this complete content tree. For VDFS_VOLUME_SUMMARY only, strict admission now tries exact REGULAR_PATHS then exact NON_DIRECTORY_PATHS; NON_DIRECTORY_UNIQUE_INODES remains forbidden in strict mode. Folder/root rules, completeness, optional byte totals, exit/error/identity/cleanup/resource gates and other listing formats remain unchanged. Receipts retain the actual matched basis. Reproduction with fabricated regular files and both symlink types fails on the published baseline and is expected to pass with the narrow correction; off-by-one, inode-only and legacy-format controls remain rejected. Vendor VDFS stays Preview pending native rc3 validation. No kit, device, target execution or analysis-limit change.


## 1.10.0-rc3 local acceptance and authorized publication

B6c G1–G5 PASS at fixed build `5bb2e8362077ed624666806d8fe215795ce742dc`. Source 978 tests per mode (963 PASS / 15 SKIP; 953 PASS / 25 SKIP). Each of two byte-identical packages runs 963 installed tests per mode (948 PASS / 15 SKIP; 938 PASS / 25 SKIP), zero failures/errors. Archive `527cde64919f8caa56102159b7975a236b8bb9169f580d24272168969e769820`, 817314 bytes / 296 files; 295 internal checksums and 124 script identities pass. Fresh installed demo and both unchanged kits pass; host fresh/resume succeeds and input mutation fails closed. VDFS stays Preview pending native rc3 validation. Only the exact vendor strict-count contract changes; no other gate, format, limit, kit, device or target execution change. Final privacy and unchanged-remote fast-forward checks remain required.


## WP-18 development authorization

Start from accepted 1.10.0-rc2, fast-forward synchronized before editing; develop 1.11.0-dev as separate local commits per item. No push, device access, target execution, increased limit or kit change is authorized. Implement deterministic TAR-member selection, bounded trusted EXT extraction, actionable EROFS diagnostics, explicitly allowlisted HTTP repository inputs, focused risk exports, progress, dependency-delta reporting and sanitizer observations. Research alternative closure providers without changing grading. Synthetic tests use only loopback services. Native revalidation and count-only research outputs stay workspace-local; unexpected replay changes require explanation or a stop.


## WP-18 A1: explicit TAR payload identity

Use preparation.tar_member as an exact canonical relative member name, independently of GPT partition names. A uniquely recognized EXT rootfs.img has DEFAULT_ROLE; a sole recognized payload retains automatic selection. Other multi-payload archives fail with bounded member candidates and configuration guidance. Normal Rootfs TAR handling remains unchanged; filenames never establish format.


## WP-18 A2: trusted EXT content extraction

Reuse the release preparation read-only bwrap projection with admitted host debugfs/e2fsck. A single unchanged extraction deadline covers version, read-only filesystem check, strict recursive ls -p inventory and rdump. Bound captures, live bytes/entries, disk reserve, VERIFIED process cleanup and final source/tool identities remain mandatory. Independently match all extracted paths/types and regular-file sizes against the listing, not an assumed inode total. Ownership and security metadata are NOT_RESTORED. Real synthetic EXT4 extraction and a listing mismatch/size-limit rejection pass without root or image execution.


## WP-18 A3: actionable EROFS unsupported-feature diagnostic

Keep EROFS_FEATURE_UNSUPPORTED and feature validation unchanged. Explain the explicitly trusted matching-bootstrap fsck.erofs alternative through the native validator preparation config, and document the complete formats override and its replacement semantics. Extra-device restrictions remain unchanged.


## WP-18 A4 explicit HTTP acquisition

Share an empty-by-default HTTP host allowlist between snapshot and repository clients. Preserve HTTPS verification, refuse TLS downgrade and reject off-boundary redirects. Resolve standard architecture/noarch layouts from SHA256-verified repository metadata; retain bounded resumable downloads, per-package digest checks and private-database signature checks when keys are supplied. Record HTTP_UNVERIFIED in provenance and reports. Tests contact loopback only. No external repository or host is contacted.


## WP-18 HTTP continuation before rc3 rebase

Resume the preserved original development checkout. Reuse reviewed local HTTP implementation and controls: explicit empty-by-default host allowlist, HTTP_UNVERIFIED provenance, metadata/package checksums, bounded resumable architecture/noarch package acquisition, no off-boundary redirect or TLS downgrade, incremental metadata parsing and private RPM signature verification. Exact filename removal and verified signature records prevent filename text from establishing authentication. Unsigned digest-only output is NOT_PRESENT; malformed or missing signature receipts fail closed. Tests use loopback only; real unsigned RPM Payload workflow and synthetic signature receipts are distinguished. Preserve all earlier state in verified local backups; no push, device, target execution, limit increase or kit change.


## WP-18 B5 observed-importer risk projection

Publish confirmed-risk.csv for INCOMPATIBLE findings carrying observed baseline-importer evidence, with symbol/provider/count and bounded importer examples. Put its count first in the compact summary and human report. This is an evidence-filtered projection, not new grading or proof of actual loader binding; IDs, statuses and reasons remain unchanged.


## WP-18 B6 bounded report triage files

Write incompatible and unknown CSV projections in the same pass and with exactly the main findings CSV cells/schema; do not depend on SQLite. Configure compact high-risk preview length at report.high_risk_findings, default 5 and maximum 200. No detector outcome, underlying Finding or analysis resource limit changes.


## WP-18 B7 observable stage progress

Publish bounded atomic run-progress.json with stage, completed/total jobs, counting unit and the unchanged phase budget. Throttle counter publication; log each stage transition in run.log without per-object durability work. Status retains the final receipt exit code and also exposes progress. Job completion counts include attempted work with gaps and are not coverage or compatibility credit. Batch counts pairs; collection counts content groups or archives. No deadline, worker, RSS or storage limit changes.


## WP-18 B8 directional dependency observations

Keep the existing DT_NEEDED_CHANGED Finding identity and UNKNOWN grading; add needed_added/needed_removed, a dedicated CSV and separate entry/object counters. This deliberately changes the dependency-statistics presentation only; no availability conclusion is added.


## WP-18 B9 absent database guidance

A rootfs RPM_DATABASE_NOT_FOUND observation points operators to a repository from the same build for package coverage. Available packages still do not prove installation; missing unrequested inventory remains informational and does not lower execution. No package or compatibility status is upgraded.


## WP-18 B10 sanitizer report separation

Observe sanitizer dependencies and dynamic import/export prefixes independently per side. Group symbols in their own CSV and display an opening warning that size deltas are not directly comparable. Preserve existing instrumentation grading and every Finding ID/status/reason. NOT_OBSERVED is not evidence of a non-sanitized build; neither observations nor symbol grouping establish runtime compatibility.


## WP-18 development-version documentation consistency

The initial full source suite ran 1000 tests and found two version-documentation mismatches after changing VERSION to 1.11.0-dev. Synchronize the Skill title and current guide family; keep accepted rc2 archives and every historical package untouched. No detector, grading or test expectation is weakened. Retain the initial failure log and rerun both full modes on the corrected development source.


## WP-18 C11 alternative-provider research only

The saved 573 incompatible observations comprise 572 export removals and one size increase. Other candidate available objects export the same symbol/version for 113 removals. Of 91 removals with observed importers, 90 have alternatives in every observed consumer's name-based dependency graph; only one has all such graphs uniquely resolved and inventory-complete. All 8672 consumer associations are DSOs without a proven root context; Loader environment/cache completeness are false. Confirmed downgrades remain zero. Preserve provider contract Findings and resolver gates. Any future consumer-satisfaction refinement needs complete Loader, version, ABI and execution-context evidence and an explicit policy. See ALTERNATIVE_PROVIDER_RESEARCH.md; raw data and names remain local.


The next documentation gate exposed additional root Quick Start/release-family headers still naming the prior family. Synchronize every file checked by that existing gate, retaining historical package identities and acceptance claims. No test is relaxed; all prior failure logs remain local and both full modes must pass before completion.


For running/blocked reports, the leading confirmed_risk_count is null (unmeasured), rather than a fabricated zero. Complete report counts retain the evidence-filtered definition.


Preparation resume identity also pins the new EXT implementation and shared sandbox module, so stale extraction logic cannot be reused after either changes. Input/tree validation and all limits remain required; no historical prepared artifact is rewritten.


Progress includes repository metadata, verified package transfers and snapshot archive transfers before analysis begins. Transfer counters distinguish verified archives from ELF jobs; stages without an existing aggregate time budget show null rather than inventing one. Existing per-request/download deadlines and traffic/count ceilings remain unchanged. The real loopback RPM workflow checks both sides' acquisition-stage log entries.


## WP-18 full source regression

The final functional source passes both complete modes: 1005 run, normal 990 PASS / 15 named SKIP and restricted 978 PASS / 27 named SKIP, zero failures/errors. This is 30 added tests over the accepted 975-test rc2 baseline. Preserve initial synthetic-fixture and version-documentation failure logs as corrected development evidence. The source is bound read-only with before/after byte hashes; test temp space remains the original 4 GiB namespace limit. Production evidence CRC/SHA, syncfs/fsync and ledger publication remain unchanged. No package is built and neither kit is changed.


## WP-18 final local acceptance

The signature-receipt correction adds one more permanent test after the earlier 1005-test checkpoint. Final source: 1006 run in each mode, 991 PASS / 15 named SKIP and 979 PASS / 27 named SKIP, zero failures/errors; 31 additions over rc2. Exact-scope rc2/development manifest replays each retain 114043 Findings and 573 INCOMPATIBLE (572 export removals, one data-size increase), with 91 observed-importer risks. Entire core sets, both manifest byte streams, main CSV and 19 quantitative summary sections are unchanged. Both reports pass all-column JSON/CSV and full-ledger verification (26392 gzip records plus five plain files each). Fresh/reuse differs only by 3041 omitted per-object DWARF UNKNOWNs and one aggregate unexecuted limitation; they are not resolved or compatible. No budget/kit/grading change, device contact, target execution, new package or push. See WP-18/FINAL_REPORT.md and EVIDENCE_SUMMARY.json; raw data stay local.


## WP-18 original-checkout continuation onto rc3

Verify and preserve the requested original checkout, its partial HTTP work and the completed local donor. Finish HTTP as one local commit before rebasing the five unpublished commits onto accepted rc3; preserve published history. Reuse separately committed existing items 5–11 and resolve documentation/test additions without losing either scope. VERSION stays 1.11.0-dev. Exact source/test union verification retains rc3 VDFS source and controls byte-for-byte; all other scripts/tests equal the previously verified development source. Current full suites and saved-input reconciliation remain mandatory before refreshed acceptance. No push, package, device, target execution, higher limit or kit modification.


## WP-18 post-rc3 local acceptance

At tested source `afbf00c3329e97250969da50c0cb2c26f74b4ce1` on accepted rc3 `79ad36f66cd3a114f17b5bea1b532fceb1ebde6a`, both complete suites pass: 1009 run, normal 994 PASS / 15 named SKIP; restricted 982 PASS / 27 named SKIP; zero failures/errors. Frozen rc3/development replays retain 114043 Findings and 573 INCOMPATIBLE (572 export removals, one data-size increase), 91 with observed importers, zero core changes and byte-identical manifests/main CSV. All 34 quantitative sections plus independent ledger/JSON–CSV checks pass. Fresh/reuse DWARF omission is documented, never resolved. Research gives zero confirmed downgrades. Original/donor state preserved; retain rc3 VDFS, old packages and kits. No higher limit, package, push, device or target execution. Updated FINAL_REPORT/EVIDENCE_SUMMARY supersede the pre-rebase checkpoint for current acceptance.


## WP-18 group A — C04 observations

Pause original SR TAR validation at input admission; no active owned process or uncommitted tracked change required a WIP commit, and preserve all evidence plus blocker commit. For owner-prioritized C04-02/03/04, add separately hashed identity/attribute observations under existing bounded reads and verified persistence. Do not rewrite legacy structural detail bytes, status, mandatory checks or Findings. PT_INTERP/role, Build ID and ARM/AArch64 fields remain UNKNOWN or explicit failures when evidence is absent/unsupported. Field-level changes are report rows, never new grading. Matrix PARTIAL boundaries include AEABI file scope and incomplete vendor/property semantics. Version stays 1.11.0-dev; no push, device, target, kit or limit change.


## WP-18 group A — C07 observations

Prioritize C07-01/03/05 for the single planned 1.11.0 delivery. Reuse captured readelf output and existing internal-symbol detail to publish separate verified observational inventories; preserve legacy exports/imports, symbol detail, matching and Finding grading. Physical rows retain type/value/size/section/binding/visibility/definition state with explicit partial or absent provenance. Public/local/undefined strong/weak/ABS/COMMON axes are not an all-FUNC intersection. Same-range/same-address/ICF and clone-name hints remain candidates only; per-table section-range unions and a preferred table prevent additive alias bytes. Missing/truncated legacy inputs stay unknown and integrity checks remain enforced. Matrix PARTIAL boundaries include actual compiler/linker identity, physical mapping and incomplete evidence. No new tool invocation, target/device, kit or higher limit.


## WP-18 group A local acceptance

C04 and C07 six owner-prioritized rows now have explicit PARTIAL boundaries and exact permanent tests. Fifteen additions give 1024 tests per mode: normal 1009 PASS / 15 named SKIP; restricted 997 PASS / 27 named SKIP; zero failures/errors. Corrected saved-input replay retains 114043 Findings, 573 INCOMPATIBLE and 91 observed-importer risks, zero core changes and all 34 old quantitative sections; all 43 old CSVs are byte-identical. Six independently verified structured tables are additive. All-column JSON/CSV and full-ledger checks pass. Original raw-TAR validation stays paused at input admission; no active process or tracked edit required a WIP. Preserve old evidence and the interrupted rehearsal; no grading, limit, kit, package, device, target execution or push change. See WP-18/GROUP_A_ACCEPTANCE.md.


## 1.11.0-rc1 owner-authorized candidate

PM accepts the A-group local implementation: all 15 independently rerun tests pass and six matrix rows remain PARTIAL. Stopping original SR TAR validation on unavailable matching originals is accepted; the owner authorizes no download and SR original TAR/EXT4 remains NOT_EXECUTED. PM-confirmed native rc3 VDFS suppress extraction on both sides is EXTRACTED_WITH_METADATA_LOSS with exact NON_DIRECTORY_PATHS listing matches; its explicit content-only route is Available, with security metadata NOT_RESTORED. Assembled-image archives, HTTP repositories and sanitizer identification await rc1 native validation. The operator-confirmed VD layout includes product at /prd and data at /opt; supplied layout provenance stays OPERATOR_DECLARED with its file hash, not independently image-proven. Package VERSION 1.11.0-rc1 with unchanged production behavior, tests, kits, limits and historical archives; G1–G5 and final privacy checks plus unchanged remote are required before the owner-authorized ordinary fast-forward main push. No device contact, target execution or external download.


## B-group X01-06 specialist referrals

The preceding rc1 task is closed as stopped with private evidence and no package or push. Start local development at its preserved documentation commit and retain the native VDFS acceptance boundaries. Specialist performance/security/endurance/product testing is EXTERNAL_REFERRAL, never auto-PASS; separate observation files and summary counts preserve existing Findings and CI rules. The matrix remains PARTIAL because independent specialist acceptance is external. No new input, higher limit, kit change, target/device action or publication.


## B-group X02-05 general exception observations

Use an optional bounded local exception file, separate from legacy waiver entries, with exact rule/object scopes, owner rationale and approval record, pinned input identities and explicit expiry/input-change invalidation. Reject blanket or unsupported selectors/conditions. APPROVED_EXCEPTION is an independent observation retaining the original Finding ID/status/reason; unsigned owner text grants neither execution authority nor reduced CI grading. Expired, mismatched, malformed and unavailable entries remain visible. No additional real input is required for implementation or tests.


## B-group C07-07 separated symbol views

Reuse verified A-group inventories and existing ABI/resolver outputs for five separate views. Internal rows require complete tables on both sides for observational differences; missing/stripped tables, unnamed rows and duplicate-name ambiguity never imply removals or identity equivalence. FUNC/OBJECT/TLS statistics preserve unknown counts rather than zero. No new ABI or loader verdict, original Finding mutation, SQLite dependency or source input is introduced. Matrix remains PARTIAL for stripped evidence, ambiguity and actual loader behavior.


## B-group C05-04 scoped resource observations

Keep existing resource totals/gates untouched. Add independent per-level deltas/ratios, zero-baseline N/A, interval unions and evidence-based inode/TAR-header deduplication through a bounded companion inventory. Original filesystem records and Finding inputs remain unchanged. Missing or inconsistent geometry/identity/ownership is unmeasured, not a duplicated or fabricated zero-byte success. Per-object raw extents are non-additive with aliases; package/image subtotals charge representatives once, distinguish header scope, and claim neither allocated disk size nor Runtime RSS. Matrix PARTIAL covers missing legacy evidence and whole-product accounting. No worker, budget, guard, target or kit change.


## B-group C03-03 local observation decision

Separate original mode, owner, special-bit, virtual-target and original link-topology observations in filesystem-metadata-observations.csv and hardlink-groups.csv. Resolve symlinks inside the image inventory only; incomplete/excluded scopes and lost ownership/link metadata remain UNKNOWN. Existing Findings and permissions are unchanged; access-policy and runtime behavior remain unverified.


## B-group C09-06 local observation decision

Add both available-set dependency graphs, edge changes, missing/ambiguous records and cycle-safe direct/transitive potential impacts in four separate CSVs. Preserve all provider candidates and existing linking Finding references. Search order, cache, namespace, secure execution and dynamic loading are explicitly unverified; graph reachability is not observed Runtime binding. Existing output and grading remain unchanged.


## B-group C02-03 local observation decision

Expose RPM header Provides/Requires, versions, file/capability/rich expressions, Conflicts/Obsoletes and weak declarations in rpm-contract-declarations.csv and rpm-contract-differences.csv. Preserve numeric flags and distinguish runtime/script phases using recorded RPM flags; missing headers, unknown flags and parallel-version pairing remain UNKNOWN. Archive provenance is AVAILABLE, never installation proof. Existing package grading and script execution remain unchanged; dependency solving is not claimed.


## B-group C03-05 local observation decision

Add nonelf-change-observations.csv for configuration, script, systemd, IPC, firmware, loader and plugin candidates and potential startup/permission/search/load impact. Reuse existing four-byte reads and verified content hashes without new source I/O. Missing magic, content or inventories remain UNKNOWN; path-only classes are candidates, not format or Runtime assertions. Original filesystem Findings and CSVs remain unchanged.


## B-group C14-01 local observation decision

Add static-toolchain-edges.csv and static-toolchain-matrix.csv: four side contexts and four observed GCC/LLVM compiler-marker cells plus UNKNOWN, distinct related Finding counts and explicit evidence grades. Linker-only/image labels/conflicting or missing compiler markers never determine a toolchain. All edges remain available-set candidates, ABI is not regraded and Runtime is NOT_VERIFIED. Authenticated complete provenance and dynamic binding remain outside this PARTIAL scope.

C03-03 scope clarification: absent installed-tree metadata is an explicit UNKNOWN observation. Available archives are never assembled into a pseudo-rootfs for metadata comparison; a proven empty non-repository filesystem is NOT_APPLICABLE. Payload namespace pairing and unrecorded original metadata remain outside this PARTIAL tree view.

Additive CSV integrity integration: all nineteen exact observation filenames join the existing plain-artifact families for SHA/length verification on reuse. No arbitrary paths or weaker acceptance are introduced. Tests: tests/test_observation_integrity.py::ObservationIntegrityTests.test_every_additional_csv_is_verified_on_reuse_and_tampering_is_rejected and test_old_report_without_observation_artifacts_still_reuses. Existing schemas, compatibility grading and legacy report reuse remain unchanged.

C03-05 archive boundary: different archive namespaces are UNPAIRED_ARCHIVE_MEMBER / UNKNOWN, never installed-file additions/removals. Keep archive members separate, report RPM_AVAILABLE_ARCHIVES scope, and leave stable cross-archive non-ELF namespace pairing outside this PARTIAL view. A pre-fix replay was interrupted during REPORT and retained privately; no partial report is accepted as validation. Regression: tests/test_nonelf_views.py::NonelfTests.test_unpaired_archive_members_do_not_claim_installed_file_addition_or_removal.


## B-group local engineering acceptance

All nine scoped implementations pass both full-suite modes and remain PARTIAL in the mandatory matrix. Final suite: 1,068 per mode; 1,053 PASS / 15 SKIP normal and 1,041 PASS / 27 SKIP restricted, zero failures/errors. Saved-input reuse retains 114,043 core records, 573 INCOMPATIBLE and 91 confirmed-risk rows; all 51 existing CSVs are byte-identical, including two nested function tables. Nineteen separate observation CSVs contain 1,218,206 rows with reconciled counts and full artifact/JSON–CSV verification. No grading change, raised limit, changed kit, device contact, target execution, download, package or push. The first unsealed replay was interrupted for the added archive-scope correction and is not accepted as a result. This is local engineering evidence, not PM/owner approval or product certification. See the count-only B-group REPORT and JSON evidence.


## Candidate fixture continuation

Owner authorizes continuation from WIP 5fcc833. Only the newly added CLI fixture changes: its injected-failure attempt uses a fresh nonexistent output directory and all assertions follow that directory. The output-empty admission, production code, existing tests, kits and limits are unchanged. Five directed tests pass locally; both synthetic host-only CLI runs exit 1 with byte-identical findings.csv, retained headline states, complete original reports, explicit optional FAILED status and discarded writer CSV/artifact entries. The WIP stop record remains historical; subsequent commits complete that WIP rather than rewriting it. Full source/package gates and unchanged-remote checks remain required before push.


## Candidate scope and continuation

Prepare 1.11.0-rc1 containing the accepted input/report and PARTIAL A/B-group work. Nineteen optional CSV families are additional observations only; isolated writer failures do not change original Findings or exit grading. WIP 5fcc833 is completed by the subsequent fixture commit, with five directed tests passing. Keep the original STOP as historical evidence. The operator-declared VD layout maps data to /opt and product to /prd; assembled-image archives, HTTP and sanitizer remain pending intranet validation. SR original TAR/EXT is NOT_EXECUTED. VDFS suppression is PM-confirmed native rc3 content-only Available; restored security metadata and Runtime remain unverified. Source/package gates, zero native-token privacy hits, fixed kit hashes and unchanged remote are required before the owner-authorized ordinary main push. No scanner/whitelist, production-code, original-test, guard, limit or kit changes in this continuation.


## Candidate acceptance after fixture continuation

Fixed build `2cbdf6317495c33c2583d8d2f32a75dab66c1bd9` completes WIP 5fcc833 through subsequent commits without rewriting its history. Source 1073 per mode: 1058 PASS / 15 SKIP normal and 1046 PASS / 27 SKIP restricted. Each of two identical archives runs 1058 installed tests per mode: 1043 PASS / 15 SKIP and 1031 PASS / 27 SKIP, all zero failures/errors. G1–G5 PASS; archive ed32a0fb40f1ea3eb36bd94eff22041487cc252ef661641c31bb59c6c8995168, 887770 bytes / 331 files, 330 internal sums and 141 script byte identities verified. Saved-input scope retains 573 incompatible, 91 confirmed-risk and all 70 CSV bytes. The two unchanged kits pass fresh installed rehearsal and host-only resume/mutation controls. Original scanner rules and whitelist are unchanged; zero native-token privacy hits and unchanged remote are required on final HEAD before the authorized ordinary main push. Candidate-only scope, operator-declared layout, pending intranet features and original TAR/EXT NOT_EXECUTED remain explicit. No download, device contact, target execution, raised limit or weakened gate.

Candidate staged privacy review passed with zero hits across 94 changed paths and 2,524 private native tokens; the original scanner and whitelist remain unchanged. The retained WIP is completed by subsequent fixture, candidate and seal commits.


## Local empty installed-RPM reporting correction

A successful zero-row query becomes EMPTY with RPM_DATABASE_EMPTY, returned_records 0, query_status COMPLETE and installed_count unavailable. Inventory execution is PARTIAL rather than COMPLETE/FAILED; existing strict and coverage gates remain in force. Package completeness/ownership must not be concluded from the zero rows. The collector preserves the explicit reason without requiring a tool-failure field, and Markdown/HTML/JSON receive same-build repository guidance. Nonempty installed queries and archive availability remain unchanged. Four synthetic cases cover empty, nonempty, missing database, typed manifest validation and report/receipt propagation. One initial new test had an incorrect collect call signature; its log is retained and the fixture correction passes. Source VERSION is 1.11.0-dev; no package or push.

Empty-query regression acceptance: 1,077 tests in each mode, 1,062 PASS / 15 SKIP normal and 1,050 PASS / 27 SKIP restricted; zero failures/errors. The prior real-database test initialized an empty database and expected COMPLETE; its assertions now require EMPTY / RPM_DATABASE_EMPTY, an unavailable installed count and unchanged source bytes. The first full-suite failure is retained as evidence of the corrected old expectation.


## Local system-root provenance correction

Use SYSTEM_ROOT_SELECTED only when the selected root is absent from the explicit partition layout. Record SYSTEM_PARTITION_CONFIG or PARTITION_LAYOUT_ROOT as the selection basis. Explicit root and other layout mappings retain OPERATOR_DECLARED, the original layout-file digest and mapping digest; only these explicit mounts count toward operator_declared_mounts. Synthetic tests cover configured root, inferred explicit root, and both selectors together, including persisted assembly, resume, collected manifest and run-summary propagation. No mount/extraction, permission, resource or Finding rule changes.

Root-provenance regression acceptance: 1,080 tests per mode, 1,065 PASS / 15 SKIP normal and 1,053 PASS / 27 SKIP restricted, zero failures/errors; all three directed cases pass. Explicit mount digests and image-derived mount evidence remain unchanged.


## Local observation-writer measurement after reporting fixes

The saved-input SR replay retains 114,043 core records, 573 incompatible and 91 confirmed-risk, with all 70 existing CSVs and both manifests byte-identical to the accepted same-contract control. Both installed inventories remain nonempty COMPLETE, 1,248 records per side; RPM-state differences 0. Independent ledger/CRC and 20-column JSON–CSV checks pass. Seven new regression tests bring the final suite to 1,080 per mode, zero failures/errors. Private process-only hooks measure all nine writers and 1,218,206 rows; maximum sampled incremental RSS is 39,682,048 bytes, below the 1 GB trigger. Shared model memory, allocator reuse, single-size sampling and the unrequested waiver path limit the result; no production optimization or grading change is inferred. Preserve the established fresh/reuse DWARF gap as unexecuted, not resolved. Count-only report and evidence are recorded in WP-19/REPORT_FIXES.md and REPORT_FIXES_COUNTS.json. No package, push, device contact, target execution, new input, kit, guard or limit change.


## Local HTTP correction R1: literal repository components

Repository URL path segments allow a literal colon after the first character; snapshot filenames retain their stricter contract. Raw control characters, userinfo, query/fragment delimiters, traversal, separators and percent-encoded components remain rejected. Metadata location hrefs explicitly reject colons at every level. Content-addressed local cache names are unchanged. Four loopback/synthetic tests pass, including the distinction between repository-base paths and metadata locations. VERSION remains 1.11.0-dev; no package, push, external download or device work.


## Local HTTP correction R2: pair-wide metadata preflight

Separate URL admission, bounded metadata preflight and verified package acquisition. Admit all remote sides before any request, then verify both metadata inventories and existing package/byte/RSS limits before any RPM request. Preserve per-side content-addressed caches, resume, checksum and signature behavior. Eight admission tests pass; request journals prove zero package requests on either-side metadata failures and candidate count/byte violations.


## Local HTTP correction R3: final failed workflow summaries

Caught run failures replace the admitted attempt's RUNNING summary before completion receipts are finalized. Preserve structured exception codes, class and root-candidate counts; repository transport failures map to REPOSITORY_HTTP_ERROR, rejected components to REPOSITORY_URL_COMPONENT_REJECTED. Unknown typed analysis exceptions get explicit class-based fallback codes. Status includes reason_codes and still verifies receipt/summary identity. A returned workflow without a final summary fails closed instead of retaining RUNNING. Twelve loopback/synthetic admission and finalization tests pass; input/output admission gates and exit semantics are unchanged.


## Local HTTP correction R4: bounded snapshot repository discovery

Probe direct and parent repodata before traversing only the supplied snapshot's repos/repository/architecture/packages shape. Accept only validated relative one-component child links; literal project colons stay in paths. Exclude debug/debuginfo components, cap each listing at 64 entries and existing metadata bytes, stop at three child levels, and refuse discovery redirects. An optional rpm_repository.discovery_arch selects an exact architecture; without it, only a unique available root is accepted. Missing/ambiguous roots produce address-free REPOSITORY_ROOT_NOT_FOUND / REPOSITORY_ROOT_AMBIGUOUS with candidate_count. Preserve direct/packages-parent lookup and record discovered, selected_relative_path and selected architecture. Twenty-five loopback/synthetic tests pass, including limits, count-only failed summaries, metadata failures and zero-RPM preflight. No cache naming, trust boundary, signature/checksum, runtime or analysis-limit changes.


## Local HTTP acceptance before rc2

R1–R4 add 25 loopback/synthetic regressions. Full source suites: 1,105 per mode, normal 1,090 PASS / 15 SKIP and restricted 1,078 PASS / 27 SKIP, zero failures/errors. Both URL admissions and both metadata inventories precede any package download; journals prove zero RPM requests on preflight failure. Specific failed summaries/status codes and bounded count-only root discovery pass. Saved-input SR replay retains 114,043 records, 573 incompatible and 91 confirmed-risk, with all 70 CSVs and both manifests byte-identical; full ledger/CRC and 20-column JSON–CSV verification pass. Preserve manifest-reuse and native-HTTP validation limits. No grading, cache naming, kit, guard, budget, package or push change; no device contact or target execution.


## Local review corrections S1–S8 acceptance

Retain 1.11.0-dev with no package or push. Each requested defensive correction has a reproduced counterexample and a passing regression; 19 new tests raise both full-suite modes to 1,124 run with zero failures/errors (normal 15 SKIP; restricted 27 SKIP). Reject contradictory complete-export manifests without normalizing production data; synthetic fixtures explicitly declare consistent status. Propagate actual child CI failures while preserving report-only resource observations. Both candidate-only ELF gap cases reproduce and now lose full coverage credit; the explicit 100% CI threshold fails without changing the default unknown policy. Saved-input SR reuse preserves 573 INCOMPATIBLE, 91 confirmed-risk, all 70 CSVs and both manifests byte-for-byte, with full ledger/CRC and 20-column JSON–CSV verification. Keep manifest-reuse/DWARF and real-Runtime limits explicit. Existing privacy rules pass without whitelist changes. No changed kit, raised limit, device contact or target execution. See WP-19 REVIEW_FIXES.md and REVIEW_FIXES_COUNTS.json for commit/test attribution and retained local evidence boundaries.


## Local snapshot directory-link correction

Directory-listing child names may strip one dot-slash prefix and decode percent escapes once before the unchanged component admission. Decoded original names retain set-based deduplication and literal URL concatenation. Explicit user URLs remain canonical-only; unsafe separators, double encoding, traversal and remote URLs remain rejected. Four new loopback regressions reproduce two former root-not-found errors; all 29 repository-admission cases and both 1,128-test full-suite modes pass with zero failures/errors. Saved-input SR reuse preserves 573 INCOMPATIBLE, 91 confirmed-risk, all 70 CSVs and both manifests byte-for-byte; core and full ledger/CRC plus 20-column JSON–CSV reconciliation pass. Existing privacy rules give zero hits. Retain 1.11.0-dev, unchanged kits/limits and manifest-reuse limitations; no package, push, device contact or target execution. See WP-19 HTTP_LISTING_FIX.md for the four test names and acceptance boundaries.


## 1.11.0 formal local delivery authorization

Owner authorizes a version/document/package-only local seal from 9c9478a, with no push or tag. Freeze scripts, tests, kits and builder bytes. Document supported image/RPM/HTTP/snapshot-root routes, explicit architecture discovery, the 105 implementation mappings within 114 requirements, PARTIAL A/B scope and nine C/D NOT_EXECUTED validations with individual prerequisites. Retain checksum-versus-authentication, no-key signature, slow-send total-time, VDFS metadata-loss, operator-layout, no device/sanitizer execution, original SR TAR/EXT and manifest-reuse limitations. G1–G5, independent double build, original privacy scanner and unchanged whitelist are required before sealing. Historical packages remain unchanged.


## 1.11.0 formal local delivery acceptance

Fixed build `a0deba0a2a32358442ad18df3aa919db21dfc238` passes G1–G5 without functional-code, test, kit or builder changes. Source suites 1128 per mode: 1113 PASS / 15 SKIP normal, 1101 PASS / 27 SKIP restricted, zero failures/errors. Each independently built installed package runs 1113 tests per mode with zero failures/errors; 15/27 skips. Both archives equal `18967baf882d90937aff8801b0df6cfe630f1011e32814f21082cd27bb15df7a`, 909210 bytes / 335 files, 334 internal sums and 141 script byte identities. All twelve demos, Markdown/anchor/disclosure guards and both unchanged kit rehearsals pass, including host-only resume and changed-input refusal. Saved-input SR reuse retains 573 INCOMPATIBLE, 91 confirmed-risk and all 70 CSV bytes, with full ledger/CRC and JSON–CSV reconciliation. Preserve the 105 implementation mappings versus nine unexecuted validations, intranet-only unauthenticated HTTP/no-key signatures/slow-send limits, metadata-loss and operator-layout boundaries, no device/sanitizer execution, and original SR TAR/EXT NOT_EXECUTED. This is a formal local static delivery, not product certification; final original privacy scan passed with zero hits across 117 changed paths and 2524 native tokens, with no whitelist expansion. No push or tag is authorized or performed.


## 1.11.0 generic vendor-image wording and local reseal

Owner-authorized documentation-only continuation from 7974edf; fixed rebuild `53f930e03314a48912b3640896a5e4667c2f804c`. Replace the two platform-specific EROFS descriptions with generic VD image-feature wording, retaining the remainder of each sentence. VERSION, scripts, tests, both kits, builder and support/validation limits are unchanged. G1 and G4 are explicitly reused from the prior accepted seal, not rerun (source 1128 per mode; saved-input SR 573/91 and 70 unchanged CSVs). New G2, double-build G3 and installed G5 pass. Each new archive runs 1113 installed tests per mode, 1098/1086 PASS and 15/27 SKIP, zero failures/errors; twelve demo scenarios, Markdown/anchor/disclosure guards, 334 sums and 141 script identities pass. The current archive is `d52ee85afc1b6ce5c6707a7198fc2652583b4180827b94447649e60c5fe47e03`, 909210 bytes / 335 files, superseding current-file digest `18967baf882d90937aff8801b0df6cfe630f1011e32814f21082cd27bb15df7a` without rewriting history. The prior package has a verified local backup. Only the image-preparation guide and its checksum differ inside the archive. Non-archive retired-token search is zero; final original privacy scan passed with zero hits across 118 changed paths and 2524 native tokens, with no whitelist change. No push, tag, device contact or target execution.


## WP-20 baseline before changes

Unmodified c1b8691 saved-input SR replay measured before any production edit: 411.272499 seconds, 2,350,642,842 logical report bytes / 30,767 files. Retain 573 INCOMPATIBLE, 91 confirmed-risk, all 70 old CSVs and both manifests, independently verified. Inherited codegen pairs: same-content 65, compared 2244, deferred 728, unpaired 8; replay does not rerun collection. Begin 1.12.0-dev local-only work; preserve detection, existing CSV bytes, guards, default budgets and both kits. No push/package/device/target execution.


## WP-20 existing-result library triage

Add triage.csv from the existing confirmed-importer risk predicate and full baseline importer sets, deduplicating consumers across symbols and review group IDs across rows. Do not infer Runtime binding or mutate Findings. Preserve unknown package ownership and incomplete importer inventories explicitly. Sort by distinct affected importers, then confirmed count and stable package/path; show twenty libraries first in Markdown and both HTML modes with closed details. Keep the original confirmed headline and CSVs; the former first-line-only assertion is updated for the explicitly requested new first section.


## WP-20 lossless blocked evidence storage

Pack eligible large-report object detail and raw evidence into bounded indexed gzip blocks, retaining every original compressed byte and logical CSV reference. Shard and member SHA/length/CRC verification and filesystem durability precede original-file removal and schema-2 ledger publication; failures remain incomplete. Keep schema-1/per-file reads and report.evidence_storage=files, bounded random access, object-ID/ref retrieval, virtual-source integrity checks and unchanged enhanced-index input budgeting. Do not pack manifests, CSVs or navigation pages. Small reports and oversized individual members retain per-file storage. Existing ArtifactBatch durability regressions and new packed/read/reuse/corruption/failure tests pass; the real SR file/byte target remains for final measured acceptance.

### WP-20 codegen scheduling

- Changed object pairs use deterministic barriers: observed-importer confirmed risks, other existing risks, pending review, other uncertainty, then ordinary pairs; identical bytes stay skipped. The original decoder budget and worker count remain unchanged.
- The summary records pair categories, completed/partial/deferred counts and ranking. Manifest replay retains inherited observations and explicitly does not invent a new scheduling measurement. Three host-only scheduling tests pass; no Finding is reclassified.

### WP-20 bounded repository concurrency

- One bounded shared pool serves both admitted repositories after both metadata preflights. `download.workers` defaults to 4 and is capped at 16; request journals, verification observations, signature checks, receipts and progress remain ordered.
- Retry traffic uses shared per-side byte accounting. Workers cannot publish completion receipts; one failed archive fails the acquisition. Four loopback-only regressions pass, including cross-side concurrency and zero package requests after metadata failure.

### WP-20 absolute transfer deadlines

- Body reads use one socket read at a time, checking the absolute deadline before and after each read. Socket waits are bounded by the remaining deadline; redirect hops and retries share the original transfer deadline. An exhausted deadline is DOWNLOAD_TIMEOUT and is not retried.
- Three host-only tests pass, including continuously trickled metadata and archive bodies. Existing snapshot transfer tests pass. The current slow-body limitation is removed; count, byte, checksum, resume and redirect boundaries are retained.

### WP-20 local acceptance

- Both source modes pass 1152 tests with zero failures/errors (15 and 27 named skips). Saved SR replay retains 114043 core records, 573 incompatible Findings, 91 confirmed risks, all 70 original CSV bytes and both manifests.
- Final report files decrease from 30767 to 4504 (85.3609%); bytes from 2350642842 to 2341820164. Whole-report evidence/CRC and all twenty JSON/CSV columns reconcile. Object-ID reading passes. Codegen collection remains unexecuted under manifest reuse; inherited pair counts do not prove the new ordering was run on native inputs.
- Privacy/publication checks retain the original rules and whitelist. Both kits remain byte-identical. VERSION remains 1.12.0-dev; no package, push, device contact or target execution.

### WP-21 section-presence observations

- Add replacement probes after existing Finding finalization, with a distinct analysis origin and UNKNOWN-only findings; confirmed-risk and original core fields remain separate. New CSVs retain full section type/flags/bytes and normalized-name aggregates.
- Build-ID removal is independent of the old ignore setting. Prelink observes both performance and security; referenced loadable linker sets need explicit baseline symbol references. Incomplete/unpaired structure never proves absence. Four synthetic tests pass. No device, target execution, download, package or push is authorized.

### WP-21 ELF-kind transitions

Complete paired execution-kind and interpreter evidence produces additive ELF_KIND_CHANGED observations. Executable-to-library transitions are HIGH; other supported transitions are MEDIUM. UNCERTAIN remains unverified. Three synthetic tests pass.

### WP-21 hardening observations

PIE, RELRO, immediate binding, stack protection, fortified imports and explicit stack execute permissions are compared per binary. Only observed regressions emit UNKNOWN/MEDIUM; incomplete imports and absent stack evidence remain partial. Three synthetic tests pass; exploitability is not assessed.

### WP-21 ARM unwind coverage

Bounded optional table reads occur after existing structure/inventory parsing and keep failures isolated. Exactly-one unwind words are counted in either byte order; a ten-percentage-point ratio rise is an UNKNOWN/INFO observation. Legacy manifests expose geometry-only counts with unknown contents. Four synthetic tests pass; budgets are unchanged.

### WP-21 neutral comparison labels

Display labels come from the two configured comparison toolchains, falling back to baseline/candidate. Static and enhanced pages escape labels; machine column keys and collected compiler evidence retain their original identities. Three synthetic tests pass.

### WP-21 declared replacement focus

Jobs accept only the six explicit replacement categories, also available through comparison configuration and the CLI. Declared scopes place related check outcomes first and list missing evidence plus target behavior as unverified; they do not establish causality. Four synthetic tests pass. No declaration retains the prior triage-first layout.

### WP-21 cross-runtime standard-type boundaries

Existing bounded SONAME/ABI traversal supplies conditional available-set process closures. A version-matched imported/exported mangled standard-type candidate between differently attributed C++ runtime families produces UNKNOWN/HIGH. Ambiguous or incomplete closure stays unverified; no actual loading or binding is asserted. Three synthetic tests pass.

### WP-21 exception/unwind provider conflicts

Multiple distinct objects exposing unwind/exception functions from disjoint attributed runtime families generate UNKNOWN/HIGH per conditional process closure. Providers outside the dependency closure do not count; incomplete providers keep the check unverified. Three synthetic tests pass; actual symbol selection remains unproven.

### WP-21 time/large-file API-mode hints

Only 32-bit observed API imports provide mode hints; absent or mixed APIs never prove a macro setting. Differing legacy/wide hints on a consumed dependency edge produce UNKNOWN/MEDIUM. Three synthetic tests cover wide, legacy, mixed, absent and non-32-bit evidence. Layout and actual interoperability remain unverified.

### WP-21 dynamic glibc component observations

NSS declarations, bounded conversion-module configuration, locale data and external private imports are observed separately. Missing-file findings require a complete image path inventory; repositories never masquerade as installed files. Newly collected conversion text has a separate manifest field, leaving legacy configuration grading intact. Four synthetic tests pass. Built-in NSS services and actual dynamic search remain verification limits.

### WP-21 producer-derived option comparisons

Per-object option CSVs use explicit recorded debug producers. Absent switches are unknown, multiple translation-unit options stay partial, and no producer evidence makes the pair NOT_EXECUTED. No Finding or macro default is inferred from missing options. Three synthetic tests pass.

### WP-21 kernel compiler/CFI observations

Three explicit image kernel-config keys are compared. A candidate CFI declaration plus a module attributed to another compiler by its comment produces UNKNOWN/HIGH. Missing or multiple kernel configs and missing/mixed module attribution remain unverified. Three synthetic tests pass; no running-kernel or module-loading claim is made.

### WP-21 conservative integration checks

Four additional host-only tests preserve same-contract legacy core records and output exit behavior, respect excluded dimensions, keep missing evidence partial, and accept explicit relocation references for linker-set candidates. Known runtime providers are attributed by their own identity before dependency hints; unknown family stays partial. All 44 new synthetic tests pass. Fresh-versus-reuse DWARF differences are pre-existing and are not used as an equality baseline.

### WP-21 side-scoped closure evidence and attribution

Runtime closure/mode rows cover both baseline and candidate with distinct side-scoped Finding identities; explicit private time-wide APIs are recognized. Known runtime-source packages exclude companion objects from external private-import attribution, while unknown ownership remains explicit. Four further synthetic tests pass, for 48 new tests total. The mandatory matrix supplement uses distinct probe labels, preserving exactly 114 original identifiers and both matrix regression tests. No native identities are committed.

### WP-21 publication and optional-input closure

A public POSIX API spelling collided with an input executable basename in the unchanged privacy scanner. Referencing the standard-library API name as data preserves the exact API set without calling it; neither scanner rules nor allowlist changed. An optional conversion-text read failure is isolated from legacy collectors. Two further synthetic tests pass (50 added tests total); the first native replay already preserved every old core record and matched both reference counts. Final replay reuses that verified packed report with identical input manifest bytes.

### WP-21 local acceptance

Both full suite modes pass 1202 tests with zero failures/errors (15/27 named skips), including 50 new synthetic tests. SR replay preserves all 114043 original core records and all original twenty-column rows, with 573 incompatible and 91 confirmed-risk unchanged. Added UNKNOWN findings: 4104 (2503 build-ID, 634 hash, 710 hardening, 256 private imports, 1 unwind table). Repeated packed-report replay has the identical complete core set; full artifact and JSON/CSV checks pass. Closure inventory, legacy exception-table content, debug producer and kernel config gaps remain explicit. No push, package, device or target execution.

### WP-21 correction: differential private imports

The earlier 256 private-import observations are rejected as a candidate-only inventory false positive; the historical acceptance remains preserved. Only a new private import at the same path against a complete baseline can emit GLIBC_PRIVATE_IMPORT_ADDED (UNKNOWN/MEDIUM). Shared imports are PRE_EXISTING CSV observations; runtime source-package companions and conversion modules are exempt. Incomplete or ambiguous baseline evidence cannot prove an addition. All other Finding identities, statuses and reasons stay unchanged. Seven additional synthetic tests cover the differential, exemption and incomplete-evidence cases; final suite and SR counts are recorded separately. No device contact, target execution, download, package or push is authorized.

### WP-21 correction: real-input acceptance and readiness

The 256 prior private-import false positives are withdrawn; the other 117891 Finding rows are identical across all twenty CSV columns. Differential private-import additions are zero in replay and fresh collection; twelve shared-import rows remain observational only. Both suite modes pass 1209 tests with zero failures/errors and 15/27 named skips. The identity-verified normalized Rootfs TARs were freshly collected without reuse: 573 incompatible and 91 confirmed-risk remain, with 2894 measured exception-table pairs and 301 additional UNKNOWN/INFO ratio observations. Explicit path-loss declarations still block closure checks; DEBUG_ONLY structural prerequisites prevent producer capture in these inputs; the kernel config is absent. The original flashing extraction remains NOT_EXECUTED. Missing producer fallback is a documented follow-up, not a waived gate. Full integrity and JSON/CSV verification passes; details are in the correction acceptance and count-only validation. No push, package, download, device contact or target execution.

### WP-22 environment isolation

Optional decoder identity remains in the function-evidence cache key: host ELF, digest and version admission is necessary before trusting that cache. Cache/inventory and optional-attribute tests now explicitly exclude the unrelated decoder, preserving their original zero-collector and retry-count assertions. An alternate-host suite reproduces two cache failures and retry-call contamination with an injected host ELF decoder; EROFS integration admits capabilities instead of mere existence. Non-ARM wiring uses controlled readelf-shaped replies and separately proves that failed relocation capture remains PARTIAL. Exact native binutils failure wording/version is pending PM evidence; no warning, exit or collection guard is relaxed. Eight host-environment tests cover discovery, cache, retries, failed capture and old extractor capability rejection; final full-suite results are recorded at task completion.

### WP-22 current documentation and preserved history

Current root/installed quick starts and production readiness derive their exact identifier from Skill VERSION through sync_current_docs.py; stale versions fail documentation tests. Historical root reviews and inputs move intact in scope to docs/history with an index, preserving their context and rewriting navigation. Dead raw-log links now point to the existing retirement/backup record, not invented evidence; obsolete checksum links are removed. A current sealing template requires commit, Python/tools, both suite modes, every named skip and archive digest. Relative navigation is checked across tracked Markdown; generated HQ-layout links are tied to the demo producer rather than mistaken for repository files. No archive is rebuilt.

### WP-22 synthetic example semantics

The current engine regenerates the synthetic report from its preserved fabricated manifests/evidence without target execution. Semantic expectations cover objective, execution, overall coverage, compatibility, CI, each Finding reason/status population and partial-reason inventory; a second replay must match. Two regression tests pass. Optional decoder/demangler discovery is disabled for the semantic contract; raw timing, paths and host versions are not golden fields. Original synthetic bytes remain in history and the workspace-local backup.

### WP-22 report front and bounded workflow summary

Markdown, ordinary HTML and paged HTML share the fixed conclusions / incompatible evidence / collapsed English triage / evidence gaps / next-steps front. Overall analysis coverage and observed applicable export-inventory coverage are distinct; zero tests are explicitly NOT_REQUESTED, and empty/all-zero tables are omitted without hiding unknown evidence. Workflow summary defaults to bounded valid JSON up to 4 KiB, retains headline populations and five risk previews, and --full returns the complete contract. Every main workflow subcommand has help and an example. Six new presentation/CLI tests and existing triage/example tests pass; the synthetic example is rerendered without semantic changes. Findings and gates are untouched.

### WP-22 triage alternative providers

A report-only annotation indexes matching candidate exports for the confirmed removal targets and reuses the bounded observed SONAME/ABI graph with the baseline consumers' existing contracts. POSSIBLE means every observed association has another matching provider in that conditional graph; it never proves actual Loader selection, Runtime binding or compatibility. Ambiguous path/environment context remains unverified, absent evidence is not declared absence, and partial association coverage is explicit. Uncovered confirmed-risk libraries precede all-association possible-alternative libraries, then review-only rows; original ordering remains within groups. Six synthetic tests cover graph membership, ABI/inventory/visibility/version/default matching and unchanged Findings. No grading or risk count changes.

### WP-22 Runtime-count presentation boundary

Pre-final checking caught that total test records can include compile/link-only records. The front now counts explicit execution-stage observations separately and labels retained manifest evidence as not rerun. A new synthetic regression preserves this distinction; no Runtime trust, authorization or compatibility gate changes. The first source-gate attempt was intentionally interrupted before completion, its logs retained, and final gates are rerun.

### WP-22 superseded presentation test contracts

The first completed normal suite found four old presentation expectations superseded by this task: old first-section ordering and default full summary output. The integrity test now explicitly exercises --full while retaining its exact large-receipt equality assertion; front/focus tests enforce conclusions first and declared replacement detail after next steps. Original review notices, counts and gates remain asserted. These are required contract migrations, separate from the environment failures; no retry-count assertion, collector result or skip is weakened. Final full suites are rerun with the failed attempt preserved.

### WP-22 final snapshot and archival wording

The final synthetic snapshot is regenerated after provider annotations. Repository CSV record separators and Markdown whitespace are canonicalized for review, with artifact metadata republished and both top-level/nested summary references synchronized. Semantic and full artifact digest/CRC/length checks pass. Two archival terminology lines are rephrased as “hard link” to meet the unchanged native-token scanner; originals remain in history and verified backups. No scanner/allowlist or production judgment changes.

### WP-22 local acceptance with pending native diagnostic

Both final full-suite modes run 1235 tests, zero failures/errors, with 16/28 named skip events including subtests. All 117891 SR Finding rows match across twenty CSV columns, 573 incompatible and 91 confirmed risks; only triage.csv changes among 82 prior CSVs. The unobserved/unverified alternative-provider risk library now ranks first (three importers); nineteen remaining top-20 entries are POSSIBLE, never verified binding. Summary output is 3026 bytes, and --full equals the saved summary. Twelve host-only demos and sixteen clean Markdown files plus anchor checks pass. Publication/privacy guards pass without allowlist changes; scripts and kits match the native-replay source. The exact native non-ARM tool failure cause is still NOT_VERIFIED pending PM evidence. All attempts and backups remain local; no package, push, download, device contact or target execution.

## WP-23 shared provider ABI identity

Use one runtime ABI key across provider resolution, loader checks and fallback pairing; ARM requires known nonconflicting EABI and floating-point PCS. Unknown identity remains uncertainty, including when an identically named known provider exists. Explicit path comparisons remain diagnostic comparisons. Local development only; VERSION unchanged.

## WP-23 unified image ELF pairing

Share the deterministic path-first, unique-SONAME-plus-ABI image plan across comparison, coverage and resource aggregation. Ambiguity is recorded without pairing. Publish an auditable pairing CSV in generated reports. Preserve repository elf_pairs ownership and safe-pair semantics.

## WP-23 embedded C++ runtime definitions

Record public defined C++ and unwinder signatures in non-runtime ELF as possible static embedding observations, including internal symbol inventories. Exclude runtime SONAME identities, never infer from package names, and treat family/presence changes as UNKNOWN without modifying old Findings or confirmed risk. Missing or stripped symbols do not prove absence.

## WP-23 local static acceptance

Both modes pass 1258 tests with zero failures/errors (16 and 28 skip events); 23 methods added. Saved SR replay retains all 117891 original Findings across every decoded field, with 573 INCOMPATIBLE and 91 confirmed risks unchanged. Compact table references are reindexed; serialized CSV bytes are not claimed identical. Added UNKNOWN records: 90 (EMBEDDED_CXX_RUNTIME_CHANGED=83, RELRO_REDUCED=3, BUILD_ID_REMOVED=4). Independent integrity and JSON/CSV reconciliation pass. VERSION stays 1.12.0-dev; both kits unchanged; no push, package, device contact or target execution.

## WP-25 lightweight static replacement assessment

Preserve the PM comparison-goal design byte-for-byte as deferred design; do not implement goal configuration or new acceptance policy. Group existing static failures, incomplete evidence and complete issue-free obligations for presentation only. Required-gap occurrences can overlap UNKNOWN Findings and must not be summed into a single total. Reference observations remain separate and collapsed. Runtime and external contracts remain unverified.

## WP-25 exception code locations

Preserve existing failure reason codes and exception classes while recording bounded traceback code positions in failure summaries, native-validator receipts and owned run.log files. Skill files use script-relative paths; standard-library files use basenames and other external paths are masked. Do not record source lines, locals or exception messages. A previously uncaught internal exception in the legacy engine now returns the existing incomplete/failure code with an independent receipt rather than losing the traceback at the workflow boundary.

## WP-25 prelink observation deduplication

Retain at most one prelink observation per ELF in performance, preserving the existing performance record and removing its security duplicate. If both directions occur, retain the original removal observation; the section CSV still retains both directions. Count all intentionally removed records by reason during replay. No other Finding may change after decoding.

## WP-25 native feedback and local acceptance

PM reports a successful assembled retry with 5569 INCOMPATIBLE, 352 confirmed risks, 5417/5407 ELF and 99.96% export coverage, without exhausted budgets; the first TypeError remains unexplained and two historical IDs changed without changing their reason totals. Local source suites pass 1278 tests in both modes (zero failures/errors; 16/28 skip events); SR replay preserves all 117981 decoded Findings, 573/91 and all 84 CSVs. Local cache/interleaving/budget/path-complete diagnostics did not reproduce TypeError. ID preimages/call sites are unchanged historically; the two native causes remain NOT_VERIFIED pending field-level evidence. No speculative grading, ID algorithm or runtime fix was made; VERSION stays 1.12.0-dev and this is local-only development.

## WP-25 item 6: readable static assessment

Reuse existing confirmed-risk rows for library/symbol previews, ranked by observed in-image consumer count; unconsumed incompatible records are counts only. Sort unfinished static checks and evidence-requiring UNKNOWN populations independently by count, with concrete input/tool/evidence requests maintained in one reason table and named-check fallback. BEHAVIOR_NOT_VERIFIED and RUNTIME_EVIDENCE_MISSING are runtime-only presentation exclusions; compiler-runtime static evidence is retained. Hide overlapping gap totals in the first screen. Preserve original Findings, execution/coverage status, CI gate, configuration and exit policy. VERSION remains 1.12.0-dev; local commits only, no package or push.

### WP-25 item 6 local acceptance

Both final full-suite modes pass 1287 tests, zero failures/errors (16/28 named skip events); nine new methods. Saved SR replay retains all 117981 decoded Findings, 573 incompatible / 91 confirmed risks, all 84 CSVs and both manifests byte-identical. Actual compact CLI is 3477 bytes including newline and retains export statistics. Exclude only 20746 BEHAVIOR_NOT_VERIFIED and 24 RUNTIME_EVIDENCE_MISSING gap occurrences from the static presentation; original execution, coverage and CI remain unchanged. Full before/after sections are preserved as count-only snapshots. Independent artifact/JSON/CSV checks pass. No package, push, device contact or target execution; previous native diagnostics remain unresolved.

## WP-25 item 7: per-symbol confirmed-risk previews

PM accepts item 6 after 1287 tests with zero failures and 16 skips. Group the existing confirmed records by exact symbol text including version; union full observed baseline importer paths across providers, never add stored counts or use the five CSV examples as the full set. Rank by consumers, then distinct provider files, and show five symbols. Preserve the CSV, Finding and exit contracts. Missing consumer identities do not prove a multi-provider union. Count affected required-check instances by dimension/obligation/check identity when fully attributable, otherwise name and count the aggregate check groups. Report distinct inventory object paths only when the complete gap population reconciles to actual paths; unresolved or repository-ambiguous attribution omits the object count. These are presentation counts, not changed coverage or Runtime evidence. Local commits only; VERSION unchanged.

### WP-25 item 7 local acceptance

Both full modes pass 1297 tests with zero failures/errors (16/28 skip events); ten new methods. Saved SR replay preserves all 117981 decoded Findings, 84 CSVs and both manifests byte-for-byte, with 573 incompatible / 91 confirmed-risk records and unchanged exit 1. These 91 records represent eight exact symbols across 52 provider files; the five previews have file/consumer counts 49/173, 12/13, 1/3, 6/2, 1/2. Independent importer-set and gap-count audits pass. Actual CLI is 3514 bytes including newline; expanded Markdown assessment is 3240 bytes with the reference body collapsed. Append-only count snapshots preserve item 6. No new compatibility policy, configuration, package, push, device contact or target execution.
