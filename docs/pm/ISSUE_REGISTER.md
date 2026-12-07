# Issue Register — Tizen Image Compatibility Skill

Owner: technical PM (Claude). Maintained by Codex from PM decisions. Baseline commit for all review findings: `2d43c58b8753c53f58fae906cc4c821bd6227397` (v1.5.1).

- **Sources:** "Claude review" means the PM's independent production-readiness review (2026-11-26). "Kimi review" means Kimi's adversarial source review of the same commit (labelled "v1.1" in that report), stored in `docs/pm/reviews/` if the owner provided it.
- **Evidence levels:** CONFIRMED-exec (reproduced by running the code), CONFIRMED-static (source reading), LIKELY, NEEDS_VERIFICATION, DESIGN_GAP.
- **Status values:** Open, In progress, Implemented (awaiting PM review), Verified, Closed, Deferred, Rejected, Merged.

## Release blockers and v1.5.2 scope

| Issue | Source | Sev | Evidence | Module / location | Root cause (short) | PM decision | Selected solution | WP | Status |
|---|---|---|---|---|---|---|---|---|---|
| F-01 | Claude | P0 | CONFIRMED-exec | elf.py L135, L201 | readelf prints st_size > 99,999 as 0x hex; regex accepts decimal only, so the inventory is incomplete and the marker leaks | Accept | Parse hex or decimal; marker handling; revision bump | WP-1 | Verified (PM, 2026-11-27, ae4d269) |
| F-02 | Claude | P0 | CONFIRMED-exec | elf.py L190-196, core.py L341-343 | `-r` output pushes dynsym past the 16 MiB parse window | Accept | Separate relocation call; full-output parse | WP-1 | Verified (PM, 2026-11-27, ae4d269) |
| F-03 | Claude | P1 | CONFIRMED-exec | compare.py L138-142 | Any type change is INCOMPATIBLE, including FUNC↔IFUNC | Accept | Declarative symbol rule table | WP-1 | Verified (PM, 2026-11-27, ae4d269) |
| F-04 | Claude | P1 (blocker) | CONFIRMED-exec | repository.py L55-81, L146-149 | ELF pairing is package-local; library loss across packages is reported as INFO | Accept | Repository-wide SONAME/path index; LIBRARY_REMOVED | WP-2 | Verified (PM, 2026-11-27, 323e0e1) |
| F-05 | Claude | P1 (blocker) | CONFIRMED-static | repository.py L158-163 | No DT_NEEDED or versioned-import satisfiability check in repository mode | Accept | Closed-world AVAILABLE_SET requirement check | WP-2 | Verified (PM, 2026-11-27, 323e0e1) |
| F-06 | Claude | P1 (blocker) | CONFIRMED-exec | linker.py L64, L207-249 | One finding per root × closure × import; mostly UNKNOWN HIGH by default | Accept | Memoize per (object, requirement); aggregate; NOT_EXECUTED without loader profile | WP-3 | Verified (PM, 0c40d40) |
| F-07 | Claude | P1 (blocker for VD) | CONFIRMED-exec | repository.py L258; QUICK_START | No ASan/instrumentation confound detection (Clang ASan: global st_size 40→96 B) | Accept | Build-profile detector; CONFOUNDED run status | WP-2 | Verified (PM, 2026-11-27, 323e0e1) |
| OBJ-1 | PM + Kimi K-F02 | P0 | CONFIRMED-exec | tizen_compat.py L214-221; config.yaml ci | Exit 0 means only "threshold not hit"; no objective-completion status | Accept (K-F02 merged) | run-summary.json objective block; compat_run.py exit 4 = OBJECTIVE_NOT_MET; legacy CLI exits unchanged | WP-5 | Closed (6991426 objective handoff; 16c1554 requested-work hardening) |
| AGT-1 | PM | P0 | CONFIRMED-static | 9 CLIs; SKILL.md 16 KB | No bounded summary or single entry point for weak agents | Accept | run-summary.json + compat_run.py doctor/run; SKILL.md ~60 lines | WP-5 | Closed (6991426 workflow; 16c1554 bounded integrity summary and agent guidance) |
| AGT-2 | Handover | P0 | NOT_EXECUTED | — | Real internal-agent validation missing | Accept | Drill with ClineSR after WP-5 | WP-5+ | Open |
| OPS-1 | Owner | P0 | — | — | PM/Codex continuity backup | Accept | docs/pm/ + verified local backup + push to main | WP-1 | Verified (PM, 2026-11-27, ae4d269) |
| OPS-2 | PM | P0 | NOT_VERIFIED | workspace | Local state unknown to the PM | Accept | WP-1 Step 0 report | WP-1 | Verified (PM, 2026-11-27, ae4d269) |
| OPS-4 | Claude | P0 | CONFIRMED (16 skips) | tests | Release suite passes while skipping all real RPM, EROFS and ARM tests | Accept | Real-tool CI image; skips fail under COMPAT_RELEASE_CI=1 | WP-6 | Closed for required static hardening checks; 13 optional skips itemized below |
| K-01 | Kimi K-F01 | P2 | CONFIRMED-exec | compare.py L36-37; repository.py L169-171 | Duplicate decorated dynsym names collapse in a dict; order-dependent result | Accept | Multimap; duplicates make the inventory incomplete | WP-1 | Verified (PM, 2026-11-27, ae4d269) |
| K-03 | Kimi K-F03 | P1 | CONFIRMED-exec | preparation.py L31-38 | All-zero file accepted as an empty TAR; UNKNOWN with gate PASS, exit 0 | Accept | Reject zero-member TAR without a recognized payload; exit 2 | WP-1 | Verified (PM, 2026-11-27, ae4d269) |
| K-06 | Kimi K-F06 | P1 | CONFIRMED-static | core.py L305-318 | Unbounded stdout/stderr written to disk | Accept | Bounded capture for all tools; OUTPUT_LIMIT reason | WP-1 | Verified (PM, 2026-11-27, ae4d269) |
| K-09 | Kimi K-F09 | P1 | CONFIRMED-static | report_io.py L111 | /proc/pressure/memory read unconditionally | Accept | NOT_AVAILABLE + meminfo/cgroup fallback | WP-1 | Verified (PM, 2026-11-27, ae4d269) |
| VD-1 | Handover | P0 | NOT_EXECUTED | VD workstation | Real VD sample measurement (v1.5.1) | Accept | ClineSR prompt docs/pm/clinesr/VD-1_PROMPT.md | VD-1 | Verified on the VD-1 and VD-1b samples |
| VD-2 | Handover | P0 | CONFIRMED-exec (PM) | Native repositories | Full repository acceptance | Accept | Native rc3–rc7 and 1.6.0 evidence in DECISIONS.md | VD-2 | Closed; new flashing-image assembly has a separate native-candidate gate |

