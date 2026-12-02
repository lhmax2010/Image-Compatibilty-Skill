# WP-9 v1.6.0-rc1

## 1. Step 0

Started from `ae574c5e08c44430f19cede9fef49ecc6231587a` on main.
The specification was copied byte-for-byte with SHA-256
`ab30aa052c5c0db119c1388d2888c9f8632741591485581ad53226ef9b1a9abc`.
The four decisions were recorded, backed up and pushed first.
[Decisions](../../DECISIONS.md#wp-9-decisions-for-v160-rc1)

## 2. Changes per step

| Step | Commit | Result |
| --- | --- | --- |
| 0 | `8fb62d48fda26748ac6661b0d83c8d0c27c50edf` | Prompt and decisions |
| 1 | `2d58b40d598f4c25b6b2762b8794b11c49737e1a` | Independent resource gate and legacy option mapping |
| 2 | `434d4e90f65265de6dc1f146f07ac2156ebecf5c` | Resource measurements, budget violations and reports |
| 3 | `096a16b0abbf28d7ad360c3dea5eefd0fd0768d1` | Extended RPM headers and comparisons |
| 4 | `ff31279fd0ec096e5b3c1a82f6c271a9577f9d0c` | Compiler-runtime families, transitions and mixed closures |
| 2 integrity follow-up | `985ee9d52cbf447dfede37a4b85f4778d1193a8d` | Plain CSV sidecar checksum and corruption test |
| 5 | `1787aa8ffc3c5137124b282fbc4f25ad94c829be` | Kit 15 |
| 6 | `11c081adc79a1330c2b10ca57ff8dc96eb58a866` | Guides, schema, rules and limits |
| 7 | `47470a03d6b55bd92688651c70627cae15ec81d1` | RC1 version and release notes |
| 7 validation fix | `6809583f61e98fdf0063a2132e6f55106b94c4e1` | Preserve the repository pairing flag consumed by the resource and runtime reports |
| 8 | This commit | Review evidence |

## 3. Validation

| Test | Outcome |
| --- | --- |
| `test_t_res_sep` | Passed at Step 2. A 50% increase with the legacy setting left compatibility, Finding counts and review state unchanged. Advisory, gated and excluded exit codes were 0, 1 and 0. |
| `test_t_res_elf` | Passed, including from the unpacked package. Section totals reconcile and NOBITS occupies the bss category. |
| `test_t_res_agg` | Passed. Package, scope, directory, addition/removal, Top-N, minimum delta, partition and historical missing-data controls. |
| `test_t_pkg_fields` | Passed. Weak dependency, script body, interpreter and trigger changes, legacy coverage note and body nonretention. |
| `test_t_rt_summary` | Passed. Family classification, transitions, complete transitive mixed closure, baseline-existing count and the incomplete closure control. |
| `test_plain_sidecar_hash_detects_changed_bytes` | Passed. The checksum validator rejects a same-size edit. |
| Kit 15 | 9 passed. Both readers completed on WP-9 and saved RC7 reports. |
| Full suite | Incomplete on this host. Two tests completed and passed before the third blocked in the storage journal. No final full-suite count is available. |
| Example regeneration | Both historical examples reproduced RC7's status and Finding counts from the same saved manifests, without overwriting the originals. |
| Packaging | Compileall, Git whitespace checks, reproducible gzip, package checksums, unpacked CLI help and resource test passed. |

## 4. Peak RSS and wall time

Sequential comparison and report regeneration from the largest saved
synthetic fixture used the same manifests on both versions. The fixture
had 1,001 RPMs and 1,501 ELF objects per side. Both generated 2,504
Findings with identical status distributions. The paired measurements
used the same warm file cache, uncompressed manifests and inline Finding
text.

| Manifest replay | Wall time | Peak RSS |
| --- | ---: | ---: |
| RC7 | 5.58 s | 433,356 KiB |
| WP-9 RC1 | 5.74 s | 443,904 KiB |
| Delta | +0.16 s | +10,548 KiB |

These figures cover comparison and report creation. The fresh raw-RPM
run blocked during RC7 collection in `jbd2_log_wait_commit`, so there
is no fresh-collection wall time or peak RSS comparison.

## 5. Kit revision 15

Commit `1787aa8ffc3c5137124b282fbc4f25ad94c829be`.
SHA-256 `3f3614d257b75fa60bb694d3adefb9649081f21bede6de292bf27533e141ea9b`.
[Kit usage](../../clinesr/VD-1_PROMPT.md#revision-15)

## 6. RC1 package

The verified archive uses `6809583f61e98fdf0063a2132e6f55106b94c4e1`.
It was rebuilt byte-identically after the pairing validation fix. The
workspace-local archive SHA-256 is
`05efb1e0a29158b285ecedfd6d31bcc1e67618d648176501fd5dd6f0de4f21d9`.
The HQ RC7 archive still matches its existing published SHA-256.

## 7. Deviations

Early large-fixture validation exposed a missing pairing flag in the
repository report model. The follow-up retained the existing pairing
decision for downstream resource and runtime aggregation. The final
archive and the paired measurements include that fix.

The host's storage journal also blocked production-path artifact writes
in the full suite and the fresh fixtures. Kit and example compatibility
were validated through the real report generator with uncompressed saved
manifests. Full regression and fresh collection remain to be verified on
a responsive workspace volume. The tests and publication integrity checks
remain enabled.
