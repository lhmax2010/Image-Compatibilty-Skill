# User Guide

Current release family: 1.8.0. See VERSION in the Skill for the exact release identifier.

The complete [v1.8.0-rc1 User Guide](.agents/skills/tizen-image-compatibility/references/USER_GUIDE.md) ships inside the Skill directory at `references/USER_GUIDE.md`. It covers project and user Cline installations, CLI configuration, report browsing and querying, Impact, History, optional SDK builds, SDB authorization, exact binding and expected-test reconciliation.

Use the [Quick Start](QUICK_START.md) for an independent CLI install or follow the [Cline installation steps](.agents/skills/tizen-image-compatibility/references/USER_GUIDE.md#install-for-cline-or-use-the-cli).

The v1.6 [resource and runtime report guide](.agents/skills/tizen-image-compatibility/references/USER_GUIDE.md#resource-budgets-and-runtime-families)
describes resource CI, RPM header changes and compiler-runtime closure coverage.

### Images without loader configuration

For a static image comparison, read `statistics.requirements` in
`run-summary.json`. The `IMAGE_AVAILABLE_SET` scope compares baseline consumer
requirements against the observed ELF providers in each input. The `by_kind`
counters include satisfied, failed and unknown requirements. Use
`requirement-findings.csv` for individual changes and the per-side closure
counters in `compiler_runtime_summary` for mixed-runtime observations.
