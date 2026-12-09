# rc6 baseline integration and scope review

Part A published final 1.8.0 at c0ea025bfb031e28f5acf94b9351787ffc3ae39e; Part B published documentation at 3db5e5cfb7d4ec88ab517760304575ddca0fc51c. Each was independently fetched and matched origin/main. The root checkout stays at Part B, with owner inputs untouched.

Sixty-four unpublished development commits were rebased onto Part B; full old-to-new mapping is in RC6_REBASED_COMMITS.json. No published commit was rewritten or force-pushed. One initial document-resolution attempt was backed up and safely restarted after detecting omitted published text; every commit in the final rebase retains the published decision.

## Resolution by file

- docs/pm/DECISIONS.md: Retain both the final publication decisions and every maintenance decision.
- .agents/skills/tizen-image-compatibility/SKILL.md: Use current development version; retain final 1.8.0 history, published baseline and version-scoped limitations where applicable.
- .agents/skills/tizen-image-compatibility/VERSION: Use current development version; retain final 1.8.0 history, published baseline and version-scoped limitations where applicable.
- .agents/skills/tizen-image-compatibility/references/QUICK_START.md: Use current development version; retain final 1.8.0 history, published baseline and version-scoped limitations where applicable.
- .agents/skills/tizen-image-compatibility/references/USER_GUIDE.md: Use current development version; retain final 1.8.0 history, published baseline and version-scoped limitations where applicable.
- CHANGELOG.md: Use current development version; retain final 1.8.0 history, published baseline and version-scoped limitations where applicable.
- README.md: Use current development version; retain final 1.8.0 history, published baseline and version-scoped limitations where applicable. Retain new candidate entry and historical 1.8.0 limitations; move historical sections before appended current-feature sections.
- RELEASE_NOTES.md: Use current development version; retain final 1.8.0 history, published baseline and version-scoped limitations where applicable. Retain current candidate entry and place the published final history next to historical 1.8.0 entries.
- docs/pm/hq-package/README.template.md: Use current development version; retain final 1.8.0 history, published baseline and version-scoped limitations where applicable.
- compat/core.py: automatic merge; final bytes equal the rc5 source. One DEBUGINFOD isolation empties URLs and uses Tools.raw/.debug-cache. Both legacy and maintenance environment controls pass in G1.
- compat/report.py: automatic merge retains the version-scoped limitation provider; no compatibility classifier was changed.
- compat/release_limits.py: retain the legacy gate and add only four true 1.9.0 boundaries with separate rendering controls.

## Gates before sealing

G1: 843 tests in each source environment, 13 ordinary / 19 restricted-PATH skips, zero failures/errors. The immutable source snapshot has 795 files and remains unchanged. G2: compileall, twelve shell syntax checks, ordinary/staged diff checks and publication guard pass. Source test_release190 has four distinct Markdown/HTML limitation controls and one version-boundary control. The inherited test_release180 and maintenance DEBUGINFOD controls pass unchanged.

G3–G5 are pending independent build/replay/kit verification; no candidate push is authorized by this intermediate record alone.

## Accepted remaining limits

D3 PARTIAL: 3033.6 s historical SR wall versus 2700 s target; C12 Phase 2 is saturated at 1800 s by design. No performance changes, durability relaxations or resource-threshold changes. Runbook scheduling allows about 60–70 min for native VD. B3 is cancelled. R16 remains Preview until same-build native listing equality, both loss classes, cleanup VERIFIED and SYSTEM_PRODUCT_DATA execution are confirmed. Formal product Runtime remains UNKNOWN. No device contact or target execution occurred.

The rc5 directory remains byte-identical to its pre-rebase tree. No old archive or historical report is overwritten; rc6 is sealed in a new directory.
