# Tizen Image Compatibility Skill

Internal Developer Release for Linux. Compare the public interfaces required by applications built for a baseline Tizen image against a candidate image. The default Python CLI runs offline and records findings, coverage and reviewable evidence. The same directory works as an Agent Skill in Cline.

Current candidate is v1.9.0-rc7 structured static evidence, rebased onto the published and PM-verified 1.8.0 baseline. Earlier packages remain unchanged. Candidate publication requires all rc7 gates; this is not product Runtime compatibility certification. The [sealed rc7 candidate](docs/pm/hq-package/v1.9.0-rc7/) has SHA-256 `b060f4dd2433e914eb8bd3cb5711280ee95762879f98b7f8d057cf35211d0acb`. Its Runtime status remains UNKNOWN; see the counted session admission result in the seal.

Published baseline release is v1.8.0. The final package is locally sealed under [HQ archive and checksum](docs/pm/hq-package/v1.8.0/). The 1.8.0 final release was published to main after PM independent verification. Archive SHA-256 `703edad20d89c532b199793cf62bcf994d6f54641866c1c1a19ca419e021ba57`. Earlier candidate archives remain unchanged.

## 1.8.0 scope limitations (historical; applies only to 1.8.0)

The following feature absences describe 1.8.0 only; they do not assert missing implementations in 1.9.0.

Code generation / disassembly analysis (C12), relocation-type loader-capability checks, segment/RELRO/section structure comparison, image loader-profile use and device-targeted verification are **not implemented in 1.8.0**. They are planned for 1.9.0.

The VD `/opt` VDFS trusted extractor remains **Preview**. Native extraction fails during extended-attribute restoration: per side 11,760 `security.SMACK64` EPERM errors and one `system.*` EINVAL. Version-probe exit 122 is informational. SYSTEM_PRODUCT_DATA is NOT_EXECUTED; the validated VD scope is SYSTEM_ONLY. Security-label and ACL fidelity are not established.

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

1. Get the [v1.8.0 archive and checksum](docs/pm/hq-package/v1.8.0/). Verify the archive against its accompanying `SHA256SUMS`, then extract the complete `tizen-image-compatibility` directory. Remote publication remains gated separately.
2. Use the [Quick Start](QUICK_START.md) for your first static comparison. Python 3.10+ on Linux is required. Use Linux, WSL or a remote Linux shell with Cline.
3. Use the [User Guide](USER_GUIDE.md) for project/user Cline installation, report navigation, SDKs and authorized Runtime. See the [release notes](RELEASE_NOTES.md) and [verification record](RELEASE_ACCEPTANCE.md).

| Included | What you get |
| --- | --- |
| Images | Rootfs directories, rootfs TAR/TAR.GZ, supported SquashFS, merged OCI rootfs and RPM repositories. Read-only flashing-package inspection and opt-in trusted host extraction/partition assembly |
| Static evidence | ELF/ABI, API/headers, symbol versions and dynamic links, RPM ownership, isolated RPM payload exports and imports, provider/consumer roles, coverage and Findings |
| Reports and automation | JSON, CSV, HTML, Markdown and raw Evidence. Configurable CI gates, Impact Analysis, History and optional bounded SQLite indexing |
| Optional validation | SDK build/links, frozen GCC/Clang probe bundles, authorized SDB observations, exact bindings, expected-test reconciliation and unified reports |

Switch baseline and candidate to test the reverse direction. The default static path requires no SDK, device, SDB, QEMU, root or network. For input coverage, tooling and optional extraction see the [bundled image guide](.agents/skills/tizen-image-compatibility/references/image_preparation.md). An `UNKNOWN` finding reflects insufficient evidence. CI exit 0 only means that the configured gate passed.

VD flashing images: system partition (EROFS) via trusted extractor — Available, validated on the real VD images.

/opt (VDFS) via trusted extractor — Preview: on these images unpack.vdfs reports errors that an unprivileged sandbox cannot avoid; such a partition is reported FAILED and the comparison falls back to the system partition, with the reason in the report.

