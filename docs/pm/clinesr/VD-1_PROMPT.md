FOR CLINESR ONLY — VD-1 revision 4.2 (measurement only, not acceptance)

Rules: Do not commit, push, pull, merge or upload anything. Do not change the RPM folders.
Create files only inside /home/liushanshan/Toolchain/Tools/Image-Compatibilty-Skill
(the script uses .local-work/ there). Run one step at a time. Wait for each step to finish,
then check its last line. If any line starts with "STOP:" or the expected last line is
missing, stop and give me the step number and the last 30 lines.
Do not print or report package names.

Step 1 (download the kit; read-only Git):
cd /home/liushanshan/Toolchain/Tools/Image-Compatibilty-Skill
git fetch origin main
mkdir -p .local-work
git cat-file -e origin/main:docs/pm/clinesr/vd1_measure.sh || echo "STOP: kit not published on GitHub yet"
git show origin/main:docs/pm/clinesr/vd1_measure.sh > .local-work/vd1_measure.sh
sha256sum .local-work/vd1_measure.sh
Expected: ee9b0b6c109f67b9dd27bb70bce053b542364cc7a8f27017382be9a6cdb49a1a

Step 2:
bash .local-work/vd1_measure.sh check
Expected last line: CHECK OK

Step 3 (set the two real repository paths; ask me if you do not know them; may take several minutes):
BASE=/path/to/baseline-gcc-rpms CAND=/path/to/candidate-llvm-asan-rpms bash .local-work/vd1_measure.sh prepare
Expected last line: PREPARE OK WORK=<path>. Copy that path.

Step 4 (long; do not interrupt):
bash .local-work/vd1_measure.sh run <WORK path from Step 3>
Expected last line: RUN OK. Exit codes 0, 1 or 3 inside the output are fine.

Step 5:
bash .local-work/vd1_measure.sh summary <WORK path from Step 3>
Give me the complete output from "VD-1 RESULT" to "END OF VD-1 RESULT", plus anything unexpected.
Keep the WORK directory.

## Revision 5

Published script SHA-256 `8bf3dc72b7d2a20b5ac1f98fbd4c7aa77cd9b100c512134b7053dd5a8780af66`. The downloaded revision matched
`16035e63e8b1197bdfe32d59f376da3ba1f4b62ec9a05ed75640844bc41efcdf`.
The delegated privacy and confinement review restricted diagnostic signatures
and file labels, moved new tool streams to private logs, and made rerun logs
exclusive. Existing revision 4.2 WORK remains readable.

```sh
bash .local-work/vd1_measure.sh rerun <WORK> <40-hex-published-commit>
bash .local-work/vd1_measure.sh summary <WORK> 323e0e1 0c40d40
bash .local-work/vd1_measure.sh detail <WORK> <7-hex-tag>
```

## Revision 7

Download the current kit through the same read-only Git workflow. Verify the
published SHA-256 `4a8b6ae5d4442604a36cb2362690d0f344c186ec8a635f58980b9583a84cfb78`.
The source handoff matched
`3effc6819b0b35d1f44c8e0f360e8707a2c61fcb74396df55000f1f4fc846abb`.

Summary skips tags that have no run in the current WORK. Detail reads both
legacy and compressed RC reports and includes export inventory shape,
extraction-error categories, owner-review counts and copy relocation counts.
The local privacy review restricted report keys and values to fixed output
categories and bounded decompressed diagnostic reads. WP-3b, RC1 and the
redaction fixture passed locally. Forward the counts-only output and retain
the private logs on the server.

## Revision 8

The download matched `735ae9920d77605b8c0fd56c63bc2cb1a3bf36b2d35bdc1d56989f50b15c9057`.
Use the read-only Git workflow above and verify the published digest `2b7e11529940345f71476b7ec37fcec8714e2e0aeac7111935ff1b09f24b0263`.
Revision 8 adds duplicate-source, build-ID/size and dynsym sh_info counts.
Extraction-error reasons use a fixed allowlist before any output can be shared.
Build-ID/size matches are diagnostic counts. SHA-256 establishes byte identity.

## Revision 9 initial publication

Superseded kit SHA-256 `fd3244ced6221d4fd12c87f919649d6b64d1adefc0b1dbc0d42cfee939376c3a`.

