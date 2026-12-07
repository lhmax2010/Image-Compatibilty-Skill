# Candidate rc3 package acceptance

Build commit 9be18c0f16c103fbe5f12682273d75f7437ccde7. Two independent builds are byte-identical: SHA256 ad6056084bee90f86376d4b6ba60eda70bc4335115b4250f83c8e2fe83e672ee, 567312 bytes. All 190 internal checksums and 87 shipped script blobs pass independent verification; the archive contains 191 files and passes gzip CRC.

Both unpacked builds pass 580 ordinary tests (567 PASS, 13 SKIP) and 580 minimal-PATH tests (561 PASS, 19 SKIP), with zero failures/errors. Actual host LLVM availability also passes 580 (567 PASS, 13 SKIP). Fixed source: 595 run, 582 PASS, 13 SKIP. Ten builder controls, all nine demos, Markdown cleanliness on ten reports, anchors and disclosure guards pass. No package test overlay or target execution occurred; all nine previous archives remain unchanged.

See [rc3 acceptance](../../work-packages/WP-15/RC3_ACCEPTANCE.md) for R12–R15, source causes, test names, skip prerequisites, native boundaries and kit identity. This is a local candidate, not final 1.8.0 authorization or vendor/runtime certification. The accepted fallback and historical candidate folders are unchanged.