## Important, scheduled

| Issue | Source | Sev | Evidence | Module / location | Root cause (short) | PM decision | Selected solution | WP | Status |
|---|---|---|---|---|---|---|---|---|---|
| F-08 + K-05 | Claude + Kimi K-F05 | P1 | LIKELY / CONFIRMED-static | erofs.py L54-56, L82-96 | Whole tree must fit a 1 GiB RAM tmpfs; unknown compat bits refused; bwrap ro-binds host `/`, `/dev`, `/proc` | Accept (merged) | Private disk scratch and minimal bind set. Unknown features fail closed | WP-4 | Fallback validated locally. Standard EROFS tools unavailable |
| F-09 | Claude | P1 | LIKELY | images.py L57; packages.py L199; debuginfo.py L89 | A single 60 s default timeout covers long operations | Accept | Per-operation timeouts | WP-3 | Verified (PM, 0c40d40) |
| F-10 | Claude | P1 | CONFIRMED-static | rpm_payload.py L236-262, L76/L94 | Serial RPM collection; Python byte-sum CRC on all payload bytes | Accept after VD-1 data | Process pool; CRC only for 070702; content-hash cache | post-RC unless VD-1 > 2 h/side | Pending data |
| F-11 | Claude | P2 | CONFIRMED-exec | compare.py L96-100 | Identical debug-only files give UNKNOWN HIGH | Accept | DEBUG_ONLY exports NOT_APPLICABLE | WP-2 | Verified (PM, 2026-11-27, 323e0e1) |
| F-12 | Claude | P2 | CONFIRMED-static | repository.py L184-204 | Version change counted as CHANGED although it is a missing requirement; roles mixed | Accept | Per-role, requirement-based counts; acceptance counts restated | WP-2 | Verified (PM, 2026-11-27, 323e0e1) |
| F-15 | Claude | P2 | CONFIRMED-exec | linker.py L89-94 | Linking verification needs security-dimension metadata | Accept | Always collect execution metadata when linking is active | WP-3 | Verified (PM, 0c40d40) |
| F-16 | Claude | P2 | LIKELY | collect.py L211-230 | Cache trusts stored JSON; no permissions; non-atomic | Accept | 0700 per-user cache; re-derive from evidence; atomic writes | WP-6 | PARTIAL (private cache permissions fixed; cached ELF JSON trust remains v1.7 backlog) |
| F-18 | Claude | P2 | CONFIRMED-exec | testing.py; runtime_authorization.py; SKILL.md | Legacy config-only Runtime dispatch | Accept | Owner conversation confirmation plus external exact environment/artifact allowlist; preserve frozen/SDB enrollment | WP-15 | Closed in candidate; config-only dispatch and changed identity negative tests in test_wp15.RuntimeAuthorizationTests |
| F-20 | Claude | P3 | CONFIRMED-exec | core.py L20 | Stale collector version 1.3.1-phase8a | Accept | Read VERSION | WP-1 | Verified (PM, 2026-11-27, ae4d269) |
| F-21 | Claude | P2 | LIKELY | rpm_payload.py L252 | `rpm -qp --xml` capped at 16 MiB | Accept | Validated per-archive XML capture limit and OUTPUT_LIMIT evidence | WP-3 | Verified (PM, 0c40d40) |
| F-22 + K-F08 | Claude + Kimi | P2 | DESIGN_GAP | report_browser.py L152-232 | No local access token; fixed port 8765 | Accept (merged) | URL token; `--port 0` default | WP-6 | Closed (16c1554 token, cookie and random port) |
| F-23 | Claude | P2 | CONFIRMED-exec | agent_view.py; run_summary.py; report_text.py | Image-controlled agent presentation | Accept | Control stripping, per-name cap and explicit data marking; raw evidence unchanged | WP-15 | Closed in candidate; hostile synthetic names in test_wp15.AgentSummaryTests |
| F-24 | Claude | P3 | CONFIRMED-static | images.py L106-140 | No disk-free preflight for TAR | Accept | doctor preflight | WP-5/6 | Closed (6991426 TAR disk preflight) |
| K-11 | Kimi K-F11 | P3 | CONFIRMED-static | images.py L188 | /proc, /sys, /run silently excluded | Accept | Record as mountpoint metadata + limitation | WP-6 | Closed (16c1554 explicit virtual-filesystem exclusions) |
| OPS-3 | Handover | P1 | Reported | tests (frozen_runtime / runtime_release interrupt tests) | Flaky interruption test | Accept | Root cause; no retries, no weakened assertions | WP-2 | Closed — not reproduced in 800 executions (200 × 4 concurrent), assertions unchanged; reopen on recurrence |
| PUB-2 | PM | P3 | CONFIRMED-static | references/implementation.md L38; examples/synthetic-report/* | Personal paths in tracked files; packaging regex misses /opt/*/<user>/ | Accept | Sanitize; widen scanner | WP-6 | Closed in current-tree hygiene; historical Git blobs remain retained |
| REQ-AGG | PM WP-2 | P1 | CONFIRMED-exec | requirements.py | Missing SONAME and baseline-unsatisfied detail floods Findings | Accept | Group by consumer and SONAME; preserve each CSV detail and counts | WP-3 | Verified (PM, 0c40d40) |
| F-07b | PM WP-2 | P1 | CONFIRMED-exec | compare.py; report.py | Rootfs comparison omitted instrumentation profiling | Accept | Share image profile and per-pair size rules | WP-3 | Closed (PM accepted 0c40d40) |
| PORT-310 | ClineSR | P1 | CONFIRMED-exec | manage.py; demo generator | Python 3.11-only hashing on a Python 3.10 support claim | Accept | Chunk hashing; complete interpreter regression in WP-4 | WP-3 | Closed. ClineSR Python 3.10.22 suite passed on da37925 |
| RPT-SIZE | ClineSR | P2 | CONFIRMED-exec | report.py | Repeated JSON whitespace inflates scale reports | Accept | Compact machine outputs and measured size breakdown | WP-3 | Verified (PM, 0c40d40) |
| PROC-1 | Owner | P2 | CONFIRMED-exec | HANDOVER.md | A Codex work package was given to ClineSR | Accept | Audience banners and owner-only result relay | WP-3 | Verified (PM, 0c40d40) |

