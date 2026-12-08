# Authorized rc4 distribution scope

The PM accepts R17/R18 at c5575f391ae634eecfa19382dbd9cbe59cfe5692, including a zero-failure suite on a host without bubblewrap. This is PM-supplied acceptance, not a new local native run.

Build 1.8.0-rc4 now without waiting for R16. Set VERSION, refresh version-bearing guides and the matching validation kit, build the HQ archive twice byte-identically under docs/pm/hq-package/v1.8.0-rc4/, and complete package acceptance including the minimal-PATH suite. Preserve every older archive. Publish only with ordinary main commits and Git push; do not create branches, tags, PRs, Releases, Actions or API operations. Keep all work and backups within the workspace, and never execute target binaries.

Required README and USER_GUIDE feature status:

- VD flashing images: system partition (EROFS) via trusted extractor — Available, validated on the real VD images.
- /opt (VDFS) via trusted extractor — Preview: on these images unpack.vdfs reports errors that an unprivileged sandbox cannot avoid; such a partition is reported FAILED and the comparison falls back to the system partition, with the reason in the report.

The fallback means the native validator's independent system-only report; it does not complete the assembled-image comparison or cover the data partition. No extraction, security or compatibility gate is relaxed. Generic standard-EROFS validation is separate from the matched trusted-vendor route.

R16 remains pending. Its diagnosis/fix is reserved for final 1.8.0; VDFS may become Available only after a successful native result. Do not guess a new classifier rule in rc4 or create a final 1.8.0 version commit. Report commits, tests and package/kit SHA256. This authorization supersedes the previous instruction to defer rc4 packaging until R16 arrived.
