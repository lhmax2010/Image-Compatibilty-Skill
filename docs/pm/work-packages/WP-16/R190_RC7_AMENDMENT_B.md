FOR CODEX ONLY

R190_RC7 amendment B (2026-12-10). One complete task; continue from the stopped rc7 state (`d445fec`). All rules of R190_RC7_DEVICE.md still apply unless changed here.

## Ruling 1 — G4 identity sampling change: ACCEPTED

Identity sampling went 27→26 and deferred 59→60. This is a deterministic consequence of the accepted loader-binding fix (two loader digests added to the exchange under the fixed 16 KiB cap):
- the static records are unchanged;
- the D1 main plan (25 items, categories, types, unknown reasons) is unchanged.

G4 for rc7 is: static ID/status/reason/component identical to rc6 and the main plan identical, with identity sampling allowed to vary only through the byte cap, recorded with its cause. Do not raise the 16 KiB cap.

## Ruling 2 — capability: root fix first, owner-approved fallback second (owner decision 2026-12-10)

**Diagnosis.**
- The shell has CapEff 0 / CapAmb 0, but CapInh includes bit 1 (CAP_DAC_READ_SEARCH).
- Exec'd image binaries such as `cat` and `awk` gain 0x2 through their own **file capabilities** combined with the inherited set. This is a property of the measured binary, not of the channel.
- The real test processes are our probe and the image loader.

**B2-ROOT (do first).**
1. Before the probe (or the launch wrapper) executes the image loader or any image binary, it must:
   - `prctl(PR_SET_NO_NEW_PRIVS, 1)`, so execve does not honour file capabilities;
   - clear the ambient set (`PR_CAP_AMBIENT_CLEAR_ALL`);
   - set its inheritable set to 0 (`capset`).

   No privilege is needed for any of these.
2. The admission capability gate must measure the launch path the tests actually use, not an `awk` child of the sdb shell. Prove the point with the image's own `/bin/cat /proc/self/status`:
   - started through the new launch path, it must show CapPrm = CapEff = CapAmb = 0 and NoNewPrivs = 1;
   - this is the same binary that showed 0x2 before.

   Keep the per-run `ARMED_IDENTITY` zero check.
3. Write a reproduce-first synthetic test (protocol level) and, if the probe is rebuilt, record the rebuild reproducibly. Read-only on the device, as before.
4. If B2-ROOT cannot be completed and proven on the board today, use B2-FALLBACK. Do not mix the two in one session.

**B2-FALLBACK (owner pre-approved only if B2-ROOT fails).**
1. New authorization field `allowed_effective_capabilities_mask`, value exactly `"0x2"` (CAP_DAC_READ_SEARCH). Admission accepts CapPrm and CapEff that are subsets of 0x2, with CapAmb 0.
2. This applies only to CPU_FEATURES, FILE_IDENTITY and LOADER_LIST. LOADER_RELOCATE (resolver code) still requires 0, so those items are NOT_EXECUTED with reason `CAPABILITY_NOT_ZERO`.
3. Every result produced under the fallback carries the trust label `CAPABILITY_EXCEPTION_DAC_READ_SEARCH`, shown in the summary.
4. The field is absent by default; without it, behaviour is unchanged. Tests cover default rejection, the exact mask, a wider mask rejected, and RELOCATE still blocked.

## B3 — codegen tool discovery (C12 did not run on the intranet server)

**Native evidence.** The first `llvm-objdump` on PATH is a vendor POSIX shell script, so all objects were `CODEGEN_TOOL_NOT_HOST_ELF`, while `/usr/bin/llvm-objdump-20` and `-22` (x86-64 ELF, LLVM 20.1.8 / 22.0.0) exist.

**Fix in `compat/codegen.py:llvm_tool`.** When the configured or default name does not pass the host-ELF and version ≥14 checks:
- search `llvm-objdump-<N>` on PATH, plus `/usr/lib/llvm-*/bin/llvm-objdump`;
- choose the highest version that passes the same checks;
- record the chosen path, SHA-256 and version, plus the count of rejected candidates by reason.

An explicit `tools.llvm-objdump` config value that fails must stay failed; no silent override. Never execute a non-ELF candidate, including its `--version`.

**Tests.** Write these with a synthetic PATH: script first, ELF fallback chosen; only a script, still NOT_HOST_ELF; explicit config failing, no fallback. Static output on inputs where the first candidate is valid must be unchanged (G4).

## B4 — VDFS listing parser

Pending. The PM will send the real label set in amendment C, after the intranet diagnosis. Do not guess the format. Prepare nothing beyond the existing parser.

## Order today

1. Implement Ruling 1, B2 and B3, with gates G1–G3 on the candidate build.
2. Run Part C on `<rpi4-llvm>` with the B2-ROOT path, or the fallback if needed. The candidate build may be used for the device run before sealing; record its SHA-256.
3. When amendment C arrives, add B4, then run the full gates G1–G5 once and seal rc7.
4. Push under the existing conditional pre-authorization: G1–G5 PASS, fast-forward, publication checks clean, and a completed real session, or a documented block.
5. If amendment C has not arrived by 17:00 local, seal and push rc7 without B4. VDFS stays Preview, and the report says so.

## Report (Chinese, concise, no private values)

- B2: ROOT or FALLBACK; capability lines (hex) of the new launch path; NoNewPrivs.
- B3: chosen-tool logic tests.
- Part C outcome counts per test type, with the trust label.
- Gates G1–G5, rc7 SHA-256, and the push result.
- PM_DECISIONS_NEEDED.