| RC-INV | Codex | P1 | CONFIRMED-exec | findings | Missing stable reason codes | Record | See WP-3b and VD-1 evidence | WP-3b | Verified (PM, 2633672) |
| EXP-RC | Codex | P1 | CONFIRMED-exec | elf.py | Incomplete exports lack explanation | Record | See WP-3b and VD-1 evidence | WP-3b | Verified (PM, 2633672) |
| EXP-CTX | Codex | P1 | CONFIRMED-exec | ELF export findings | Missing removal and importer context | Record | See WP-3b and VD-1 evidence | WP-3b | Verified (PM, 2633672) |
| LINK-AGG | Codex | P1 | CONFIRMED-exec | linker.py | Per-import observations dominate real reports | Record | See WP-3b and VD-1 evidence | WP-3b | Verified (PM, 2633672) |
| RPT-SIZE-2 | Codex | P1 | CONFIRMED-exec | CSV and JSON output | Matched symbol rows and repeated inventories inflate reports | Record | See WP-3b and VD-1 evidence | WP-3b | Verified (PM, 2633672) |

| POL-WEAK | Owner VD-1b | P1 | CONFIRMED-exec | compare.py | Weak C++ removals dominate | D-POL-WEAK | UNKNOWN LOW pending owner review | WP-4 | Implemented and fixture-verified. Owner review remains pending |
| POL-BINDING | PM VD-1b | P1 | CONFIRMED-exec | compare.py | Defined weak/global changes have overstated risk | D-POL-BINDING | Loader-aware binding policy | WP-4 | Implemented and fixture-verified. Awaiting PM review |
| COPY-REL | PM VD-1b | P1 | CONFIRMED-exec | elf.py | Executable copy relocation uses verneed | Accept | Classify import and check provider size | WP-4 | Verified on real x86-64 and ARMv7 fixtures. Awaiting PM review |
| DT-AGG | PM | P1 | CONFIRMED-exec | linker.py | Individual non-breaking DT_NEEDED findings | Accept | Group and retain detail | WP-4 | PM accepted 82,992 Linking findings for RC1 against the 80,000 target |
| RPT-SIZE-3 | VD-1b | P1 | CONFIRMED-exec | reports | 15.5 GB full repository projection | Accept | Compression and compact rows | WP-4 | PM accepted the SR result for RC1. Native VD sizing remains the gate |
| SUITE-ARM | PM | P1 | CONFIRMED-exec | ClineSR | Python 3.10 test host needed | Accept | Publish a private-output suite runner | WP-4 | Closed. ClineSR Python 3.10.22 ran 391 tests with 13 skips and no failures or errors on da37925 |
| VD-ASAN | Owner | P2 | CONFIRMED | VD QuickBuild | ASAN is a name only | Close | Fixture-only validation | N/A | Closed |
| PERF-LINK | PM | P2 | CONFIRMED-exec | linker.py | Scale cost | Measure only | Defer optimisation | post-RC | Measured in WP-4. Optimisation deferred |

