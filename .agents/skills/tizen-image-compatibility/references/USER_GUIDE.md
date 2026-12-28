# Tizen Image Compatibility v1.11.0 User Guide

Current release family: 1.11.0. See VERSION in the Skill for the exact release identifier.

## 1.11.0 scope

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
- The existing total-download time check can be exceeded by a server continuously sending data slowly. It is not a hard wall-clock deadline. Existing count, byte, checksum and redirect boundaries remain enforced; no timeout fix is included in this frozen release.
- VDFS suppression is content-only and loses metadata: xattrs, SMACK, ACL and file capabilities are NOT_RESTORED, with unavailable ownership/mode evidence explicit. Native content extraction passed on both sides with exact listing matching; it proves neither restored security metadata nor Runtime compatibility.
- VD partition mappings are OPERATOR_DECLARED, not proven from the image. The reviewed example is `{"do_not_use.img":"/opt","prd_t.img":"/prd"}`. The selected system root is recorded separately. Failed required partitions still block complete assembly.
- This delivery does not run programs on a device or execute sanitizer binaries. Sanitizer classification is a static observation; relevant size comparisons are not directly comparable. Product Runtime compatibility remains unverified.
- Original SR flashing TAR and native EXT4-path validation are NOT_EXECUTED because matching original packages are unavailable. Synthetic extraction tests and saved-manifest replay do not replace that missing native test.
- Manifest reuse does not rerun DWARF ABI analysis: old per-object DWARF UNKNOWNs are not carried, and the dimension is DIMENSION_NOT_EXECUTED. Fresh collection is unaffected.

### VD operator-declared partition layout

The operator confirmed that the system startup scripts mount `prd_t.img` read-only at `/prd`. Supply the complete reviewed layout below, saved as `vd-layout.json`, together with `vdfs-suppress-preparation.json`:

```json
{"do_not_use.img": "/opt", "prd_t.img": "/prd"}
```

Pass `--partition-layout vd-layout.json --preparation-config vdfs-suppress-preparation.json` to the native validator. Save the preparation JSON from the content-only suppression example as that preparation-config file; match its program paths to the actual trusted bootstrap. The `formats` object replaces the complete default map. The tool records this layout as OPERATOR_DECLARED with the layout-file SHA256: it is an operator declaration, not a mount mapping independently proven from the image. Analysis copies content without mounting or changing the product. A missing optional partition is NOT_PROVIDED; a provided but failed required partition still blocks complete assembly.

## Install for Cline or use the CLI

Download the archive and `SHA256SUMS` from the internal v1.11.0 distribution. Verify the archive SHA-256 digest against the checksum file before extracting. Keep the complete extracted directory with its original name. For independent CLI use, follow the [Quick Start](QUICK_START.md) and point `SKILL` to that directory. There is no dependency on an agent API.

For Cline, copy the complete directory into one of these locations in Cline's execution environment.

| Scope | Installed entry |
| --- | --- |
| Project | `<project>/.cline/skills/tizen-image-compatibility/SKILL.md` |
| User | `~/.cline/skills/tizen-image-compatibility/SKILL.md` |

For example, extract to a staging directory then run the following from that directory. Choose one destination.

```bash
dest=/path/to/project/.cline/skills
# For user scope use dest="$HOME/.cline/skills"
mkdir -p "$dest"
test ! -e "$dest/tizen-image-compatibility" &&
  cp -R ./tizen-image-compatibility "$dest/"
```

Open the intended project in Cline, find and enable the Skill in the Skills tab, then select `/tizen-image-compatibility` from chat suggestions or request it by name. Use the installed directory containing the loaded `SKILL.md` when resolving scripts.

> Use tizen-image-compatibility to compare baseline /images/gcc-rootfs with candidate /images/llvm-rootfs in static mode. Write a new report to ./reports/gcc-to-llvm and distinguish incompatibility, UNKNOWN and coverage gaps.

