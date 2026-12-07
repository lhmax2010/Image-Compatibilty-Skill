# Final development candidate acceptance

Result: LOCAL CANDIDATE VALIDATED; NATIVE VD ACCEPTANCE PENDING.
Version is **1.8.0-rc1**, not the final 1.8.0 release. Keep accepted 1.7.0 as the HQ fallback. No target ELF was executed, no image was changed and no archive bytes were downloaded for cached validation. All raw logs, images and derived reports stay private and local.

## Source and reproducible delivery

- Baseline: 26ff5f2fd428c7392e34b3e41b0c489dfe20797b.
- Prompt backup: bdcd958adc40b19415a2a05f73bcadb7efccad80.
- Shared fallback: 8b6e1af; agent receipts: 5105c92; requested evidence: c3feaab.
- Confined extraction: 84efb71; scoped assembly/authorization: 5882d63; native kit: 65ee219.
- Supplied structural decisions: 250d013; production fixes: 3cc8fc164912f30c44437950f9cd90d79f4bef3d.
- Final build/test commit: 051efa3d441d5b6dae5aa87818d543357616f370 (fixture alignment; production bytes equal 3cc8fc1).
- SOURCE_CHANGES.json lists all 63 changed source/test/document paths, sizes and SHA256 at that fixed build commit.

Two independent builds from the build commit are byte-identical. Archive SHA256 **d620d0a7ae52ea74e6640397b504ce4709ba99d510b554e82224fa1da0a957a3**, **540578 bytes**, 186 files including 185 internally checksummed files. Independent inspection verified every checksum and all **86 shipped script files** against the Git blobs. Each build passed disclosure/address/work-package-label guards, Markdown anchors, all nine demos and T-MARKDOWN-CLEAN on ten generated Markdown reports. All eight prior archive hashes remain unchanged. No vendor tools or native reports are shipped.

Reproduce from the committed source:

```bash
bash docs/pm/hq-package/build_hq_package.sh --commit 051efa3d441d5b6dae5aa87818d543357616f370 --output .local-work/hq-first
bash docs/pm/hq-package/build_hq_package.sh --commit 051efa3d441d5b6dae5aa87818d543357616f370 --output .local-work/hq-second
cmp .local-work/hq-first/tizen-image-compatibility-1.8.0-rc1.tar.gz .local-work/hq-second/tizen-image-compatibility-1.8.0-rc1.tar.gz
```

## Regression and interpretation

| Gate | Observed result |
| --- | --- |
| Full fixed-source suite | 537 run; 524 PASS; 13 optional SKIP; 0 failures/errors; 49.900 s |
| First independently unpacked suite | 522 run; 509 PASS; 13 SKIP; 0 failures/errors; 51.140 s |
| Second independently unpacked suite | 522 run; 509 PASS; 13 SKIP; 0 failures/errors; 51.437 s |
| HQ builder controls | 8 PASS; 0 failures/errors |
| G9 targeted plus adjacent controls | 77 PASS; 0 failures/errors |
| Updated historical optional-note/header controls plus G9 | 15 PASS; 0 failures/errors |
| compileall; shell syntax; publication; whitespace | PASS |
| Original fixed-source files after isolated suite | All 595 bytes/file identities unchanged |

The full suite uses `python3 -m unittest discover -s .agents/skills/tizen-image-compatibility/tests -v` from a verified Git-archive copy in the existing HQ sandbox, with network isolation and writable storage confined to local work. Python is 3.12.3 here; this is not a new native Python 3.10 claim. The source suite adds 47 tests over accepted 1.7.0. The package excludes the existing 15 administrative environment tests; it retains all functional candidate tests.

Source-suite GNU time reports 158,252 KiB maximum RSS and 50.16 s wall time. This is a process/child high-water measurement, not a sampled whole-tree peak. Native-kit tree RSS is separately labeled sampled.

Thirteen skips retain actual missing optional prerequisites: libabigail opt-in, Clang semantic/ARM opt-in, matching GCC/Clang matrix tools, ARM compiler/PCS fixtures, LLVM readelf, host Clang/ASAN fixtures and standard mkfs.erofs/fsck.erofs. Two skip events are separate ARM-family subtests. Exact test names/reasons are retained in local full logs and the existing issue-register skip table; no simulated receipt is counted as real tool success.

The first post-diagnosis package failed two historical assertions (note-retry ordering and additive raw-header fields). Those fixtures now assert the new contract explicitly. Early source isolation attempts also denied RPM temporary-file writes or free-space checks in a read-only root; no production threshold changed. The final source run uses the same established private-share/tmp sandbox as package acceptance and passes. Failed/interrupted attempts remain local; neither failed archive is published. There are no unexplained final failures.

