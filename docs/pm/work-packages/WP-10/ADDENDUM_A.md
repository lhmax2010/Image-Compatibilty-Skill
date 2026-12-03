> **FOR CODEX ONLY.** Addendum A to WP-10 (v1.6.0-rc5). Put it at `docs/pm/work-packages/WP-10/ADDENDUM_A.md`.
> It adds four small items from your own SR retrospective. Do them inside WP-10, before Step 7 (packaging). Everything in WP-10 still applies.

### A1. D-TWO-ANSWERS: the report answers two questions separately
The report's top section (summary.md, index.html, and a `verdicts` block in run-summary.json) shows two answers, each with its own status and coverage:
1. **Prebuilt-binary risk**: exports that consumers built against the baseline use and that the candidate removed or changed
   (INCOMPATIBLE export findings, the review queue, test scope kept separate).
2. **Candidate self-consistency**: whether consumers shipped in the candidate find every needed SONAME, version node and symbol
   (the requirement check; scope `IMAGE_AVAILABLE_SET`, `RPM_AVAILABLE_SET` or the loader-environment model).
If a check did not run, its answer says `NOT_EXECUTED` with the reason in words. It must never be shown as 0 failures.
The existing overall `compatibility_status` stays as it is.

### A2. D-COVERAGE-TWO-WAYS: path coverage and unique-content coverage
Next to the existing export coverage (by path), report coverage by unique content SHA-256: complete / applicable unique contents.
Also list, by reason, the top unique contents that make up the gap, as counts of paths per content (no names in run-summary.json;
names may appear in the local CSV). This builds on D-SAME-CONTENT.

### A3. D-BOOT-SCOPE: boot packages are not root filesystems
When the input is a boot package (kernel image, modules, HAL or boot partitions without a root filesystem or RPM database), label the
scope `BOOT_PACKAGE`, not `RUNTIME_ROOTFS`. Report coverage per part (HAL objects, kernel modules, other partitions). The missing
installed-RPM database is a per-partition "not applicable", not a coverage failure.

### A4. D-PROVENANCE: every run records where it came from
`run-summary.json` gets a `provenance` block:
- tool `VERSION`;
- the Git commit SHA when the skill directory is inside a Git work tree, and whether that tree is dirty;
  otherwise the SHA-256 of the packaged tool files (the `SHA256SUMS` approach);
- the SHA-256 of each input (archive, image or the manifest digest for repository and rootfs inputs);
- the SHA-256 of the effective configuration;
- host OS, Python version, `readelf` version;
- start and end time.
Show it in a short "Run details" section of index.html.

### Tests
- **T-TWO-ANSWERS:** a not-executed requirement check renders as `NOT_EXECUTED`, not 0.
- **T-COVERAGE-TWO-WAYS:** two paths with the same unreadable content count once in unique-content coverage and twice in path coverage.
- **T-BOOT-SCOPE:** a boot-package fixture gets scope `BOOT_PACKAGE`, with per-part coverage.
- **T-PROVENANCE:** fields present; dirty tree detected; packaged-tool hash used outside Git.

Record A1–A4 in `DECISIONS.md`, and include them in the WP-10 report and the SR validation table.
