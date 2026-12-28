# Tizen Image Compatibility Skill

Local **v1.12.0-dev** development: triage and report/download performance, with unchanged detection and Runtime boundaries. No new package or push.

Previous delivery: Formal **v1.11.0** local delivery, not product compatibility certification. The [archive, checksum and acceptance](docs/pm/hq-package/v1.11.0/) are sealed locally only; no GitHub upload or tag is part of this task. Older archives remain unchanged. Archive SHA-256: `d52ee85afc1b6ce5c6707a7198fc2652583b4180827b94447649e60c5fe47e03` (909210 bytes, 335 files); G1–G5 pass.

Compare baseline requirements with candidate evidence on Linux. Use the complete Skill directory as an offline CLI or Agent Skill.

## Local development: result triage and storage

The first report section is a collapsed top-twenty library triage; `triage.csv` adds distinct importer and review-group counts without changing compatibility grading. Object evidence uses verified lossless shards, with `report.evidence_storage: files` for the legacy layout and `report_evidence.py` for object-ID reads. Repository acquisition uses `download.workers` (default 4, maximum 16) after both metadata preflights, with absolute body deadlines. See [storage and acquisition controls](.agents/skills/tizen-image-compatibility/references/report_storage.md) and the [local measurements](docs/pm/work-packages/WP-20/REPORT.md).

## 1.11.0 release scope

### Inputs and evidence scope

Supported input paths are Rootfs directories, image containers (trusted EXT4, EROFS, VDFS and explicitly declared multi-partition assembly), local RPM files/collections/repositories, and explicitly allowlisted HTTP RPM repository or snapshot-root URLs. A snapshot root with multiple architectures needs `rpm_repository.discovery_arch`; more than one remaining repository still requires an exact root. Trusted local extraction tools and the matching bootstrap are prerequisites, not bundled vendor tools. An implemented input path is distinct from native validation of every format/build.

### Requirements matrix

Of 114 requirements, 105 have implementation mappings: 99 are PARTIAL and six OPTIONAL. This is implementation coverage, not 105 complete acceptance claims. The six A-group and nine B-group requirements remain PARTIAL; the nineteen additional observation CSV families do not alter original Finding or CI grading. The remaining nine C/D-group requirements are NOT_EXECUTED for this release, with the specific prerequisites below. Historical implementation backlog labels are retained separately in the detailed matrix.

| Requirement | Group | Release validation | Missing prerequisite |
|---|---|---|---|
| `C01-04` | C | NOT_EXECUTED | Complete compiler/linker options require matching build logs or producer records; full optimization, macro and feature configuration is not supplied. |
| `C02-05` | C | NOT_EXECUTED | Matching build logs and build manifests identifying failed/excluded subpackages and mixed or prebuilt origins are not supplied. |
| `C03-06` | C | NOT_EXECUTED | A complete same-build installed file inventory and generated-file ownership ledger are needed for authoritative Rootfs-to-package reconciliation. |
| `C05-05` | C | NOT_EXECUTED | Matching linker maps and symbol/debug attribution are needed to explain section changes, padding and residual bytes completely. |
| `C07-06` | C | NOT_EXECUTED | Identity-matched debug packages or unstripped objects are not supplied for internal-symbol restoration across the native inputs. |
| `C08-01` | C | NOT_EXECUTED | An owner-authoritative public API/ABI contract, version script and external-consumer scope are not supplied; current image consumers cannot define the whole public contract. |
| `C11-06` | C | NOT_EXECUTED | Matching linker maps and complete build/disassembly evidence are needed to attribute ARM/Thumb thunk, ICF and section-GC changes. |
| `C14-06` | D | NOT_EXECUTED | Matched native/reference environments, SDK/probe identities, authorized devices and trusted cleanup evidence are missing for real four-quadrant execution. |
| `C15-05` | D | NOT_EXECUTED | Paired authorized device environments, identical inputs and agreed behavior/tolerance oracles are missing for differential execution. |

