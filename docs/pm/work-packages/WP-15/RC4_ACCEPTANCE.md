# 1.8.0-rc4 distribution acceptance

LOCAL DISTRIBUTION PASS. The PM accepts R17/R18 at c5575f391ae634eecfa19382dbd9cbe59cfe5692 and reports a zero-failure suite without bubblewrap. The new instruction authorizes rc4 now, superseding the previous wait for R16. Final 1.8.0 and any guessed R16 rule are outside this task.

| Step | Commit |
| --- | --- |
| Acceptance and scope backup | 1aabd6f2e5f0282a39ca03d77d953bc45ea02e5e |
| Version, kit, feature wording and fixed build | 981dd457af4726ea5fc043849efca4ceb6421d57 |

No detector or extractor-classifier code changed from the accepted baseline. The only script change is the matching kit comment; executable wrapper logic is identical. VERSION, Skill/guide titles, changelog and release notes now identify 1.8.0-rc4. The immutable older archives remain tied to their own build commits.

## Candidate identity

- Archive SHA256: **e0a2f9232b6e25232723909b41881cdae85a882545e1c7073906ac43347b51eb**.
- Size: **570,717 bytes**; two independent builds are byte-identical.
- Inventory: 192 files, 191 internal checksums, 87 scripts equal byte-for-byte to the fixed Git blobs.
- Kit SHA256: **eac983ecdc97ee32f38fea15bd4e550d40a76d3ff039dec640ffc6ed482c573d**. The PM and shipped copies are byte-identical, mode 0755. Use the matching rc4 engine.
- Distribution gzip CRC, all checksums, anchors and disclosure/IP/work-package guards pass.

See [archive/checksum](../../hq-package/v1.8.0-rc4/), [kit](../../clinesr/wp15_vd_validate.sh), [scope](RC4_SCOPE.md) and [machine receipt](RC4_VALIDATION.json).

## Measured checks

| Environment | Run | PASS | SKIP | Failures / errors |
| --- | ---: | ---: | ---: | ---: |
| Fixed source in isolated host filesystem/network | 606 | 593 | 13 | 0 / 0 |
| Build A, original unpacked package | 591 | 578 | 13 | 0 / 0 |
| Build A, PATH omitting bubblewrap and LLVM demanglers | 591 | 572 | 19 | 0 / 0 |
| Build B, original unpacked package | 591 | 578 | 13 | 0 / 0 |
| Build B, PATH omitting bubblewrap and LLVM demanglers | 591 | 572 | 19 | 0 / 0 |
| Original package with actual host LLVM decoder discovery | 591 | 578 | 13 | 0 / 0 |
| Builder controls | 10 | 10 | 0 | 0 / 0 |

Each build passes all nine demo scenarios and T-MARKDOWN-CLEAN on ten reports. The original unpacked package is tested without overlays. Its bytes and all 627 copied source files remain unchanged. All eleven older tracked HQ archives remain unchanged. Compileall, shell syntax, publication and whitespace pass. Source wall time: 53.53 seconds; time-command peak RSS: 159,120 KiB. Local source Python is 3.12.3; these are not invented server measurements.

The thirteen ordinary skips retain the optional matching compiler/ARM/libabigail/standard-EROFS prerequisites. Minimal PATH adds the five existing native-kit integrations and the confined EROFS command fixture because real bubblewrap is unavailable. Synthetic argv/demangler controls and the actual private RPM database test still execute. The fifteen repository-only historical host-admin tests explain the source/package count difference. No test threshold or compatibility gate was relaxed.

## Required feature distinction

The actual archive's README and USER_GUIDE were independently inspected. They state:

- VD flashing images: system partition (EROFS) via trusted extractor — Available, validated on the real VD images.
- /opt (VDFS) via trusted extractor — Preview: on these images unpack.vdfs reports errors that an unprivileged sandbox cannot avoid; such a partition is reported FAILED and the comparison falls back to the system partition, with the reason in the report.

This validation evidence is PM-supplied native evidence for the matched trusted EROFS route. Generic standard-EROFS layouts retain their separate fixture-tested Preview status. The native kit's fallback is an independently scoped SYSTEM_ONLY report, excluding /opt. A required partition failure leaves the assembled comparison unexecuted/incomplete; it is not full-image success. Vendor tools are not shipped. Security metadata and formal Runtime retain their separate evidence requirements.

R16 remains deferred to final 1.8.0 pending diagnosis and verification. VDFS can become Available only after native success. No vendor extraction, target binary, SDK setup, device operation or full enhanced SQLite job ran in this task. Rc4 server confirmation of R17/R18 remains pending.

## Reproduction and publication

```bash
bash docs/pm/hq-package/build_hq_package.sh \
  --commit 981dd457af4726ea5fc043849efca4ceb6421d57 \
  --output .local-work/rc4-build-a
bash docs/pm/hq-package/build_hq_package.sh \
  --commit 981dd457af4726ea5fc043849efca4ceb6421d57 \
  --output .local-work/rc4-build-b
cmp .local-work/rc4-build-a/tizen-image-compatibility-1.8.0-rc4.tar.gz \
    .local-work/rc4-build-b/tizen-image-compatibility-1.8.0-rc4.tar.gz
```

Use fresh directories. Raw logs, synthetic data and per-step verified backups remain workspace-local. Publication uses ordinary main pushes only: no branches, PRs, tags, Releases, Actions or APIs. Unrelated untracked work is preserved and excluded. Stop after candidate delivery; do not start R16 or final 1.8.0 automatically.