## G9 diagnosis, synthetic proof and bounds

All tests below are in `test_wp15_inventory.NativeInventoryTests` and use readelf-shaped synthetic text, never native component names.

| Decision | Test methods | Proven boundary |
| --- | --- | --- |
| D-OS-BINDING | test_g9a_os_specific_unique_and_unknown_binding; test_g9a_symtab_is_not_dynsym_and_relocation_columns_are_unchanged | Both multi-token forms parse; numeric 10 shares UNIQUE policy; other values retain UNKNOWN binding class; real GLOBAL removal still INCOMPATIBLE; ordinary symtab never supplies exports |
| D-COPY-VERSION | test_g9b_defined_required_version_global_weak_and_local_definition; test_g9b_real_export_version_still_requires_definition | GLOBAL/WEAK required-version definitions share one copy/import path with requirement file; no duplicate COPY requirement; absent/ambiguous requirement data stays incomplete; actual exports still require definitions |
| D-READELF-OPTIONAL-EXIT | test_g9c_optional_attributes_retry_and_warning_controls | Clean exit-1 retries without attributes and then notes; omitted metadata NOT_VERIFIED; warnings, truncation and timeouts retain gaps/reasons |
| D-MALFORMED-ELF | test_g9d_malformed_elf_is_counted_excluded_and_byte_identical; test_g9d_classified_malformed_file_is_not_a_collector_failure | Independent raw geometry plus unknown type/structural errors classify applicability; plausible geometry stays unknown; malformed count separate from successful ELF parse; identical bytes remain IDENTICAL |
| Combined | test_g9_combined_export_and_collector_checks_are_complete | Recovered synthetic observations plus classified malformed object yield complete export/collector checks and complete unique-content denominator |

The initial red controls produced six failures and one error; all eight final G9 methods pass. Existing real version removal, GNU version marker, ABS, COPY-size, binding-review and Phase 7A controls remain passing. Cache inventory revision advances so recollection cannot reuse the old parser result silently.

The PM supplied native diagnosis, not native post-fix results: 16 incomplete paths representing 13 unique contents. **Actual native unique-content export coverage of 100%, absence of collector/export partial causes and new Finding deltas restricted to the five newly readable group-A objects are NOT_VERIFIED locally.** Cached-manifest replay cannot recollect rows. The server must run the kit and privately check component attribution; no desired percentage is hard-coded. No fabricated native reason delta is published.

## Other delivered contracts and evidence

- Trusted preparation: 17 tests in test_trusted_preparation cover host-ELF admission, rejected non-host/privileged/escaping executables, exact sandbox shape, writable copies, pre/live/post limits, timeouts, retained partial partitions, GPT/XZ bounds, fstab/layout mounts and verified resume. Local standard EROFS round-trip remains a named SKIP. The prior vendor extraction is PM evidence, not this integrated adapter's native acceptance.
- Original modes/UID/GID are promoted only with actual per-entry preservation/receipt evidence. Xattrs, ACL, Smack, capabilities, hardlinks, specials and ramdisk remain independent coverage fields. UNMAPPED required partitions block complete-rootfs absence conclusions.
- F-23: test_wp15.AgentSummaryTests verifies control stripping, 200-character name caps, untrusted-data marking and unchanged raw findings. Bounded presentation follows integrity publication.
- F-18: test_wp15.RuntimeAuthorizationTests proves config alone cannot dispatch; exact private external enrollment binds environment, artifact, companion and argv. Conversation consent remains mandatory; agents cannot create consent. Existing frozen/SDB gates are unchanged.
- G1–G5: test_wp15.WorkflowReceiptTests checks detached-terminal completion, atomic exit/end-state/wall receipts, output ownership, stale receipts and batch outcomes. `.compat-run` is JSON ownership metadata, not completion proof; `run-receipt.json` is bound to the compact summary. Existing exit rules remain.
- G6–G8: test_wp15.ServerReasonTests preserves nonempty collector reason counts; image lexical headers default to NOT_REQUESTED, including incidental headers, and explicit requests remain checked. Importer headline and all-removal counters have explicit different population labels; the server's 203/202 is not forced into one number.
- C1/C2: test_wp15.DemanglerFallbackTests verifies selection, per-name retry, failures and shared review CSV decoding. The C3 observations below use real host demanglers, not mock receipts.
- Part F/G10: test_native_validation.NativeKitTests uses a real reviewed host-only synthetic extractor in bubblewrap, actual ELF collection, both comparison scopes, input immutability and resume. The data partition supplies an additional provider in the fixture. ReferenceCounterTests proves aggregate/streamed count comparison without names. No image ELF executes.

