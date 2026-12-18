# B6 local host acceptance

PASS for the scoped implementation at `d5c095e4247719363d4f280f599f3cfaf5c2888a`. The separate B1-W5 acceptance is `f955cbdc33d6460b43bcf2e16a9838838c65dfc6`. VERSION remains `1.10.0-dev`; no rc package or push was made. Native vendor validation remains the PM's follow-up, so VDFS `/opt` stays Preview.

`formats.vdfs.xattr_restore: suppress` is the only opt-in value. Missing field leaves the prior path unchanged; other formats reject the field. Configuration is included in assembly plan identity, the admitted extraction receipt carries the field and filter hash, and changing it invalidates resume. The implementation hash includes the filter module only for opted-in plans.

| ELF machine / audit architecture | setxattr | lsetxattr | fsetxattr | setxattrat |
| --- | ---: | ---: | ---: | ---: |
| ELF64 LE x86-64 (62), 0xc000003e | 188 | 189 | 190 | 463 |
| ELF64 LE AArch64 (183), 0xc00000b7 | 5 | 6 | 7 | 463 |

The pure Python filter contains 15 classic BPF instructions (120 bytes). Architecture mismatch and the x32 syscall bit kill the process. The four listed setters return `SECCOMP_RET_ERRNO | 0` without executing; remaining calls return ALLOW. A sealed memfd is passed only to the extraction bwrap invocation via the one explicit inherited FD, and closed after capture/cleanup. Version and listing invocations do not receive it. Unsupported machine/class, missing seccomp support, unverified help-probe cleanup or unavailable sealed FD produce `EXTRACTOR_SECCOMP_UNAVAILABLE`. Real enforcement was verified on x86-64; AArch64 has interpreter coverage only.

Suppressed extraction requires a COMPLETE listing including file/folder counters, exact REGULAR_PATHS and folder counts (root included or excluded), matching bytes when provided, exit zero and no VDFS error line. Existing capture/deadline, live size/entry, source/program identity and VERIFIED-cleanup gates remain. Failure codes retain `EXTRACTOR_LISTING_UNVERIFIED`, `EXTRACTOR_LISTING_MISMATCH`, `TRUSTED_EXTRACTION_FAILED`, `TOOL_TIMEOUT`, `INPUT_CHANGED` and the existing resource codes. Neither a symlink/inode-only match nor known metadata errors can admit this mode.

Success is EXTRACTED_WITH_METADATA_LOSS with `xattr_restore: SUPPRESSED_BY_SANDBOX`. No suppressed-call count is invented. Xattrs, SMACK, ACL and file capabilities stay NOT_RESTORED, even if a caller declares security completeness. Known errors from non-suppressed partitions are kept separately as observed_restore_errors. The marker is verified through assembly, system-only views, hash-checked resume, collection manifests, native-validator output, run-summary and its count-only projection. It does not establish security or runtime compatibility.

## Tests and retained evidence

The new pre-fix tests fail before implementation. The completed direct suite has 18 PASS, 0 SKIP, 0 failures/errors. The final full source suite has 968 tests in both modes: normal 953 PASS / 15 SKIP (90.156 seconds); optional-tool-restricted 945 PASS / 23 SKIP (87.795 seconds), 0 failures/errors. This is 18 tests above the B1 acceptance baseline of 950. Two real host integration cases pass in normal mode; in restricted mode they have the named B6_HOST_GCC_OR_BWRAP_UNAVAILABLE skip. Exact named skip counts are in B6_ACCEPTANCE.json. No target binary executes.

The reviewed host C fixture builds directories and attempts both security.SMACK64 and system.posix_acl_access setters, exercising all four syscall forms. Without suppression it exits 255 and writes zero regular files. With suppression it exits zero and writes three files; the five directories match the listing's four excluding root. Raw error output is empty, cleanup is VERIFIED, xattrs are absent, and original image/program hashes are unchanged. A separate retained reproduction under `.local-work/wp17-b6/evidence/real-suppress/` preserves the host source, host binary, bounded raw outputs and both receipts. It does not use a vendor extractor or image.

Controls cover malformed/unsupported configuration, unchanged default VDFS/EROFS/SquashFS execution path, exact FD transport and closure, BPF interpretation, arch/x32 refusal, listing absence/count/byte failures, nonzero exit, stdout/stderr VDFS errors, timeout, output cap, cleanup failure, source/program changes, missing seccomp/memfd, legacy/mixed loss rollups, both user entry points and resume identity. Default argument and metadata shapes are preserved. The final source snapshot matches the implementation files byte-for-byte. Compileall, whitespace and publication checks pass; DEFAULTS AST and all six kit shell files are unchanged.

The full preparation example is [vdfs-suppress-preparation.json](vdfs-suppress-preparation.json), SHA-256 `fe9deb52fe5a62be8a279ea5058c4c7f8343c7febef7dbb2057afa92c1c784b1` (564 bytes). It uses default EROFS arguments, `/usr/bin/unpack.vdfs -o {output} {input}`, and `/usr/bin/info.vdfs` with parser `vdfs-info`. The USER_GUIDE explains the full-engine wrapper for prepare_image and the direct formats object for vd_validate.

All outputs, caches, temporary directories and backups are workspace-local. Full-suite host filesystems are read-only outside the task work bind; direct fixture commands use the task TMPDIR/cache paths. No device contact, target execution, root configuration, namespace mapping change, limit increase, kit change or release build occurred. The accepted backup's refs/index/bundle agree at the implementation commit.

## Process deviations

Syscall-map verification used a read-only public GitHub raw-source retrieval instead of the owner's Git-only interaction path. No content was uploaded and no GitHub API was called; subsequent verification used local files. This deviation is recorded rather than described as compliant.

The first post-implementation backup overlapped commit completion. Its stronger consistency check rejected that snapshot, which remains local for audit. A replacement was created after completion and verified against refs, index and HEAD. No source or historical evidence was discarded.

There is no implementation STOP or additional PM design decision. Native VDFS acceptance is still pending ClineSR's scoped intranet run; no native support or security/runtime PASS is claimed.
