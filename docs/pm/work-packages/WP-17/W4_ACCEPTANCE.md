# Batch durability: implementation preserved, native acceptance STOP

**NOT READY / PM_DECISIONS_NEEDED.** The batch-durability implementation and
source controls pass. Saved-input precollection exposed one loss of original
COMPLETE evidence per side, so the mandatory STOP applies. Neither fresh
comparison nor any later package/replay/kit gate was started. No corrective W1
change, cap increase, push, device contact or target execution followed the stop.

M2 is `43227efef45e0de0d6707366c4ce176cae2154e1`, based on
`44f6570edf613957322d75581e2b74c8cd8b755f`. VERSION stays 1.10.0-dev. Effective
workers stay two; phase allowance 1,200 seconds, RSS ceiling 8,000,000,000 bytes
and the original space/wall guards are unchanged. Implementation and invariants:
[W4_BATCH_DURABILITY.md](W4_BATCH_DURABILITY.md). Count-only evidence and original
file hashes: [W4_ACCEPTANCE_COUNTS.json](W4_ACCEPTANCE_COUNTS.json).

## Measured comparison

Only the structural interval is comparable below: the old full Phase 1 included
interfaces, whereas the new experiment intentionally stopped after precollection
as soon as the original-COMPLETE-loss guard fired. The old precollection was
budget-censored; the new one visited all 5,668 unique contents. Neither is a
successful full-coverage acceptance. Worker seconds overlap between workers.

| Structural metric | Before | After |
| --- | ---: | ---: |
| File/directory fsync calls | 26,998 | 0 |
| fsync cumulative worker seconds | 1,723.784 | 0 |
| Evidence-write exclusive worker seconds | 2,093.798 | 93.932 |
| Precollection wall seconds | 1,200.165 | 233.685 |
| Actual structural calls | 4,939 | 5,668 |

The whole new diagnostic engine made five fsync calls: three for the durable
pending summary boundary and two for the ledger. Their cumulative time was
0.182594 seconds. It made one syncfs call, 0.734338 seconds; the complete final
bulk-flush step, including path/device checks, was 0.762172 seconds. No individual
evidence fsync, CRC/SHA/length check or failed-barrier retry was hidden in these
counts. Per-file CRC/SHA read-back remains active. The ledger itself was
independently read through CRC and checked against its summary SHA after the stop;
that is not a full successful comparison or a new full-artifact acceptance.

The new phase clock at the prepass stop was 233.708392 seconds, remaining
966.291608 seconds. **Full Phase 1 wall time is NOT_MEASURED:** interfaces were
not run. The private profiler's legacy scope label PREFIX_REFERENCE_ONLY means
this early return; it does not mean a 500-pair slice. All 3,041 logical entries
per side were scheduled. Whole diagnostic wall was 299.336 seconds and sampled
tree RSS peak 705,347,584 bytes. No external resource guard fired.

The new exclusive active structural costs were: reading/hashing 73.501 seconds
(19.06%); tools/capture/cleanup 185.422 (48.09%); parsing 32.692 (8.48%); evidence
93.932 (24.36%). Archive extraction did not repeat inside Phase 1. Object-duration
P50/P95/max was 0.039060 / 0.101499 / 7.193484 seconds. These observations do not
license increasing workers, detail caps or any other limit.

## Native STOP and attribution

Both sides had the same observed prepass totals:

| Layer | COMPLETE | Other |
| --- | ---: | --- |
| structure | 3,038 | 2 PARSE_ERROR, 1 PARTIAL |
| relocations | 3,039 | 2 PARTIAL |
| symtab | 3 | 3,037 ABSENT_STRIPPED, 1 PARTIAL |
| build_evidence | 3,038 | 3 PARTIAL |

Per-object comparison against the frozen reference found one lost COMPLETE in
structure and one in build_evidence on each side. Relocations and symtab lost no
original COMPLETE. Better aggregate candidate coverage does not cancel this
per-object failure. Interface completeness, findings, the 216 restorations,
573-INCOMPATIBLE set and two-fresh core equality were not measured.

Read-only attribution identified an existing W1 pair-disposition problem:

- One object per side already had a legitimately PARTIAL relocation detail in
  the frozen reference: ANALYSIS_DETAIL_BUDGET_EXCEEDED at the unchanged 128-MiB
  detail ceiling. Record counts are 949,927 / 949,823; no cap was raised.
- All four persisted detail files for these objects are byte-identical to their
  frozen counterparts. In particular, structure and build_evidence still have
  COMPLETE raw details; relocation detail remains PARTIAL and symtab remains
  ABSENT_STRIPPED. This is not lost/corrupt gzip data.
- Existing analysis_pipeline.precollect_structural_pair selects any reason
  starting ANALYSIS_ and applies incomplete() to every layer on both pair
  members. Thus the relocation detail cap is incorrectly propagated into
  unrelated COMPLETE summaries. The global clock was not exhausted and the
  RSS ceiling was not reached.
- That pair-disposition code is byte-identical to the W4 starting commit. Faster
  collection exposed its late-input case. No production repair was attempted
  after the mandatory stop. A future PM-authorized W1 correction should preserve
  genuine shared timeout/RSS symmetry while keeping detail-budget gaps local to
  their own layer. Raising the detail ceiling is not proposed.

The controller's M1_CHECKPOINT_MISSING message is downstream of this deliberate
prepass stop: the interface checkpoint was intentionally never reached. It is
not grounds for retrying the native job.

## Tests, guards and preserved attempts

G1 PASS on the fixed M2 source: **946 per mode**, normal 931 pass / 15 skip,
restricted 925 pass / 21 skip, zero failures/errors. The 15 new controls cover
batch equivalence, interruption/crash refusal, failure closure, CRC/SHA, fallback,
constant syncfs-path fsync counts, descriptor lifetime and old-format reuse.
Optional compiler, tool and sandbox prerequisite skips retain their named reasons.
The tested source scripts/tests match the fixed native snapshot byte-for-byte.

Earlier source attempts are preserved as superseded: the first had one failure
and two errors (overbroad legacy-ledger flushing, legacy component API activation,
and a 60-second RPM-build timeout during filesystem I/O). The second had only
the component API failure. Both compatibility issues were fixed by keeping plain
legacy registries/writers unchanged and activating batch_evidence explicitly only
in the complete-report CLI. No old test was weakened or timeout increased. The
third source snapshot passed, followed by a final fourth snapshot including the
interrupted-publication control; the final two-mode counts above are the latter.

A private measurement startup first failed because an observer module filename
was inconsistent with its import, before input collection. That log/output is
preserved. The filename was corrected and a distinct output directory used for
the one actual native measurement described here. No failed native acceptance
was retried after the COMPLETE-loss stop.

G2 PASS: compileall, whitespace and publication checks; reader ASTs, ABI/API/
Linking detectors, resource configuration, trusted_extractor.py and the ARM
smoke manager are unchanged. G3 and G5 NOT_EXECUTED after the STOP. G4 NOT_READY;
no new comparison, package acceptance, legacy native replay or full fresh-report
CRC/JSON/CSV reconciliation is claimed. Prior gate records remain historical.

Kit revision 9 remains unchanged, SHA-256
`6e680e422aab1b9c18044810378571a5ff7286b078d01cdeb5eefb6a2d46f4dd`.
No development package was built or published in this task. Original reports,
all local failed/superseded attempts, the verified source snapshot, raw evidence
and backup bundles are retained inside the workspace. The published release
clone remains unchanged. B1 stays open pending the specific W1 decision above.
