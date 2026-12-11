# Structural efficiency: measured STOP before optimization

M1 is complete. B1 remains NOT READY / PM_DECISIONS_NEEDED. The explicitly
requested optimistic repeat-removal projection still exceeds 1,200 seconds, so
M2 and its two fresh acceptance comparisons were not started. No budget,
validation, default worker, production collector, kit or compatibility rule was
changed. Development stays local at 1.10.0-dev. W1 and W2 are preserved.

## Measurement identity and scope

The starting commit is `05a4c1f8bda4de52bc6ff9f03261014635449380`.
The opt-in measurement implementation is
`732f62732823a8b28ede26ebf634f7935277e957`; its four controls preserve nonempty
synthetic findings CSV bytes and derived compressed artifacts byte-for-byte.
The source skill tree has zero changed files relative to the starting commit.

All three jobs used new outputs and empty analysis caches, the original saved
inputs/configuration, the original resource guards, and no target execution.
The full measurement continues all original Phase 1 collection, then intentionally
raises M1_MEASUREMENT_COMPLETE_NO_COMPATIBILITY_VERDICT at the first manifest
checkpoint, before comparison/codegen. Its engine exit 2 is the planned private
diagnostic stop; the measurement driver exit 0 means the snapshot was collected,
not a successful compatibility analysis. The two prefix jobs intentionally stop
after precollection. All three driver exits are 0; no resource guard fired.

Runtime input recognition observed two normalized Rootfs TARs, each extracted
exactly once during startup. There were zero RPM payload extractions and zero
archive extractions inside Phase 1. The saved A2 entry is therefore not exercising
the repository payload path. The hypothesized repeated per-object archive
extraction is not supported by this run. Input/configuration SHA-256 values were
rechecked unchanged; their identities and all evidence hashes are in
[W3_M1_COUNTS.json](W3_M1_COUNTS.json).

## Cost table

Values below are exclusive active worker seconds, with nested costs removed.
They overlap between workers and must not be added to wall time. Percentages use
only instrumented active worker time, not queue backlog or uninstrumented
orchestration. An observed zero outside this scope does not mean zero total cost.

| Stage | Structural | Interfaces | Combined | Active share |
| --- | ---: | ---: | ---: | ---: |
| Archive recognition/location | 0.00 | 0.00 | 0.00 | 0.00% |
| Input reading / hashing | 70.21 | 3.58 | 73.79 | 2.19% |
| External capture / execution / cleanup | 105.88 | 235.68 | 341.56 | 10.15% |
| Parsing and wrapped orchestration | 52.13 | 48.01 | 100.13 | 2.98% |
| Evidence serialization / publication / verification | 2,093.80 | 756.51 | 2,850.31 | 84.68% |

Startup recognition separately took 19.98 seconds; startup extraction/reading
was 45.55 exclusive seconds. These precede the Phase 1 budget. Structural
precollection wall time was 1,200.165070 seconds; all Phase 1 was 1,768.409635
seconds, remaining 0. The measured interface tail was 568.244565 seconds.
Whole diagnostic wall time was 1,838.059 seconds and sampled process-tree peak
RSS was 2,012,999,680 bytes. Phase 1 parent/child CPU was 417.323 / 47.324 seconds.

The measured dominant cost is durable evidence I/O, not archive extraction:
41,444 fsync calls accumulated 2,390.888 worker seconds. These are mandatory
file-before-replace and directory-after-replace synchronizations, nested inside
the writing cost, not an additional wall-time term. 20,722 streamed CRC/SHA
read-backs took 19.252 worker seconds. Tool spawn alone was 13.535 worker seconds;
process-group cleanup was 274.856 worker seconds, also inclusive and not additive.
No synchronization, integrity or cleanup check was removed.

The structure binary reader itself used 15.439 cumulative seconds over 4,939
calls; full collect_structure, including publication, used 610.145 worker seconds.
These differ in scope from a four-layer precollection wall time. The earlier
other-environment structure-only figures were not remeasured and cannot serve as
a like-for-like throughput guarantee.

## Object, read and queue accounting

The inputs have 3,041 logical ELF entries per side and 2,834 unique contents per
side. There were 4,939 actual structural calls: 4,937 uncensored and two crossing
the budget. Their all-call P50/P95/max was 0.393676 / 0.575769 / 128.065984 seconds;
uncensored P50/P95/max was 0.393686 / 0.575769 / 128.065984 seconds. These are
observations, not invented durations for the unvisited remainder. The two longest
calls had only about 0.03 seconds thread CPU each. The exact storage/external
cause of this long waiting tail is NOT_VERIFIED; fsync timing is not proof of a
filesystem defect or external writer.

There are 3,001 tracked physical path keys per side, aggregating logical aliases.
Each side has 6,082 full hash passes across its logical entries. Per-physical-key
hash-pass histograms on each side are: 2 passes for 2,981 keys; 4 for 3; 6 for 15;
8 for 1; 10 for 1. Python logical read bytes (baseline/candidate) are
762,789,740 / 746,676,232 during startup, 810,056,299 / 793,973,156 during structure,
and 808,312,868 / 791,183,440 during interfaces. External input-pass histograms
and read-session histograms are preserved in the count file. A process invocation
is not proof that every byte was read; physical disk/page-cache bytes are not
inferred. Different phases' Python reads must not be equated with decompressions.