Run `summary` and `detail` against the existing WORK directory and tag. The kit
reads RC3 compact results, recognizes the coverage sidecar, and streams
plain or gzip manifests. The WP-3b, RC1 and RC2 formats remain readable.

The new histograms use pairs of counts. `symbols_per_group_distribution`
pairs the symbol count with the number of groups of that size.
`findings_per_object_top_10` lists up to ten distinct finding counts,
largest first, with the number of objects sharing each count. Distinct
package totals count unambiguously attributed baseline packages.
Unattributed and ambiguous objects are counted separately. Requirement
totals come from the run's available-set accounting and include rows that
the detail CSV omits. Linking incompatibility counts come from Finding rows.

Only aggregate counters and fixed labels appear in shareable output. Text
references are counted and range-checked. Their prose and unrelated large
inventories are skipped. The detail command reads the sidecar to count
stored coverage units. The parser retains at most one selected record at a
time, with a limit of 64 × 1,024 × 1,024 decoded characters per record,
plus maps for distinct objects,
packages and legacy importer lookups.

### Verification

Both commands completed on the RC3 synthetic RPM report and archived WP-3b,
RC1 and RC2 reports. Local revision 8 controls demonstrated the manifest
memory failure under a 64 MiB address-space limit. Revision 9 completed
that control and an 82,645,566-byte results file under the same limit.
The small unmodified RC3 control also completed with revision 8. The
native revision 8 traceback was not supplied.

The RC3 fixture yielded 60 export-removal objects in 60 packages, 60
review groups of 30 symbols each, and 3,060 satisfied available-set
requirements. The focused tests additionally cover default-version loss,
nonzero Linking incompatibility, reference errors and name redaction.

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s docs/pm/clinesr/tests -v
bash -n docs/pm/clinesr/vd1_measure.sh
```

## Revision 9 full-repository triage

Current kit SHA-256 `63bb6583d26599e25829f4a9e7be199439d650b8a2e35bbdd162101ab1b3cc40`.

Run both readers on the existing WORK directory and tag. `summary` reads
`run-summary.json` when present. Legacy WORK without a receipt uses a bounded
reader for selected aggregates. `detail` streams the Finding and associated
CSVs. It uses incremental JSON for original removal-context fields and
repository pair identities absent from CSV. Manifests are decoded one ELF
record at a time. Working storage includes targeted Finding, symbol and object
keys. Unrelated Finding payloads and manifests do not accumulate in memory.

INCOMPATIBLE triage covers `EXPORT_REMOVED` and `DEFAULT_VERSION_LOOKUP_LOST`.
The cross-tab groups object kind, binding, C++ class, versioning, observed
importers and the fixed test-path flag. Importer counts describe the saved
observation when present, otherwise the collected version-qualified imports
and copy relocations on either side. The original providers are excluded
when known. Missing evidence is reported as unknown. The test-path flag
checks exact path segments and basename suffixes and is case-sensitive.
Top-10 and top-50 shares use all triaged Findings of that reason as their
denominator. Package counts use unambiguous baseline attribution. Duplicate
sources are counted per object and one object can contribute to several
sources. Byte identity uses matching path and SHA-256. The build-ID/size
count remains a separate diagnostic.

### Full-size memory verification

The synthetic report contained 2,818,687,900 bytes, including
2,080,009,853 CSV bytes and 736,169,909 JSON bytes. It contained 1.5 million
Findings, 20,279 targeted INCOMPATIBLE rows, and 24,000 ELF objects on each
side. The two manifests decode to 142,851,932 bytes total. Verified outputs
include both targeted reason totals, 698 review groups with 146,072 symbols,
and 343 duplicate-identity objects per side. Test artifacts stayed local.

| Reader | Wall time | Maximum RSS | Exit |
| --- | ---: | ---: | ---: |
| `summary` | 0.07 s | 13,256 KiB | 0 |
| `detail` | 117.22 s | 69,916 KiB | 0 |

GNU time recorded both processes under a 1,953,125 KiB address-space
ceiling. Both peaks are below 2 GB. This is a controlled synthetic
measurement. The native full VD report remains a ClineSR validation input.
Local RC3 RPM, WP-3b, RC1 and RC2 report controls passed both commands.
Five focused tests covered CSV triage, sanitization, legacy reading,
report selection, test-path boundaries and failure log permissions.

```bash
work="$PWD/.local-work/kit9-scale-new"
python3 -B docs/pm/clinesr/tests/make_kit9_scale.py "$work"
for reader in summary detail; do
  (
    ulimit -v 1953125
    /usr/bin/time -v -o "$work/$reader.time" \
      bash docs/pm/clinesr/vd1_measure.sh "$reader" "$work" f000009 > "$work/$reader.txt"
  )
