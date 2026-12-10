FOR CODEX ONLY

R190_RC7 amendment D (PM ruling on the second-defect STOP). This is one complete task. Continue from local commit `8743511` in `.local-work/wp16-dev`. All rules of R190_RC7_DEVICE.md and amendments B and C still apply unless changed here.

## Accepted as reported

- **B2-ROOT is proven on the board.** The image status reader, run through the pinned static launcher, shows Inh/Prm/Eff/Amb all zero and NoNewPrivs=1. No capability fallback is used, and none may be added.
- **B3, and B4 with G1–G5 on `3878005`, are accepted** as local results.
- **The STOP was correct.** Both defects below are now authorized for a fix. The fix cycle allowed by Part C step 5 is not used up: this ruling resets it once, for these two defects only.

## Defect 1: the inventory ENTRY digest field carried "digest + whitespace + path"

The admission check correctly refused it. Keep the parser strict: the field must be exactly 64 lowercase hex characters. Never accept, trim or repair a digest that has a path attached.

**D1-DIAG: read-only, board, inside the remaining session budget, at most 5 minutes.**
1. Use the exact enrolled serial, through the same pinned launcher.
2. Print only labelled counts and booleans to a private file:
   - the resolved path and identity of the `sh` that `find -exec sh` reaches under PATH (realpath, and whether it equals `/bin/sh`);
   - whether `${x%% *}` strips correctly on a fixed literal string (`"abc  def"` must give 3 characters), tested in both `/bin/sh` and the PATH `sh`, each started directly and inside a nested `sh -c '...'`;
   - whether `sha256sum` reading a fixed harmless file gives a 64-character first field when the result is split with `set -f; set -- $x; d=$1`.
3. Do not run it on any image target file. Do not execute any target ELF. Remove scratch and verify its absence.

The working hypothesis, which the diagnosis must confirm or reject, is that the nested producer runs under a different shell (PATH `sh`) whose pattern removal differs from `/bin/sh`. The host control used a different shell, so it could not show this.

**D1-FIX.**
- Make the producer independent of the shell variant. Invoke the nested shell by absolute path (`/bin/sh`), and extract the digest without pattern operators: split the line on whitespace and take the first field.
- On the producer side, validate that the field is 64 lowercase hex characters. If it is not, print `UNREADABLE=1` for that entry; never print a malformed ENTRY.
- The same rule applies to the other operations that use `${x%% *}` (ADMIT, IDENTITY, PIN). Change them the same way, so that one shell assumption cannot break admission.
- **Reproduce-first test.** On the host, put a fake `sh` first on PATH whose `%%` does not strip, and show that the old producer emits a 103-character field. With the fix, the field is 64 characters, or the entry is `UNREADABLE`. Also check that the parser still rejects a field with a path appended.

## Defect 2: an ADMIT-stage transport error leaves no results receipt

At ADMIT, an inventory transport error currently marks every item INCONCLUSIVE. The schema allows only NOT_EXECUTED at that stage, so validation raises EXCHANGE_REJECTED and nothing is saved.

**Do not widen the schema.** Fix the producer of the result:
- Any failure before plan-item execution (admission, inventory, pin, identity, transport) maps every item to `NOT_EXECUTED`.
- Each such item carries one explicit reason code, for example `ADMISSION_INVENTORY_PROTOCOL` or `ADMISSION_TRANSPORT`. Use the existing reason vocabulary if it already covers the case; otherwise add the code, with a test.
- A schema-valid device-results receipt is always written, with execution count 0, the stage reached and scratch cleanup status.
- The harness treats a missing receipt as BLOCKED with its own reason, never as a Python exception.

**Tests:**
- the preserved synthetic reproduction now produces a valid receipt with all items NOT_EXECUTED;
- an offline replay of the preserved native responses produces the same receipt;
- an INCONCLUSIVE result after real execution remains valid and unchanged.

## Order

1. Make a verified backup. Write both reproduce-first tests and show them red.
2. Run D1-DIAG on the board. If D1-DIAG rejects the working hypothesis, STOP and report what it shows. D1-FIX is not applied blind.
3. Apply D1-FIX and the Defect 2 fix, and show both tests green.
4. Run G1–G3 on a fresh candidate build. Run G4 as a static-identity check against rc6: ID/status/reason/component identical, D1 plan 25 items. Device modules only, so any static difference means STOP.
5. **Part C session 2. This is the last session.**
   - Use the same authorization scope; expiry stays `2026-12-11T02:00:00Z`.
   - Run dry-run → admit → execute → ingest into a new output directory.
   - Delete scratch and verify its absence.
   - If a third defect appears, do not fix it: record it and continue to step 6.
6. Run G5 once on the final build, seal `docs/pm/hq-package/v1.9.0-rc7/`, and commit with exact paths.
7. **Push (plain fast-forward to `origin/main`), replacing the Part D condition.** Push if:
   - G1–G5 PASS, and
   - the publication and disclosure checks are clean.

   This holds whether session 2 completed or was blocked again.
   - **If it was blocked again:** the release documents Runtime as `UNKNOWN`, with 0 executed items and the stop reason, in the README and release notes. It must not claim that runtime ran on a device.
   - **Why push in that case:** the static fixes (B3 codegen discovery and B4 VDFS reconciliation) are needed for Friday's intranet rerun and do not depend on the board.

No other source change. No WP-17 code. No root, installation or policy change. No sdb connect, disconnect or state change. The other rpi4 is not authorized.

## Report (Chinese, concise, no private values)

- **D1-DIAG:**
  - shell identity: PATH `sh` equals `/bin/sh` yes/no;
  - strip results for each of the 4 shell/nesting combinations;
  - split result length.
- **Fixes:** red → green test names and commits.
- **Part C session 2:** per test type REPRODUCED / NOT_REPRODUCED / INCONCLUSIVE / NOT_EXECUTED; CPU feature outcomes; FILE_IDENTITY matched/mismatched; unknown-requirement sampled/resolved/failed/inconclusive; duration; scratch cleanup; or the blocking stage and reason.
- **Release:** G1–G5 counts, the rc7 archive SHA-256, kit revision hashes, and the push result with the final `origin/main`.
- **PM_DECISIONS_NEEDED.**
