# WP-18 real SR input validation — BLOCKED

Starting HEAD: `ef2794301caa114e959919f8bcfe7956d23768d9`; main, clean tree, VERSION 1.11.0-dev. PM acceptance of the local implementation is recorded separately: 59 independently rerun WP-18/VDFS tests passed, HTTP boundaries reviewed, and no automatic alternative-provider downgrade accepted. That acceptance does not establish the native TAR/EXT pipeline below.

This attempt stops at original-input admission. No production code, tests, config defaults, kit, old report or package is changed. No device contact, target execution, download or push. All diagnostics and verified backups stay workspace-local.

## Actual input checks

- The two historical original download paths are absent: 0/2 files present. Both normalized B1-W5 Rootfs TAR inputs and the accepted fresh report remain present.
- Scan the whole workspace including hidden/ignored paths, then inspect archive signatures and metadata read-only. Of three large image-archive candidates, two older archives pass gzip CRC; their associated historical normalized files differ from B1-W5 in all four compared system-identity files per side. They cannot substitute for the required input pair.
- The remaining range-download candidate fails gzip integrity. No incomplete archive is admitted.
- No verified same-input pair of original flashing TAR.GZ files is available. Do not regenerate an archive from normalized trees, substitute the older pair, download replacements, or relax identity/integrity checks.

Only read-only headers, gzip checks and existing normalized-file identity comparisons were performed. No original partition was manually unpacked or mounted.

## Requested native results

| Measurement | Baseline | Candidate |
| --- | --- | --- |
| TAR selection / DEFAULT_ROLE / selected member | NOT_EXECUTED | NOT_EXECUTED |
| Trusted EXT4 extraction | NOT_EXECUTED | NOT_EXECUTED |
| EXT exact path/type/file-size listing reconciliation | NOT_VERIFIED | NOT_VERIFIED |
| Regular-file and directory count basis | NOT_MEASURED | NOT_MEASURED |
| Observed metadata_loss | NOT_OBSERVED | NOT_OBSERVED |

Expected implementation behavior, such as ownership NOT_RESTORED, is not presented as a measured native result.

| Comparison | Accepted B1-W5 fresh reference | This native attempt |
| --- | ---: | --- |
| Findings | 117083 | NOT_EXECUTED |
| INCOMPATIBLE | 573 | NOT_EXECUTED |
| EXPORT_REMOVED | 572 | NOT_EXECUTED |
| DATA_SIZE_INCREASED | 1 | NOT_EXECUTED |
| With observed baseline importers / expected confirmed-risk rows | 91 | NOT_EXECUTED |

The reference predates confirmed-risk.csv; its compact-summary importer count and the separately accepted WP-18 reuse projection both give 91. No new native CSV exists. Counts are unavailable, not zero. No fresh/reuse report is substituted for the requested fresh TAR/EXT workflow, and no finding difference is attributed to metadata without measurement.

## Timing, RSS and status

TAR selection, EXT listing/extraction, collection, comparison and reporting did not start. Their wall times and peak RSS are NOT_MEASURED. No in-run status snapshot can be obtained.

A real pre-run `compat_workflow.py status --output <new-output>` diagnostic exits 2 because that output has no run-summary.json. The following is a redacted field projection of its stderr JSON, not a running analysis or successful receipt:

```json
{
  "report_status": "INCOMPLETE",
  "objective_completion": "BLOCKED",
  "execution_status": "FAILED",
  "compatibility_status": "UNKNOWN",
  "coverage_status": "NOT_EXECUTED",
  "errors": [{"reason_code": "ANALYSIS_BLOCKED"}]
}
```

## Required input and continuation

Provide or restore both original SR flashing TAR.GZ files corresponding to B1-W5 inside the workspace, with their existing SHA-256/source records or exact current paths. A path clarification has been requested. If the only copies are outside the workspace, owner authorization is required before accessing/copying them. No network recovery is undertaken.

After identity admission, use new output directories for normal TAR selection, trusted EXT4 extraction and full compat_workflow. Then measure listing/folder bases, original-file immutability, metadata loss, stage time/RSS, a real in-run status snapshot, and fresh-report comparison with 573 incompatible / 91 observed-importer risks. Any unexplained delta or required guard relaxation remains a STOP. Current native acceptance is BLOCKED, not PASS; local implementation acceptance remains unchanged.

Raw evidence: `.local-work/wp18-sr-native/` contains complete archive discovery, read-only CRC/header diagnostics, count-only identity comparison, the actual status stderr/exit, a local blocker record and verified Git/state backup. Only this count-only document is committed.
