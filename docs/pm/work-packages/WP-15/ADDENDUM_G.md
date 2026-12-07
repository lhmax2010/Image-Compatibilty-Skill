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

G9 reports unique-content export gaps: baseline 13, candidate 3; row-consistency 5/1, version-record consistency 4/1, readelf diagnostic 1/1, and an unspecified incomplete-object count. Parser changes are prohibited until the anonymized structural server evidence arrives. At that earlier point no structural evidence had been supplied; addendum 3 below supersedes this hold.

G10 adds requirement counts by_kind and by_reason, including ALSO_UNSATISFIED_IN_BASELINE, to both the system-only and combined system/product/data kit summaries, so the contribution of the additional partition is measurable. No native component names are published.

## Continued — structural diagnosis now supplied (addendum 3)

The PM reports 16 incomplete export inventories representing 13 unique contents on the native system partition, using GNU readelf 2.38. These are diagnosis/expected-acceptance inputs, not local native execution results.

- G9a / D-OS-BINDING: five baseline objects and one identical candidate object, 29 rows. Multi-token `<OS specific>: N` and `<processor specific>: N` bindings must parse as one token. Map 10 to GNU_UNIQUE with existing unique-binding policy. Preserve other numbers as BINDING_N with unknown semantics. Check dynamic/static symbol-table and relocation parsers; never assume an unknown binding is global.
- G9b / D-COPY-VERSION: four baseline and one identical candidate executable. Defined required-version symbols are imports backed by copy or local definition, independent of binding. Record the requirement file, remove them from export-version checks, and share the GLOBAL/WEAK path. Preserve real missing-version and missing-provider controls.
- G9c / D-READELF-OPTIONAL-EXIT: three baseline objects fail only optional -A with exit 1 and empty stderr. Retry without -A, then without -n if appropriate; successful clean fallback marks omitted attributes/notes NOT_VERIFIED. Any stderr, truncation or tool failure remains incomplete. Retain every attempt's evidence.
- G9d / D-MALFORMED-ELF: one baseline and one byte-identical candidate, 1,464 bytes, unknown type and provably invalid section/program header geometry. Classify MALFORMED_ELF outside the export denominator, count malformed_elf_files in coverage, and preserve byte-identical observation without promoting runtime/ABI validity.

Use synthetic readelf-shaped text only, without native names. Expected native acceptance: unique-content export coverage 100% on both sides; these causes no longer make export_inventory/collectors partial; new Finding deltas only arise from the five previously unread group-A objects, reported by reason. The server must measure those outcomes; local synthetic acceptance cannot substitute for them. Keep VERSION 1.8.0-rc1 and rebuild the candidate after these fixes. The earlier local pre-addendum archives are intermediate evidence only.
