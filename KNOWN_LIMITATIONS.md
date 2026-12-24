# Known Limitations

- RPM header comparisons cover dependency and script metadata. Package transactions are out of scope. Static file, section and segment sizes describe artifact resources. Runtime memory use and boot time are out of scope.

- ELF and RPM coverage depends on available collectors, debug/public headers and input completeness. Loader environment, application scope and security or kernel behavior can remain UNKNOWN. A matching symbol list is insufficient for complete ABI proof.
- Private filesystems such as VDFS require a trusted external extractor. Some flashing formats and incomplete extraction only support inspection or partial evidence. The Skill does not flash, mount or run input image code.
- Linux Python is the verified platform. Native Windows is outside scope. WSL or remote Linux provides the CLI environment.
- SDK and SDB are optional and require pre-existing trusted SDK inputs, authorized devices and scoped execution. LLVM headed is a functional reference. The original private DSO `dlopen` case was blocked by that Loader, and libc++ lacked runtime dependencies.
- VD headed native/reference and cross-image verification, the formal headless matrix (0/8), and an independent trusted target supervisor are pending. Product compatibility certification remains UNKNOWN.
- Real SR full-size enhanced SQLite acceptance is pending. Small synthetic indexes and read-only queries are within the verified scope.
- RPM reports cover available archives and observed ELF contracts. Installed loader/provider selection, completeness of a product image, and behavior still require matched Rootfs or Runtime evidence. The v1.5.2 real ARMv7 test used synthetic RPMs and matching local SR SDKs. The actual VD RPM repositories remain to be validated on an authorized workstation.
- Standard EROFS execution needs compatible local erofs-utils, Bubblewrap, and tar. Samsung KantSU2e remains unverified and requires a matching trusted vendor adapter with the feature/algorithm attestations and any companion inputs, or a same-build replacement.
- Company Agent execution and separate real user accounts remain rollout gates. The offline controller has been exercised in parallel with two clean installs and two HOME directories under one unprivileged UID. Whole-job production resource ceilings require OS isolation and quotas. [Production readiness](docs/production-readiness/PRODUCTION_READINESS.md)

The image available-set scope establishes provider membership within the input.
Search paths, RPATH/RUNPATH ordering, interposition and dynamic loading require
additional evidence. The closure counters describe that scope. Module checks
cover the classic import CRC layout. Missing or unsupported sections leave a
measurement gap.

## Candidate VDFS content-only extraction

Opt-in trusted VDFS `xattr_restore: suppress` can avoid metadata-restore aborts by suppressing all four xattr-setting syscall forms in the extraction sandbox. PM-confirmed native rc3 `/opt` extraction passed on both sides as EXTRACTED_WITH_METADATA_LOSS using NON_DIRECTORY_PATHS. This explicit content-only route is Available; assembled-image archives await rc1 native validation. Success requires exit zero, no VDFS error lines, COMPLETE matched exact regular/non-directory-path and folder listing and all existing guards. Xattrs, SMACK, ACL and file capabilities are NOT_RESTORED; suppressed calls are uncounted. This is for static content analysis only and supplies no security or runtime compatibility conclusion. The real bwrap fixture was verified on x86-64; the AArch64 map has interpreter tests only. Unsupported machines or missing seccomp/sealed-FD support fail closed. See the development option in USER_GUIDE.

During suppressed extraction, the host live inventory cannot count content behind directories it cannot traverse (for example a mode-0644 directory). It records EXTRACTOR_ENTRY_UNREADABLE observations rather than treating hidden content as measured. Live counters retain the peak entry-error observations per scan separately for rootfs and work, not a total of unique files across polls. Such hidden content is outside live byte/entry totals until the final private-tree access normalization and full inventory. Those final scans retain the original byte/entry limits and reject oversized output. A live scan is not proof that the full output is within bounds; the disk reserve, cleanup, final listing and immutable-input checks remain required.