Structural queue wait P50/P95/max was 664.365 / 1,133.758 / 1,133.759 seconds
across 3,045 eagerly submitted jobs. The 2,025,063.431-second cumulative queue
backlog overlaps useful work and is not added to elapsed time. Interface queue
waiting was NOT_INSTRUMENTED, not zero; the requested structural queue is measured.

## Projection and required stop

Holding measured discovery/outside-pair time (66.254 seconds) constant and
extrapolating uncensored structural-call throughput from 4,937 to 5,668 unique
contents gives 1,367.672 seconds for full precollection. Adding the observed
568.245-second interface tail gives **1,935.917 seconds** for Phase 1. The remaining
object composition and additional cache publication may add cost; this is an
estimate, not a successful complete run.

| Identified repeat opportunity | Summed worker seconds |
| --- | ---: |
| Exact clean repeated tool invocations on unchanged content | 107.391 |
| Equal-content repeated full hashes | 3.236 |
| Repeated verified detail reads | 8.879 |
| Repeated same-content serialization | 171.213 |
| Total | 290.719 |

Even subtracting all 290.719 worker seconds directly from elapsed time, without
dividing by two and without charging replacement validation, leaves
**1,645.198 seconds** projected. Even the already budget-censored observed Phase 1
minus that optimistic saving is **1,477.691 seconds**. Both exceed 1,200 seconds.
This satisfies the prescribed M1 STOP: no M2 implementation was attempted.
Mandatory distinct artifact fsync calls are not silently classified as duplicate
work or erased. Any future batching must independently prove its durable-unit,
CRC, crash-detection and output-equivalence contract. The result does not prove
that all possible future optimizations are impossible.

## Deterministic first 500 pairs: reference only

The original changed-first ordering was sliced at 500 pairs. Each run observed
794 unique structural calls and 500 COMPLETE logical entries per side. Only the
explicitly authorized reference copy changed the worker count; defaults and the
saved configuration remained unchanged.

| Workers | Precollection wall seconds | Whole diagnostic seconds | Sampled tree peak RSS bytes |
| ---: | ---: | ---: | ---: |
| 2 | 153.840456 | 193.880 | 144,572,416 |
| 4 | 125.040451 | 157.846 | 291,848,192 |

Four workers reduced this prefix's precollection time by 18.72% (1.23x). The
prefix P50/P95/max object times were 0.252191 / 0.418675 / 1.175852 seconds at two
workers, and 0.425860 / 0.627076 / 4.387471 at four. This is not a full-input
acceptance or proof that four workers meet the budget. Fresh analysis caches do
not imply cold OS page caches or an otherwise idle/stable shared volume.

## Acceptance and gates

The full diagnostic prepass had, on each side, 2,656 structure COMPLETE,
2 PARSE_ERROR and 383 PARTIAL entries. At the later interface checkpoint, both
sides had structure 2,656 COMPLETE / 385 PARTIAL; relocations 2,657 COMPLETE /
384 PARTIAL; symtab 2 COMPLETE / 2,656 ABSENT_STRIPPED / 383 PARTIAL; build_evidence
2,656 COMPLETE / 385 PARTIAL. These remain incomplete observations. Symmetry does
not meet B1's full-coverage requirement. No new comparison result was generated.

- G1 PASS: source 931 per mode; normal 916 pass / 15 skip, restricted
  910 pass / 21 skip; zero failures/errors. Four additional measurement controls
  passed, including nonempty CSV and compressed-detail byte equality. Named
  optional tool/compiler/sandbox prerequisite skips were retained.
- G2 PASS: compileall, baseline-to-HEAD and worktree whitespace checks, and the
  tracked publication guard. G1 source scripts/tests match the current product bytes.
- G3 NOT_EXECUTED after the M1 STOP. No new development archive was produced;
  the previously preserved W1 gate evidence remains historical.
- G4 NOT_READY: neither repair nor the two fresh acceptance comparisons ran.
  The 216-record restoration, zero COMPLETE losses, exact 573-INCOMPATIBLE set,
  other UNKNOWN differences and two-run core equality are NOT_VERIFIED. Frozen
  reference 573 = 572 EXPORT_REMOVED + one DATA_SIZE_INCREASED is not a new result.
- G5 NOT_EXECUTED after the STOP. Kit revision 9 is unchanged, SHA-256
  `6e680e422aab1b9c18044810378571a5ff7286b078d01cdeb5eefb6a2d46f4dd`.

## PM_DECISIONS_NEEDED

Decide the next bounded experiment from these costs and the worker comparison.
No budget/worker/storage/RSS increase is assumed. Evidence batching is a possible
separate design/validation investigation, not an implemented saving. The current
measured no-duplicate projection does not qualify for automatic M2 under this
work package. B1 stays open. All prior work, raw outputs, partial receipts,
measurement snapshots and verified backup bundles remain workspace-local. There
was no push, device contact or target program execution.
