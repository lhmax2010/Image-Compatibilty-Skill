# WP-20: 1.12 A — triage and performance

Local development from c1b8691 on main. Set VERSION 1.12.0-dev; no push, package, tag, device contact or target execution. All outputs/temp/cache remain workspace-local. Keep native names and private identities out of commits.

0. Measure an unmodified saved-input SR replay first: stages, bytes/files, five largest subdirectories, and codegen same-content/compared/deferred counts.
1. Add triage.csv from existing results only: library/package, confirmed risk count, distinct affected baseline importers, review group count, dominant reasons; sort by distinct importers descending. Put the most affected twenty libraries first in Markdown/HTML, with collapsed detail.
2. Preserve every existing CSV byte-for-byte. Shard object details/evidence, preserve integrity and retrieval by object ID, retain a legacy per-file configuration. Reduce replay file count at least 75%; reduce bytes where feasible.
3. Skip byte-identical codegen pairs; prioritize confirmed-risk/review objects over ordinary objects under unchanged budgets. Record ordering and per-category completion/defer counts.
4. Add download.workers default 4, maximum 16. Complete both preflights before using one shared download pool. Keep validation/receipts/journal/progress order deterministic; any package failure fails all, preserving reason codes.
5. Enforce absolute request deadlines in the body read loop; slow senders must fail DOWNLOAD_TIMEOUT. Remove the superseded known limit.
6. Test each item, including loopback concurrency/slow sends. Pass both full-suite modes. Final SR reuse retains 573 INCOMPATIBLE, 91 confirmed-risk and the 70 old CSV bytes; triage.csv is additive.
7. Commit each item locally and report before/after timing, bytes/files, codegen counts, tests and any deviations. Saved manifest reuse is not fresh codegen collection or Runtime proof.