### Included corrections

- An installed RPM query returning no rows is EMPTY / RPM_DATABASE_EMPTY, not a verified zero-package image; provide a matching repository when needed.
- Automatically chosen system-root provenance is SYSTEM_ROOT_SELECTED; only explicit layout entries are OPERATOR_DECLARED, with their layout-file digest.
- Repository URL components accept an original literal colon after the first character. Both URLs and both metadata inventories are admitted before any RPM download. Failed runs publish concrete reason codes and final receipts.
- Bounded snapshot-root discovery recognizes standard repository layouts. Directory links may remove one dot-slash prefix and percent-decode once; unsafe or double-encoded names stay rejected and equivalent spellings are deduplicated. Explicit input URLs still require original literal spellings.
- Review fixes S1–S8 confine image links; compare unrounded coverage; preserve child resource/CI failures; reject contradictory complete-export manifests; report missing raw-TAR end markers; prevent HTTPS downgrade before transport; retain candidate-only ELF collection gaps; and align statically blocked plan inputs with run admission. Reports and replay retain their existing Finding semantics.

### Limits and security boundary

- HTTP_UNVERIFIED uses repository-provided SHA-256 checksums for integrity, not source authentication. Owner-reported HTTP use is intranet-only; local acceptance uses loopback, not public servers. RPM signatures are checked only when a signed RPM and trusted public keys are provided. With no public key, signature checking is not performed.
- VDFS suppression is content-only and loses metadata: xattrs, SMACK, ACL and file capabilities are NOT_RESTORED, with unavailable ownership/mode evidence explicit. Native content extraction passed on both sides with exact listing matching; it proves neither restored security metadata nor Runtime compatibility.
- VD partition mappings are OPERATOR_DECLARED, not proven from the image. The reviewed example is `{"do_not_use.img":"/opt","prd_t.img":"/prd"}`. The selected system root is recorded separately. Failed required partitions still block complete assembly.
- This delivery does not run programs on a device or execute sanitizer binaries. Sanitizer classification is a static observation; relevant size comparisons are not directly comparable. Product Runtime compatibility remains unverified.
- Original SR flashing TAR and native EXT4-path validation are NOT_EXECUTED because matching original packages are unavailable. Synthetic extraction tests and saved-manifest replay do not replace that missing native test.
- Manifest reuse does not rerun DWARF ABI analysis: old per-object DWARF UNKNOWNs are not carried, and the dimension is DIMENSION_NOT_EXECUTED. Fresh collection is unaffected.

Release 1.9.0 is a limited static Skill delivery based on the accepted rc7 code. It is not product compatibility certification. The [formal package and acceptance](docs/pm/hq-package/v1.9.0/) (archive SHA-256 `c83ec5e472c37a33da815c01a7ca1e8c4f77da291bdd074c23bae9b6b42d582c`) retain UNKNOWN Runtime and Preview VDFS boundaries; earlier archives remain unchanged.

Historical release v1.8.0 remains available unchanged. The final package is locally sealed under [HQ archive and checksum](docs/pm/hq-package/v1.8.0/). The 1.8.0 final release was published to main after PM independent verification. Archive SHA-256 `703edad20d89c532b199793cf62bcf994d6f54641866c1c1a19ca419e021ba57`. Earlier candidate archives remain unchanged.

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

1. Get the [v1.11.0 archive and checksum](docs/pm/hq-package/v1.11.0/). Verify the archive against its accompanying `SHA256SUMS`, then extract the complete directory. Older package folders and their historical acceptance remain unchanged. Use this release only within its recorded scope.
2. Use the [Quick Start](QUICK_START.md) for your first static comparison. Python 3.10+ on Linux is required. Use Linux, WSL or a remote Linux shell with Cline.
3. Use the [User Guide](USER_GUIDE.md) for project/user Cline installation, report navigation, SDKs and authorized Runtime. See the [release notes](RELEASE_NOTES.md) and [verification record](docs/history/RELEASE_ACCEPTANCE.md).

