# WP-6 v1.5.3-rc5

## 1. Step 0

Local and remote main were clean at
`d7a5436840f88e4ac35420d2393b67e36cc25a3b`. The work package was copied
byte-for-byte. The PM acceptance, native RC4 test and artifact receipts,
CRC diagnosis and name-free triage counts were published first at
`e11c349ba8018dcb1c2eb77f608149cc2b038683`.
[PM decisions](../../DECISIONS.md#wp-6-step-0-and-native-rc4-acceptance)

## 2. Changes by item

| Item | Commit and result |
| --- | --- |
| Step 0 | `e11c349ba8018dcb1c2eb77f608149cc2b038683` records RC4 acceptance. |
| D-DUP-IMPORT | RC5 commit containing this report. The collector accepts only import-only duplicate identities with the specified sh_info diagnostic and complete underlying readelf evidence. Both original import entries remain available. Cache inventory revision is 9. |
| D-POL-TEST | RC5. Test scope takes precedence over export review. Rootfs Finding and linker rows, repository pairs and available-set requirement rows share the path policy. Coverage and strict gating omit test units. |
| D-POL-UNIQUE | RC5. Unimported GNU unique C++ removals with complete inventories enter `UNIQUE_CXX` review. Imported removals and C symbols retain confirmed grading. |
| D-POL-EXEC | RC5. Unimported executable removals and default lookup losses enter `EXECUTABLE_EXPORT` review. ET_EXEC, DF_1_PIE and ET_DYN with an interpreter and no SONAME share one classifier. |
| Review reports | RC5. Group and symbol CSVs, review receipt and headlines include all three kinds. Existing group and weak-symbol IDs still work. |
| Kit 11 | `f14dbce4944d0fd78e88ba717e337ef1d22413b3` publishes the tested kit. |
| Packaging | RC5 sets VERSION and adds the changelog and policy documentation. |

Use `git log -1 --format=%H -- docs/pm/work-packages/WP-6/REPORT.md` to identify
the commit containing these results.

## 3. Deviations and accounting

When a removal qualifies for several enabled review policies, RC5 uses
the symbol-specific GNU unique or weak C++ kind before executable review.
That preserves existing weak-review IDs and decisions for executable
exports. A default-version lookup loss can still have a separate
executable review reason. Two Findings with the same symbol and review
kind use one decision row.

Test-scope counts reconcile with retained Finding rows. Repository
requirements account for full detail separately from retained examples.
The exclude mode omits test comparison details while retaining source
inventory and provider evidence for production consumers. The HTML
per-object preview is bounded. JSON and CSV retain the full list in report
mode. Loader profiles, execution-integrity gates and optional probe
protocols retain their existing scope.

The dynsym exception retains structural, version and output completeness
checks. A reused legacy manifest keeps its previous completeness decision
until recollection supplies current evidence.

## 4. Tests

| Check | Result |
| --- | --- |
| Test scope | Report, gate and exclude passed. The custom pattern, strict and minimum-coverage control, repository requirement CSV and scoped Rootfs linker anchor passed. |
| GNU unique | Unreferenced C++ removal enters review. Imported and C controls remain incompatible. The strict setting restores the old finding. |
| Executable | PIE removal and default lookup loss enter review. Imported and shared-library controls stay incompatible. The strict setting restores confirmed grading. |
| Review kinds | Counts by kind, group ACCEPT, symbol REJECT override, legacy weak ID and pending headline passed. |
| Import duplicates | Real ELF section edits produced the GNU readelf warning. Import-only passed. Export duplicates, mixed duplicates and additional diagnostics retained UNKNOWN. |
| Full RC5 suite | 414 run, 408 passed, six existing optional skips, zero failures and zero errors. Compileall and diff checks passed. |
| Kit 11 | Seven tests passed. Both readers completed on a synthetic RC5 RPM report and saved RC4 RPM report. Redaction canaries did not appear in shared output. |

```bash
python3 -m unittest discover -s .agents/skills/tizen-image-compatibility/tests -v
python3 -m unittest discover -s docs/pm/clinesr/tests -v
python3 -m compileall -q .agents/skills/tizen-image-compatibility
git diff --check
```

## 5. Policy before and after

The focused fixture counts below ran against the archived RC4 engine and
the RC5 engine. Only the selected policy Findings are counted in this table.

| Fixture | RC4 | RC5 |
| --- | --- | --- |
| Test path | 1 INCOMPATIBLE `EXPORT_REMOVED` | 1 UNKNOWN/LOW `TEST_BINARY_SCOPE` |
| GNU unique with C and imported controls | 3 INCOMPATIBLE `EXPORT_REMOVED` | 2 INCOMPATIBLE `EXPORT_REMOVED`, 1 UNKNOWN/LOW `UNIQUE_CXX_EXPORT_REMOVED_UNREFERENCED` |
| Executable with imported and shared-library controls | 4 INCOMPATIBLE `EXPORT_REMOVED`, 2 INCOMPATIBLE `DEFAULT_VERSION_LOOKUP_LOST` | 3 INCOMPATIBLE `EXPORT_REMOVED`, 1 INCOMPATIBLE `DEFAULT_VERSION_LOOKUP_LOST`, 2 UNKNOWN/LOW `EXECUTABLE_EXPORT_REMOVED_UNREFERENCED` |
| Dynsym source controls | 3 UNKNOWN inventories | 1 COMPLETE import-only inventory with both informational diagnostics, 2 UNKNOWN inventories |

On the real synthetic RPM fixture with 61 packages per side, RC4 and RC5
both retained 4,682 Findings. RC4 had 60 INCOMPATIBLE and 1,861 UNKNOWN.
RC5 had 58 INCOMPATIBLE and 1,863 UNKNOWN. Both had 2,760 COMPATIBLE and
one IDENTICAL. Two configured test objects accounted for 156 scoped
Findings. The original reasons were 62 `EXPORT_REMOVED`, 90
`SYMBOL_BINDING_WEAKENED`, two pre-existing baseline requirement gaps and
two unclassified observations. Two former gate failures and 60 previously
reviewed weak removals became test-scope Findings. Pending weak-symbol
review went from 1,800 to 1,740.

## 6. Kit revision 11 SHA-256

`22682f935b764b69671299db526ab55af07eae9092a867adad0de25dfe055fbd`.
[Kit usage](../../clinesr/VD-1_PROMPT.md#revision-11)

## 7. Backup and push evidence

Step 0 and Kit 11 were independently pushed to GitHub main and verified
against its branch ref. Verified local backups were recorded in
`pm/20261201T060707Z` and `pm/20261201T062042Z` under `.local-backups/`.
The final backup is selected by `.local-backups/LATEST`. Publication uses
a normal main branch push.

## 8. Open risks

The native RC5 Finding mix, peak RSS, artifact totals and review
distribution remain unmeasured. The narrow import-duplicate exception
requires recollection on the native RPM inputs. Access to the relevant
product consumers and plugins remains necessary when the owner reviews
outside-consumer risk.

## 9. Recommended next step

Have ClineSR run the release suite and repeat the full native comparison
on RC5 with the same RPM inputs. Use kit 11 to reconcile each test-scope
and review-kind total and both informational diagnostics against RC4.
Review the remaining incompatibilities and retained source evidence before
using the native result for a product decision.
