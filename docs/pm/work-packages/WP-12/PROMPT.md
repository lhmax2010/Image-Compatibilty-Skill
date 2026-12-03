> **FOR CODEX ONLY.** If you are ClineSR or another agent, stop: this is not your task.

# Codex Work Package WP-12
## HQ delivery for v1.6.0: reproducible HQ package builder, HQ guide and demo (no tool behaviour change)

Put this file at `docs/pm/work-packages/WP-12/PROMPT.md`. Same rules as before:
- Claude is the PM and reviews your commits; communicate in English;
- no package, library or symbol names in commits; no hostnames, IPs or personal paths;
- `main` only; no tags or Releases;
- never execute analyzed binaries.

Target: report by **Dec 5**.

**Do not change tool behaviour.** ClineSR is validating v1.6.0-rc7 natively right now. No file under `.agents/skills/tizen-image-compatibility/scripts/` may change in this work package, and `VERSION` stays `1.6.0-rc7` until the PM says "release 1.6.0" (§5).

### 0. Why (record as D-HQ-BUILDER and D-HQ-V160)
The HQ packages for v1.5.3-rc2/rc5/rc7 were built by hand by the PM: a cleaned copy of the skill plus an HQ `README.md`, `demo/run_demo.sh` and `SHA256SUMS`. v1.6.0 may replace v1.5.3-rc7 for the Dec 10 decision, so the build must be reproducible and must cover the new features.

### 1. Base material
Extract `docs/pm/hq-package/tizen-image-compatibility-1.5.3-rc7.tar.gz` into `.local-work/` and verify its `SHA256SUMS`. Its `README.md`, `demo/run_demo.sh` and the cleaned skill layout are the reference for what HQ receives.

### 2. D-HQ-BUILDER: `docs/pm/hq-package/build_hq_package.sh`
Input: a Git commit (default `HEAD`) and an output directory. It produces `tizen-image-compatibility-<VERSION>.tar.gz` with the top folder `tizen-image-compatibility-<VERSION>/`, containing:
- `README.md` (the HQ guide, from a template in `docs/pm/hq-package/`, with the version filled in);
- `demo/run_demo.sh`;
- `SHA256SUMS`;
- the cleaned skill in `tizen-image-compatibility/`.

**Cleaning rules.** Reproduce the rc7 package's rules, then check the v1.6 tree for anything new of the same kinds. Remove:
- `references/implementation.md` and `examples/validation.txt`;
- the helper scripts `tests/wp*.py`, `wp1-sdk-tool.sh` and `measure_artifact_integrity.py` (keep the unit test modules the suite needs);
- everything in `tests/review` except `benchmark_v12.py`;
- `scripts/arm_smoke_admission` and its test;
- every `__pycache__`.

**Neutralize** "WP-n" headings in shipped docs into version headings.

**Guards.** Fail the build if any shipped file contains:
- `docs/pm`, `lhmax`, `github.com/lhmax`, the repository name;
- a personal home path;
- an IPv4 address;
- a hostname from a denylist file in `docs/pm/hq-package/` that you create (the list may hold the internal domains; that file itself is not shipped).

**Examples.** Regenerate them by running the demo against the packaged skill from a temporary copy at a neutral path. No absolute host paths may remain in the examples.

**Reproducible archive:** sorted entries, fixed mtime, owner 0/0, `gzip -n`. Two builds must be byte-identical. `SHA256SUMS` excludes itself.

**Acceptance (the script runs it):**
1. extract into a fresh folder;
2. `sha256sum -c`;
3. run the full test suite from the package;
4. run the demo;
5. run the guards.

### 3. D-HQ-V160: HQ guide and demo for v1.6.0
**README.md**, written for HQ readers. Keep the rc7 README's structure, and update:
- **How to run:** doctor; RPM repositories; rootfs and images; image `plan` / `batch` / resume; `--reuse` with `--review-decisions`.
- **How to read a report:**
  - the two answers (risk to prebuilt binaries; whether the candidate itself is complete) with `NOT_EXECUTED`;
  - path and unique-content coverage;
  - review tiers and `MANGLING_CHANGED`;
  - the size and resource report, and that size never changes the compatibility verdict;
  - the compiler-runtime summary;
  - kernel-module CRC/vermagic;
  - the provenance block;
  - "Report complete. Analysis coverage: …".
- **Feature status table**, with each item available / preview / in development:
  - VD EROFS images with unrecognized features and VDFS partitions: in development (needs vendor extractors);
  - permission/security metadata in non-root batch extraction: not available;
  - HTTPS archive inputs: in development;
  - on-device runtime probes: preview.
- **Known limitations** (from `KNOWN_LIMITATIONS.md`).
- **Test suite** instructions.

**demo/run_demo.sh.** Keep the five existing scenarios, then add:
1. a resource and size report scenario on synthetic objects (shows the totals table and Top-N);
2. a rootfs scenario without a loader environment, showing the candidate self-consistency answer from the available-set check (one failing and one passing requirement);
3. a kernel-module scenario with changed import CRCs;
4. a small `plan` + `batch` scenario on two synthetic image pairs, one blocked, showing the batch index and a resumed rerun.

Each scenario prints its expected key lines and fails loudly on a mismatch.

### 4. Build the candidate
- Build `tizen-image-compatibility-1.6.0-rc7.tar.gz` twice and compare the archives.
- Commit the archive and its `SHA256SUMS` line under `docs/pm/hq-package/v1.6.0-rc7/`; keep the v1.5.3-rc7 archive unchanged.
- Report: archive SHA-256 and size; file count; acceptance results (tests run/passed/skipped, demo scenarios passed, guards passed); the list of removed paths; README headings.

### 5. Release step (only after the PM writes "release 1.6.0")
- Set `VERSION` to `1.6.0` (no other code change), CHANGELOG "1.6.0".
- Rebuild with the builder and commit the archive under `docs/pm/hq-package/v1.6.0/`.
- Report its SHA-256.

No tag and no GitHub Release.

### 6. Final report format
1. Changes with SHAs.
2. Builder guards and cleaning list.
3. Demo scenarios (old 5 + new 4) and their pass lines.
4. Package acceptance results.
5. Candidate archive SHA-256.
6. Deviations.
