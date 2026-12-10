FOR CODEX ONLY

R190_RC7_DEVICE (Thursday 2026-12-10, daytime). One complete task. Goal: a real runtime closure on `<rpi4-llvm>` for Friday's 1.9.0. All hard rules of OVERNIGHT_2.md and OVERNIGHT_2_A_RETRY.md still apply. The device serial stays only in `.local-work/device/rpi4-llvm.private.json`.

## PM rulings on OVERNIGHT-2

1. **Track A BLOCKED.** Correct stop. Zero execution, no scratch directory, no sdb state change.
2. **Track B (WP-17) accepted as local development only.** B1–B5 stay in `.local-work/wp17-dev` and are NOT part of 1.9.0. One finding is recorded as a WP-17 defect for next week, not for Friday: B3 pushed candidate structure collection into ANALYSIS_STAGE_TIMEOUT, losing 216 fresh structure observations. The WP-17 acceptance rule will be that new layers must not reduce the coverage of existing layers on the same input. Do not work on WP-17 today.
3. **The device forward fixes (`34041e1`, `0dfe233`) are accepted in principle** for 1.9.0. Port them per Part B.

## Part A — read-only diagnosis of the capability stop (first)

The admission check (`device_protocol.py`: `CAPS` from `/proc/self/status` of an `awk` child in the sdb shell) reported non-zero effective capabilities for a non-root UID. The real test processes are, however, started as `systemd --user` transient units, and `ARMED_IDENTITY` checks `CapEff`/`CapPrm` on the actual probe PID. The admission check may therefore measure the wrong process.

Determine this read-only:
1. `sdb devices`: the exact private serial must be listed as `device`. Otherwise STOP.
2. In one `sdb -s <serial> shell` session, print only these labelled lines to a private file:
   - `id -u` / `id -g`;
   - the `Cap{Inh,Prm,Eff,Bnd,Amb}` lines of `/proc/$$/status` (the shell) and of `/proc/self/status` (an exec'd child);
   - whether `systemctl --user` is reachable (`systemctl --user is-system-running`, value only);
   - the `Cap*` lines of a process started the same way the protocol starts probes. Use a `systemd-run --user` transient unit that runs only `/bin/cat /proc/self/status`; this is an image binary, not target test code. Bounded 10 s, and the unit is removed afterwards;
   - `command -v setpriv capsh` (presence only).
3. Classify:
   - **CASE_TRANSIENT_ZERO:** the transient-unit child has CapEff=0 and CapAmb=0. The admission gate measured the wrong process. Fix: the admission gate must measure capabilities in the same launch path as the probe (transient unit), not in the sdb shell. Keep the per-run `ARMED_IDENTITY` check that requires zero.
   - **CASE_DROP_AVAILABLE:** the transient child has non-zero caps, but `setpriv` (or `capsh`) is present in the image. Fix: launch probes through the image's own `setpriv --inh-caps=-all --ambient-caps=-all --bounding-set=-all --no-new-privs` (or the capsh equivalent). Prove CapEff=0 in that child with the same `cat /proc/self/status` probe. Never weaken the zero requirement.
   - **CASE_NO_SAFE_CHANNEL:** neither applies. STOP Parts C–D and report. Do not use root, do not install anything, and do not relax the zero-capability rule.

## Part B — 1.9.0-rc7 in `wp16-dev` (device modules only)

1. Make a verified backup.
2. In `.local-work/wp16-dev` on top of `fb50b7d`:
   - port the changes from `34041e1` and `0dfe233` (device_verify.py, plan_exchange.py, device_protocol.py and their tests);
   - add the Part A capability fix with a reproduce-first synthetic test;
   - set VERSION to `1.9.0-rc7`.
3. No other source change. No WP-17 code.
4. Gates:
   - G1: source suites in both modes with 0 failures/errors.
   - G2: compileall, `git diff --check` and `tools/check_publication.py`.
   - G3: two `build_hq_package.py` builds byte-identical, plus the builder acceptance and the installed suites in both modes.
   - G4: on the same saved inputs, static output is identical to rc6. Use the reuse-to-reuse replay, comparing ID/status/reason/component, plus the D1 plan counts. Only device modules changed, so any static difference means STOP.
   - G5: kit rehearsal.
5. Seal to `docs/pm/hq-package/v1.9.0-rc7/`. Do not push yet.

## Part C — real board run with the rc7 tool

1. Unpack rc7 fresh.
2. Reuse the OVERNIGHT-2 A2 static report and its matched build. Re-export the exchange with `--regenerate-exchange` if the rc7 export differs. Record both hashes.
3. Write a new private authorization file. Owner consent for today (relayed by PM):
   - same test types (CPU_FEATURES, FILE_IDENTITY, LOADER_LIST, LOADER_RELOCATE) with `allow_target_resolver_code` true;
   - same 6 read-only directories, 10 s per test, 30 min per session, at most 2 sessions;
   - `expires_utc` 2026-12-11T02:00:00Z;
   - `signed_by` "OWNER (consent relayed by PM in R190_RC7_DEVICE, 2026-12-10)".
4. Run dry-run → admit → execute → ingest-exchange into a new output directory. Delete the scratch directory. Leave sdb state unchanged.
5. A real-board defect discovered here may be fixed once in rc7, with a synthetic test first; rerun the G1–G4 gates before resealing. A second defect: STOP and report.

## Part D — push (conditional pre-authorization)

Push `wp16-dev` main to `origin/main` (plain, fast-forward from `fb50b7d`) only if all of these hold:
- G1–G5 PASS;
- Part C reached execution with a completed real session (any mix of REPRODUCED / NOT_REPRODUCED / INCONCLUSIVE is fine, but not all NOT_EXECUTED), or Part A ended in CASE_NO_SAFE_CHANNEL and rc7 still contains only the ported fixes;
- the publication and disclosure checks are clean.

The device serial, IP, BUILD_ID and raw device output never enter tracked files.

## Report (Chinese, concise, no private values)

- Part A: the case, the capability lines as hex values only, and setpriv/capsh presence.
- Part B: commits, G1–G5 counts, rc7 archive SHA-256.
- Part C: per test type REPRODUCED / NOT_REPRODUCED / INCONCLUSIVE / NOT_EXECUTED; CPU feature outcomes; unknown-requirement sampled/resolved/failed/inconclusive; FILE_IDENTITY matched/mismatched; session duration; scratch deleted.
- Part D: pushed or not, and the final `origin/main`.
- PM_DECISIONS_NEEDED.
