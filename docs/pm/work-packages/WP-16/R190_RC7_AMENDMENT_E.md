FOR CODEX ONLY

R190_RC7 amendment E. Owner decision, 2026-12-10: device sessions may be root. This is one complete task. It changes one rule and then resumes amendment D. All other rules of R190_RC7_DEVICE.md and amendments B, C and D still apply.

## Owner decision

From now on, the SDB session on an authorized board may be **root (UID 0) or non-root**. Neither is a stop condition. The owner may leave the board in either state. You must still never change it yourself: no `sdb root on/off`, `su`, `sudo`, connect, disconnect or any other state change. Use the state you find, and record it as `SESSION_UID_CLASS=ROOT|NON_ROOT`.

The ADMISSION_STOP `AUTHORIZED_SDB_SESSION_IS_ROOT` was correct under the old rule. It consumed neither the fix cycle nor a session.

## What does not change: the measured test process stays unprivileged

The safety boundary moves from the session to the process that actually runs the image loader, image binaries and inventory. That process must have all of the following:
- a non-zero real, effective and saved UID and GID;
- no supplementary groups;
- CapInh, CapPrm, CapEff and CapAmb all equal to 0;
- NoNewPrivs = 1.

**Why the UID must be non-zero.** A UID-0 process with zero capabilities can still write every root-owned file through ordinary ownership rules. "Root with caps cleared" is therefore not read-only and is never accepted.

## E1 — launcher privilege drop (`assets/device/zero_caps.c`)

- **If the launcher starts as UID 0:**
  - drop identity irreversibly before anything else: `setgroups(0, NULL)`, then `setresgid(g,g,g)`, then `setresuid(u,u,u)`;
  - then apply the existing steps: clear ambient, set inheritable to 0, `PR_SET_NO_NEW_PRIVS`;
  - then verify with `getresuid`/`getresgid`/`getgroups`/`capget` that nothing is left, and that `setresuid(0,0,0)` now fails.

  Fail closed on any mismatch, before exec.
- **If it starts as non-root:** behaviour is unchanged.
- **The target identity `u:g`** comes from the private authorization field `unprivileged_identity`, default `"65534:65534"`. Both values must be non-zero, and the launcher refuses 0. The value is an owner setting, not a device-identifying value, but keep it in the private file anyway.
- Rebuild the static ARM launcher twice, byte-identical, and pin the new SHA-256 in private evidence, as in amendment B. Host-side checks on the binary only; never execute target code on the host.

## E2 — admission gate

- **ADMIT, ARMED_IDENTITY and the per-operation PIN check** must measure the launched process, through the launcher, not the session shell. Add these lines to the probe output:
  - `UID`, `EUID` and `SUID` and the GID equivalents;
  - the group count;
  - the four capability sets;
  - `NoNewPrivs`.

  Admission accepts only the combination listed above. The existing non-root check on the session shell becomes the recorded `SESSION_UID_CLASS` only.
- **Root-session file operations.** These are scratch creation, launcher deployment, PIN and cleanup. Under a root session they stay restricted to the fixed scratch path under the session user's `$HOME/.cache`:
  - exact-path `rm -f --` only;
  - no recursive delete outside the scratch directory;
  - no chmod or chown outside it.

  The scratch directory and launcher must be readable and executable for the dropped identity; set this explicitly and record the modes.
- **Unreadable inventory.** Image files that the dropped identity cannot read are reported as `UNREADABLE`. Do not elevate to read them.

## Tests (reproduce first, synthetic, host only)

Each case must be accepted or rejected exactly as stated:
1. Root session, launcher output with UID 0 and zero caps: **rejected**. This is the "root with caps cleared" case.
2. Root session, dropped UID and GID non-zero, no groups, caps 0, NNP 1: **accepted**, with SESSION_UID_CLASS=ROOT.
3. Non-root session, as before: **accepted**, and the outputs are unchanged.
4. Root session, but the PIN or ARMED_IDENTITY probe reports any non-zero cap or group: **rejected**.
5. `unprivileged_identity` set to `0:0` or malformed: **rejected** before contacting the device.
6. Launcher source check: the drop order is setgroups, then setresgid, then setresuid, and the failure branches exit before exec.

Update `device_runbook.md` and `docs/pm/DECISIONS.md` with the owner decision and the boundary. State it plainly: the session may be root, the test process never is.

## Then resume amendment D

Continue amendment D from **step 2 (D1-DIAG)**, run through the new launcher, then steps 3–7 unchanged.

- The D1-DIAG report adds `SESSION_UID_CLASS` and the dropped-identity check result.
- One session remains (session 2). Expiry stays `2026-12-11T02:00:00Z`.
- E1/E2 count as part of the same device fix cycle as D. A further device-flow defect follows D step 5: record it, do not fix it, and continue to the seal and the push.

## Report additions (Chinese, no private values)

- SESSION_UID_CLASS.
- The launched process: UID non-zero yes/no, group count, the four capability values in hex, and NoNewPrivs.
- The red → green names of the six E tests.
- The new launcher's two-build identity (yes/no). Keep the hash in private evidence.
