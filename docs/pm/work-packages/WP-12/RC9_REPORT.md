# HQ candidate v1.6.0-rc9

Source commit `8cef9a0e2d7a64070aa99854c5eea41e7ca356cf` fixes report presentation. The PM verified the preceding rc8 HQ package and repository restoration. The two candidates can be compared using their archived checksums.

## Rendering regression and audit

With the rc8 package and the new check, the static and resource summaries serialized compiler-runtime observations as HTML-escaped JSON. The recursive Markdown check also caught that defect in a batch subreport. Both rc9 surfaces now name the mixed runtime, baseline and candidate counts, and the number already seen on baseline. Closure observations identify the available set or loader environment and give verified, incomplete and total objects for each side. A mixed-scope unit test uses different denominators and nonzero incomplete counts.

`T-MARKDOWN-CLEAN` generates static, resource, available-set requirement, kernel-module and batch reports. It reads all ten generated Markdown files, including nested reports, and rejects quote entities, double-escaped quotes and quoted dictionary keys. Injecting each forbidden form into an additional report confirmed the check fails. An independent HTML text-node scan found dictionary literals in ten of ten rc8 demo pages and zero of ten rc9 pages. A separate runtime-summary test round-trips a note containing both kinds of quotes, an ampersand and angle brackets through JSON, Markdown and HTML.

The source audit covered the primary report, release plan and batch index, workflow summary, enhanced report, history, impact, repository browser and HQ demo. Human summaries render labels and counts. The detailed browser still provides explicitly labelled original finding and resolver records as JSON, inserted as DOM text. CSV downloads and raw evidence retain their original representation.

## SR manifest replay

Both versions used the same saved SR manifests, per-pair configuration, static mode and static-report objective. Comparison covered the complete relative-file inventory and SHA-256 of every file, followed by independent CSV row counts and structural comparison of both JSON summaries.

| SR pair | Findings | Matching CSVs | Matching manifests | findings.csv SHA-256 |
|---|---:|---:|---:|---|
| Boot | 437 | 11 | 2 | `dd7c000cbe51f550c3c4807413d61fcb10b0f14c6ce47ba15835113733463d8c` |
| Headless | 42,733 | 12 | 2 | `3c41b6aff1e7f76571bd5f26a4963f357ab25f77efa58b697cd5acfe64906753` |

Only the Markdown and HTML presentation and run provenance differed. Removing only the Git commit, dirty flag, tool version and start/end times from `run-summary.json` and `results.json` left identical data, including the compiler-runtime counters and verdicts. All evidence files matched. The inventories contained 217 files for boot and 4,772 for headless. The completed replays exited 0 and 1 respectively, matching rc8. Each used a private workspace-mounted temporary filesystem for generated files before copying the results for independent comparison. A redundant slower headless disk run was stopped and excluded. Raw SR data stays in the local workspace.

## Candidate verification

Two independent builds from the source commit produced byte-identical archives by direct comparison. The [candidate checksum](../../hq-package/v1.6.0-rc9/SHA256SUMS) is `3e4f95b9a78a51713204b7c135f2c71c00759cca819a2077d494d2f50c76527f`, size 463,646 bytes. An independent tar reader checked 168 internal checksums and compared all 77 shipped scripts with their source Git blobs. Both builds passed the disclosure guards.

| Check | Result |
|---|---|
| Full source regression | 450 run, 437 passed, 13 skipped |
| Each freshly unpacked package | 435 run, 422 passed, 13 skipped |
| HQ build controls | 5 passed |
| Each installed demo | 9 of 9 passed, 10 Markdown reports checked |
| Source checks | Python compilation, JavaScript syntax and Git whitespace checks passed |

The optional skips require compiler tools, matching ARM fixtures, libabigail or EROFS utilities. The exercised demo scenarios were offline collection, static change detection, partial-coverage reporting, review decisions, test scope, resource growth, available-set requirements, module CRCs, and batch resume. This candidate changes rendering and remains pending PM acceptance.