| REV-HEAD | PM WP-4 RC1 | P1 | CONFIRMED-exec | Report and CLI headlines | Owner review pending was hidden below the headline | Accept | Pending notices and a separate review gate | WP-4 B | Implemented. Local PENDING, NONE and COMPLETE tests pass |
| MEM-SCALE | VD-1c | P2 | CONFIRMED-exec | RPM ELF inventory retention | Full repository RSS projects to about 14 GB under WP-3b | Measure. Fits VD-2 server capacity | Compact live collected symbol arrays per ELF object | WP-4 B | Synthetic reduction reconciled. Native RSS measurement and larger changes are non-blocking |

| DUP-CRASH | PM VD-2 dry run | P0 | CONFIRMED-exec | coverage.py and CLI | Duplicate required check IDs abort full analysis after collection | Accept | Merge conservative coverage records, isolate unit failures and save reusable manifests first | WP-5 A | Closed on the first complete native VD full-repository RC3 run |
| IDENT | PM | P1 | CONFIRMED-exec | ELF byte identity and available-set checks | Matching objects retained unnecessary export diffs | Accept | Use SHA-256 of the bytes and keep inventory limits visible | WP-5 | Local fixture and RPM reconciliation passed |
| REVIEW-GROUP | VD owner | P1 | CONFIRMED-exec | weak export review | Per-symbol review is too large to curate unaided | Accept | Group decisions with existing symbol IDs and overrides | WP-5 | Local CLI review passed |
| RPT-SIZE-4 | VD-2 planning | P1 | CONFIRMED-exec | report serialization | RC2 native sample measured 620 MB | Accept | Share report fields and preserve full row recovery | WP-5 | Closed on native data. Full RC3 report was 2,674,646,899 bytes |
| KIT-9 | ClineSR | P1 | CONFIRMED-exec | VD measurement kit | Revision 8 reporting stops on the full RC3 repository output | Accept | Stream large JSON and produce fixed-label distributions | Revision 9 | Passed local RC3, legacy and 2.82 GB synthetic controls. Detail peaked at 69,916 KiB. Native kit rerun pending |
| DUP-ID | VD-1c | P1 | CONFIRMED-exec (PM) | Dynamic inventory | Duplicate identity origin | Accept | rc7 native acceptance in DECISIONS.md | WP-5 | Closed: 341 import-only objects per side resolved; two export+export objects per side remain UNKNOWN by design |

