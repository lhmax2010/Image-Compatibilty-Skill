> **FOR CODEX ONLY.** If you are ClineSR or another agent, stop: this is not your task.

# Codex Work Package WP-16 — Mandatory Functions v1.1 alignment + engineering close-out (target 1.9.0, deliver Friday 2026-12-11)

The normative specification is `docs/pm/work-packages/WP-16/DESIGN.md` (Chinese; identifiers in English). This prompt adds only process, ordering and delivery rules. Where the two seem to conflict, DESIGN.md wins. Report any conflict to the PM; do not guess.

## Context

- Baseline: main `6c17cc4` = 1.8.0-rc4, PM-accepted locally (package SHA-256 `e0a2f9232b6e25232723909b41881cdae85a882545e1c7073906ac43347b51eb`, 591 package tests with 0 failures on a host without bwrap).
- The reference list `Tizen_Image_Compatibility_Skill_Mandatory_Functions_v1.1.md` (repo root, untracked, owner-supplied) is guidance, not a contract. The PM gap analysis counts 114 items: 36 supported, 52 partial, 17 missing, 9 optional/configured. DESIGN.md §4 and Appendix A map every non-supported item to a workstream.
- Owner decisions: C12 (code generation / disassembly) is in scope this week. Runtime verification must really execute on a device, under the existing per-run owner authorization (F-18). The delivery deadline is Friday 12/11. Overnight runs are allowed.

## Ordering and cadence (do not wait between rcs unless a decision is needed)

0. First commit, in the WP-16 dev clone (step 1 below): `docs/pm/work-packages/WP-16/PROMPT.md` and `DESIGN.md` exactly as provided. Do not copy the untracked mandatory list into the repository; reference it by name.
1. Develop WP-16 in a workspace-local clone `.local-work/wp16-dev/` (clone of this repository, working on its local `main`). **Do not push WP-16 commits until 1.8.0 final is on origin/main.** The PM will send a separate short 1.8.0-final prompt after native rc4 results arrive. Do that prompt in the main checkout, then `git pull --rebase` the WP-16 clone onto origin/main (the commits are unpublished local commits, so this is not history rewriting) and push with ordinary `git push`. Point the clone's `origin` at the same GitHub URL as this checkout, and verify with `git remote -v` before pushing.
2. **rc1 (target Tue 12/8 evening):** WS-E (E1–E6), WS-S, WS-ST, WS-R, WS-Y. Also the C12 spike: prove on a real stripped Thumb DSO built with an SR SDK (or a reviewed synthetic one) how ARM/Thumb mode is determined without `.symtab`. Write the result to `docs/pm/work-packages/WP-16/C12_SPIKE.md`.
3. **rc2 (target Wed 12/9 evening):** WS-C (C12) and WS-F (RootFS content, loader profile, dlopen hints, dependency graph export).
4. **rc3 (target Thu 12/10 afternoon):** WS-B (build evidence, comparability, attribution), WS-G (lifecycle, waivers, contracts, verdict), WS-D (verification plans, device execution path, result write-back), plus `references/mandatory_v1.1_matrix.md` completed for all 114 IDs.
5. **1.9.0 final (Fri 12/11):** only after the PM gives the VERSION instruction. Fix native findings, write the VERSION commit, build the package twice byte-identical into `docs/pm/hq-package/v1.9.0/`, and write the acceptance record.

If time runs short, keep the order above. P2 items (DESIGN.md §4) may ship as NOT_EXECUTED/Preview **with explicit reason codes and matrix entries**. Never drop P0 items silently.

## Hard rules

- Reproduce first: every new capability or defect gets a test that fails before the change. Report the failing-then-passing evidence.
- Existing verdicts must not move. On the synthetic suite and the demos, existing finding counts and exit codes stay identical unless DESIGN.md §5 allows a new INCOMPATIBLE rule. Any change must be listed by finding id and object.
- Only the rules in DESIGN.md §5 may produce new INCOMPATIBLE results. Every other new check emits UNKNOWN, INFO or RAW_DIFFERENCE.
- The schema is additive (report_schema v1.4, `ELF_INVENTORY_REVISION = 15`). Old 1.8.0 reports must still work with `summary` and `status` (add a test).
- Large detail goes to content-addressed gz files and SQLite, never into the main manifest or `index.html`. The E1 budget is `index.html` ≤ 2 MB on VD-scale data.
- Never execute target binaries on the host. Do not use `ldd` or host libraries to fill gaps. llvm-objdump, readelf and pure-Python parsing only read bytes. Device execution happens only through `sdb_runtime.py` with an owner authorization file. Configuration alone must never dispatch execution (keep `test_config_alone_cannot_dispatch_a_controller` green and add equivalents for the new plan executor).
- Tool absence is a reported state, not a failure: a missing llvm-objdump makes C12 NOT_EXECUTED / TOOL_UNAVAILABLE and the rest of the run continues.
- Performance: record per-stage wall time and peak RSS in run-summary `measurements`. Target: VD system partition ≤ 60 min including C12, peak RSS ≤ 8 GB. Exceeding a per-object or per-stage budget gives PARTIAL with a reason code, never a crash.
- Fixtures must be synthetic or built from SR SDKs. Never commit native package, library or symbol names, hosts, IPs, device serials or personal paths.

## Delivery per rc

Report each rc as follows:
- Commits.
- Test counts for full source, the unpacked package, and the package under a minimal PATH without bwrap/LLVM. Report each skip with its reason.
- Package SHA-256 (two builds, byte-identical) and the updated kit SHA-256.
- New config keys.
- New output files and sizes on the demo data.
- Which mandatory IDs moved to which status, with the test name for each.
- Anything deferred, with its reason.

For each rc that needs native validation, ship an updated server kit under `docs/pm/clinesr/`. It may be `wp15_vd_validate.sh` extended, or a new `wp16_validate.sh`. It must print count-only results for the new layers (structure, relocations, symtab, functions, rootfs content, loader profile, build evidence, verdict, plans) so the PM can write the ClineSR prompt.

## Git rules

Use main only, with plain `git push` and `git pull`. No GitHub branches, PRs, tags, Releases, Actions or API calls, and no force-push. Use exact paths when staging (no `git add -A`). Keep all work, logs and backups inside the workspace. Do not change VERSION to 1.9.0 until the PM says so; rc versions are `1.9.0-rcN`.
