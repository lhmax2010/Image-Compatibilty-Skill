# Tizen Image Compatibility Skill

Internal Developer Release for Linux. Compare the public interfaces required by applications built for a baseline Tizen image against a candidate image. The default Python CLI runs offline and records findings, coverage and reviewable evidence. The same directory works as an Agent Skill in Cline.

Current `main` release is v1.6.1, accepted by PM.

## Test scope and owner review

The default `scope.test_binaries: report` classifies Findings for test-path
objects and consumers as TEST. It keeps diagnostic evidence and records the
original reason when an INCOMPATIBLE Finding becomes UNKNOWN/LOW. Test-scope
Findings are outside ordinary, strict and minimum-coverage compatibility gates.
Successful collection and integrity checks remain required. Configure
`scope.test_paths` with regular expressions over the ELF package path, or the
Rootfs path. Use `gate` for normal grading or `exclude` to count test objects
without reporting their comparison details.

An owner can review unimported weak C++ exports, GNU unique C++ exports and
executable exports in the same group and detail CSVs. Group decisions apply
across kinds. A symbol decision overrides its group. The `policy` settings
`weak_cxx_export_removal`, `unique_cxx_export_removal` and
`executable_export_removal` accept `review` or `incompatible`.
[Scope, CSVs and review settings](.agents/skills/tizen-image-compatibility/references/workflow.md#wp-6-test-scope-and-owner-review)

## Requirements

Python 3.10+ on Linux and GNU readelf are required.
### Optional demangler

Recommend `llvm-cxxfilt` for current constrained-template encodings. Discovery prefers `llvm-cxxfilt`, then numbered variants in descending version order, then `c++filt`. Set `tools.demangler` to an explicit executable path to override discovery; the existing `tools.c++filt` override is also honored. Returned names that remain encoded are counted, with a coverage note explaining that MANGLING_CHANGED may be incomplete. The selected path and version appear in provenance and the review-priority note.

## Start here

1. Get the [PM-accepted v1.6.1 archive and checksum](docs/pm/hq-package/v1.6.1/). Verify SHA-256 `b38f3d4b4613d3e30cd16677bca8a1a9ae5d21e46f553e1a32cbb01963cb0eb5`, then extract the complete `tizen-image-compatibility` directory.
2. Use the [Quick Start](QUICK_START.md) for your first static comparison. Python 3.10+ on Linux is required. Use Linux, WSL or a remote Linux shell with Cline.
3. Use the [User Guide](USER_GUIDE.md) for project/user Cline installation, report navigation, SDKs and authorized Runtime. See the [release notes](RELEASE_NOTES.md) and [verification record](RELEASE_ACCEPTANCE.md).

| Included | What you get |
| --- | --- |
| Images | Rootfs directories, rootfs TAR/TAR.GZ, supported SquashFS, merged OCI rootfs and RPM repositories. Read-only flashing-package inspection, standard EROFS extraction with admitted tools, and configured extraction |
| Static evidence | ELF/ABI, API/headers, symbol versions and dynamic links, RPM ownership, isolated RPM payload exports and imports, provider/consumer roles, coverage and Findings |
| Reports and automation | JSON, CSV, HTML, Markdown and raw Evidence. Configurable CI gates, Impact Analysis, History and optional bounded SQLite indexing |
| Optional validation | SDK build/links, frozen GCC/Clang probe bundles, authorized SDB observations, exact bindings, expected-test reconciliation and unified reports |

Switch baseline and candidate to test the reverse direction. The default static path requires no SDK, device, SDB, QEMU, root or network. For input coverage, tooling and optional extraction see the [bundled image guide](.agents/skills/tizen-image-compatibility/references/image_preparation.md). An `UNKNOWN` finding reflects insufficient evidence. CI exit 0 only means that the configured gate passed.

The verified SR headless static run produced **903,377 findings**, including **11,490 INCOMPATIBLE** and **860,294 Linking UNKNOWN**. Two real matching ARMv7 SDKs and representative GCC/Clang compile/link operations were verified. On LLVM headed, four frozen basic probes passed **12/12** runs and the exact binding recheck passed **1/1**. These are scoped results. The [known limitations](KNOWN_LIMITATIONS.md) cover the unverified VD/headless Runtime, supervisor, full-size SQLite and product certification boundaries. Historical evidence is retained under [docs](docs/).

For a guided offline job use the [configuration-driven workflow](.agents/skills/tizen-image-compatibility/references/workflow.md). It writes a compact `run-summary.json` for an agent or developer. The [production readiness review](docs/production-readiness/PRODUCTION_READINESS.md) records the actual validation and remaining release gates.

## Compare two RPM repositories

```bash
SKILL=/path/to/tizen-image-compatibility
python3 "$SKILL/scripts/tizen_compat.py" \
  --baseline /path/to/vd-gcc-rpms --candidate /path/to/vd-llvm-asan-rpms \
  --rpm-mode payload --output ./reports/vd-gcc-to-llvm-rpm
```

Use local directories or single RPMs. Install or provide trusted host `rpm`, `rpm2cpio` and `readelf` in the analysis environment. The RPM report records available packages and per-package ELF contracts. Start with `index.html` and the standalone package, ELF, symbol and extraction CSVs. [RPM analysis, metadata mode and EROFS fallback](.agents/skills/tizen-image-compatibility/references/rpm_repository.md)

## Reading the results

When failed is zero and unknown is positive, the readable candidate answer begins **No failures found** and states how many requirements could not be determined. Read **failed**, **satisfied** and **unknown** together. The machine status remains **UNKNOWN** until the unresolved requirements can be evaluated. Coverage remains partial.
