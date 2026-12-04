> **FOR CODEX ONLY.** If you are ClineSR or another agent, stop: this is not your task.

# Codex Work Package WP-10
## Image-mode requirement verdict, kernel-module CRC check, identical-content diagnostics → v1.6.0-rc5

You are the implementation engineer for the Tizen Image Compatibility Skill. Claude is the technical PM and independently reviews your commits, tests and evidence. Communicate in English. Do not invent product requirements. If something here is ambiguous, or a demonstrably smaller and safer solution exists, implement the safe interpretation and disclose the deviation.

**Input** (in `$DOWNLOADS` = `<codex-workdir>/Downloads`): this file → put it at `docs/pm/work-packages/WP-10/PROMPT.md`.

Starting commit: current `main` (at least `b0c88af`, v1.6.0-rc4). Target: report by **Dec 5**.

v1.5.3-rc7, `docs/pm/hq-package/` and the Dec 10 decision are unaffected.

**Keep package, library and symbol names out of everything you commit**, including names from the public SR images. Validation data stays in `.local-work/`.

---

### 0. Why (record in `DECISIONS.md` as D-IMG-AVAILSET, D-KMOD-CRC, D-SAME-CONTENT, D-VERSION-HEADER)

Your SR 20261127 image comparison (five image pairs, v1.6.0-rc4) exposed four gaps:

1. **Image mode gives no requirement verdict.** Without an operator-supplied loader environment, `linker.dependency_checks` emits `LOADER_ENV_MISSING` and skips everything:
   - `requirements_by_kind` is absent;
   - the compiler-runtime closure covers 0 objects, so "0 mixed runtimes" is empty, not a result.

   Repository mode already answers the key question with the available-set model (`RPM_AVAILABLE_SET`): does any consumer lack a needed SONAME, version node or symbol anywhere in the input? Image mode should answer it the same way.
2. **Kernel modules.** You compared module import CRCs and `vermagic` with a separate script: every module's import CRCs changed (2,284 on aarch64, 1,859 on armv7l) while `vermagic` stayed equal. The tool should report this itself.
3. **One file, 148 paths.** On every system-image side, 148 `OBJECT_INCOMPLETE` paths share one content SHA-256. `readelf` exits 1 with empty stderr. This dominates the 5–7% export-coverage gap and is collected 148 times.
4. **Version header.** `SKILL.md` still says `v1.6.0-rc1` while `VERSION` says `1.6.0-rc4`.

### 1. D-IMG-AVAILSET: available-set requirement check in image and rootfs mode

When a side has no loader environment, run the same requirement model repository mode uses (`requirements.py` `Providers`, `closure_names`, the `ALSO_UNSATISFIED_IN_BASELINE` rule) over that side's ELF objects:
- **scope:** `IMAGE_AVAILABLE_SET`;
- **requirement kinds:** `DT_NEEDED`, `VERSION_NODE`, `VERSIONED_IMPORT`, `UNVERSIONED_IMPORT`, `COPY_RELOCATION`, `CONSUMER_INVENTORY`;
- **status:** same rules as repository mode. A failure on the candidate that is satisfied on the baseline is INCOMPATIBLE; one that is also unsatisfied on the baseline is UNKNOWN with `ALSO_UNSATISFIED_IN_BASELINE`.

Also:
- Report `requirements_by_kind` / `requirements_by_reason` in `run-summary.json` exactly as repository mode does, with the scope label.
- Keep the `LOADER_ENV_MISSING` finding, reworded: path-based loader resolution was not executed, while available-set checks were.
- The compiler-runtime mixed-closure check uses the same SONAME closure when no loader environment exists. Report the closure scope and the counts of verified and incomplete closures.
- A supplied loader environment still takes precedence. Behaviour with a loader environment, and in repository mode, must not change.
- Document what the available-set check does not prove: search paths, RPATH/RUNPATH order, `dlopen`, interposition.

### 2. D-KMOD-CRC: kernel module comparison (dimension `kernel`)

For each kernel module (`.ko`, ELF REL) present on both sides, by path, read without loading or executing anything (`readelf`/section reads only):
- `vermagic` (from `.modinfo`);
- the `__versions` import CRC table (symbol name → CRC);
- `.modinfo` `depends`.

Findings:

| Change | Status | Severity | Reason code |
|---|---|---|---|
| `vermagic` changed | UNKNOWN | HIGH | `MODULE_VERMAGIC_CHANGED` |
| Import CRCs changed | UNKNOWN | HIGH | `MODULE_IMPORT_CRC_CHANGED` |
| Module added or removed | INFO | — | (existing module-path rule) |

