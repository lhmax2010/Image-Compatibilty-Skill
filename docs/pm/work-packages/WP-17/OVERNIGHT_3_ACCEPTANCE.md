# Local development acceptance: not ready

The released static Skill remains 1.9.0 at
`bce835386621d649d8d3219c6a2bf0e1c3db7fb1`. Its one authorized public push is
complete. This development work is local only, with no device contact or target
execution. The outer checkout and preserved historical reports were not changed.

## B0–B5

| Item | Result | Evidence and local implementation commits |
| --- | --- | --- |
| B0 | PASS | Verified pre-rebase and subsequent backup bundles; seven retained commits rebased onto 1.9.0, two already-ported device commits dropped. Rebased head `843753bc717761ff0daca8315a8faa8466c15235`; documentation-family correction `7ebc5f319be9a88749c568ca13c841d24dd1a7b9`. Frozen rebased-source suite: 914 run, 899 pass, 15 skip, zero failure/error. |
| B1 | UNRESOLVED | Reproduced 216 missing UNKNOWN observations, all candidate structure COMPLETE → PARTIAL / ANALYSIS_STAGE_TIMEOUT. Reproduction commit `7edd6e9524cab95e352d85fdc82c12c70acff60b`. No budget increase or historical finding substitution. |
| B2 | PASS | Path-free selected decoder version/source/rejected-reason counters, revision 9 kit; `98da452be53fdbc07f3f4149c3fe4f485faa6744`. |
| B3 | PARTIAL | Safe paired scheduling, byte-only SAME_CONTENT, shared decoder deadline, explicit deferrals and unchanged static grading; `14120796de76b0f231c4702373178de42c59d8f5`, `1c8d1a1013c530e5d525d29e9c1c361024d2c504`, `37f751cfce529c20effdb8bb603d2c902ac1cf11`. Real function layer PARTIAL, never a verified Runtime contract. |
| B4 | PASS | Host-ELF/version admission, invalid explicit selection fails closed, scripts not executed, standard-path discovery and checked fallback provenance; `d0e26198922c6e48933fa835166af57cdfd5671b`, `788e2a3a7cd32306d00cbc9f9bdd54717be59102`, `9defed1085d1fb10c1634bd29fe681020eb6389d`. |
| B5 | PASS | Full saved-input attribution counts in [B5_FULL_A2_COUNTS.json](B5_FULL_A2_COUNTS.json), commit `309ae78ab904d3ec4ad61a485912cbaec7ff801f`. Per side: 3,041 objects = 2,983 assigned + 49 no recorded owner + 9 conflicting owners. |

The two full fresh runs used identical saved input bytes and analysis parameters.
Both have 573 INCOMPATIBLE findings: 572 EXPORT_REMOVED and one DATA_SIZE_INCREASED.
Common ID/status/reason/component records did not change. Nevertheless, the
frozen fresh baseline has 116,662 findings, the new unmodified-release control
115,578, and development 115,688. Relative to frozen data, release loses 1,085
UNKNOWN records and adds one observation; development loses 974 UNKNOWN records
and adds none. Relative to the new release control, development adds 111 and
loses one tool-label observation. These losses are not resolved or compatible.

The shared 1,200-second cheap-phase clock expires before some original structure
work. Measured phase walls were 1,653.298 seconds for the new release control and
1,517.437 seconds for development. The later codegen phase cannot explain an
earlier clock expiry; the precise source of timing variation is unproved.
Generic original coverage units show zero lost COMPLETE units, which does not
prove preservation of the missing per-object structure observations. The independently streamed fresh manifests show zero lost COMPLETE objects
versus the new release control in structure, symtab, relocations and build
evidence. Baseline structure COMPLETE counts improve from 2,920 to 3,039,
candidate from 58 to 287, with identical object hashes. This particular control
does not reproduce a fresh structure loss. It also does not constitute a
deterministic B1 fix: the frozen baseline still loses 974 original observations
and the shared deadline remains unfixed. Full original-record preservation
(including the one tool-label observation) has not passed.

Development codegen: 65 SAME_CONTENT pairs, 210 compared pairs (all partial),
2,762 deferred, eight unpaired. Deferred blocking counts are 2,431 missing
function geometry and 331 deadline stops. Other retained diagnostic reason
counts overlap and must not be summed as exclusive causes. Function matching
observed 9,599 matches; verified and failed contract counts are both zero, with
an unmeasured denominator. The phase used the unchanged 1,800-second budget;
wall time including closeout was 1,800.273 seconds. Strict literal wall-budget
acceptance is not claimed. Whole development analysis: 4,334.561 seconds,
4,562,644,992-byte process-tree RSS peak. Release control: 3,864.988 seconds,
4,537,573,376 bytes. Both completed their reports with exit 3 and coverage gaps.

