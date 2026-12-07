# Candidate rc2 package acceptance

Build commit 03aa9c9e352988b4c2cb0b08d787bf11c87e7d58. Two independent builds are byte-identical: SHA256 a34228f35b17aca4d7f0bd3d8da3671aee02fa6d1ab9c1d89be1974cf8211904, 552750 bytes. All 186 internal checksums and 86 script blobs pass independent verification. Both builds passed ordinary 544-test suites (531 PASS, 13 SKIP) and minimal-PATH 544-test suites (526 PASS, 18 SKIP), zero failures/errors. Additional real host LLVM suite: 544 run, 531 PASS, 13 SKIP. Fixed source: 559 run, 546 PASS, 13 SKIP. Ten builder controls, all nine demos, Markdown cleanliness on ten reports, anchors and publication guards pass.

See [rc2 acceptance](../../work-packages/WP-15/RC2_ACCEPTANCE.md) for scope, cases and remaining native verification. The PM-approved no-g VDFS default retains unavailable UID/GID; no vendor/Runtime certification is claimed. The prior rc1 archive and accepted 1.7.0 fallback remain unchanged. Final 1.8.0 is not authorized.
