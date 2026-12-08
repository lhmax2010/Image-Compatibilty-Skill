# Overnight count-only kit

Revision 3 SHA256: `ad8ccd5d3a0c1e60eeb308ce08adeaa6eacad6cb3d19d47a48c4405f59c98790`.

The kit reads a bounded small summary and a validated exchange file. Its fixed numeric vocabulary includes all demo-tier layer counters, safe status codes, stage wall/worker time, process RSS high-water marks, budgets and named gaps. Unknown denominators remain null. It never loads the whole findings report. Missing or nonregular summary inputs fail without blocking or revealing their paths.

Accepted native output: 34 exchange items, 16262 compact bytes; synthetic output: 2 items, 1266 bytes. Both match the original exchange bytes and SHA exactly. Outside the delimited exchange block, forbidden path/library/version markers have zero matches. Private resolution maps, raw evidence and native identifiers never appear in stdout.

Four layer-summary controls pass, including budget metrics, exact-block SHA, absent layers, oversized JSON and a FIFO. Twelve exchange tests cover all fingerprint methods, both architectures, authorization/identity failures, unresolved/duplicate targets, oracle classification, timeout, redaction, retained raw evidence, history and the synthetic round trip. Empty successful loader output remains inconclusive. The classifier only interprets recorded/fake text; actual loader dispatch remains blocked because target-code nonexecution is unproven.

Per-item evidence hashes now refer to actual retained private JSON files linking operation-record hashes. Import preserves the canonical plan/results in a separate projection, shows an escaped local Finding join and never mutates original static records. Wrong-plan or duplicate prior history is rejected. The 100-entry history budget refuses further imports instead of truncating old records. Missing authorization remains blocked even for an empty plan. These are fail-closed scope corrections, not detector-grade changes.

The final immutable source snapshot passes 778 tests in both environments: normal 765 PASS / 13 SKIP; restricted PATH 759 PASS / 19 SKIP; zero failures/errors. The source file identity map is unchanged after both runs. Host compileall, shell syntax and whitespace checks pass. Installed package acceptance repeats these checks against its own shipped subset; no source result substitutes for that run.
