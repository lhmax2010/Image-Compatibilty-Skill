# User Guide

Current release family: 1.12.0 (development). See VERSION in the Skill for the exact release identifier.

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

The complete [v1.11.0 User Guide](.agents/skills/tizen-image-compatibility/references/USER_GUIDE.md) ships inside the Skill directory at `references/USER_GUIDE.md`. It covers project and user Cline installations, CLI configuration, report browsing and querying, Impact, History, optional SDK builds, SDB authorization, exact binding and expected-test reconciliation.

Use the [Quick Start](QUICK_START.md) for an independent CLI install or follow the [Cline installation steps](.agents/skills/tizen-image-compatibility/references/USER_GUIDE.md#install-for-cline-or-use-the-cli).

The v1.6 [resource and runtime report guide](.agents/skills/tizen-image-compatibility/references/USER_GUIDE.md#resource-budgets-and-runtime-families)
describes resource CI, RPM header changes and compiler-runtime closure coverage.

### Images without loader configuration

For a static image comparison, read `statistics.requirements` in
`run-summary.json`. The `IMAGE_AVAILABLE_SET` scope compares baseline consumer
requirements against the observed ELF providers in each input. The `by_kind`
counters include satisfied, failed and unknown requirements. Use
`requirement-findings.csv` for individual changes and the per-side closure
counters in `compiler_runtime_summary` for mixed-runtime observations.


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

Admission is stricter with suppression: listing must be COMPLETE and include file and folder counts. VDFS_VOLUME_SUMMARY tries exact REGULAR_PATHS, then exact NON_DIRECTORY_PATHS (regular files plus all symlinks, including symlinks to directories); a unique-inode-only match is never sufficient. Only the non-strict vendor-summary path additionally permits NON_DIRECTORY_UNIQUE_INODES; all three bases are not available under strict suppression. Legacy listing formats retain their regular-path count contract. Folders must match exactly with or without the extracted root, and bytes must match when provided. The receipt records count_basis_matched and folder_count_rule. JSON listings can supply `files`, `bytes` and `folders`; vendor `vdfs-info` volume summaries supply file/folder counts without inventing bytes. Exit code must be zero and there must be no `[VDFS-ERROR]` line, including known metadata errors. Existing timeout, output-cap, byte/entry, cleanup and input/program hash checks remain unchanged. No root privilege, namespace-map adjustment or `-g` option is needed or allowed by this mode.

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
