# Candidate rc4 package acceptance

Build commit 981dd457af4726ea5fc043849efca4ceb6421d57. Two independent builds are byte-identical: SHA256 e0a2f9232b6e25232723909b41881cdae85a882545e1c7073906ac43347b51eb, 570717 bytes. All 191 internal checksums, 192 files and 87 shipped script blobs pass independent verification; archive gzip CRC is valid.

Each original unpacked build passes 591 ordinary tests (578 PASS, 13 SKIP) and 591 minimal-PATH tests (572 PASS, 19 SKIP). Actual host LLVM discovery also passes 591 (578 PASS, 13 SKIP). Source: 606 run, 593 PASS, 13 SKIP. All have zero failures/errors. Ten builder controls, nine demos, ten-report Markdown cleanliness, anchors, disclosure guards and original-file immutability pass. Eleven older archives remain unchanged; no package test overlay or target execution occurred.

The actual README and USER_GUIDE distinguish real validated trusted EROFS system extraction from Preview VDFS. Failed required data extraction retains its reason and an independent system-only report; it does not complete assembly. No R16 fix or final 1.8.0 version is included. See [rc4 acceptance](../../work-packages/WP-15/RC4_ACCEPTANCE.md) for skip prerequisites, matching kit digest, native boundaries and reproduction.
