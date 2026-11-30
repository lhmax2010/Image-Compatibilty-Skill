# WP-4 RC1 PM review

**v1.5.3-rc1 (`da37925`) is accepted as an RC.** PM checks:

| Check | Result |
|---|---|
| Full suite (PM host) | 391 tests OK, 29 tool-dependent skips |
| COPY-REL | The PM's own non-PIE `optind` reproducer is now `COMPLETE`, and `copy_relocations` records version GLIBC_2.2.5, size 4 and provider `libc.so.6`. |
| POL-WEAK on real g++ output | Hiding a template, a class vtable, typeinfo and inline members in the candidate gives 9 × `UNKNOWN LOW WEAK_CXX_EXPORT_REMOVED_UNREFERENCED`. Their `cxx_class` and demangled names are correct, and `review.pending` is 9. |
| DT-AGG | Linking findings 82,992 against a target of 80,000. Accepted. |
| SR size | 59% against a target of 50%. Accepted, because SR is a linking-profile image case. The VD measurement decides RPT-SIZE-3. |

**Gap REV-HEAD (fix in B3):** with 9 symbols pending review, the console line says `quality gate PASS`, and the summary/HTML headline does not mention the pending review. It only appears in a section further down.

**Minor:** the `copy_relocations[].name` field keeps the `@GLIBC_2.2.5` suffix, while `version` already holds it. Store the base name.

## RC2 acceptance and native VD evidence

**v1.5.3-rc2 (`fe5b1b3`) is accepted.** PM checks:
- 392 tests OK on the PM host.
- REV-HEAD: the console and `summary.md` headline show "Owner review: 9 … pending", and `review_gate` is `PENDING`.
- Kit revision 7 (`4a8b6ae5…`) was accepted with your allowlist and role-field fixes.

**Native evidence (ClineSR, Python 3.10.22):** `run_suite.sh` on rc2 gave run=392, failures=0, errors=0, skips=13, SUITE OK.

**VD real data, the same 600-package sample per side:**

| Metric | `2633672` | rc2 `fe5b1b3` | Projection ×9.5 to 5,693 |
|---|---:|---:|---:|
| Wall time | 223 s | 248 s | ≈ 40 min |
| Peak RSS | 1,535 MB | **926 MB** | ≈ 9 GB (server has 72 GB free) |
| Report | 1,316 MB | **620 MB** | **≈ 5.9 GB** |
| INCOMPATIBLE | 23,253 | **1,386** (1,380 `EXPORT_REMOVED`, 6 `DEFAULT_VERSION_LOOKUP_LOST`) | — |
| Owner review pending | — | **21,078** | **≈ 200,000** |
| Consumer requirements failing on candidate | 0 | 0 (51,387 satisfiable checked) | — |

Further rc2 results on this sample:
- **Copy relocations:** 108 baseline objects hold 826 entries; 140 checks satisfied, 0 failed. The `VERSION_RECORDS_INCONSISTENT` count fell from 108 to 1.
- **Binding:** 25,512 `SYMBOL_BINDING_WEAKENED` are COMPATIBLE; 729 are `GNU_UNIQUE_DROPPED`.
- **rc2 report bytes:**

  | File | Size |
  |---|---:|
  | `results.json` | **262 MB** |
  | `symbol-differences.csv` | 113 MB |
  | `findings.csv` | 77 MB |
  | `requirement-findings.csv` | 62 MB |
  | evidence | 49 MB |
  | manifests (together) | 28 MB |
  | `weak-export-review.csv` | 13 MB |
- **Unexplained, identical on both sides:**
  - 340 shared libraries per side: role `UNKNOWN`, `DUPLICATE_DYNSYM_IDENTITY`, about 35 readelf warnings each (≈12,200 per side, class "other"), `elf_complete` false.
  - 352 `extraction-errors.csv` rows per side at stage `elf`; the reason code is not in the allowlist.
  - The PM checked that LOCAL symbols are already excluded and that `foo@V1` / `foo@@V2` are handled correctly, so the source of the duplicates is still unknown. Kit revision 8 classifies it: export+export, import+import or export+import; binding, type and versioning; and whether each object is identical on the other side by build ID and size.

**Decision:** a **VD-2 dry run on rc2** over the full repositories runs now on ClineSR. Formal VD-2 runs on rc3.
