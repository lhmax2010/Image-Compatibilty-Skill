# Part G — agent-drill follow-up

The PM reports an agent drill with accepted 1.7.0: results equal the prior comparison, wall time 640 seconds and compact summary 47,993 bytes. Include these requirements in 1.8.0-rc1.

1. Workflow run and batch persist final exit code/meaning, end state and wall time in run-summary.json and run-receipt.json. Status exposes the completed exit. Document the ownership marker separately.
2. Add count-only incompatible reason, observed-importer and review-kind headlines to the compact summary.
3. Every requested incomplete check gets reason-code counts in execution.partial_reasons. Header inputs proven absent remain NOT_APPLICABLE. The PM will provide the real server reasons; do not invent them.
4. Skill instructions redirect long-run stdout/stderr to an output-local log and poll status; the JSON receipt is authoritative. Explain exit 3 with a complete report as partial requested evidence, distinct from infrastructure failure. Preserve exit-code rules.
5. Keep synthetic regressions for the new receipt, counts and partial-reason contracts, including terminal detachment.

Main only; ordinary Git push/pull; no native component names or target-binary execution.