| ART-INTEGRITY | PM native RC3 | P0 | CONFIRMED-exec | gzip report artifacts | Full-length baseline manifest failed CRC and stopped kit revision 9 | Accept | Durable publication, verification and retry, exit 3 on persistent failure or reuse corruption | RC4 and kit 10 | Closed. Full native RC4 verified both manifests, coverage and all 49,155 evidence files |

| D-POL-TEST | Owner native triage | P1 | CONFIRMED-exec | Test objects | Test paths account for 9,319 removal findings | Accept | Report test binaries outside gating with configurable scope | WP-6 | Native RC5 accepted. 1,166 objects scoped |
| D-POL-UNIQUE | Owner native triage | P1 | CONFIRMED-exec | GNU unique C++ exports | 1,683 unimported removals in the exclusive triage | Accept | Owner review with retained import evidence | WP-6 | Native RC5 accepted. 1,683 symbols in review |
| D-POL-EXEC | Owner native triage | P1 | CONFIRMED-exec | Executable exports | 2,310 unimported removals in the exclusive triage | Accept | Owner review, preserve imported regressions | WP-6 | Native RC5 accepted. 2,263 symbols in review |
| D-DUP-IMPORT | PM native triage | P2 | CONFIRMED-exec | ELF inventory | Import duplicates account for 341 objects per side | Accept | Only reclassify import-only duplicate identities with the matching diagnostic class | WP-6 / WP-7 | Closed in native RC7. The exception applied to all 341 import+import objects per side |
| D-LOCAL-ROWS | PM | P2 | CONFIRMED-exec | ELF inventory | 341 objects per side had only unnamed nonzero LOCAL row diagnostics | Accept | Exempt narrowly defined relocation anchors and measure outcome | WP-7 / RC6 | Native RC6 accepted. Zero numeric-section anchors on either side |
| D-LOCAL-UND | PM | P2 | CONFIRMED-exec | ELF inventory | All 341 import+import objects per side have unnamed LOCAL UND rows | Accept | Exempt valid unnamed LOCAL UND placeholders and retain structural and duplicate gates | WP-8 / RC7 | Closed in native RC7. 5,905 baseline and 5,903 candidate placeholder rows in 351 objects per side |