| Included | What you get |
| --- | --- |
| Images | Rootfs directories, rootfs TAR/TAR.GZ, supported SquashFS, merged OCI rootfs and RPM repositories. Read-only flashing-package inspection and opt-in trusted host extraction/partition assembly |
| Static evidence | ELF/ABI, API/headers, symbol versions and dynamic links, RPM ownership, isolated RPM payload exports and imports, provider/consumer roles, coverage and Findings |
| Reports and automation | JSON, CSV, HTML, Markdown and raw Evidence. Configurable CI gates, Impact Analysis, History and optional bounded SQLite indexing |
| Optional validation | SDK build/links, frozen GCC/Clang probe bundles, authorized SDB observations, exact bindings, expected-test reconciliation and unified reports |

Switch baseline and candidate to test the reverse direction. The default static path requires no SDK, device, SDB, QEMU, root or network. For input coverage, tooling and optional extraction see the [bundled image guide](.agents/skills/tizen-image-compatibility/references/image_preparation.md). An `UNKNOWN` finding reflects insufficient evidence. CI exit 0 only means that the configured gate passed.

VD flashing images: system partition (EROFS) via trusted extractor — Available, validated on the real VD images.

/opt (VDFS) via explicitly suppressed trusted extraction — Available for content-only analysis, validated by the PM on native rc3 for both sides, with EXTRACTED_WITH_METADATA_LOSS and exact NON_DIRECTORY_PATHS listing matches. Original security metadata is NOT_RESTORED; failures still block complete assembly and retain a separate system-only report.

