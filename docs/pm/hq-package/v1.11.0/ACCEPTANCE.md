# 1.11.0 formal local package acceptance

Fixed build: `a0deba0a2a32358442ad18df3aa919db21dfc238`, based on `9c9478a`. This step changes VERSION, release documents and the sealed package only. Scripts, permanent tests, both kits and the builder are byte-identical to the baseline. No push, tag, release publication, device contact, target execution or download. Historical archives remain unchanged.

## G1–G5

| Gate | Result | Counts and evidence |
|---|---|---|
| G1 source | PASS | 1128 per mode: normal 1113 PASS / 15 SKIP; restricted 1101 PASS / 27 SKIP; zero failures/errors, source read-only and unchanged. |
| G2 checks | PASS | Compileall, whitespace and publication checks. Frozen source/test/kit/builder hashes match. Original privacy scanner/whitelist retained; final staged scan PASS with zero hits. |
| G3 package | PASS | Two independent builds are byte-identical. Each installed suite: 1113 per mode, normal 1098 PASS / 15 SKIP; restricted 1086 PASS / 27 SKIP; zero failures/errors. 334 internal sums and 141 shipped script byte identities pass. Each build runs all 12 demo scenarios twice, two Markdown-clean checks, anchor and disclosure guards. |
| G4 saved-input replay | PASS | 114043 records, 573 INCOMPATIBLE and 91 confirmed-risk. All 70 CSVs and both manifests byte-identical to the accepted pre-release control; complete core ID/status/reason/component sets and protected summary sections unchanged. All 26398 compressed artifacts, 24 plain artifacts, ledger pointer and all 20 JSON–CSV columns independently verified; IDs unique. |
| G5 installed rehearsal | PASS | A fresh installed 12-scenario demo creates a COMPLETE report before summary revision 9 runs. Plan JSON/SHA and report hashes verify. Native revision 8 runs host-only fresh/resume with exits 0/0, both scopes COMPLETE and 100% unique-content export coverage; changed input exits 3 at RESUME_VALIDATION. No target code runs. |

## Archive

- File: `tizen-image-compatibility-1.11.0.tar.gz`.
- SHA-256: `18967baf882d90937aff8801b0df6cfe630f1011e32814f21082cd27bb15df7a`.
- Bytes: 909210; regular files: 335.
- Internal checksum entries: 334; outer checksum entries: 1.
- Independent builds: byte-identical, accepted separately.
- Summary kit revision 9: `6e680e422aab1b9c18044810378571a5ff7286b078d01cdeb5eefb6a2d46f4dd`.
- Native kit revision 8: `289133a2aba87f0fba8766f7d3b612f03b50c76cc3d49ce8b61db9ff3095322c`.

## Support and limits

Supported paths include trusted EXT4/EROFS/VDFS images, declared multi-partition assembly, local RPMs and explicitly allowlisted HTTP repositories/snapshot roots. Multiple architectures require rpm_repository.discovery_arch. Of 114 requirements, 105 have implementation mappings (99 PARTIAL, six OPTIONAL); A/B remain PARTIAL and nine C/D release validations remain NOT_EXECUTED with individual missing prerequisites in the guides and matrix. These counts do not certify 105 complete requirements.

HTTP intranet use is owner-reported; local acceptance is loopback only. Repository checksums prove integrity, not source authentication. Missing keys mean signatures are not checked. A continuously slow sender can exceed the total-download time check. No timeout fix or new external validation is included.

VDFS metadata is lost; content extraction is not security-label or Runtime proof. VD layout is OPERATOR_DECLARED, not image-proven; SYSTEM_ROOT_SELECTED is separate. This delivery runs neither device nor sanitizer programs. Original SR TAR/EXT native validation remains NOT_EXECUTED because matching originals are unavailable. Manifest reuse does not rerun DWARF: omitted prior per-object UNKNOWNs remain unverified, with DIMENSION_NOT_EXECUTED retained. G4 is reuse-to-reuse, not fresh extraction.

Raw evidence and verified backups stay workspace-local. No functional-code, test, kit, scanner, whitelist, blocking condition or resource-limit change. Final privacy/publication/whitespace checks and package checksum verification are recorded before the local seal commit.

Final precommit privacy/publication/whitespace checks PASS: 117 changed paths, 2524 private native tokens checked, zero hits. Scanner rules and whitelist unchanged. Both package and installed checksum sets verify; frozen source/test/kit/builder identities match.