The native kit retains a separate system-only report; failed required partitions leave full assembly incomplete. Generic standard EROFS remains fixture-tested Preview, requiring matching local tools. See [VD preparation and the offline validation kit](.agents/skills/tizen-image-compatibility/references/USER_GUIDE.md#vd-flashing-images-with-a-trusted-extractor). Metadata fidelity is recorded separately; no sandbox or compatibility gate is relaxed.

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


## Snapshot directory input

From the current checkout, explicitly supply snapshot URLs to enable network discovery. Plan reads profile names, checksums and optional manifest metadata, and sends HEAD for archive sizes. Downloads begin in batch. The default allowed host is download.tizen.org, HTTP URLs become HTTPS, and TLS verification stays enabled. Standard environment proxies are supported without credentials or cookies.

```bash
controller=.agents/skills/tizen-image-compatibility/scripts/compat_workflow.py
old=https://download.tizen.org/snapshots/TIZEN/Tizen/Tizen-Unified-Dev/tizen-unified-dev_20261127.020800/
new=https://download.tizen.org/snapshots/TIZEN/Tizen/Tizen-Unified-Toolchain/tizen-unified-toolchain_20261127.023012/

# One snapshot inventory.
python3 "$controller" plan --baseline-snapshot "$old" --work snapshot-inventory

# Pair two snapshots, inspect the plan, then download and analyze.
python3 "$controller" plan --baseline-snapshot "$old" --candidate-snapshot "$new" --work snapshot-work
python3 "$controller" batch --baseline-snapshot "$old" --candidate-snapshot "$new" --work snapshot-work --resume
```

Read the plan table and JSON under the work directory. They give exact archive bytes, cache bytes, remaining downloads, disk space and explicit unpaired reasons. `--profiles tizen-headless-armv7l,tizen-headless-aarch64` selects a subset. `--export-sources sources.json` exports ordinary source descriptors, with verified local paths for cached archives and explicit URLs for archives pending download.

Batch is serial. Downloads use content-addressed storage, checksum verification and interruption-safe Range/If-Range continuation. Run the same batch with `--resume` to reuse verified archives and stages. `--max-download-bytes N` selects complete profile pairs within the budget and also limits archive bytes read, including retries. A zero budget permits cache-only processing. Missing archives and individual failures remain in the receipts while other pairs continue. Requests, validators and errors are recorded locally. Snapshot URL, ID and published checksum appear in each report's provenance.

Configuration uses the `snapshot` section, including `allowed_hosts`, request and download timeouts, retries, backoff and metadata/profile limits. Cleartext loopback access is available only through the explicit fixture setting. Existing local archives, direct HTTPS archive inputs and source files retain their existing commands. Boot profiles retain their existing coverage limits.

Batch status: exit 3 means an empty plan, blocked/failed pair, or incomplete requested work/report; otherwise exit 1 means an INCOMPATIBLE observation, and exit 0 means no such observation. Unpaired snapshot profiles count as incomplete. Use --profiles to select only pairable profiles when appropriate. STATIC_REPORT completion does not require unconfigured Runtime, loader or SDK work; these checks are listed as NOT_REQUESTED, while broad compatibility coverage can remain partial. Explicit strict and minimum-coverage requirements still apply.

The HQ archive's internal SHA256SUMS is authoritative; obsolete root-level package inventories are retired. Personal-path publication checks are run locally with `python3 tools/check_publication.py`. Historical Git content is retained and must be protected by repository access controls.

The local [structured-analysis candidate](docs/pm/hq-package/v1.9.0-rc1/) is reproducible; SHA-256 `15672c63e8baf31cbb0ebb67b1c2ebbe062ee7bcb843b052636fc144d699f598`. Its publication is held; later Tier 1 work remains in progress.

The local [second analysis candidate](docs/pm/hq-package/v1.9.0-rc2/) includes image byte hashes, loader facts and bounded static function evidence. SHA-256 `30903c0fe544bd98d70589936ae18535ef7b8bf53ae5b11e575008b0a6624cd9`. Its independent installed acceptance passed; native/device acceptance and subsequent demo scope are pending. Publication remains held.

The local [third demo-tier candidate](docs/pm/hq-package/v1.9.0-rc3/) adds finding-scoped plans, twelve synthetic demos and the completed capability/test mapping. SHA-256 `78cb96c3e758429b6dbabf8b05ca37089666f6adc84af18d1b7e34e785fb8ab5`. See the [delivery evidence](docs/pm/work-packages/WP-16/RC3_DELIVERY.md). No target execution or native-scale acceptance is implied; publication remains held.

The [overnight local candidate](docs/pm/hq-package/v1.9.0-rc3/overnight-1/) preserves the earlier archive. Its two builds are byte-identical: SHA-256 `dddbe59d38cd1ecb335b105c29e70023b86b2da302edc72b2ef8d1597d4280be`. Source/installed regression, twelve synthetic demos and a bounded native same-input dry run are recorded with explicit partial coverage and device trust limits. Publication remains held.

The [fourth local candidate](docs/pm/hq-package/v1.9.0-rc4/) separates cheap pair evidence, candidate-first decoding and non-risk observations. Archive SHA-256 `5f84a15c03c83c9931c604272b5eede0eeafd198424af3b39affb3fb936e2175`. Device operations are synthetic-tested only; image-default provider refinement is deferred. Native acceptance and the local-only publication boundary are recorded in the day-two delivery report.


The [fifth local candidate](docs/pm/hq-package/v1.9.0-rc5/) provides consumer-targeted plans, sampled identity preconditions, protection classification and an offline device rehearsal. Archive SHA-256 `68df15d7a2b7ccb52a5ff1db8ebfc177fd4d7163bf67dfe92b7a830004ae34c7`. Source and installed acceptance passed; native performance and failed-attempt attribution are reported separately. Publication is held, and a seal after the authorized final-baseline rebase is mandatory. No product Runtime verdict is implied.


## Current candidate device boundary

Runtime verification remains **UNKNOWN** with **0 plan items executed** in the
final enrollment check. It stopped with `AUTHORIZED_TARGET_NOT_LISTED` before
board selection, scratch creation or ADMIT; session 2 was not consumed. The
earlier H1 diagnostic stopped with `IMAGE_MISMATCH` because the post-drop
operation did not return BOOT/UID context. The original malformed
ENTRY digest is **MITIGATED_ROOT_CAUSE_UNREPRODUCED**, not resolved: both captured
operation-body echoes matched, but the context gate prevented a valid single-file
replay. Producer-side first-field extraction, strict lowercase-hex validation and
an absolute nested shell fail closed; incoming ENTRY fields remain strict.
Any future device session remains subject to the same independent authorization,
identity, cleanup and evidence gates; this task makes no further attempt. Historical scoped observations elsewhere
in this README are not results of this candidate attempt.