The native kit retains a separate system-only report; failed required partitions leave full assembly incomplete. Generic standard EROFS remains fixture-tested Preview, requiring matching local tools. See [VD preparation and the offline validation kit](.agents/skills/tizen-image-compatibility/references/USER_GUIDE.md#vd-flashing-images-with-a-trusted-extractor). Metadata fidelity is recorded separately; no sandbox or compatibility gate is relaxed.

Historical SDK, static and device evidence remains in the [archived reviews](docs/). It is not execution evidence for the 1.9.0 verification plan. Read the release-specific counts and limits below.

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


## 1.9.0 validated scope and limitations

1.9.0 is a limited static Skill delivery, not product compatibility certification.
The following native counts were supplied by the PM for the intranet rc7 run;
this version-and-documentation release does not repeat that run or contact a device.

### Static validation on the VD system partition

Native rc7 and rc6 results are identical: 5,227 INCOMPATIBLE findings comprise
4,122 EXPORT_REMOVED, 1,104 DEFAULT_VERSION_LOOKUP_LOST and one
VERSION_DEFINITION_REMOVED. There are zero new and zero disappeared
incompatibilities relative to rc6; attribution is VERIFIED.

Requirements: failed 0; checked 583,953; unknown 16,412. Of the unknowns,
16,057 (97.8%) were also unsatisfied in the baseline. This pre-existing share
does not prove candidate Runtime compatibility or resolve the remaining unknowns.

| Reported static observation | Count |
| --- | --- |
| RELRO | 47/23 |
| NODELETE removals / NOW removals | 16 / 2 |
| TLS LE to GD / NONE to GD | 6 / 3 |
| COPY relocations | 809 to 73 |
| Objects with `.hash` | 881 to 174 |
| LLD markers | 37 |

The native verification plan contains 33 items and 16,138 bytes; plan generation
is separate from execution. The native static workflow took about 55 minutes,
peaked at 5.7 GB memory and used 19 GB of working storage.

### C12 candidate-side disassembly

When the default `llvm-objdump` on PATH is not a host ELF, discovery selects
another qualifying host version at least 14. An explicitly configured tool is
never replaced. The native run recorded zero CODEGEN_TOOL_NOT_HOST_ELF cases,
167 completely decoded candidate objects, 4,661 partially decoded objects and
about 79% decoded bytes. These are byte-analysis observations, not target ISA
or Runtime proof.

Three follow-ups remain: baseline decoding is intentionally deferred, so
function-level before/after comparison is NOT_EXECUTED and current statistics
are candidate-side only; the decoder exhausted its unchanged 1,800-second
budget and 61 objects timed out; the summary does not record the selected tool
version. None is implemented or hidden by this release.

### VDFS product-data scope is not supported by this release

VDFS remains Preview. The listing parser recognized `files cnt` and
`folders cnt` in the real vendor volume summary. Unprivileged vendor extraction
failed to restore security and system attributes, exited 255, and yielded zero
regular files in the extracted tree. Listing reconciliation therefore failed
with EXTRACTOR_LISTING_MISMATCH. The partition is FAILED and supplies no
analysis result; metadata-loss acceptance does not override a listing mismatch.

SYSTEM_PRODUCT_DATA is NOT_EXECUTED with ROOTFS_INCOMPLETE. Only SYSTEM_ONLY
results are available for these images; they do not cover `/opt`. No root,
security-policy change or relaxed extraction gate is used to claim support.

### Runtime status and launch-boundary evidence

The launch boundary was separately measured on the board: after dropping
privilege the process UID was nonzero, Inh/Prm/Eff/Amb were all zero and
NoNewPrivs was 1. Root sessions are supported only through this privilege-drop
path. This is process-admission evidence, not execution of the verification plan.

The ENTRY digest anomaly is MITIGATED_ROOT_CAUSE_UNREPRODUCED. Formal Runtime
compatibility remains UNKNOWN, with zero plan items executed. This release
does not claim that its planned target tests ran on a device. Owner authorization,
image/artifact identity and independent cleanup requirements remain unchanged.

### Manifest reuse and DWARF

Manifest reuse does not re-run DWARF ABI analysis. That dimension reports
DIMENSION_NOT_EXECUTED; old per-object DWARF UNKNOWN findings are not carried
into the reuse report. Their absence is not a resolution or a compatibility
proof. Fresh collection is unaffected. Compare like-for-like analysis scopes;
use a fresh collection when current per-object DWARF observations are required.


## HTTP repository roots and early failure checks

A workflow baseline/candidate may point directly at a repository or at its snapshot root. Set the exact HTTP hosts in the runtime `snapshot.http_allowed_hosts` list (empty by default), and optionally set `rpm_repository.discovery_arch`, for example `armv7l`. Keep verified HTTPS hosts in `snapshot.allowed_hosts`. Both addresses are validated before any request; both repomd and primary inventories, checksums and existing package/byte limits must pass before either side downloads an RPM.

Direct and parent repodata are tried first, including the existing `/packages/` fallback. A snapshot root can discover exactly one `repos/<repo>/<arch>/packages/` repository; multiple repositories or architectures require an exact direct URL or an explicit architecture selection that leaves one root. Discovery follows only same-origin relative child directories, at most three levels and 64 entries per listing, within the existing metadata-byte limit. Debug/debuginfo entries and discovery redirects are not followed. No broad host search is performed. Provenance records `discovered`, `selected_relative_path` and the selected architecture.

Repository URL components accept an original literal colon after the first character (project-style names). Encoded components, traversal, separators, userinfo, query and fragment are rejected. Metadata `location href` values still reject every colon. Cache names, resumed downloads, package checksums, configured-key signature verification and the HTTPS downgrade prohibition are unchanged. HTTP_UNVERIFIED proves neither source authentication nor installed-package identity.

Failed runs finish with `execution_status: FAILED`, a concrete error reason code and a final receipt. Use `status --output DIR` or `summary --output DIR`; URL, HTTP and missing/ambiguous-root failures are shown as REPOSITORY_URL_COMPONENT_REJECTED, REPOSITORY_HTTP_ERROR, REPOSITORY_ROOT_NOT_FOUND or REPOSITORY_ROOT_AMBIGUOUS. A root failure includes the candidate count without echoing addresses. Use a new report directory for a new attempt.
