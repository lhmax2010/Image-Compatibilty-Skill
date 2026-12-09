# 1.8.0 final local acceptance

The PM accepted the native candidate as a SYSTEM_ONLY basis. The evidence below was relayed by the PM, not re-created locally. Full count-only data and the original summary digest are in FINAL_ACCEPTANCE.json.

- System extraction: 81327 / 81317 files; export coverage 100% per side.
- INCOMPATIBLE 5227: removed exports 4122, default-version loss 1104, version-definition loss 1; unchanged from the prior candidate.
- Failed requirements 0. Reference attribution VERIFIED: 96 no longer incompatible, 0 new.
- R17: zero mislabeled export-incomplete causes; all 17 incomplete dimensions have counted reasons.
- R18: missing unrequested database is informational; execution COMPLETE.
- Validator exit 3, PARTIAL / ROOTFS_INCOMPLETE. SYSTEM_PRODUCT_DATA NOT_EXECUTED.
- Wall time 899 seconds; peak RSS 5.4 GiB.
- Requirement totals 583953 checked / 16412 unknown differ from the older 571639 / 15924. The PM's independent attribution is pending; no cause is invented here.
- VDFS remains Preview: 11760 security-label EPERM and one system-xattr EINVAL per side. Probe exit 122 is informational.

This task isolates inherited debuginfod configuration and exposes the version-scoped feature limitations in all normal reports. It does not backport the later feature layers or R16 extraction policy. Existing detector grading is unchanged. Package and regression results follow after local sealing. No device contact or target execution occurred.

Remote publication is HELD until the owner relays PUSH 1.8.0 APPROVED. No push, fetch, pull, rebase, tag, release or workflow operation is performed by this task.