- For `MODULE_IMPORT_CRC_CHANGED`, record the counts of changed, added and removed imports, and the action: ship the kernel and modules from the same build; a mixed kernel and modules is rejected when module versioning is enforced.
- One finding per module, not per symbol.
- A summary block `kernel_modules` in `run-summary.json`: modules compared, vermagic-equal and vermagic-changed counts, modules with CRC changes, and total changed CRCs.
- Missing `__versions` or `.modinfo` → coverage note, no guess.

### 3. D-SAME-CONTENT: identical-content ELF diagnostics and collection

**First, diagnose the 148-path file.** You have the SR data locally; read it, do not execute it. Report, without names:
- the ELF header facts: class, type, machine, `e_shnum`, `e_phnum`, `e_shstrndx`, file size;
- why `readelf -W -h -l -d --dyn-syms -V -S -A -n` exits 1 with empty stderr;
- whether the tool should be able to read it.

**Then fix collection:**
- Collect ELF facts once per content SHA-256 per side, and reuse them for every path with that content (paths keep their own records and evidence links).
- For `OBJECT_INCOMPLETE`, record the `readelf` exit code and the header facts above in the collection log, so the cause is visible without a rerun.
- If the diagnosis shows a tool bug, fix it with a test. If the file is genuinely unreadable, keep it UNKNOWN and say so.
- Report how coverage changes on the SR images when you rerun them.

### 4. D-VERSION-HEADER

- The `SKILL.md` title takes its version from `VERSION`. Add a test that fails when the two differ.
- Check the HQ package build path too: the v1.5.3-rc7 archive must stay unchanged, so only future builds are affected.

### 5. Tests (all required)

- **T-IMG-AVAILSET:**
  - a rootfs fixture without a loader environment produces `requirements_by_kind` with scope `IMAGE_AVAILABLE_SET`;
  - a candidate consumer whose required versioned symbol is missing only on the candidate side → INCOMPATIBLE;
  - one missing on both sides → UNKNOWN `ALSO_UNSATISFIED_IN_BASELINE`;
  - with a loader environment supplied, the output is unchanged from rc4;
  - repository mode is unchanged.
- **T-IMG-RUNTIME-CLOSURE:** a mixed `libstdc++` + `libc++` closure is found in image mode without a loader environment.
- **T-KMOD-CRC:** module fixtures with equal `vermagic` and changed CRCs, a changed `vermagic`, a missing `__versions`, and added/removed modules; one finding per module with the counts.
- **T-SAME-CONTENT:** two paths with identical content run `readelf` once; both paths keep their own records; `OBJECT_INCOMPLETE` logs the exit code and header facts.
- **T-VERSION-HEADER.**
- Full suite, `compileall`, `git diff --check`. Use synthetic fixtures; never execute analyzed binaries or load modules.

### 6. Validation on the SR images (local, not committed)

Rerun the three system-image pairs and both boot-package pairs with v1.6.0-rc5. In your report, give counts only (no names) for each:
- `requirements_by_kind` (failed / satisfied / unknown);
- the INCOMPATIBLE count with and without the new requirement findings;
- the export-coverage change after D-SAME-CONTENT;
- the compiler-runtime closure counts (verified / incomplete / mixed);
- the `kernel_modules` block for the boot packages;
- wall time and peak RSS against rc4.

### 7. Steps

- **Step 0:** copy the prompt; record §0; commit, back up and push.
- **Steps 1–4:** one decision per step, with its tests; commit and back up after each.
- **Step 5:** documentation:
  - `USER_GUIDE.md`, `report_schema.md`, `severity_rules.md`, `compatibility_dimensions.md`;
  - `KNOWN_LIMITATIONS.md`: what the available-set check does not prove.
- **Step 6:** SR validation (§6).
- **Step 7:** `VERSION` becomes `1.6.0-rc5`, CHANGELOG. **No tag and no Release.**
- **Step 8:** report; commit, back up and push.

Do not change kit revision 15 unless a test proves it misreads rc5 output; if you must, publish it as revision 16 and give its SHA-256.

### 8. Constraints

- Never execute analyzed ELF files, never load kernel modules, never run RPM scriptlets.
- No sudo, no host mounts, no network beyond GitHub push/pull.
- All writes stay in the workspace.
- `main` only. No branches, PRs, force-push, history rewrite, or tags. **No GitHub Releases.**
- New fields are appended; readers keep reading older reports.
- Do not change the v1.5.3-rc7 archive or `docs/pm/hq-package/`.

### 9. Final report format

1. Step 0 state.
2. Changes per step, with SHAs.
3. Test results (counts) and new test names.
4. The 148-path file diagnosis.
5. SR validation table (§6).
6. The v1.6.0-rc5 commit SHA.
7. Deviations, if any.
