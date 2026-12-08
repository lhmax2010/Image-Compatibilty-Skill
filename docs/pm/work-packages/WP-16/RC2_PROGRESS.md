# Subsequent demo-tier work in progress

The local rc1 package is sealed at its recorded build commit and remains byte-identical. This checkpoint adds prerequisites for T1-5/6/9, not a completed rc2 pipeline. It does not change a published release or dispatch target code. Final-baseline publication is still required before any maintenance push.

## Reproduce-first controls

- Build evidence: missing-module/interface controls failed first. Seven tests now cover comment/compiler/linker distinction, DWARF producer evidence, declared image labels, mixed observed compilers, source/provenance limits and actual read-only host-built ELF collection. Large raw observations stay outside the small manifest summary. Integration into collection/reuse/reporting is pending.
- Function/ISA prerequisites: eight pure tests cover stripped Thumb, explicit mapping/data, unknown mode, exact debug identity, aliases/range rejection, streaming decode bytes, ISA candidate guards and budgets. Two additional host-Python process controls prove bounded streaming, timeout/output-limit group cleanup and no full disassembly file. No ARM program is executed. Real llvm-objdump controller integration, whole-image collection, Function-layer reports and verification plans are pending.
- Image loader facts: six synthetic tests cover little/big-endian new cache, old and compatibility formats, bounded offsets/counts/strings, hwcap selection gaps, sorted confined includes and cycles, and preservation of process-context gates. Format references are glibc's [cache declarations](https://codebrowser.dev/glibc/glibc/sysdeps/generic/dl-cache.h.html) and [cache writer](https://codebrowser.dev/glibc/glibc/elf/cache.c.html). The implementation reads no host cache or libraries. `ld.so.conf` is cache-construction evidence, not proof of compiled-in default paths; image facts never invent namespace, credentials, AT_SECURE or process environment. Full pipeline and representative native validation remain pending.

## Regression boundaries

The first post-version source run found a stale root guide and historical acceptance family marker. Root-only documentation was corrected; old historical evidence and the sealed archive were retained. The corrected complete source snapshot ran 709 tests, 0 failures/errors, 13 skips. The subsequent streaming-controller addition has two targeted passing controls and requires fresh full regression after pipeline integration. Earlier source/minimal 688-test and installed 673-test records apply specifically to the sealed rc1 package; they are not claimed for new development.

There is no rc2 package yet. Toolchain, loader and function helpers are not yet wired into the user workflow. RootFS-wide hashing, additive rootfs comparisons, finding-derived plans, three new demos, complete matrix evidence and native/device acceptance are still outstanding. This document cannot be read as a completion claim.

## Whole-rootfs content prerequisite

Five additional reproduce-first controls now exercise bounded paged hashing, numeric byte limits, unreadable inputs, descriptor-confined traversal with no symlink escape, and additive added/changed/type/move-candidate observations. Existing input bytes and modes remain unchanged. Worker futures are bounded and released as they are consumed. Missing content or path evidence remains UNKNOWN and cannot prove removal. This helper is not yet integrated into the image workflow, reuse or report/index projection; those are still required before rc2 acceptance.

## New ARM collection-boundary regression

A new negative control showed that explicit enum strings in an incomplete readelf observation could still trigger the new structured-stage representation conflict. The production gate now requires complete object collection and no explicit unverified architecture-attributes receipt before confirming this new conflict. Otherwise it emits ARM_ATTRIBUTE_EVIDENCE_INCOMPLETE / UNKNOWN. The twelve structured-comparison controls pass, including complete-pair true conflicts. The sealed local rc1 archive is retained as prior test evidence, not a publication-ready replacement for this correction. Include the fix in the next candidate; no original baseline detector or historic report is changed.

## Build-evidence integration checkpoint

T1-5 now runs through fresh ELF and image collection, verified content-cache restoration, manifest reuse, independent CSV/SQLite projections, compact run summary, and readable Markdown/HTML (including paged reports). Compiler and linker observations remain distinct from declared image labels. Raw unknown comment/producer strings remain in verified content-addressed detail; they do not earn known-tool coverage. Family/version identities, rather than changes in the number of observed objects, drive the TOOLCHAIN factor. SOURCE and INSTRUMENTATION remain qualified observations, not causal proof.

Twelve targeted controls cover those paths. The immutable source checkpoint ran 722 tests: 709 passed, 13 skipped, zero failures/errors; wall time 68.41 seconds and peak RSS 312264 KiB. This source run does not replace installed-package acceptance or native validation. No target binary ran. T1-6/9/10 pipeline integration, plans, new demos and final matrix remain outstanding.

## Approved design clarification: page congruence

A byte-only ELF32 counterexample has p_align 512, file offset 0 and virtual address 4096 with a known target page of 4096. The earlier small-alignment rule confirmed incompatibility despite zero address/offset remainder. The actual glibc load rejection checks address/offset congruence against the target page, not small p_align alone; see [dl-load.c](https://codebrowser.dev/glibc/glibc/elf/dl-load.c.html). The owner approved the corrected rule. Small alignment alone is UNKNOWN; complete geometry with a known target page and actual address/file-offset incongruence confirms incompatibility. Thirteen structured comparison controls pass, including complete byte fixtures and unknown-page/partial-evidence negatives. The sealed earlier candidate remains prior evidence and must not be published as the corrected code.
