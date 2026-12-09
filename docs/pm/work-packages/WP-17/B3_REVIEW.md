# Bounded per-function code-generation observations

The existing disassembler stream is reused: no second decoder pass is introduced. Per object, at most 10,000 function records and 10,000 instruction observations are retained. Unmeasured functions and instructions are counted. Statistics cover lexical mnemonic classes with an explicit OTHER bucket; this is not a complete ISA semantics engine. Clone/outline suffixes and same-address alias groups are hints only, and cannot prove optimizer decisions or identical-code folding.

Stack-protector-reference comparisons require complete one-to-one observed bodies on both sides. Missing or budget-truncated bodies never prove reference absence. An observed change is UNKNOWN/LOW, not evidence of missing protection or exploitability. Configured unsupported instruction classes are additional function-scoped UNKNOWN/LOW candidates. Existing decode counts, findings and grading rules are unchanged. The original 1800-second stage budget and all resource/durability guards are retained.

Red controls failed before implementation. Five new tests cover aliases, suffixes, ARM-shaped decode text, per-function/per-instruction bounds, partial/overlapping bodies, byte accounting and reference comparisons. Full isolated suite: 858 run, 844 pass, 14 skips, zero failures/errors. The optional PATH-based ARM/Thumb integration test is explicitly skipped when Clang/LLVM tools are absent.

Separately, the already verified SDK host compiler and decoder ran real synthetic ARM and Thumb assembly fixtures: two host compilation operations and two real host decode operations, both complete; no target execution, and compiled fixture bytes remained unchanged. The approved read-only SDK projection was required; the ordinary script-wrapper configuration was correctly rejected by the host-ELF tool gate and is not counted as execution evidence.

A new same-input full SR timing comparison is queued after the frozen-engine Track A run. Its required maximum five-percent wall-time change is NOT_VERIFIED until both receipts are independently compared. No SR wall-time pass is inferred from synthetic fixtures. Original saved reports are read-only and all detailed output remains private. This implementation is development-only and is neither packaged nor pushed.

## Completed native comparison

The frozen-engine fresh collection and immutable B3 snapshot used the same inputs, configuration, approved host decoder projection and original 1800-second codegen budget. Walls: 3487.789 versus 3400.741 seconds (-2.4958%, within the five-percent gate). Process-tree RSS sum peaks: 4639055872 versus 6721306624 bytes; shared pages can be counted more than once. Neither run triggered a guard. This one warm/cold scenario is not a general performance guarantee.

Fresh outputs contain 116662 and 116446 findings. All 116446 common core records and all 573 incompatible records agree. The 216 omitted UNKNOWN structural-risk observations are independently attributed to identical object bytes whose candidate structure collection timed out in the second run. They are retained in the immutable first report, not declared resolved or compatible. Both reports independently pass streamed JSON/CSV and gzip integrity reconciliation.

Using identical immutable manifests, the two engines each produce 113620 core records with zero ID/status/reason/component differences; all 216 observations are retained by both. This diagnostic consistently excludes performance checks on both sides and uses the existing no-DWARF-rerun manifest contract. It is not a fresh-to-reuse equality claim. Full counts, limitations and local evidence receipt names are in OVERNIGHT_2_ACCEPTANCE.md. No native names or private device values are included.
