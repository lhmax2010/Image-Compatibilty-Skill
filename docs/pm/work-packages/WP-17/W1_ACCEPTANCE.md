# Original-layer scheduling: STOP / NOT READY

The synthetic scheduling repair and queued documentation changes are preserved
locally. The real saved-input acceptance did not pass. No development push,
device contact or target program execution took place. VERSION stays 1.10.0-dev.

## Preserved implementation

W1: `c73bbe0a183e1a3abab88b70a1ebbdd41562ed8c`, with the traversal-state control
in `52b4d51dd5ace36e2480c72364fda1dcfba8a9a8`. The approved first strategy orders
both sides' structural evidence before interface work, prioritizes changed
logical path pairs deterministically and applies symmetric deadline disposition.
It preserves evidence without increasing budgets or inferring compatibility.
The preliminary walk uses independent traversal bookkeeping. Repository payload
collection remains per archive; this task does not redesign that path.

W2: `d4b3e3c7f7e403528cb5ca3d61162629d0a4e5e9`. The local root release-notes title
already had the correct development version without the stale candidate suffix;
the published final baseline is now explicit. Both user guides explain zero
remaining cheap-phase time and ANALYSIS_STAGE_TIMEOUT coverage gaps. These
changes wait for a future authorized push; the public 1.9.0 seal is unchanged.

Six scheduling controls passed. The slow-interface case first failed on the
old code and passed after repair. Controls also cover symmetric deadline
handling, deterministic changed-first order, duplicate-path isolation, changed
input refusal and original traversal-error isolation.

## Real acceptance and mandatory stop

The first fresh attempt used the saved input archives and unchanged analysis
configuration, including the 1,200-second phase budget, two analysis workers,
8,000,000,000-byte RSS ceiling and the original storage guards. A new output and
empty cache were used. Source/target identities had zero mismatches.

Structural precollection alone took 1,200.421759 seconds and exhausted the
allowance. Both sides had the following observed status counts:

| Layer | COMPLETE | PARTIAL | Other |
| --- | ---: | ---: | --- |
| structure | 2,496 | 543 | 2 PARSE_ERROR |
| relocations | 2,497 | 544 | none |
| symtab | 2 | 543 | 2,496 ABSENT_STRIPPED |
| build_evidence | 2,496 | 545 | none |

Relative to the frozen fresh reference, previously COMPLETE objects were lost:

| Side | structure | relocations | symtab | build_evidence |
| --- | ---: | ---: | ---: | ---: |
| baseline | 543 | 542 | 1 | 543 |
| candidate | 540 | 539 | 1 | 540 |

This meets the owner's explicit STOP condition, even though partial counts are
symmetric and the new early ordering improves on the previously starved
candidate control. Symmetric failure is not successful full coverage. The
counts alone do not constitute an independent per-path equality proof.

The private acceptance observer intentionally raised STOP_NEW_COMPLETE_LOSS
before interface collection/comparison. The workflow mapped that guard to exit
2 / INPUT_ERROR, end state FAILED, report_status INCOMPLETE. This is a deliberate
aborted acceptance attempt, not an invalid-input diagnosis or compatibility
result. Whole attempt wall time was 1,282.109 seconds, process-tree RSS peak
341,344,256 bytes, with no external resource-guard stop. The full Phase 1 elapsed
measurement was not exported after the early abort; the measured structural
interval is reported separately, and remaining phase allowance was zero.

The second fresh run was NOT_EXECUTED. The 216 exact-core restorations, missing
UNKNOWN attribution, two-fresh core equality and new INCOMPATIBLE set are
NOT_VERIFIED because comparison never ran. The frozen reference has 573
INCOMPATIBLE records (572 EXPORT_REMOVED and one DATA_SIZE_INCREASED); that is a
reference count, not a new result. No missing item is described as resolved,
compatible or zero. Partial artifacts and the failed receipt remain local.
The writer's receipt records 12,568 verified artifacts and zero failed artifact
checks; this does not make the incomplete analysis a usable comparison report.

## Gates completed before the STOP

- G1 PASS: source 931 tests per mode; normal 916 pass / 15 skip, restricted
  910 pass / 21 skip, zero failure/error in both. Optional tool, compiler,
  supplementary-group and sandbox prerequisites retain their named skips.
- G2 PASS: compileall, whitespace and publication checks; VERSION and kit fixed.
- G3 PASS, local development only: two byte-identical accepted archives,
  SHA-256 `fb8f38423841287ae894cf0f9dda19401454272332d12a31dd93d3048243a710`,
  796,823 bytes / 291 files / 290 inner checksum entries. All 122 shipped scripts
  equal the fixed build commit. Installed suites have 916 tests per mode per
  build: normal 901 pass / 15 skip, restricted 895 pass / 21 skip; zero errors
  or failures. Disclosure, checksum, anchor, demo and Markdown guards passed.
  The existing exact-development-version private builder adapter remains local;
  no release guard or resource threshold was changed.
- G4 FAIL: new loss of original COMPLETE evidence. Reuse replay and the second
  fresh run were not started after the STOP.
- G5 NOT_EXECUTED after the STOP. Kit revision 9 remains byte-identical, SHA-256
  `6e680e422aab1b9c18044810378571a5ff7286b078d01cdeb5eefb6a2d46f4dd`.

Initial source/package checks preceded the final traversal-state control; their
artifacts and private orchestration failures are preserved as superseded, not
counted as the final gates. The final source, test and native snapshot identities
are tied to the fixed build commit. No product code changed after it.

## PM_DECISIONS_NEEDED

Authorize further measured efficiency investigation or an alternative bounded
implementation. This run proves that the current precollection implementation
does not finish the full pair in the existing allowance; it does not prove
which combination of tool execution, parsing and durable evidence I/O dominates,
and it does not prove that increasing a budget is necessary. No optimization,
retry, larger limit, historical-result substitution or further analysis was
attempted after the mandatory STOP.

Count-only machine evidence: [W1_ACCEPTANCE_COUNTS.json](W1_ACCEPTANCE_COUNTS.json).
Original inputs, raw reports, partial evidence, superseded attempts, local
archives and verified backup bundles remain in the workspace.
