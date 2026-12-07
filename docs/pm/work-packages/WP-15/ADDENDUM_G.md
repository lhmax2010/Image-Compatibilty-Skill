# Part G — agent-drill follow-up

The PM reports an agent drill with accepted 1.7.0: results equal the prior comparison, wall time 640 seconds and compact summary 47,993 bytes. Include these requirements in 1.8.0-rc1.

1. Workflow run and batch persist final exit code/meaning, end state and wall time in run-summary.json and run-receipt.json. Status exposes the completed exit. Document the ownership marker separately.
2. Add count-only incompatible reason, observed-importer and review-kind headlines to the compact summary.
3. Every requested incomplete check gets reason-code counts in execution.partial_reasons. Header inputs proven absent remain NOT_APPLICABLE. The PM will provide the real server reasons; do not invent them.
4. Skill instructions redirect long-run stdout/stderr to an output-local log and poll status; the JSON receipt is authoritative. Explain exit 3 with a complete report as partial requested evidence, distinct from infrastructure failure. Preserve exit-code rules.
5. Keep synthetic regressions for the new receipt, counts and partial-reason contracts, including terminal detachment.

Main only; ordinary Git push/pull; no native component names or target-binary execution.

## Continued — server reason evidence and decisions

The PM supplied a compact-summary identity prefix f138db5c and reported readelf PARTIAL entries with empty reasons: four baseline errors and one candidate error. G6 requires reason-code counts on every partial/failed collector, using the applicable export-gap categories.

G7 changes the default for image/RUNTIME_ROOTFS lexical Header checks to NOT_REQUESTED, including rootfs trees containing incidental Header files. Explicit configuration requests are required. Found Header files are an informational count. Requested checks with proven empty inputs remain NOT_APPLICABLE; genuine requested incomplete inventories remain partial.

G8 requires reconciliation or distinct labels for all removed-export observations with importers (203) and the confirmed prebuilt-risk subset (202). Do not force counters to match different populations.

G9 reports unique-content export gaps: baseline 13, candidate 3; row-consistency 5/1, version-record consistency 4/1, readelf diagnostic 1/1, and an unspecified incomplete-object count. Parser changes are prohibited until the anonymized structural server evidence arrives. No new structural evidence has been supplied yet.

G10 adds requirement counts by_kind and by_reason, including ALSO_UNSATISFIED_IN_BASELINE, to both the system-only and combined system/product/data kit summaries, so the contribution of the additional partition is measurable. No native component names are published.