## Native RC7 acceptance (final release candidate)

Kit 14 and Python 3.10.22 recorded 417 tests, 0 failures and 13 skips.
The full run completed with exit 1 in 1,892.2 s at 9,629 MB peak RSS
and produced 2,599,057,351 bytes. All integrity checks passed.

Export coverage rose from 94.21% to 99.21% on the baseline and from
94.41% to 99.41% on the candidate. readelf extraction errors fell
from 718 to 36. INCOMPATIBLE rose from 6,889 to 6,901 and
`EXPORT_REMOVED` rose from 5,756 to 5,768. The 12 additional findings
were unimported GLOBAL C++ removals in three more objects.
Requirements recorded 613,707 satisfied and 0 failed. Pending review
stayed at 87,725 symbols in 756 groups.

**Open, cosmetic.** Kit 14's `export_incomplete` line includes
informational objects under shape `OTHER`. The tool's
`export_incomplete_by_reason` is correct.
[Native RC7 decision](DECISIONS.md#native-rc7-acceptance-final-release-candidate)

## Native v1.6.0-rc3 acceptance

The run used Kit 15, and the 424-test suite passed. The full run took 1,910.3 s
at 9,650 MB peak RSS. Compatibility matched RC7 with 6,901 INCOMPATIBLE
Findings, zero failed requirements and unchanged review at 756 groups
and 87,725 symbols. All seven additional UNKNOWN Findings were
`SCRIPTLET_CHANGED`.

`libstdcxx` dependents rose from 3,558 to 3,613. `libcxx` dependents
stayed at 37. Mixed C++ runtime and mixed unwinder counts were both zero.
Runtime ELF paired deltas in bytes were `text` −57,954,052, `rodata`
−10,296,841, `load_mem_bytes` −58,984,912, `eh` +8,618,614,
`symtab` +39,532,796, `other` +14,955,793 and `file_bytes` −3,849,452.

| Issue | Status |
| --- | --- |
| Two RC1 suite errors caused by missing `stderr_truncated` metadata | Fixed in RC2. Both regressions passed. |
| Null RC2 load and section totals with partial measurements | Fixed and verified on native RC3 under `D-RES-TOTALS`. |
| Installed package size grew by 610,959,380 bytes (+3.4%) as `rpm_bytes` fell by 135,328,570 bytes | Repository growth attributed. The image-scope split remains open. |
| D-RES-CSV. The CSV formula guard treated negative numeric resource deltas as text. | Fixed in v1.6.0-rc4. Text retains the existing guard. The v2 breakdown script also reads RC3 CSV. |

The native RC3 package breakdown measured 611 MB of net installed growth.
One package contributed 567 MB with no ELF file-byte change. The
`-devel` and `-static` categories added 155 MB and 90 MB of non-ELF
content, respectively.

[Native RC3 decision](DECISIONS.md#native-v160-rc3-acceptance)

## v1.6.0-rc4 PM acceptance and corrected native RC3 size breakdown

The PM accepted RC4 with the 426-test suite passing. The corrected
native RC3 repository breakdown measured +611.0 MB net. Three
build-only packages contributed +813 MB in total. They were an
image-build bootstrap tool, a `-devel` package and a `-static` package.
The remaining 5,686 packages shrank by about 202 MB net.
Of those, 2,300 shrank, 1,457 grew and 1,929 were unchanged.

**Open.** The installed-size total covers the compared repositories.
Use the image `.packages` lists for the next measurement to isolate
package deltas for each image.
[RC4 PM decision](DECISIONS.md#v160-rc4-pm-acceptance-and-corrected-native-rc3-size-breakdown)

## Deferred / owner-decided

| Issue | Source | Sev | Decision | Target |
|---|---|---|---|---|
| F-13 | Claude | P2 | Unstable finding IDs: defer (identity key vs payload hash) | v1.6 |
| F-14 | Claude | P2 | IDENTICAL surface compares addresses: fix with the rule table if trivial, else defer | WP-1 optional / v1.6 |
| F-17 | Claude | P2 | debuginfo creates a new Image() per object | v1.6 |
| F-19 | Claude | P2 | Runtime hard-coded product identity (build-ID regex, IPv4, RPi serial) | v1.6 (runtime experimental) |
| K-04 | Kimi K-F04 | P1 | Frozen Runtime stops after the first case (fail-safe) | v1.6 (runtime experimental; documented) |
| K-07 | Kimi K-F07 | P3 | killpg misses setsid children; rename the field | v1.6 |
| K-10 | Kimi K-F10 | P3 | COMPLETE without evidence; add evidence_complete | v1.6 |
| K-12 | Kimi K-F12 | P3 | Stamp vs re-hash; document "inputs must be frozen" | docs |
| K-13 | Kimi K-F13 | P3 | SDB admission sleep/env | v1.6 |
| MANGLE-FALLBACK | PM | — | Deferred: retry each name left encoded by the selected demangler with the other available demangler. Record both tool identities in provenance and count names still undecoded. Headed ARMv7 removed-name evidence: LLVM 364, GNU 81. | v1.7 |
| REVIEW-DEMANGLER | PM | — | Deferred: weak_review.py demangled column uses the same selected demangler and per-name fallback as review_priority, replacing its c++filt-only path. | v1.7 |
| PUB-1 | PM | — | Owner: temporary public repo, private after the task; no Releases; push/pull only | Closed (decided 2026-11-26) |
| PUB-3 | PM | P3 | No remote tags; two old review/* branches remain; keep, do not push tags | Closed (keep) |

## Native v1.6.0-rc7 acceptance

| Scope | Native evidence supplied by PM |
|---|---|
| Full repositories | Kit 15, Python 3.10, suite 446 OK, 5,689 RPMs per side. Findings reproduced: 6,901 INCOMPATIBLE, 0 failed requirements, 756 review groups. Peak RSS 6,024.7 MB (previously 9,650 MB), 1,970.6 s, provenance present, report status COMPLETE. |
| Installed-list image comparison | 2,348 / 2,346 RPMs. 5,287 INCOMPATIBLE: 4,195 EXPORT_REMOVED, 1,091 DEFAULT_VERSION_LOOKUP_LOST, 1 VERSION_DEFINITION_REMOVED. 172 with observed baseline importers. Review 504 groups / 69,001 symbols. Candidate requirements 0 failed / 592,753 satisfied / 15,536 unknown. |
| Resources and scope | Paired installed size −29.2 MB, text −38.9 MB, load memory −38.3 MB, mixed runtimes 0. Shared-latest base fallback on both sides. Builds two months apart. |

**Open for image-pair v3.** Name normalization can select extra packages. The v2 listed-but-not-found counts were −5 / −4. Verify exact list membership before attributing size or compatibility differences to a toolchain.

**Closed — rc7 HQ packaging review.** PM accepted the corrected candidate, SHA-256 `f77d79990cf6791e0b3d85486f46afb8446924f9cf8c66a3c77cad517adce319`. Script identity was verified for 76/76 files, non-test work-package labels were removed, and standard EROFS was documented as Preview.

## 1.7 hardening backlog and optional checks

- REPORT-PAGING: page the ordinary HTML report; agents must read only the compact summary and Markdown.
- F-16 remainder: re-derive cached ELF facts from evidence instead of trusting stored JSON; private permissions alone do not establish correctness.

### Explicit post-1.8.0 scope

- VDFS listing pre-check: evaluate unpack.vdfs4 1.70 `-c file` type listings as a bounded pre-extraction inventory. PM supplied the usage fact; parsing/completeness validation and tests are deferred. Keep `-g` / `--keep-going` OFF.

- REPORT-PAGING: bounded ordinary HTML paging; current agent guidance uses compact JSON/Markdown.
- F-16 remainder: independent cached JSON fact validation; private file permissions alone are insufficient.
- PERF-LINK: optimize resolver costs after preserving complete per-requirement reconciliation.
- Image-scope size split: separate installed image selection from repository availability before attributing growth.
- Debuginfo abidiff: require matching source/debug provenance and an available trusted ABI tool.
- Loader profile: derive and validate the image's ld.so.conf search configuration without inferring runtime scope.
- Optional-tool skips: matching ARM SDK, Clang, LLVM and standard EROFS integrations remain named skips when unavailable.

AGT-2 remains Open pending the PM's independent ClineSR agent acceptance. The reported drill (640 seconds, compact summary 47,993 bytes, results unchanged) and follow-up G1–G10 are evidence, not that acceptance. The PM subsequently supplied structural G9 rules; readelf-shaped synthetic controls cover the four corrections. Actual native coverage and reason deltas remain server acceptance, not an inference from local fixtures.

The current static hardening acceptance executes all required checks. The following 13 skips are optional SDK/target/tool integrations, not substitute PASS results. Runtime and matching SDK certification remain separately unverified.

| Test | Optional prerequisite / reason |
|---|---|
| test_real_abidiff_embedded_and_split_layout_break (test_correctness.ExplicitToolIntegrationTests.test_real_abidiff_embedded_and_split_layout_break) | Set COMPAT_TEST_ABIDIFF to run real libabigail integration |
| test_real_clang_ast_and_arm (test_correctness.ExplicitToolIntegrationTests.test_real_clang_ast_and_arm) | Set COMPAT_TEST_CLANG to run real Clang semantic/ARM integration |
| test_explicit_probes_exact_matrix_ids_with_simulated_receipts (test_release_review.ReleaseReviewTests.test_explicit_probes_exact_matrix_ids_with_simulated_receipts) | Needs real GCC/Clang compile tools |
| test_real_arm_v6_v7_and_vfp_fixtures (test_release_review.ReleaseReviewTests.test_real_arm_v6_v7_and_vfp_fixtures) | Needs actual Clang ARM compiler |
| test_real_erofs_images_extract_and_collect_elf (test_rpm_payload.ErofsTests.test_real_erofs_images_extract_and_collect_elf) | Standard EROFS extraction requires local mkfs.erofs and fsck.erofs |
| test_real_hard_softfp_and_soft_pcs (test_v12.TargetAbiTests.test_real_hard_softfp_and_soft_pcs) | Needs real Clang |
| test_negative_llvm_marker_and_relocation_failure (test_wp1.WorkPackageTests.test_negative_llvm_marker_and_relocation_failure) | BLOCKED: missing llvm-readelf (WP1_LLVM_READELF) |
| test_t01_t03_and_cli_clang_x86 (test_wp1.WorkPackageTests.test_t01_t03_and_cli_clang_x86) | BLOCKED: missing clang (WP1_CLANG) |
| test_t01_t03_and_cli_sr_arm (test_wp1.WorkPackageTests.test_t01_t03_and_cli_sr_arm) (family='GCC') | BLOCKED: missing SR ARM GCC fixture wrapper (WP1_ARM_GCC) |
| test_t01_t03_and_cli_sr_arm (test_wp1.WorkPackageTests.test_t01_t03_and_cli_sr_arm) (family='CLANG') | BLOCKED: missing SR ARM CLANG fixture wrapper (WP1_ARM_CLANG) |
| test_t06_package_split_sr_arm (test_wp2.RepositoryFixtures.test_t06_package_split_sr_arm) | BLOCKED: missing SR ARMv7 GCC fixture wrapper |
| test_t08_clang_asan_confound_and_plain_control (test_wp2.RepositoryFixtures.test_t08_clang_asan_confound_and_plain_control) | BLOCKED: missing Clang |
| test_t08r_real_asan_and_minority_case (test_wp3.WP3Tests.test_t08r_real_asan_and_minority_case) | clang unavailable |
