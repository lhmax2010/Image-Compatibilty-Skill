FOR CODEX ONLY — WP-13b: hardening from the external review, on top of 1.7.0-rc1 (REVISED: supersedes any earlier WP-13b text)

WP-14 is accepted by PM as 1.7.0-rc1 (main 22c3a97). Because main is now 1.7.0-rc1 and we work on main only, this package
ships as 1.7.0-rc2, and after PM acceptance a VERSION commit 1.7.0 becomes the HQ version (instead of 1.6.1).
Every robustness item below also applies to the new snapshot code (scripts/compat/snapshot.py and the snapshot batch path).

An external review reported the findings below. PM confirmed in the source the ones marked [PM-confirmed]. For every
item: first reproduce it with a synthetic test (it must fail before the fix), then fix it, then keep the test.
If you cannot reproduce an item, report it as NOT_REPRODUCED with the evidence, and do not change code for it.

A. Agent-facing output size [high]
A1. run-summary.json is about 3.5 MB on a real headed SR run (about 3.0 MB of it is artifact_integrity, one record per
    evidence file). SKILL.md tells agents to read it first. Fix:
    - Move the per-file records to a separate artifact-integrity.json (it may be gzip, like the other evidence files).
    - run-summary.json keeps only counts and status (files, verified, failed, total bytes, and the integrity file's
      SHA-256).
    - artifacts.py verification reads the new file and still accepts older reports.
    - Add a size-budget test: a synthetic run with 12,000 artifacts must give run-summary.json <= 64 KB.
    - Measure on your local WP-13 real reports (rerun with --reuse) and report the before and after sizes.
A2. index.html is about 11 MB on real data, so "bounded report preview" in SKILL.md is false. For 1.7.0, correct
    SKILL.md: agents read run-summary.json and summary.md, and never read index.html. Paging index.html goes to the v1.7
    backlog (REPORT-PAGING).

B. Batch robustness and exit codes [high]
B1. [PM-confirmed] In release_stages.py ext_tree, shutil.which('bwrap'/'e2fsck'/'debugfs') can return None, so
    subprocess.run gets None and raises a TypeError that release_batch's except list does not catch. The result is a
    traceback, exit 1, and no batch-summary.json or batch-index.html. Fix:
    - resolve the tools through the config tools overrides (the same Tools.path logic as the engine);
    - plan and preflight report the missing tools by name with reason TOOL_UNAVAILABLE;
    - a pair whose tool is missing becomes a FAILED row with that reason;
    - the same per-pair isolation applies to the snapshot download loop (any Exception except KeyboardInterrupt and
      SystemExit becomes a FAILED profile row; the other profiles continue);
    - per pair, catch every Exception (except KeyboardInterrupt/SystemExit), turn it into a FAILED row with
      failure_stage and an exception type, and log the traceback to that pair's stage log;
    - batch-summary.json and batch-index.html are ALWAYS written, also after failures (try/finally).
B2. [PM-confirmed] compat_workflow.py batch returns 3 only on blocked_pairs, and 0 otherwise, even for INCOMPATIBLE
    findings, incomplete required checks or an empty plan. New rule, documented in README, SKILL.md and
    references/workflow.md:
    - 3: the plan is empty, any pair is blocked or failed, or any pair's report is not COMPLETE;
    - otherwise 1: any pair has INCOMPATIBLE findings;
    - otherwise 0.
    Snapshot profiles that cannot be paired (NO_ARCHIVE, ONLY_IN_*) count as incomplete, so exit 3, as in your WP-14
    acceptance. Choosing only pairable profiles with --profiles gives 0 or 1. State this in the docs.
    Add tests for each case.
B3. http.client.IncompleteRead, http.client.HTTPException, socket timeouts and URLError in the remote paths of
    release_plan AND snapshot.py become a clean per-input failure, not a traceback. PM note: snapshot.download and the
    snapshot batch loop catch only (OSError, ValueError, RuntimeError); http.client.HTTPException (for example
    IncompleteRead on a chunked reply) is not among them. Retries apply to it like to OSError. Test with a fixture server
    that cuts a chunked reply.
B4. A remote download stops at the size the plan recorded: bytes beyond it are DOWNLOAD_SIZE_MISMATCH. The 100 GiB
    LIMIT stays only as an upper bound when no size is known.
B5. --sources validation: each side must be a JSON array of strings. A string or any other type is an InputError
    before any filesystem walk. Also refuse "/" or any filesystem root as a source directory.
B6. PyYAML is imported only when a YAML config is actually used (lazy import). batch and plan with JSON inputs work
    without PyYAML; test this with the import blocked.

C. Completion status that agents can reach [medium, high impact on agents]
C1. With the default config (no loader profile, runtime off), STATIC_REPORT reaches COMPLETE almost never, so exit 3
    ("incomplete or infrastructure failure") becomes the normal result (run_summary.py, near the
    `execution != 'COMPLETE' or coverage != 'COMPLETE'` branch). Rule:
    - Checks that the configuration did not request (runtime off, no loader profile) are NOT_REQUESTED. They are
      listed in the summary but do not lower completion.
    - Checks that were requested or are required by the objective and lack evidence still give PARTIAL or
      NOT_EXECUTED, and exit 3.
    - The two top answers (prebuilt_binary_risk, candidate_self_consistency) keep their existing NOT_EXECUTED wording
      when their own inputs are missing.
    Show in your report which checks fall under NOT_REQUESTED in the default config, and confirm that
    the default synthetic demo and a default STATIC_REPORT run now finish with 0 or 1, not 3. PM reviews this list
    before acceptance.
