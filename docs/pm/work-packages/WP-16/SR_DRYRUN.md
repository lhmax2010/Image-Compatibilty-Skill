# Local native-scale dry run

Fixed source `851e7d502d58ce41e0a0c56008d6ec2c521b6cb1`; existing local input pair, no download, no target execution, no device contact. Fresh cache and separate outputs. Both engines are enclosed by a readonly-host network namespace, private device/proc mounts and cleared debug-network settings.

| Engine | Exit | Wall seconds | Sampled tree RSS bytes | Stop |
| --- | ---: | ---: | ---: | --- |
| current | 1 | 2146.027 | 2103537664 | none |
| legacy | 1 | 361.944 | 1453666304 | none |

Tree RSS sums shared pages and is sampled, so it is not a precise allocation attribution. Stage RSS is process high-water mark, not per-stage allocation. The added-stage operator wall limit is 1800 seconds; total supervision stops at 3600 seconds, tree RSS at 8 GB, disk free below 40 GB.

| Side/stage | Objects | Wall seconds | Worker seconds | Process RSS HWM bytes | Budget reasons |
| --- | ---: | ---: | ---: | ---: | --- |
| baseline/object_formats | 3 | 0.511576 | 0.511576 | 41168896 |  |
| baseline/structure | 1933 | 130.112671 | 140.850079 | 664182784 |  |
| baseline/symtab | 1935 | 265.800818 | 303.042528 | 664182784 |  |
| baseline/relocations | 1933 | 141.693234 | 154.744991 | 664182784 |  |
| baseline/build_evidence | 1933 | 22.069144 | 22.240052 | 664182784 |  |
| baseline/functions | 1933 | 1161.635753 | 1929.164081 | 664182784 |  |
| baseline/image_build_evidence | 1 | 0.166482 | 0.166482 | 686661632 |  |
| baseline/loader_profile | 1 | 0.180192 | 0.180192 | 686661632 |  |
| baseline/rootfs_content | 1 | 1.318968 | 1.318968 | 686661632 |  |
| candidate/object_formats | 3 | 0.307429 | 0.307429 | 822665216 |  |
| candidate/structure | 775 | 39.917952 | 44.913348 | 1224613888 |  |
| candidate/symtab | 775 | 79.475738 | 96.093524 | 1224613888 |  |
| candidate/relocations | 775 | 39.729468 | 45.291927 | 1241751552 |  |
| candidate/build_evidence | 775 | 6.881983 | 6.951895 | 1241751552 |  |
| candidate/functions | 773 | 214.848496 | 333.679946 | 1241751552 |  |
| candidate/image_build_evidence | 1 | 0.009151 | 0.009151 | 1283678208 |  |
| candidate/loader_profile | 1 | 0.161018 | 0.161018 | 1283678208 |  |
| candidate/rootfs_content | 1 | 2.237945 | 2.237945 | 1283678208 |  |
| candidate/additional_analysis | 1226 | 0.000393 | 0.000393 | 1247633408 | ANALYSIS_STAGE_TIMEOUT=1226 |
| postprocessing/verification_plans | 1 | 0.510724 | 0.510724 | 1526808576 |  |

| Engine | IDENTICAL | INCOMPATIBLE | UNKNOWN | COMPATIBLE | NOT_APPLICABLE |
| --- | ---: | ---: | ---: | ---: | ---: |
| legacy | 464 | 231 | 17317 | 22920 | 2 |
| current | 464 | 231 | 27462 | 22920 | 2 |

HTML: index 6986 bytes, 849 pages including entry, largest 51153 bytes. Plan: 34 items, 197 deferred, 16262 compact bytes; redaction PASS.

## Function evidence

baseline: functions=282623, decoded_bytes=114709640, decode_failed_bytes=379312, undecoded_bytes=61592, undecoded_mode_unknown_bytes=0. Reasons: CODEGEN_ADDRESS_OVERLAP=95, CODEGEN_BYTES_UNDECODED=173, CODEGEN_DECODE_FAILED=781, CODEGEN_FEATURE_LIMIT=4, CODEGEN_INSTRUCTION_CROSSES_RANGE=24, FUNCTION_GEOMETRY_UNAVAILABLE=2, FUNCTION_SIZE_UNAVAILABLE=190, UNATTRIBUTED_BYTES=2133.
candidate: functions=71046, decoded_bytes=19793376, decode_failed_bytes=85292, undecoded_bytes=1866, undecoded_mode_unknown_bytes=0. Reasons: ANALYSIS_STAGE_TIMEOUT=1413, CODEGEN_ADDRESS_OVERLAP=12, CODEGEN_BYTES_UNDECODED=46, CODEGEN_DECODE_FAILED=132, CODEGEN_FEATURE_LIMIT=4, CODEGEN_INSTRUCTION_CROSSES_RANGE=5, FUNCTION_GEOMETRY_UNAVAILABLE=2, FUNCTION_SIZE_UNAVAILABLE=53, UNATTRIBUTED_BYTES=788.

Original ID/status/reason/component tuples: 40934; new total 51079; missing or changed originals 0.

Additional observations by reason: DYNAMIC_FLAGS_CHANGED=2, DYNAMIC_LOAD_INTERFACE_OBSERVED=370, INITIALIZATION_CHANGED=718, PROGRAM_HEADER_CHANGED=3869, RELOCATION_COUNTS_CHANGED=578, ROOTFS_CONTENT_CHANGED=2160, ROOTFS_ENTRY_ADDED=224, ROOTFS_ENTRY_REMOVED=69, ROOTFS_FILE_CONTENT_INCOMPLETE=7, SECTION_LAYOUT_CHANGED=723, STRUCTURE_EVIDENCE_INCOMPLETE=1425.

Input immutability: readable content and observed metadata match before/after. Seven regular files per side cannot be read by the current user; no original permissions were changed. All input bytes are therefore NOT_VERIFIED. Runtime and full native SQLite are NOT_EXECUTED / NOT_VERIFIED.

## Preserved non-acceptance attempts

The first attempt inherited host debug-network settings and was stopped; external requests remain UNKNOWN. A readonly-root retry failed tool startup because its device mount was readonly. A subsequent admission caught a readonly-proc nested UID-map failure and the owned pipeline was stopped. Each output remains private and immutable. These runs are not accepted collector/performance baselines. The final attempt was started only after both GNU readelf and trusted LLVM decoder version probes passed inside the actual isolation boundary.

## Independent report check

A two-pass streaming reader resolves the compact report-value table before checking Evidence. All 51079 JSON records match unique CSV ID/status/reason/component tuples and the summary status histogram. Missing or out-of-root Evidence references: zero. Treating compact `$value` references as literal filenames was rejected as an invalid checking method; no product data was modified. Layer and per-status counters are preserved in SR_LAYER_COUNTS.json, with a closed count-only projection and no native names.

current: user_seconds=935.33, system_seconds=519.32, max_process_rss_kib=1777732.

legacy: user_seconds=138.42, system_seconds=48.65, max_process_rss_kib=1440024.

The before/after table compares an older, narrower detector with the enabled new layers; it is not a like-for-like throughput regression claim. There is no valid unbounded native performance baseline: the preserved failed admissions cannot establish one. The new run is within the stated whole-run budget, while the explicit stage budget limits candidate detail and does not weaken original interface findings.