## Automated and package gates

- G1 PASS: final source suite 925 tests in each mode; normal 910 pass / 15 skip,
  restricted 904 pass / 21 skip; zero failures and errors in both.
- G2 PASS: compileall, whole development-range whitespace, publication and
  installed disclosure/script-equality guards.
- G3 PASS for local development: two byte-identical archives, SHA-256
  `99ff7d2589d87d481389628741a970f51bf96cab7f2818d20587481a4375f805`,
  792,588 bytes, 290 files, 289 inner checksum entries. Installed suite 910 per
  mode per build: normal 895 pass / 15 skip, restricted 889 pass / 21 skip;
  zero failure/error. All 122 shipped scripts equal build commit
  `ae2270cf1747b5124d5b786928962df454f1e8a6`.
- G4: zero lost COMPLETE structure objects against the newly collected control,
  but the required original-record preservation and B1 deterministic fix are
  not established. Independent reuse reconciliation is recorded separately in
  the final counts and cannot close the fresh regression.
- G5 PASS: revision 9 kit SHA-256
  `6e680e422aab1b9c18044810378571a5ff7286b078d01cdeb5eefb6a2d46f4dd`;
  rehearsal on the newly unpacked development package and two preserved older
  reports, all three exit zero. Older summaries correctly retain NOT_VERIFIED
  where selected-tool metadata was not recorded.

There are 11 new targeted tests beyond the rebased source suite. Initial gates
exposed two stale test assumptions: installed standard-path demanglers leaking
into an absence mock, and an identical-byte pair being expected to decode. They
were corrected in `7f4ad14c556126cb49efbecb206ddee0b3b8c219` and
`ae2270cf1747b5124d5b786928962df454f1e8a6`; failed attempts remain in local logs.
No production threshold was relaxed to obtain green tests. Normal skips cover
optional real compiler/ARM, libabigail, EROFS tools and supplementary-group
integration prerequisites. Restricted mode adds six sandbox-dependent skips.

The permanent release builder rejects development version strings. An exact
1.10.0-dev admission adapter was used only in the private workspace, retaining
all other script-equality, checksum, disclosure, anchor and installed-test
checks. The development archives remain local and are not HQ release candidates.
Native analyses used production commit
`9defed1085d1fb10c1634bd29fe681020eb6389d`; its 127 production scripts are
byte-identical to the package build commit. Only tests changed between them.

## PM_DECISIONS_NEEDED

1. Review a bounded original-layer scheduling or budget-isolation design before
   B1 can be closed; require a new unchanged-input fresh comparison. No automatic
   increase of deadlines, RSS or storage protection is authorized by this result.
2. Keep the function layer PARTIAL. Byte identity and function observations do
   not establish Runtime or product compatibility.
3. Accept or reject the local development changes independently of the blocked
   zero-loss release gate. No development commit has been pushed.
4. The public root release-notes first title retains an old release-candidate
   suffix; its 1.9.0 section and sealed package version are correct. Correct this
   cosmetic title in a later authorized documentation push. The one permitted
   public push has already been used; no second push is made here.

Independent reuse core reconciliation PASS: 113,620 versus 113,620; zero
missing, added or changed ID/status/reason/component records; identical 573
INCOMPATIBLE records. Both independently streamed JSON–CSV tables have unique
IDs and the same core-set SHA-256. All ledger artifacts verified: release
23,766 gzip plus two plain; development 23,777 gzip plus two plain. The extra
artifacts are retained evidence, not extra core findings. Manifest reuse has
roots=None and does not repeat DWARF; it is compared only with the same reuse
contract, never the frozen fresh count.

Detailed count-only evidence is [OVERNIGHT_3_COUNTS.json](OVERNIGHT_3_COUNTS.json).
Both fresh reports independently passed all ledger CRC/size/hash checks and
streamed JSON–CSV core equality with unique IDs: release 19,596 gzip plus five
plain artifacts; development 20,042 gzip plus five plain artifacts. A slow
physical replay was cancelled after 2,301.449 seconds and preserved. Its old
private orchestration subsequently exited on the expected absent replay CSV,
after both fresh integrity checks completed; that failed orchestration is not
claimed as a successful gate. The bounded workspace-local RAM replay keeps all
production write/CRC/fsync checks and persists complete results as durable
private archives. No global mount configuration or resource threshold changed.

Raw reports, cancelled-attempt logs, backup bundles and development archives
remain in the authorized local workspace. No target program was executed.
