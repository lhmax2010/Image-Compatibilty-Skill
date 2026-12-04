FOR CODEX ONLY — WP-14: SR snapshot directory input (target v1.7.0-rc1)

Background
v1.6.1 accepts local archives and explicit HTTPS archive links. The last SR rerun needed manual work: browsing
images/standard/, matching profiles, checking SHA-256 and resuming downloads. WP-14 adds a snapshot-directory input
that discovers, pairs, plans, downloads and verifies the image archives, then hands them to the existing batch flow.
PM checked the two acceptance snapshots. Each has a directory per profile under images/standard/ (tizen-boot-aarch64-rpi,
tizen-boot-armv7l-rpi, tizen-headed-aarch64, tizen-headed-armv7l, tizen-headless-aarch64, tizen-headless-armv7l).
A complete profile directory holds MD5SUMS, SHA1SUMS, SHA256SUMS, manifest.json,
<snapshot-id>_<profile>.{tar.gz,packages,files,ks,xml,log,license}. The LLVM tizen-headed-aarch64 directory holds only
the .log file. The sizes in the HTML listing are rounded (for example "271.7 MiB"), so they are not exact.

Decisions (D-SNAPSHOT-*)
1. D-SNAPSHOT-OPT-IN: the tool stays offline by default. Network access happens only when a snapshot URL is given, and
   only in the plan and batch stages that handle it. Every request (URL, method, status, bytes, time) is logged in the
   plan/batch receipts, and the snapshot URLs, IDs and SHA-256 values go into each report's provenance.
2. D-SNAPSHOT-HOST: v1 allows one host, download.tizen.org (an allowlist in config, so more hosts can be added later).
   http:// links to this host are rewritten to https://. TLS verification is always on. A redirect to any other host is
   refused. A proxy is taken from the standard environment variables. No credentials and no cookies.
   Python standard library only (urllib); no new dependencies.
3. D-SNAPSHOT-DISCOVERY: the HTML autoindex is used only to list the profile directories under images/standard/.
   Per profile, the machine-readable files are used: SHA256SUMS (required) and manifest.json (recorded if present).
   The archive is the single *.tar.gz entry in SHA256SUMS whose name matches <snapshot-id>_<profile>.tar.gz. The exact
   size comes from a HEAD request (Content-Length), not from the listing. Names taken from the server must be plain
   file names that pass a strict regex (no "/", no "..", no control characters); anything else is refused with a reason.
4. D-SNAPSHOT-PAIRING: the pair key is the profile directory name (for example tizen-headless-armv7l); the
   architecture is parsed from it. Pairing is exact; there is no fuzzy matching. Status per profile:
   PAIRED, ONLY_IN_BASELINE, ONLY_IN_CANDIDATE, NO_ARCHIVE (directory exists without an archive),
   CHECKSUM_MISSING, CHECKSUM_ENTRY_MISSING, MULTIPLE_ARCHIVES, NAME_REJECTED, HTTP_ERROR.
   --profiles selects a subset. A single snapshot URL gives a one-side inventory with no pairing.
5. D-SNAPSHOT-PLAN: plan reads only directory listings, SHA256SUMS, manifest.json and, optionally, the .packages
   lists. For archives it sends HEAD only and never GETs an archive body. Output, as a table and as JSON: pairs,
   unpaired profiles with reasons, exact bytes per archive, the total to download, and the bytes already cached.
   Optionally (if .packages was read), add per-pair package counts: common, only-baseline, only-candidate (counts only).
   Free-space check: plan reports the free space in the download directory against the total to download. batch
   refuses to start when the total is larger than the free space, unless --max-download-bytes or a smaller --profiles
   set brings it below.
6. D-SNAPSHOT-DOWNLOAD:
   - one archive at a time by default;
   - write to <name>.part; resume with Range plus If-Range (ETag or Last-Modified). If the server ignores Range (200) or
     the validator changed, restart from zero;
   - timeouts, and limited retries with backoff;
   - verify the SHA-256 against SHA256SUMS before renaming to the final name;
   - the cache is content-addressed (keyed by the published SHA-256), so a verified archive is reused across runs and
     snapshots without a new download;
   - a checksum mismatch deletes the .part, retries once, and then marks that pair FAILED (CHECKSUM_MISMATCH);
   - one failed pair never stops the others, and completed reports are kept.