done
```

## Revision 10

Published kit SHA-256 `c3cf77ff2c43dd6f8076f6fa7dfe42990c4e9ff11b955bd1c04d3a9c1053a8c3`.

Both readers report an `integrity` section with GNU `gzip -t` pass and
fail counts by artifact kind. A damaged artifact prints a fixed kind
and exception class, such as `unreadable baseline_manifest BadGzipFile`.
The reader continues with the remaining sections. The kit leaves the
source unchanged. Share the aggregate output and keep raw logs local.

Six focused tests passed. Both readers also completed on the RC3 RPM
fixture, the WP-3b fixture and a separate RC3 report with a flipped
baseline CRC byte. The corrupted control counted one baseline failure,
and its candidate manifest and coverage sidecar remained readable.

## Revision 11

Published kit SHA-256 `22682f935b764b69671299db526ab55af07eae9092a867adad0de25dfe055fbd`.

The readers now print test-scope totals, counts for the three owner-review
kinds and informational ELF inventory diagnostics. Detail triage recognizes
the three new policy reasons. The built-in test-path flag includes
`usr-ut`. Executable classification uses ET_EXEC, DF_1_PIE, or ET_DYN with
an interpreter and no SONAME.

Both readers completed on a synthetic RC5 RPM repository report and the
saved RC4 RPM report. The RC5 report exercised two configured test
objects and two gated export regressions that moved to test scope. The
name-free controls also covered all new reason and review labels.

## Revision 12

Published kit SHA-256 `fac0b1cc5e02cbbe7608e5aa5a21a5eb47a78f20fde6904c61fba035d9c8ff78`.

Run `detail` on the existing RC5 WORK and tag. For the native full run
produced by RC5 commit `8c627ec`, use:

```bash
bash docs/pm/clinesr/vd1_measure.sh detail "$WORK" 8c627ec
```

Send the two `d_dup_import` lines and the GNU readelf version line from
`readelf --version`. Keep the report and private logs local. Each line
counts the objects by confirmed blocker and missing evidence. It also
counts fixed-vocabulary warning templates and, where available, the
failed symbol-table row checks. [Interpretation and binutils comparison](../work-packages/WP-7/DUP_IMPORT_DIAGNOSTICS.md)

## Revision 13

Published kit SHA-256 `e5e5d5026efdb04c095a440e5d6f8afa6e3ca5176c9af003e36966978e2ac5b3`.

Use `detail "$WORK" <rc6-tag>` on the report collected by RC6.
`d_dup_import` shows recorded `applied` and `blocked` object outcomes,
with `unverified` when the available evidence cannot establish either.
It also totals `local_anchor_rows` among duplicate-identity objects.
The separate run-summary `local_anchor_rows` line covers all collected
objects. The saved RC5 report can also be replayed with `detail "$WORK"
8c627ec` to distinguish valid anchor-shaped rows from unnamed UND and
other LOCAL rows in the old `ROWS_INCONSISTENT` bucket.
Share only the count lines.

## Revision 14

Published kit SHA-256 `68e66adac02c5c86f109ed558f7828e43e053e00255281253d8c849a086a585f`.

`summary` and `detail` report the number of unnamed LOCAL UND
placeholder rows and the number of objects containing them by side.
`detail` also reports the row total for duplicate-identity objects
in each `d_dup_import` line. For older reports the new counters
display `not recorded`. Run the same commands on the new RC7 report
and share the aggregate count lines.

## Revision 15

Published kit SHA-256 `3f3614d257b75fa60bb694d3adefb9649081f21bede6de292bf27533e141ea9b`.

Both readers show runtime-scope resource totals and budget violations,
extended RPM header change counts and compiler-runtime family and
transition counts. Missing sections in older reports display
`not recorded`. Share the fixed-label totals and keep per-component
rows and raw evidence local.