## C3 cached SR reconciliation

All comparisons use the original cached manifests and identical parameters, forcing GNU as the primary decoder and the existing LLVM host decoder as fallback in the candidate. The accepted 1.7.0 archive supplies an independent same-manifest `--reuse` control. Original source hashes before/after match; zero download bytes; network is unshared. All copied report files are independently hashed after a capped 3 GiB temporary report staging area. This storage choice does not change analysis/resource gates.

For **all three** comparisons, Finding ID/status/reason sequence hash, complete status distribution, incompatible reasons, review group/symbol counts, tiers and semantic verdicts are identical to the 1.7.0 reuse control. Tag/evidence enrichment is expected; no whole-CSV byte-identity claim is made for new annotations.

| Profile | INCOMPATIBLE | Review groups / symbols | Tier 1 / 2 / 3 groups | exact before → after | template_args before → after | Undecoded before → after |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| tizen-headed-armv7l | 495 | 494 / 36002 | 4 / 0 / 490 | 14411 → 14763 | 15 → 72 | 1329 → 0 |
| tizen-headless-aarch64 | 240 | 263 / 9198 | 2 / 0 / 261 | 4843 → 4855 | 10 → 10 | 322 → 0 |
| tizen-headless-armv7l | 231 | 273 / 9400 | 2 / 0 / 271 | 4848 → 4860 | 10 → 10 | 323 → 0 |

Symbol tiers are unchanged: headed 254 / 0 / 35,748; AArch64 167 / 0 / 9,031; ARMv7 headless 167 / 0 / 9,233. Candidate/removed undecoded counts fall 1,248/81 → 0/0, 318/4 → 0/0 and 319/4 → 0/0 respectively. Candidate replay wall times are 108.43, 36.75 and 41.44 seconds. Detailed count-only input hashes and equality checks are in C3_COUNTS.json.

Comparing a first-collection report directly with a reuse report has a pre-existing DWARF scope difference: per-object unavailable-DWARF observations are not rerun, and reuse emits one aggregate Runtime unknown. Removed DWARF observations count 3,041 / 2,133 / 2,135; the aggregate adds one. This is reproduced by accepted 1.7.0 and is not attributed to the new parser. The controlled reuse-to-reuse comparison closes that ambiguity. An earlier direct-disk replay was intentionally interrupted during journal waits; its evidence and partial output remain local.

## Native kit handoff

Exact path: `docs/pm/clinesr/wp15_vd_validate.sh`; mode 0755; SHA256 **4c2197b1f54ade1d0ecd29a1b27ebf7164fd12e028facf4d0ca755202a929dba**. The shipped wrapper is byte-identical. Use the extracted candidate's Skill directory for `--tool`:

```bash
bash docs/pm/clinesr/wp15_vd_validate.sh --workspace /path/to/workspace --work /path/to/workspace/.local-work/native-validation --gcc-bootstrap /path/to/gcc-bootstrap --llvm-bootstrap /path/to/llvm-bootstrap --gcc-images /path/to/gcc-images --llvm-images /path/to/llvm-images --tool /path/to/extracted/tizen-image-compatibility --partition-layout /path/to/reviewed-layout.json
```

Use exact mounts supported by the system fstab/mount units or explicit layout. Add `--preparation-config` for reviewed vendor argv/limits when needed; never weaken limits to manufacture success. A second identical invocation verifies and reuses extraction. The private logs retain tool stderr and identities; public stdout contains fixed counters, virtual mount points and summary SHA only. Both SYSTEM_ONLY and SYSTEM_PRODUCT_DATA print requirements by_kind/by_reason, including ALSO_UNSATISFIED_IN_BASELINE.

For native G9 reason deltas, optionally supply `--reference-system-report` with the independently selected older system report in a new work directory. The kit pins reference hashes and prints count-only by-reason differences. It explicitly leaves component attribution NOT_VERIFIED; privately inspect the new findings against the diagnosed group. Without reference input the delta is NOT_REQUESTED, not zero.

## Remaining gates and stop condition

Native vendor extraction/metadata fidelity, the G9 real-image targets, independent AGT-2 acceptance, product Runtime/headless quadrants, full real SQLite and matching optional-tool integrations are not closed here. No target device, network image retrieval, recompilation of frozen ARM artifacts or Runtime execution is part of this candidate. Post-1.8.0 deferrals remain in ISSUE_REGISTER.md. PM must inspect native results before authorizing final 1.8.0. Stop at this candidate.