7. D-SNAPSHOT-HANDOFF: discovery can export a normal --sources file (local paths after download, plus the source URL
   and SHA-256 per side). batch on a snapshot input is "discover → download → write --sources → existing batch
   flow". Partition detection runs only after an archive is downloaded and verified. The existing behavior of local
   archives, HTTPS direct links and --sources does not change.
8. D-SNAPSHOT-SCOPE: boot profiles (*-rpi) are paired and run like the others. Their reports keep the existing coverage
   statements for boot/FAT/HAL content; nothing new is claimed for them.

CLI (adjust names to the existing controller style, but keep these capabilities)
  plan  --baseline-snapshot URL [--candidate-snapshot URL] [--profiles a,b] --work DIR [--export-sources FILE]
  batch --baseline-snapshot URL --candidate-snapshot URL [--profiles ...] --work DIR [--max-download-bytes N] [--resume]
  The existing commands and flags keep working unchanged.

Tests (synthetic only; a local HTTP server on 127.0.0.1 serving a fixture snapshot tree. Loopback is allowed by the
WP-12 guard rule)
- one-side inventory; exact-profile pairing; NO_ARCHIVE (directory with only a .log); ONLY_IN_* ; MULTIPLE_ARCHIVES;
  CHECKSUM_MISSING and CHECKSUM_ENTRY_MISSING; rejected names (path traversal, "/" and control characters);
- http→https rewrite (allowlisted host only), and refusal of a cross-host redirect;
- plan sends no archive GET: the fixture server records every request, and the test asserts that only HEAD reached
  archive paths;
- download: an interrupted transfer resumes (Range); a server that ignores Range restarts; a changed ETag restarts;
  a checksum mismatch gets one retry and then FAILED while the other pairs complete; a verified archive is reused with
  no request for the body;
- free-space refusal and --max-download-bytes;
- the --sources export round-trips into the existing batch;
- regression: the existing local-archive, HTTPS-direct and --sources tests all pass unchanged.
Fixture names are synthetic (profile names like tizen-headless-armv7l are fine, because they are public). No real
package names go into commits.

Real acceptance (in your workspace; images and full reports are not committed)
A. plan with baseline https://download.tizen.org/snapshots/TIZEN/Tizen/Tizen-Unified-Dev/tizen-unified-dev_20261127.020800/
   and candidate https://download.tizen.org/snapshots/TIZEN/Tizen/Tizen-Unified-Toolchain/tizen-unified-toolchain_20261127.023012/
   (http:// forms must work too). Expected: 5 PAIRED profiles (boot-aarch64-rpi, boot-armv7l-rpi, headed-armv7l,
   headless-aarch64, headless-armv7l), and tizen-headed-aarch64 shown as NO_ARCHIVE on the candidate side. Report the
   plan table, the exact download bytes, and confirm from the request log that no archive body was fetched.
B. batch on all 5 pairs. Interrupt one download once and resume it. Then rerun batch and show that all archives are
   reused from the cache with no downloads.
C. For the 3 system pairs, the findings must match your v1.6.1 SR validation: INCOMPATIBLE counts by reason, review
   tiers and coverage. Any difference must be explained. Report the boot-pair headlines separately.
D. The README and SKILL.md show user examples for one snapshot (inventory) and two snapshots (plan, then batch).

Delivery
- VERSION 1.7.0-rc1 (a normal commit). No HQ package for this rc.
- Commit, on main: code, tests, docs, and docs/pm/work-packages/WP-14/ (design notes, the plan output for the two SRs,
  and acceptance results with counts only). This is also the backup.
- Report: commit SHAs, the test counts (source tree), the plan table, the request-log check, the resume and reuse
  evidence, and the C comparison table.
Rules: main only; git push / git pull only — no Releases, tags, Actions or API. No credentials, hosts other than the
public snapshot host, personal paths or real package names in commits. Do not modify downloaded images.
Note: the VD trusted extractor (vendor EROFS/VDFS tools), previously called WP-14, is renumbered WP-15 and is not part
of this package.