C2. K-11: /proc, /sys and /run are skipped silently while the path inventory says complete. Record them as excluded
    (count, plus the reason VIRTUAL_FILESYSTEM_EXCLUDED) in coverage. They must not lower completion, but they must be
    visible.

D. Extraction limits [medium, security]
D1. SquashFS (images.py, unsquashfs): enforce max_extract_bytes and max_extract_files BEFORE extraction. Use the
    archive's own listing (for example unsquashfs -lls or -stat, inside the same sandbox rules as now) to sum file
    sizes and count entries, and refuse with EXTRACT_LIMIT_EXCEEDED. Also check the result after extraction.
    Test: a small crafted image that would expand beyond a 1 MiB limit is refused without being extracted.
D2. TAR headers: GNU long-name/long-link (L/K) and PAX (x/g) headers are read whole by tarfile before any limit
    applies. Add a streaming pre-check of the raw 512-byte headers that refuses an L/K header over 64 KiB, or an x/g
    header over 1 MiB, with TAR_HEADER_LIMIT_EXCEEDED, before tarfile parses them. Make both limits configurable.
    Test: a crafted archive of about 2 MB that today drives peak RSS above 1 GB is refused, with peak RSS under
    200 MB.

E. Local report browser [medium on shared servers]
E1. F-22: the native server is shared by several users. Add a random per-start access token: required in the first
    URL, then carried by a cookie. Requests without it get 403. Default to a random free port (a --port option keeps
    a fixed port possible), and print the URL with the token. Keep the 127.0.0.1 binding and the Host check.

F. Documentation and repository hygiene [low, except F1]
F1. PUB-2: personal paths are committed while the repository is temporarily public. 22 text files contain
    <codex-workdir>/... (synthetic example reports and manifests, tests/review/*.txt, reports/preflight/*, PM work
    package prompts, DECISIONS/HANDOVER and other docs), 4 files contain <codex-workdir>/..., and the debug paths
    inside the example .so files contain them too. Fix in normal commits:
    - regenerate the synthetic examples with a neutral build and output path (for example /work), and rebuild the
      example .so files with -fdebug-prefix-map (or without debug paths);
    - in docs, replace the paths with placeholders (<codex-workdir>, <server-workspace>);
    - remove reports/preflight/ and reports/review/ from the tree (they are in .gitignore but were force-added; their
      content is summarized in docs/pm already, so check nothing unique is lost first);
    - extend the publication guard so that any absolute /home/<user>/ path in a tracked file fails it (an allowlist
      for test strings that are clearly synthetic only).
    Do not rewrite history; git history keeps the old content, and the owner will make the repository private.
F2. Stale versions: QUICK_START.md, USER_GUIDE.md, RELEASE_NOTES.md, RELEASE_ACCEPTANCE.md, SHA256SUMS and
    PACKAGE_FILES.txt at the root, and the packaged references/USER_GUIDE.md ("v1.5.2 User Guide"), still say v1.5.2.
    - Update the user-facing ones to 1.7.0 (written so that the final VERSION commit only changes the number).
    - Add 1.6.0, 1.6.1 and 1.7.0 sections to RELEASE_NOTES (1.7.0 = snapshot input + this hardening).
    - Remove the root SHA256SUMS and PACKAGE_FILES.txt, or regenerate them as part of the release (say which). The
      HQ package's own SHA256SUMS is the authoritative one.
    - Add a test that fails when a user-facing document names a version other than VERSION as current.
F3. [PM-confirmed] references/workflow.md line 3: `"$SKILL/scripts/compat_workflow.py doctor` is missing the closing
    quote. Fix it.
F4. After the package builder rewrites headings ("v1.5.3 ..."), links still point to anchors like
    #v1.5.3-export-policies, which GitHub-style slugs turn into #v153-export-policies, so they break in the package.
    Make the builder rewrite the anchors consistently, and add a package test that every internal Markdown anchor in
    the package resolves.
F5. ISSUE_REGISTER: close OBJ-1, AGT-1 and F-24 (each with the commit that fixed it); F-16 becomes PARTIAL (cache
    permissions fixed; cached ELF JSON still trusted — v1.7); F-22, K-11 and PUB-2 are closed by this package;
    OPS-4: list the 13 skipped tests with their reasons (optional tools), and keep it open only if a skip hides a
    required check. Add v1.7 items: REPORT-PAGING, F-16 rest.

Delivery
- VERSION 1.7.0-rc2 (a normal commit).
- Rebuild the HQ package twice (byte-identical) into docs/pm/hq-package/v1.7.0-rc2/, and rerun the package acceptance:
  checksums, script byte-equality, the suite from the unpacked package, the demos, T-MARKDOWN-CLEAN, and the new anchor
  test.
- Rerun the SR validation on rc2 through the snapshot batch (the cache holds all archives, so 0 bytes are
  downloaded). Verdicts, review tiers and coverage of the 3 system pairs must equal 1.6.1, and the 2 boot pairs must
  equal your WP-14 results. Report the run-summary.json size before and after, and the batch exit code: it must be 3
  with all profiles, and 1 with --profiles limited to the 5 pairable ones.
- Commit docs/pm/work-packages/WP-13b/ (this prompt, a findings table with one row per item:
  CONFIRMED/NOT_REPRODUCED, the fix commit, the test name, and acceptance evidence as counts only). This is also the
  backup.
- Report: commit SHAs, test counts (source tree and unpacked package), the findings table, the C1 NOT_REQUESTED list,
  the package SHA-256 and size. Do not make the 1.7.0 VERSION commit; PM gives that after acceptance.
Rules: main only; git push / git pull only — no Releases, tags, Actions or API. No credentials, hosts, personal paths
or real package names in commits.
