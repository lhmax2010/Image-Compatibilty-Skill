# Known Limitations

## 1.12.0-dev replacement observations

The replacement probes are additive static candidates. New Findings are UNKNOWN and never enter confirmed-risk. Section absence needs complete paired tables; build-ID loss is informational ABI evidence, independent of the old ignore option. Hash and prelink changes do not establish loader, security or performance behavior. Linker-set candidates need observed start/stop references.

ARM exception-table ratios require recorded contents on both sides; old manifests supply at most size-derived counts and cannot be retroactively decoded. A ten-percentage-point rise is an observation. Stack protection and fortified-call counts are imported-symbol evidence, not complete mitigation coverage.

C++ boundaries and unwind-provider conflicts use conditional ABI/SONAME available-set closures. Actual loaded paths, interposition, namespaces, lazy bindings, static runtimes and erased/indirect standard types remain unverified. Imported time/large-file APIs are mode hints, not proof of macros or public type layouts.

NSS may implement services inside the core runtime without separate modules. Conversion-module includes/binary caches and actual dynamic search are not fully reconstructed. Locale-file presence does not prove usable locale behavior. Missing old text is NOT_EXECUTED; missing path findings require complete image inventory.

Debug producer strings may omit flags or mix translation units: omitted switches are unknown, and missing producer evidence is NOT_EXECUTED. Image kernel configuration and module comments do not identify a booted kernel or prove CFI interoperability. Compressed modules and missing/mixed compiler evidence remain outside this static observation.

Configured toolchain labels and `changes` are operator declarations, never measured causal attribution. Both report modes list unverified related checks. No target programs are executed.

## 1.11.0 release scope and outstanding prerequisites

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

## Additional and historical limitations

- RPM header comparisons cover dependency and script metadata. Package transactions are out of scope. Static file, section and segment sizes describe artifact resources. Runtime memory use and boot time are out of scope.

- ELF and RPM coverage depends on available collectors, debug/public headers and input completeness. Loader environment, application scope and security or kernel behavior can remain UNKNOWN. A matching symbol list is insufficient for complete ABI proof.
- Private filesystems such as VDFS require a trusted external extractor. Some flashing formats and incomplete extraction only support inspection or partial evidence. The Skill does not flash, mount or run input image code.
- Linux Python is the verified platform. Native Windows is outside scope. WSL or remote Linux provides the CLI environment.
- SDK and SDB are optional and require pre-existing trusted SDK inputs, authorized devices and scoped execution. LLVM headed is a functional reference. The original private DSO `dlopen` case was blocked by that Loader, and libc++ lacked runtime dependencies.
- VD headed native/reference and cross-image verification, the formal headless matrix (0/8), and an independent trusted target supervisor are pending. Product compatibility certification remains UNKNOWN.
- Real SR full-size enhanced SQLite acceptance is pending. Small synthetic indexes and read-only queries are within the verified scope.
- RPM reports cover available archives and observed ELF contracts. Installed loader/provider selection, completeness of a product image, and behavior still require matched Rootfs or Runtime evidence. The v1.5.2 real ARMv7 test used synthetic RPMs and matching local SR SDKs. The actual VD RPM repositories remain to be validated on an authorized workstation.
- Standard EROFS execution needs compatible local erofs-utils, Bubblewrap, and tar. Vendor-specific EROFS features in VD images remain unverified and requires a matching trusted vendor adapter with the feature/algorithm attestations and any companion inputs, or a same-build replacement.
- Company Agent execution and separate real user accounts remain rollout gates. The offline controller has been exercised in parallel with two clean installs and two HOME directories under one unprivileged UID. Whole-job production resource ceilings require OS isolation and quotas. [Production readiness](docs/production-readiness/PRODUCTION_READINESS.md)

The image available-set scope establishes provider membership within the input.
Search paths, RPATH/RUNPATH ordering, interposition and dynamic loading require
additional evidence. The closure counters describe that scope. Module checks
cover the classic import CRC layout. Missing or unsupported sections leave a
measurement gap.

## Candidate VDFS content-only extraction

Opt-in trusted VDFS `xattr_restore: suppress` can avoid metadata-restore aborts by suppressing all four xattr-setting syscall forms in the extraction sandbox. PM-confirmed native rc3 `/opt` extraction passed on both sides as EXTRACTED_WITH_METADATA_LOSS using NON_DIRECTORY_PATHS. This explicit content-only route is Available; assembled-image archives await rc1 native validation. Success requires exit zero, no VDFS error lines, COMPLETE matched exact regular/non-directory-path and folder listing and all existing guards. Xattrs, SMACK, ACL and file capabilities are NOT_RESTORED; suppressed calls are uncounted. This is for static content analysis only and supplies no security or runtime compatibility conclusion. The real bwrap fixture was verified on x86-64; the AArch64 map has interpreter tests only. Unsupported machines or missing seccomp/sealed-FD support fail closed. See the development option in USER_GUIDE.

During suppressed extraction, the host live inventory cannot count content behind directories it cannot traverse (for example a mode-0644 directory). It records EXTRACTOR_ENTRY_UNREADABLE observations rather than treating hidden content as measured. Live counters retain the peak entry-error observations per scan separately for rootfs and work, not a total of unique files across polls. Such hidden content is outside live byte/entry totals until the final private-tree access normalization and full inventory. Those final scans retain the original byte/entry limits and reject oversized output. A live scan is not proof that the full output is within bounds; the disk reserve, cleanup, final listing and immutable-input checks remain required.

## Provider identity and embedded definitions

ARM identity gaps never establish provider satisfaction or a SONAME fallback pair. Static C++ runtime and unwinder recognition uses observed public definitions only; generic ABI helpers do not prove a unique family. Namespace definitions may be template instantiations, while stripped or hidden definitions may be missed. Changes remain UNKNOWN and do not enter confirmed risk.