To update, verify and extract the new archive to a staging area, then move the old directory out of the discovery path before installing the complete new one. To uninstall, disable the Skill and remove or relocate its directory. Preserve local analysis outputs and operator-managed settings separately. An enabled user-level copy can take precedence over the project copy. Official discovery and invocation details are in [Cline Skills](https://docs.cline.bot/customization/skills).

## Inputs and configuration

Start with a root filesystem directory, a rootfs TAR/TAR.GZ, a supported SquashFS image, an exported merged OCI rootfs or a local RPM archive collection. RPM collections report available archive and payload contracts, while an image's installed RPM database supplies installed inventory and ownership. Follow the [RPM repository guide](rpm_repository.md) for scoped analysis and the optional repository browser. Use independently collected same-build SDK/sysroot inputs where required. For a flashing container, inspect before preparing it. Unsupported filesystem or incomplete preparation is an explicit coverage gap. See [image preparation](image_preparation.md) for EXT4, GPT/XZ, VDFS adapters and alternative inputs.

```bash
python3 "$SKILL/scripts/prepare_image.py" /path/to/flash-package.tar.gz \
  --inspect --output ./image-inspection
python3 "$SKILL/scripts/tizen_compat.py" \
  --baseline-manifest ./comparison/baseline-manifest.json \
  --candidate-manifest ./comparison/candidate-manifest.json \
  --mode static --output ./reused
```

The default static run uses the Python standard library and read-only image collection. Install the optional dependency in your Python environment if you use `--config` (`python3 -m pip install -r "$SKILL/requirements.txt"`). See [config.yaml](../config.yaml) and [Tool requirements](tool_requirements.md). Use `--fail-on HIGH`, `--strict`, and the YAML `ci.minimum_coverage` / `ci.fail_on_collector_failure` as needed. Preserve the distinction between findings, coverage, and CI exit status. [CI and severity rules](severity_rules.md)

## VD flashing images with a trusted extractor

VD flashing images: system partition (EROFS) via trusted extractor — Available, validated on the real VD images.

/opt (VDFS) via explicitly suppressed trusted extraction — Available for content analysis. PM-confirmed native rc3 runs on both sides are EXTRACTED_WITH_METADATA_LOSS with exact NON_DIRECTORY_PATHS listing matches. All identity, clean-exit, complete-tree, error, cleanup and resource gates remain required; security metadata is NOT_RESTORED.

The native validation kit continues its independent SYSTEM_ONLY report; required partition failure still blocks complete assembly. A system-only result does not cover /opt. The assembled-image archive route awaits rc1 native validation. The historical 1.9.0 failure record is unchanged by the accepted rc3 content-extraction result. The separately frozen 1.8.0 scope remains system-only. Vendor tools and images are not distributed. Generic standard EROFS remains fixture-tested Preview requiring matching local tools; that route is distinct from the validated matched trusted extractor.

Unpack an operator-trusted bootstrap independently of all image and output directories. Explicitly opt in with a reviewed preparation configuration. The example paths are placeholders; select the actual program paths and supported arguments in that bootstrap.

```yaml
preparation:
  system_partition: system.img
  partition_layout:
    do_not_use.img: /opt
    prd_t.img: /prd
  trusted_extractor:
    enabled: true
    root: /path/to/trusted-bootstrap
    formats:
      erofs:
        program: /usr/bin/fsck.erofs
        args: ["--extract={output}", "{input}"]
      vdfs:
        program: /usr/bin/unpack.vdfs
        args: [-o, "{output}", "{input}"]
        version_args: []
        preserves_mode: false
        xattr_restore: suppress
        listing:
          program: /usr/bin/info.vdfs
          args: ["{input}"]
          parser: vdfs-info
```

```bash
python3 "$SKILL/scripts/prepare_image.py" ./inputs/partitions \
  --assemble --config ./trusted-config.yaml --output ./work/prepared
```

GPT ranges require both valid tables and checked boundaries. XZ has memory/output limits. Each extractor must be an executable host ELF confined to the trusted bootstrap; foreign-machine, escaping-link and privileged programs are refused before version probing. Bubblewrap builds a tmpfs namespace root, binds each bootstrap top-level entry read-only and recreates its symlinks. It creates proc, private devices and `/run/compat/work` itself, so the bootstrap needs no tmp/proc/dev changes. The namespace root is remounted read-only; one private writable work bind supplies input/output placeholders and TMPDIR. Namespaces/network are unshared and capabilities dropped. VDFS works on a space-checked reflink/copy, removed on success. The original stays read-only. Pre-listing when supported, live/final entry and byte limits, output capture limits and deadlines apply independently. Unknown EROFS flags are retained for the admitted trusted tool to handle; the builtin route keeps its existing checks.

The selected system partition supplies fstab/mount-unit mappings when exact partition identities can be proved. The layout map overrides these mappings. Opaque block-device numbers are not guessed. Unknown mounts are UNMAPPED and excluded. Overlay and calibration partitions require explicit layout consent. Any failed/unmapped required partition makes preparation PARTIAL, retains other extracted partitions and prevents absence-based compatibility analysis. Inspect every partition's status, format, counts, mount and reason in extraction-manifest.json. READY describes the recorded mapped set, not an assertion about all product partitions or a ramdisk.

For the operator-confirmed VD layout, create a separate reviewed layout file and pass `--partition-layout layout.json` together with `--preparation-config vdfs-suppress-preparation.json` to the native kit:

```json
{"do_not_use.img": "/opt", "prd_t.img": "/prd"}
```

Layout provenance records IMAGE_FSTAB, IMAGE_MOUNT_UNIT or OPERATOR_DECLARED, together with the source file SHA256. Operator declarations are **not proven from the image**; the assembly and compact run summary state that limitation. An inline map without a source file keeps that file digest unavailable and records the map digest. The kit treats an absent `prd_t.img` as optional NOT_PROVIDED; `--optional-partition NAME` selects a different optional set. An optional input that is provided but fails extraction still blocks complete assembly.

After extraction the tool records modes and makes only its private copy owner-readable/traversable. Original mode values remain in metadata used by collection and package-field checks. It adds no group/other permission or ownership. Each copy/access failure is counted, keeps other entries and partitions, and makes the affected scope incomplete. Source directories, archives and bootstraps are not chmodded.

VDFS defaults to `-o DIR image_name`. The PM confirmed that unpack.vdfs4 1.70 defines `-g` / `--keep-going` as continuing after unpack errors and printing an error summary on exit. It does not preserve ownership. Keep this switch OFF. VDFS UID/GID remain unavailable; do not infer ownership from the extracted host files. An empty `version_args` probes without arguments; null disables the probe. A usage/nonzero response is informational VERSION_UNPARSED, with a recognized version line retained. Interrupted execution or unverified probe-process cleanup still stops safely. Failed phases print a sanitized first-stderr preview of at most 300 characters; raw evidence remains private.

One narrowly classified non-suppress exception is metadata loss: every `[VDFS-ERROR]` line must exactly report an xattr restore failure, with no other error class. The allowlist is `security.<name>` with EPERM (`err:1`) or `system.<name>` with EINVAL/EOPNOTSUPP (`err:22` / `err:95`). A COMPLETE listing must match the complete extracted tree exactly. For VDFS_VOLUME_SUMMARY, strict `xattr_restore: suppress` admission accepts only REGULAR_PATHS or NON_DIRECTORY_PATHS (regular files and all symlinks, including links to directories). NON_DIRECTORY_UNIQUE_INODES is an additional basis only on the non-strict vendor-summary path; it never admits strict suppression. Legacy listing forms retain REGULAR_PATHS only. Folder counts must match with the root included or excluded; supplied logical regular-file bytes must also match. A missing vendor byte total stays NOT_PROVIDED. The receipt records count_basis_matched and folder_count_rule. Inode equality alone and approximate counts never admit an extraction. Strict suppression additionally requires zero exit and no VDFS error lines. The PM-confirmed native rc3 suppressed extraction matches using NON_DIRECTORY_PATHS on both sides. This is content-only acceptance, not security-metadata or Runtime compatibility.

Accepted partitions are `EXTRACTED_WITH_METADATA_LOSS`, with counted `metadata_loss.security_xattrs_unset` and `system_xattrs_unset`; counted label identities remain in private extraction evidence. Extraction manifests, collected input scope and run summaries mark xattrs, Smack and ACL evidence NOT_RESTORED, and operator declarations cannot promote them. Content-based analysis may proceed; UID/GID, security-label, ACL and permission-context compatibility are not thereby proved. Another error class, signal exit, unreadable entries, listing mismatch, timeout, listing/extraction capture reaching its cap, live guard stop or unverified cleanup still fails. Writable input copies are removed only after accepted extraction; failures retain evidence. The original image is never changed.

Export-derived incompatible observations require complete inventories on **both** sides. Otherwise they are UNKNOWN / `EXPORT_INVENTORY_INCOMPLETE`, with the would-be reason retained in `scope_original_reason`. The run summary exposes `guarded_findings` by reason and `objects_with_incomplete_inventory` per side. Such observations qualify coverage; they are not confirmed prebuilt risks or pending weak-export decisions.

Read `execution.partial_reasons` and `coverage.partial_reasons` independently. Requested-work completion can be COMPLETE while execution records an unexecuted package collector or coverage still lacks type/layout or loader evidence. Each gap includes fixed reason codes and counts; coverage counts refer to incomplete required checks or unknown obligations, not unique files. Virtual filesystem exclusions and NOT_APPLICABLE objects do not themselves create incomplete export evidence. Markdown and HTML display the same explanations. Exit-code and strict/minimum-coverage policy are unchanged.

The native validator's optional `--reference-system-report` additionally reconciles CSV Finding IDs in both directions. Its system-only output includes findings no longer incompatible and newly incompatible, grouped by reason and anonymous object index, plus reference/current export-inventory status/reason. ABSENT differs from a still-present UNKNOWN observation. No component paths or Finding IDs are printed. `component_attribution=VERIFIED` requires complete observed object attribution and unchanged source hashes; missing, ambiguous or unreadable evidence retains PARTIAL. Aggregate reason deltas remain observations, not proof of attribution. An unreadable optional reference never blocks extraction or comparison.

Physical extraction ownership is not original ownership. Mode is retained only where the configured trusted tool preserves it. Original UID/GID can be carried through an optional input-bound metadata receipt (see [preparation contract](image_preparation.md#trusted-bootstrap-metadata)). Missing fields stay unavailable. Xattrs, ACL, Smack, capabilities, hardlinks and special-file fidelity remain separate UNKNOWN/NOT_RESTORED evidence; readable ELF bytes cannot complete them.

For native server acceptance use `scripts/wp15_vd_validate.sh --workspace ./workspace --work ./workspace/.local-work/validation --gcc-bootstrap /path/to/gcc-bootstrap --llvm-bootstrap /path/to/llvm-bootstrap --gcc-images /path/to/gcc-images --llvm-images /path/to/llvm-images --tool /path/to/tizen-image-compatibility`. The explicit workspace must exist. Supply `--partition-layout layout.json` if mounts are opaque, and `--system-partition` for a different observed identity. `--preparation-config` accepts reviewed format templates and extraction limits. The script is offline, never executes image programs, prints counts for both system-only and assembled comparisons, and verifies source/bootstrap/config/output hashes before extraction reuse. Private raw logs stay below the work directory. It refuses incomplete required assembly; it does not repair mounts or install tools.

The kit prints path and unique-content export coverage, malformed-file counts and requested collector/export statuses. To compare the system-only incompatible reason counts against an independently selected earlier report, add `--reference-system-report /path/to/earlier-system-report` in a fresh work directory. It reads compact aggregates or streams the older findings CSV using the shared finite 256 MiB field limit and pins the observed reference hashes. These are count deltas against an operator-selected reference, not proof that every input or affected component is identical. Native review must still confirm that new findings arise only from the newly readable objects. Omitted reference input is NOT_REQUESTED; an unreadable one is UNAVAILABLE with a reason and does not block extraction/comparison. Neither produces a fabricated zero delta.

Every safely admitted attempt writes `validation-receipt.json` and a retained `receipts/ATTEMPT.json`, including early input/configuration failures and interrupts. The printed receipt path is relative to `--work`. Read its exit code, last stage, reason and wall time; do not infer success from terminal output. Illegal/unowned work paths, lock conflicts and unwritable storage are refused without bypassing the work boundary. Use a fresh rc2 work directory rather than adopting an unowned pre-rc2 failure directory or bypassing changed-implementation resume checks.

Manifest reuse recomputes findings from collected inputs. It retains recorded executable tests and skips checks that need the original files, such as a new DWARF layout comparison. Reuse can therefore have a different coverage record from a direct scan.

## Reports, Impact and History

Start with the original `index.html`, `summary.md`, full JSON/CSV and original Evidence. Use a separate output when building an optional index. Success requires completed `run.json` and `validation.json`. Keep the original reports where their evidence paths resolve. Resource guards apply to index builds.

```bash
python3 "$SKILL/scripts/enhance_report.py" build --input ./comparison --output ./index
python3 "$SKILL/scripts/impact_report.py" build --input ./index --output ./impact
python3 "$SKILL/scripts/history_report.py" build \
  --before ./older-index --after ./index --scope 'Same product lineage and direction' \
  --output ./history
python3 "$SKILL/scripts/history_report.py" query --report ./history entries --limit 20
python3 "$SKILL/scripts/enhance_report.py" serve \
  --report ./index --impact ./impact --history ./history
```

Open the loopback address printed by the server. Use `/impact` and `/history` after mounting the corresponding sidecars. Impact separates confirmed, inferred and unassessed consumers. Compare like-for-like verified reports in History. A disappearing observation can still be unresolved. [Report schema](report_schema.md)

An unavailable RPM inventory stays UNKNOWN in the enhanced index. The index retains observed assessment rows and keeps their count separate from the installed total.

## Optional SDK and Runtime

The standalone static route can be used without these prerequisites. For optional compile/link choose trusted, matched SDKs and SDK identities. Supply compiler, sysroot, startfiles and source settings yourself. For target tests use an authorized adapter in a supported isolated environment. See [Execution configuration](execution.md) for the general four-quadrant matrix and external or Podman runner.

For the SDB workflow use the documented `runtime_workflow.py` phases. The reviewed build recipe is a local JSON object with `sources` (paths), `sdk` (by alias), `steps` and `probes`. Each SDK includes `host`, `sysroot`, `startfiles`, `lock`, `lock_sha256`, `label` and `compiler_sha256` keyed by driver path. Each build step uses `sdk`, `driver`, `flags`, `out` and optionally `expected_returncode` with `stderr_contains` for a declared link failure. In the build namespace sources are under `/work/src`, outputs under `/work/out` and the target sysroot is `/sysroot`. Each probe uses `artifact_id`, a `files` mapping from local bundle leaf to step output, and `runtime_expectation` with `exit_code`, `stdout` and `stderr`. The executable leaf is `probe`. Optional `outcome` supports `exit`, `loader-error` and `timeout`.

```bash
python3 "$SKILL/scripts/runtime_workflow.py" build --config ./build-config.json --output ./frozen
python3 "$SKILL/scripts/runtime_workflow.py" run --config ./runtime-config.json --output ./runtime-plan
python3 "$SKILL/scripts/runtime_workflow.py" run --admit --config ./runtime-config.json --output ./admission
python3 "$SKILL/scripts/runtime_workflow.py" run --execute --config ./runtime-config.json --output ./runtime
python3 "$SKILL/scripts/runtime_workflow.py" report --config ./report-config.json --output ./unified
```

An [example offline plan](../examples/runtime-workflow.json) shows `runs[].manifest`, independently fixed `manifest_sha256`, `bundle`, `enrollment` and `artifacts`. Repetitions and required/optional policy can be specified per artifact. Before using a reviewed bundle, obtain its digest and the target identities through independent review. Use a pre-existing SDB connection to a specifically authorized non-root device. The enrollment carries `sdb_serial` (explicit IPv4 and port), `scope`, `image_family`, `build_id`, `cpu_serial_sha256` and `provider_sha256`. Provider pins include `ld-linux.so.3`, `libc.so.6`, `libgcc_s.so.1`, `libm.so.6` and `libstdc++.so.6`, plus needed supported optional libraries. For execution, enrollment `authorization` needs `execute: true`, the original artifact SHA256 map under `artifact_sha256`, `manifest_sha256`, and `target_sha256` computed by `compat.probe_bundle.target_pin` against the independently reviewed enrollment. Plan-only and read-only admission can use `execute: false`. A pinned `environment_id` binds the current admission on re-use.

Exact `binding_contracts` entries contain `consumer`, `provider`, `symbol`, `version` (or null) and `provider_sha256`. Use `bundle:probe` for the executable, `bundle:<leaf>` for a companion DSO and an admitted absolute library path for a system endpoint. Legacy `binding_symbols` carries name-only evidence. Loader version checking and actual binding are separate observations.

Every planned attempt slot appears in `runtime-expected-plan.json`. Report configuration may include `static_report` (`directory` and `scope`), `build_reports` and `runtime_reports` (paths), and independently pinned `expected_runtime_plan` and `reviewed_runtime_attempts` (each with `path`, `sha256`). The latter uses schema `tizen-compat-runtime-reviewed-attempts/v1` and maps receipt SHA256 to `test_id` and `review_basis` in its `attempts` object. Optional `legacy` marks reviewed old records and `eligible: false` keeps a historical attempt without final credit. Use `final_attempts` to map a Test ID to its explicitly selected reviewed receipt digest. Unreviewed imports remain visible without verification credit.

Headed observations preserve their own Scope, target identity, behavior and cleanup evidence. Formal product Runtime needs matched image identities, native references and independent trusted cleanup supervision.
## Resource budgets and runtime families

With `performance` in `analysis.modes`, the report compares static
ELF file, load-segment and section sizes by scope. It also provides
object, package, directory and known partition detail. File-backed
bytes and static load memory are separate measures. A missing
historical measurement appears as `not recorded` in the human reports
and CSV and as null in JSON.

```yaml
resource:
  ci_gate: false
  min_delta_bytes: 4096
  top_n: 20
  budgets:
    object_growth_percent: 15
    total_growth_percent: 10
```

Budgets start unset. `resource.ci_gate: true` makes a measured budget
failure fail CI with exit 1. Keep the default for advisory budgets.
Legacy `performance.enabled: true` maps `performance.tolerance_percent`
to the object budget when that budget is unspecified and adds a
deprecation notice to `collection.log`. Use `--exclude performance`
to omit resource reporting and budgeting.

`compiler-runtime.csv` groups observed DT_NEEDED entries and reports
transitions for complete paired objects. Read the closure totals
to distinguish direct inventory from verified dependency closure.
Mixed-family Findings identify evidence for further runtime review.
RPM header changes report weak dependencies and script or trigger
fingerprints. Read the original RPM evidence when reviewing a script.


## 1.9.0 validated scope and limitations (historical; not the current candidate)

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

### VDFS product-data scope in 1.9.0 (historical)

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


### Cheap-phase deadline and structural coverage

When `analysis_phases.PHASE1_CHEAP.remaining_seconds` is zero, some objects'
structural conclusions may be PARTIAL with `ANALYSIS_STAGE_TIMEOUT`. Inspect
the corresponding per-object coverage gaps; an unmeasured structure is not a
compatible structure. The local development scheduler collects both sides'
structure, relocations, symtab and build evidence before interface/DWARF work
and applies deadline disposition to both members of a pair. Later slow
interface collection does not retroactively invalidate accepted structural
evidence. Existing resource limits and compatibility rules are unchanged.


## Candidate opt-in: VDFS content-only xattr suppression

This candidate option is disabled by default and only accepts `"xattr_restore": "suppress"` in the trusted `vdfs` format specification. Other formats reject the field. Existing extraction without the field retains its previous behavior; EROFS defaults and the validation kit are unchanged. PM-confirmed rc3 native `/opt` extraction on both sides is accepted for content-only suppression, with EXTRACTED_WITH_METADATA_LOSS and exact NON_DIRECTORY_PATHS listing matches. This route is Available; host fixtures alone do not establish native or Runtime support.

Use this only when a reviewed VDFS extractor aborts while trying to restore metadata that an unprivileged sandbox cannot set. The sandbox supplies a sealed, in-memory classic BPF filter to Bubblewrap `--seccomp FD` for the **extraction invocation only**. Version probing and listing receive no filter. The filter checks the admitted host ELF architecture, kills architecture mismatch and x32 syscall numbers, and returns success without executing `setxattr`, `lsetxattr`, `fsetxattr` or `setxattrat`. Every other syscall retains its existing sandbox behavior. Reviewed maps cover ELF64 little-endian x86-64 and AArch64; unsupported machines, unavailable sealed FDs or missing Bubblewrap seccomp support fail closed with `EXTRACTOR_SECCOMP_UNAVAILABLE`. The real host integration was verified on x86-64; AArch64 has filter-interpreter coverage only.

Suppression affects all xattr names, including user attributes. No xattr syscall count can be measured by this filter, so no suppressed-call count is reported. A successful result is `EXTRACTED_WITH_METADATA_LOSS` with `metadata_loss.xattr_restore: SUPPRESSED_BY_SANDBOX`. Xattrs, SMACK, ACL and file capabilities are `NOT_RESTORED` throughout assembly, system-only views, resume, manifests, native-validator output and run-summary. An input-scope declaration cannot override this loss. Known restore-error counts from a different, non-suppressed partition remain separate under `observed_restore_errors` when the losses are combined. Host ownership is not original ownership; VDFS UID/GID remain unavailable.

Admission is stricter with suppression: listing must be COMPLETE and include file and folder counts. VDFS_VOLUME_SUMMARY tries exact REGULAR_PATHS, then exact NON_DIRECTORY_PATHS (regular files plus all symlinks, including symlinks to directories); a unique-inode-only match is never sufficient. Legacy listing formats retain their regular-path count contract. Folders must match exactly with or without the extracted root, and bytes must match when provided. The receipt records count_basis_matched and folder_count_rule. JSON listings can supply `files`, `bytes` and `folders`; vendor `vdfs-info` volume summaries supply file/folder counts without inventing bytes. Exit code must be zero and there must be no `[VDFS-ERROR]` line, including known metadata errors. Existing timeout, output-cap, byte/entry, cleanup and input/program hash checks remain unchanged. No root privilege, namespace-map adjustment or `-g` option is needed or allowed by this mode.

The `formats` object **replaces the complete default format map**; it is not merged with auto-discovered entries. Include every format needed by the selected partition set. Program paths are relative to the actual trusted bootstrap and must match its files: use `"program": "/usr/sbin/fsck.erofs"` when that is where its EROFS tool resides; use `/usr/bin/fsck.erofs` only if that path exists in that bootstrap. The example below uses the `/usr/sbin/` layout. This documentation does not change extractor discovery or executable behavior.

Example for `vd_validate.py --preparation-config`: program paths below are relative to the separately supplied trusted bootstrap. Verify those programs and their supported arguments first. If its listing utility is named `vdfs-info`, select that reviewed program instead of `info.vdfs`; the parser name remains `vdfs-info`.

```json
{
  "formats": {
    "erofs": {
      "program": "/usr/sbin/fsck.erofs",
      "args": [
        "--extract={output}",
        "{input}"
      ],
      "preserves_mode": true
    },
    "vdfs": {
      "program": "/usr/bin/unpack.vdfs",
      "args": [
        "-o",
        "{output}",
        "{input}"
      ],
      "version_args": [],
      "preserves_mode": false,
      "xattr_restore": "suppress",
      "listing": {
        "program": "/usr/bin/info.vdfs",
        "args": [
          "{input}"
        ],
        "parser": "vdfs-info"
      }
    }
  }
}
```

For `prepare_image.py --config`, use the same `formats` object under `preparation.trusted_extractor`, together with `enabled: true` and the bootstrap `root`; keep the usual explicit system partition/layout settings. The native validator accepts this example's top-level `formats` directly. Existing empty version arguments remain an informational usage/version probe.

These results permit static analysis of extracted **content only**. They do not establish security-label, access-control, privilege, loader-context or runtime compatibility. All such conclusions require independent original metadata and authorized runtime evidence. The original image is never modified.

### Candidate namespace DAC admission

Only opted-in VDFS suppressed EXTRACTION retains CAP_DAC_OVERRIDE in the existing user namespace, following cap-drop ALL with cap-add CAP_DAC_OVERRIDE. There is no UID override or mapping change. Version probes, listings and non-suppressed calls still drop all capabilities. A bounded reviewed host probe must demonstrate CapEff 2, no other capability bits, NoNewPrivs 1, creation below its own 0644 directory, read-only-write denial with EROFS and VERIFIED process cleanup; otherwise EXTRACTOR_CAPABILITY_UNAVAILABLE refuses extraction. The receipt records retained_capabilities and the capability_admission observation. After cleanup, only that newly created probe directory is restored to 0700 for host canary readback.

VDFS preserves_mode remains false. This capability permits content extraction in private directories; it does not establish original file modes, ownership, security labels or Runtime compatibility. Live host scans cannot traverse some extracted directories and record EXTRACTOR_ENTRY_UNREADABLE instead of measuring hidden content. Hidden descendants are outside live byte/entry totals; final private owner-access normalization and a full inventory enforce the original limits before acceptance. Disk reserve, clean exit, complete matched listing, immutable inputs, output limits and cleanup remain required. The PM-confirmed native rc3 suppression route passed extraction and exact listing matching on both sides. Assembly is supported with explicit operator layout; original SR TAR/EXT native validation remains NOT_EXECUTED, and security/Runtime fidelity remains unverified.

## Unsupported EROFS feature recovery

EROFS_FEATURE_UNSUPPORTED keeps the unknown-feature guard closed. A matching, reviewed host fsck.erofs from the same trusted bootstrap can be explicitly selected; this is not permission to ignore feature bits or execute image programs. For the native validator, save this complete preparation override as preparation.json and pass `vd_validate.py --preparation-config preparation.json` together with the already required input/bootstrap/work arguments:

```json
{
  "formats": {
    "erofs": {
      "program": "/usr/sbin/fsck.erofs",
      "args": ["--extract={output}", "{input}"],
      "version_args": ["--version"],
      "preserves_mode": true
    }
  }
}
```

The formats map replaces defaults, so include every selected format; use /usr/bin/fsck.erofs instead only if that is its real path in the bootstrap. With prepare_image.py --config, put this formats object under preparation.trusted_extractor, add enabled=true and set root to the absolute authorized bootstrap directory. All existing listing, input identity, time, output, storage and cleanup gates remain required. Extra device requirements remain blocked; a different build's tool or Rootfs is not an equivalent input.

## Explicit repository transport policy

HTTP is disabled by default. Configure an exact lowercase host allowlist at runtime under `snapshot.http_allowed_hosts`; snapshot discovery and repository acquisition share it. Keep `snapshot.allowed_hosts` for verified HTTPS. HTTPS redirects to HTTP are refused, and every redirect must remain on the configured host boundary. Tests use loopback only; the following local example authorizes no external host:

```json
{"snapshot":{"http_allowed_hosts":["localhost"]},"rpm_repository":{"public_keys":[]}}
```

Point a workflow baseline/candidate at a repository URL and set its `engine_config` to the policy file. Supported repositories have `repodata/repomd.xml`, SHA256-verified primary metadata and relative RPM locations such as `packages/armv7l/` and `packages/noarch/`; repository roots that themselves end in `packages/` are supported. Missing repodata there may resolve at its parent on the same admitted host. Acquisition verifies every RPM checksum and resumes bounded partial downloads with the existing snapshot limits. With local public keys, signatures are checked against a private RPM database without installation or scriptlets. The report records HTTP_UNVERIFIED: byte integrity is not source authentication. No unknown host or TLS downgrade is implicitly trusted.

## Dependency-change counters

DT_NEEDED changes keep the existing Finding ID, UNKNOWN status and DT_NEEDED_CHANGED reason. New needed_added and needed_removed fields distinguish directed set differences; dt-needed-changes.csv carries both and run-summary.needed_changes counts objects plus added/removed entries. Entry counts can exceed object counts; reordering alone has two empty directional sets and remains an existing change observation. These counters do not claim installed-provider or runtime availability.

## Sanitizer observations and triage outputs

The opening report identifies observed sanitizer runtime dependencies and dynamic import/export prefixes per side. Absence is NOT_OBSERVED, not proof of an unsanitized build. sanitizer-symbols.csv groups the evidence separately. When instrumentation evidence is present, size differences are marked NOT_DIRECTLY_COMPARABLE: use a matching build configuration for an attributable size comparison. This presentation does not automatically change compatibility grading or resource gates.

confirmed-risk.csv selects INCOMPATIBLE findings with existing observed baseline-importer evidence; this is not proof of runtime binding. findings-incompatible.csv and findings-unknown.csv preserve the main CSV cells. report.high_risk_findings controls the compact preview (default 5, maximum 200). status exposes phase job counts and budgets; run.log records stage switches. Attempted jobs and final receipt exit codes must be read separately from evidence completeness. An absent RPM database can be supplemented with a repository from the same build, whose available set does not establish installed packages.

## TAR member selection and standard EXT preparation

For a flashing TAR with several recognized payloads, select one exact relative member in the engine configuration:

```json
{"preparation":{"tar_member":"parts/system.img"}}
```

The member must have a recognized byte signature; a suffix does not establish its format. platform_partition retains its GPT partition role; tar_member selects the TAR layer. With no member configured, one unique EXT payload named rootfs.img is selected with selection DEFAULT_ROLE. A single remaining recognized payload is accepted as UNIQUE_PAYLOAD. Other multiple-payload cases stay FLASH_PAYLOAD_AMBIGUOUS and identify selectable members plus the config field. Ordinary Rootfs TAR inputs retain their processing.

Standard EXT preparation uses trusted host bwrap, debugfs and e2fsck with a read-only image, no installation, no mounting and no image-program execution. It enumerates debugfs paths/types/file sizes independently before extraction and requires an exact extracted inventory match. Existing byte/file/time/output/storage, cleanup and source/tool hash guards remain required. Missing tools or unmatched inventories fail closed. Ownership is NOT_RESTORED; security attributes and unsupported metadata receive no fidelity credit. The standard EXT4 host fixture is tested; this does not assert validation of a particular vendor image. Resume identity pins the EXT and shared sandbox implementation.

Progress identifies structural object pairs, content groups, verified archives or batch pairs according to the stage. A stage without a known total or existing aggregate budget shows null; per-tool/download limits still apply. Attempted jobs and verified evidence coverage are separate.

## Empty installed RPM query

A successful query returning no header records is EMPTY / RPM_DATABASE_EMPTY, with returned_records 0 but installed_count unavailable. Query execution alone does not prove an installed-empty image or complete package ownership. The package check stays incomplete and provides the same-build repository hint; available archives are not installation proof. Nonempty installed database queries keep their existing behavior. Recorded old manifests are reused as recorded evidence, not queried again; recollect a historical zero-count database to obtain the new receipt.

### System-root selection and explicit layout provenance

A root selected by `system_partition` is `SYSTEM_ROOT_SELECTED`, with `selection_basis=SYSTEM_PARTITION_CONFIG`. A root inferred from the explicit `/` mapping records `PARTITION_LAYOUT_ROOT`; explicitly mapped partitions, including a mapped root, remain `OPERATOR_DECLARED` with the original layout-file and mapping digests. `operator_declared_mounts` counts only explicit layout entries. Root selection alone is not proof of an image mount configuration. Assembly records, resume and collected report provenance retain the distinction.


## HTTP repository roots and early failure checks

A workflow baseline/candidate may point directly at a repository or at its snapshot root. Set the exact HTTP hosts in the runtime `snapshot.http_allowed_hosts` list (empty by default), and optionally set `rpm_repository.discovery_arch`, for example `armv7l`. Keep verified HTTPS hosts in `snapshot.allowed_hosts`. Both addresses are validated before any request; both repomd and primary inventories, checksums and existing package/byte limits must pass before either side downloads an RPM.

Direct and parent repodata are tried first, including the existing `/packages/` fallback. A snapshot root can discover exactly one `repos/<repo>/<arch>/packages/` repository; multiple repositories or architectures require an exact direct URL or an explicit architecture selection that leaves one root. Discovery follows only same-origin relative child directories, at most three levels and 64 entries per listing, within the existing metadata-byte limit. Debug/debuginfo entries and discovery redirects are not followed. No broad host search is performed. Provenance records `discovered`, `selected_relative_path` and the selected architecture.

Repository URL components accept an original literal colon after the first character (project-style names). Encoded components, traversal, separators, userinfo, query and fragment are rejected. Metadata `location href` values still reject every colon. Cache names, resumed downloads, package checksums, configured-key signature verification and the HTTPS downgrade prohibition are unchanged. HTTP_UNVERIFIED proves neither source authentication nor installed-package identity.

Failed runs finish with `execution_status: FAILED`, a concrete error reason code and a final receipt. Use `status --output DIR` or `summary --output DIR`; URL, HTTP and missing/ambiguous-root failures are shown as REPOSITORY_URL_COMPONENT_REJECTED, REPOSITORY_HTTP_ERROR, REPOSITORY_ROOT_NOT_FOUND or REPOSITORY_ROOT_AMBIGUOUS. A root failure includes the candidate count without echoing addresses. Use a new report directory for a new attempt.

Example runtime policy (loopback illustration only):

```json
{"snapshot":{"http_allowed_hosts":["localhost"]},"rpm_repository":{"public_keys":[],"discovery_arch":"armv7l"}}
```

Example workflow inputs may be `http://localhost/snapshots/old/` and `http://localhost/snapshots/new/`, with `engine_config` pointing at that policy. Supplying these URLs explicitly opts into repository metadata and package acquisition under the existing limits. It does not authorize a search outside those supplied roots or on a different host.
