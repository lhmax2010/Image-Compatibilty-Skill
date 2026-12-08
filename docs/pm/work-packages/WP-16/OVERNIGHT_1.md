> **FOR CODEX ONLY.** If you are ClineSR or another agent, stop: this is not your task.

# WP-16 overnight run 1 (Tue night → Wed morning): finish Tier 1 locally and seal rc3

The owner is offline until morning. Do not wait for answers. If a decision is needed, choose the more conservative option (UNKNOWN or NOT_EXECUTED instead of a verdict, a smaller scope instead of a guess). Record each such decision under `PM_DECISIONS_NEEDED` in the overnight report and keep going.

The normative documents are, in precedence order:
1. `ADDENDUM_B.md`
2. `ADDENDUM_A.md`
3. `DESIGN.md`
4. `PROMPT.md`

All four are in `docs/pm/work-packages/WP-16/`. `ADDENDUM_B.md` and this file exist only in the **main checkout**, untracked. Copy both byte-for-byte into the dev clone and commit them first, as in PROMPT.md step 0.

All hard rules in PROMPT.md still apply. In addition:
- **No `git push` tonight.** WP-16 stays local until 1.8.0 final is on origin/main.
- **Do not modify the main checkout.** Read only, except for copying the two files.
- **Do not contact any device.** That includes `sdb devices`, `admit` and any SDB call. Use only the fake transport.
- **Never execute target binaries.**
- **Network:** you may download from SR image URLs only, and only if step 5 truly lacks inputs. Never download from VD URLs.
- **Workspace and disk:** keep every file inside the workspace. Keep at least 40 GB free on the workspace filesystem; at last check 122 GB were free.

## Work items, in order

Commit after each item once its targeted tests pass. Run a full source regression at least after items 1, 2, 4 and 6. Never end the night with a failing committed tree. If an item stays red after about 2.5 hours of work, stop it, record the blocker and the failing test names, and move to the next item. Mark the stopped item NOT_EXECUTED in the matrix with its reason.

1. **Checkpoint the current work.** Finish the uncommitted verification-plan and integration changes in the clone, run their targeted tests and a full source regression, and commit. If the changes are not salvageable, keep them in a workspace-local patch file under `.local-work/wp16-dev-wip/` and restore the tree to the last green commit. Report which you did.
2. **T1-11 per ADDENDUM_B:**
   - `verification_plan.py export-exchange` and `ingest-exchange`.
   - `device_verify.py` with `admit` and `execute`.
   - Authorization schema `device-authorization/1`.
   - Generalized admission: arch taken from the plan; configurable fingerprint source; no writes needed for the three test types. The old RPi path and its tests must stay green.
   - The redaction validator.
   - Every fake-transport test listed in ADDENDUM_B, plus the synthetic end-to-end chain.

   Also add an owner-facing template `docs/pm/work-packages/WP-16/DEVICE_AUTHORIZATION_TEMPLATE.json`. Use placeholders only, with every field documented.
3. **T1-13 demos.** Add three synthetic scenarios under `docs/pm/hq-package/demo/` (in the clone):
   - (a) RELR/TEXTREL/segment change;
   - (b) declared-vs-observed toolchain mismatch;
   - (c) ISA beyond the target profile, with the generated plan-exchange block, a fake-device results block and the ingested report.

   Each must reproduce from the installed package with one command, and its README must show the expected counts.
4. **T1-12:**
   - Complete `references/mandatory_v1.1_matrix.md` for all 114 IDs.
   - Give every Tier 2 item `DEFERRED_POST_DEMO` with a reason.
   - Give every implemented item its test names.
   - Enforce the E1/E3 budgets. Add a test that the matrix has exactly 114 unique IDs and that every referenced test exists.
5. **Native-scale dry run on local SR data.** This is performance and robustness evidence before the intranet run.
   - **Inputs:** reuse the SR image-pair inputs already under `.local-work/sr-20261127/` (`prepared`, `cache` and `sources`). If they cannot form a GCC/LLVM pair, download one SR pair from SR URLs into `.local-work/wp16-sr-input/`.
   - **Run:** run the clone's current engine with every Tier 1 layer enabled, including C12 with the host llvm-objdump, into a new `.local-work/wp16-sr-dryrun/<UTC timestamp>/`.
   - **Record:**
     - per-stage wall time and peak RSS, and the total;
     - `index.html` size, page count and the largest page;
     - counts per layer and per status;
     - C12 functions, decoded bytes and decode failures;
     - the plan-exchange item count, its compact byte size and its redaction check;
     - the old-engine vs new-engine ID/status/reason tuple comparison on the same inputs (no original tuple may be lost).
   - **Budgets:**
     - If C12 or any stage pushes the run past 60 minutes, or peak RSS past 8 GB, fix it with bounded work or budgets that give PARTIAL with a reason code.
     - Re-run and report before and after.
   - **Where results go:** write a **counts-only** summary to `docs/pm/work-packages/WP-16/SR_DRYRUN.md`, with no native names, paths or BUILD_ID values. Raw outputs stay in `.local-work/`.
6. **Native kit.** Update `docs/pm/clinesr/wp16_validate.sh`:
   - It prints count-only results for every Tier 1 layer.
   - It prints the measurements.
   - It prints the plan-exchange block exactly as exported, plus its sha256.
   - It never prints a path, package, library or symbol name.

   Prove the last point by running the kit against the item 5 dry run and against a synthetic report. Grep the kit's stdout for `/`, `.so`, `@`, `GLIBC_` and `lib`, outside the plan-exchange block's hex and base fields, and expect zero hits. Record the kit sha256.
7. **Seal local rc3.**
   - Set VERSION to `1.9.0-rc3`.
   - Build twice, byte-identical, into `docs/pm/hq-package/v1.9.0-rc3/` in the clone.
   - Run the installed-package suite and the minimal-PATH suite (no bwrap, no LLVM).
   - Run all demos, old and new.
   - Replay the old 1.8.0 reports with `summary` and `status`.
   - Write the candidate acceptance record.

   If items 2–4 are not all green, seal whatever is green as rc3 and list the rest as NOT_EXECUTED with reasons. Never ship a red item.
8. **Overnight report.** Write `docs/pm/work-packages/WP-16/OVERNIGHT_REPORT.md` in the clone and commit it. Also print the same content as your final message. It must contain:
   - **Commits:** hash and subject, per item.
   - **Test counts:** source, installed and minimal PATH, with each skip and its reason.
   - **Builds:** package sha256 for both builds, kit sha256, byte size and file count.
   - **Tier 1 status:** T1-1 to T1-13, each one of DONE, PARTIAL or NOT_EXECUTED, with test names and reason codes.
   - **Mandatory IDs:** which IDs moved status tonight.
   - **Dry run:** the item 5 numbers, before and after any performance fix.
   - **Verdicts and findings:** any finding or verdict change versus 1.8.0-rc4 on the synthetic suite and the demos, listed by finding id and object.
   - **`PM_DECISIONS_NEEDED`:** the decisions you made conservatively, each with the alternative you did not take.
   - **Push plan:** the exact commands for the morning, after 1.8.0 final: `git pull --rebase` of the clone onto origin/main, then plain `git push`. Do not run them.
