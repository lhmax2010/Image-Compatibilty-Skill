# RC4 P0 ART-INTEGRITY

The PM's native RC3 baseline manifest failed `gzip -t` despite retaining its
expected file length. The observed CRC mismatch was `0x1098398d != 0x2963c9a3`.
The native file was unavailable for local inspection. On a separate
synthetic fixture, a single flipped CRC byte reproduced the gzip rejection.
RC3 printed an input error and returned 2. RC4 printed
`ARTIFACT_INTEGRITY_FAILED` with `baseline_manifest` and returned 3.

## Durable publication and reuse

The gzip writer hashes and counts the compressed stream and the original
payload as it writes. It closes gzip, flushes and fsyncs the temporary file,
atomically replaces the destination, and fsyncs the destination directory.
It streams the published file through gzip to EOF, verifies CRC and trailer
length, and compares both SHA-256 values and both byte lengths to the write
record. A failure replays the original manifest or coverage data, or
rewinds the retained evidence stream, once. A second failure blocks the
run and reports the artifact kind. A valid gzip with changed contents also
fails against the recorded digest and lengths.

`run-summary.json` records each compressed artifact by relative report
path in `artifact_integrity`. The `sha256` field is the compressed file's
digest. The ledger also records `compressed_bytes`, `uncompressed_bytes`,
`crc_ok` and `kind`. The CLI includes the reason and kind in a blocked
receipt. Legacy compressed reports remain reusable when verification
passes. Existing ABI and compatibility gates were preserved.

The direct CLI, explicit manifest pair and workflow reuse all classify
compressed corruption with exit 3. Reuse preflights the source manifests,
coverage sidecar and recognized compressed evidence. Retained artifact
ledger entries provide an additional digest and length check. Source
reports remain read-only.

## Validation

| Control | Result |
| --- | --- |
| Flip a published manifest CRC on the first write | Rewrites once. The completed report's artifact ledger reconciles with disk. |
| Flip both publications | Exit 3 with `ARTIFACT_INTEGRITY_FAILED` and the manifest kind. |
| Corrupt a reused artifact | Both manifests, the coverage sidecar and evidence each return exit 3 in separate controls. |
| Replace source with a CRC-valid gzip containing changed data | Rejected against the original run's ledger. |
| Reuse a real synthetic-RPM RC3 report | RC4 completed with its original Finding counts. All 378 gzip files independently reconciled against their ledger, including 375 evidence files, two manifests and coverage details. |
| Full RC4 suite | 407 run, 401 passed, six existing optional skips, zero failures and zero errors. Compileall and diff checks passed. |
| Kit revision 10 | Six tests passed. Both readers completed on the damaged control, healthy RC3 and WP-3b. They printed the failing kind and continued with the unaffected sections. |

## Large-manifest check

The fixture uses the production `write_json` path, compact JSON, gzip level
3 and the `encode_packed_rows` default. Every write contained 1,392,817,491
uncompressed bytes.

| Writer | Compressed bytes | Wall time | Peak RSS | GNU gzip CRC |
| --- | ---: | ---: | ---: | --- |
| RC3 | 76,615,960 | 12.82 s | 24,920 KiB | PASS |
| RC4 first write | 76,615,930 | 14.64 s | 24,984 KiB | PASS |
| RC4 repeat | 76,615,930 | 16.05 s | 24,992 KiB | PASS |

The two RC4 outputs were byte-identical and passed internal verification.
The local test did not reproduce a write-time CRC fault at this size.
The native failure's origin remains unconfirmed. RC4 detects it during
publication or reuse, and kit 10 can summarize the remaining native data.

```bash
skill=.agents/skills/tizen-image-compatibility
python3 -B "$skill/tests/measure_artifact_integrity.py" .local-work/art-integrity-large.json.gz
gzip -t .local-work/art-integrity-large.json.gz
python3 -m unittest discover -s "$skill/tests" -v
python3 -m unittest discover -s docs/pm/clinesr/tests -v
```
