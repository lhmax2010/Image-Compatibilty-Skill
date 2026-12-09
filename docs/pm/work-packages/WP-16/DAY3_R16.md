# R16 extraction metadata boundary

R16 ships only in the later local candidate, not the separately sealed system-only final release. The PM-relayed diagnosis is 11760 security-namespace EPERM restore errors plus one system-namespace EINVAL per side. Native reproduction is not available here; VDFS remains Preview.

The allowlist accepts exactly security-namespace EPERM or system-namespace EINVAL/EOPNOTSUPP. Other marked errors, signal exits, timeout, a capture reaching its limit, guards and unverified cleanup still fail. A complete regular-file listing must match the extracted regular-file count and any listed logical-byte total. A listing without a byte total explicitly reports NOT_PROVIDED, never zero measured bytes; live and final extraction byte limits still apply. Version-probe exit 122 stays informational; keep-going remains disabled.

Metadata loss carries both counters, counted label identities and original evidence. Smack, xattrs and ACLs are NOT_RESTORED through extraction, assembly, resume, collection and summary; operator scope declarations cannot promote these fields. Security conclusions remain UNKNOWN with EXTRACTION_SECURITY_METADATA_NOT_RESTORED. File contents may proceed, without product-runtime or security-fidelity certification.

Seven synthetic controls cover the mixed allowed errors, each allowed system errno, unknown errors, listing mismatch, absent listing bytes, exact capture limit, signal exit, cleanup refusal and loss propagation. Six initial tests reproduced failures before changes. The twelve original metadata-loss controls remain required. All raw evidence stays local; final suite and kit results are recorded separately.


The shipped guide and feature table now describe both accepted xattr namespaces, optional listing bytes, explicit ACL loss, and the current candidate scope. The stale statement that R16 was pending for final 1.8.0 is removed from this candidate only. The separately frozen final release and its archive are unchanged. VDFS remains Preview. Documentation synchronization changes no script, test or VERSION bytes; the final package is rebuilt from the documentation commit with the same runtime/analysis code as the completed collector.
