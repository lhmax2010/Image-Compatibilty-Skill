# HQ candidate v1.6.0-rc8

The PM accepted the native rc7 tool run. The rc8 candidate adds a presentation fix and is submitted for separate HQ acceptance. The native measurements and the open image-list normalization issue are recorded in the [decisions](../../DECISIONS.md) and [issue register](../../ISSUE_REGISTER.md).

## Rendering

Commit `edcdc97a884b057a2b8a82cd5dc36e9b597c8eba` formats the existing prebuilt and candidate answers in per-pair Markdown, per-pair HTML and the batch HTML index. Counts come from the same structured verdicts as before. HTML escapes the text at the presentation boundary. A check that did not run displays NOT_EXECUTED and its reason. A candidate with zero failed requirements and unresolved evidence can still have status UNKNOWN.

Both T-VERDICT-RENDER tests failed on rc7 and passed on rc8. The populated test checks the RPM scope, all three requirement counts, importer evidence and pending groups. The other test checks that an unexecuted answer retains its reason, quotes and ampersand without acquiring measured zeroes. Both check the corresponding machine-readable verdicts. The full source suite ran 448 tests with 13 skips and no failures or errors.

## Two independent SR replay comparisons

For each pair, the rc7 and rc8 CLIs independently performed `--reuse` on the same saved rc7 manifests with the original per-pair configuration, `--objective STATIC_REPORT --mode static` and separate empty outputs.

| Pair | Finding rows | CSV bytes | SHA-256 shared by both versions | Candidate status |
|---|---:|---:|---|---|
| Boot | 437 | 130,882 | `dd7c000cbe51f550c3c4807413d61fcb10b0f14c6ce47ba15835113733463d8c` | NOT_EXECUTED |
| Headless system | 42,733 | 18,595,218 | `3c41b6aff1e7f76571bd5f26a4963f357ab25f77efa58b697cd5acfe64906753` | UNKNOWN |

The comparison covered every file in both replay outputs. All CSVs, manifests and evidence matched byte for byte. Only the Markdown overview, HTML overview and the two JSON files differed. Removing the verdict paragraphs from Markdown gave identical text. In HTML, the only differing sections were the verdict table and run provenance. Both JSON files compared equal after excluding only the tool identity, version and timestamps from provenance. The comparison uses replay against replay to hold the evidence mode constant. Raw SR outputs remain in the private workspace.

## HQ package

- Build input `1c0a3744d3473b6ea24aaa1fa8c2fd15473975fe`. Archive commit `c1094be1020b08333d9e373b4ed7230ec37486fc`.
- Two independent builds produced identical archives by direct byte comparison. SHA-256 `1aef9fad5632d5189b9f98617b1a2a7bb95ead6056017e3ca3b61ac41daec00d`, 461,441 bytes, 167 files.
- An independent tar reader verified the 166 internal checksums and compared all 76 shipped scripts directly to the pinned Git tree. Both builds passed the IP, hostname, home-path, private-identifier and non-test work-package guards. Four build-harness regression controls also passed.
- Each fresh installation ran 433 tests with 13 skips and zero failures or errors. The skips cover optional compiler, SDK, DWARF and EROFS tools.
- The guide marks standard EROFS as **Preview**, explains the failed / satisfied / unknown counters, and describes why zero failed can yield UNKNOWN. The previous HQ candidates remain available at their recorded digests.

## Installed demo results

| Scenario | Observed in both installations |
|---|---|
| Doctor | Offline ELF collector available |
| Static comparison | 6 deliberate incompatibilities detected |
| Workflow | Report complete, coverage partial, exit 3 |
| Owner review | 9 accepted decisions, confirmed removal retained |
| Test scope | 1 test object separated from executable review |
| Resource growth | Totals and Top-N show 65,536 paired bytes of growth |
| Candidate available set | 1 requirement satisfied, 1 failed |
| Kernel module | 1 changed import CRC with equal vermagic |
| Batch and resume | 1 reported pair, 1 blocked pair, 7 verified stage skips |

The release version remains 1.6.0-rc8 pending PM acceptance and separate release authorization.

## Local verification after workflow removal

Commit `6ab8081178f6ba26d425cc5f4fea24d00f688ce7` removed the push-triggered workflow. Local compileall, the 448-test source suite (13 skips, zero failures or errors), whitespace checks and standalone package assembly passed. The PM acceptance of the corrected rc7 HQ archive is recorded in both PM registers.

Two fresh HQ builds from `a4cce754738178af50ac9866c5b405b7499eb8ca` matched each other and the committed rc8 archive byte for byte. Both installations passed the 76-script comparison, disclosure guards, 433-test suite (13 skips, zero failures or errors) and all nine demos above. The saved boot and headless SR replays were independently reconciled again, including both CSV digests and the machine-readable verdicts. The remaining image-pair normalization issue is open for v3.
