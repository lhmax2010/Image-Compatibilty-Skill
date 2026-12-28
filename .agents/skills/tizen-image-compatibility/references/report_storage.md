# Triage and lossless evidence storage

`triage.csv` summarizes existing confirmed-importer risks and pending review groups by library/package. Distinct baseline importer paths are counted once across symbols; missing importer names stay explicit, never an inferred zero-risk result. The top twenty rows are the first, collapsed section in Markdown and both HTML report modes. Original Finding IDs, statuses and reasons do not change.

## Original evidence bytes, fewer files

Default `report.evidence_storage: packed` packs reports with at least 128 eligible content-addressed detail/evidence gzip files. Smaller reports retain ordinary files to avoid packaging overhead. Large original members remain ordinary files rather than raising any read budget. Fixed CSV exports and manifests are never packed or rewritten by this step. Existing CSV evidence references remain logical references to the same exact bytes.

Each shard contains independently decompressible gzip blocks holding the original compressed members verbatim. Bounded blocks permit indexed reads without unpacking a whole report. Ledger schema 2 binds physical shard SHA-256/CRC/lengths, block offsets and original member hashes/lengths; original inner gzip CRC and payload checks remain required. Legacy schema 1 and per-file reports remain readable. All shard verification and filesystem durability complete before deleting only this run's eligible originals and publishing the ledger. Failure leaves the report incomplete; it never grants completion.

Use `report.evidence_storage: files` to retain the original per-file layout. Both storage modes preserve old CSV bytes. Artifact totals report physical bytes separately from packed logical members; report files/bytes must be measured from the output directory.

## Read by object ID

The object catalog binds side, scope, path, original content and archive identity to a stable object ID. Reading never executes image code. From a complete Skill installation:

```bash
python "$SKILL/scripts/report_evidence.py" --report REPORT --list-objects
python "$SKILL/scripts/report_evidence.py" --report REPORT --object-id ID --kind structure
python "$SKILL/scripts/report_evidence.py" --report REPORT --ref structure/DIGEST.json.gz
```

Use a real ID or reference returned by the catalog/CSV. `--raw` returns original compressed bytes; otherwise the command returns decoded evidence. An optional `--output FILE` creates a new file outside the immutable report and refuses overwrites. Corrupt/unsealed reports, unknown IDs, unsafe references and excessive payloads fail closed with exit 3. The existing enhanced-browser evidence path and source-index accounting use the same logical evidence; packing does not justify lower resource reserves or omitted data.

Repository acquisition uses `download.workers` (default 4, range 1–16).
Both URL and metadata preflights finish before one shared pool starts fetching
archives from either side. Verification observations, journals, signature checks,
receipts and progress use the original metadata order. Retry traffic shares the
existing per-side byte cap. Any failed package prevents COMPLETE acquisition.
