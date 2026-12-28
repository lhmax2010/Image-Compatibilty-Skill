# WP-21 — replacement-scenario probes

Local development based on main 002dcd8; origin/main recorded at c1b8691. VERSION remains 1.12.0-dev. Each item gets a separate local commit and synthetic tests. No push, package, download, device contact or target execution. Temporary outputs stay workspace-local.

Implement, in order: section presence and normalized summaries (including build-ID, hash, prelink, unwind and referenced linker-set observations); ELF kind transitions; hardening regressions; ARM unwind-table coverage; configurable comparison labels; optional replacement changes with focused results and uncovered checks; cross-C++ runtime standard-type boundaries; conflicting exception/unwind providers; inferred 32-bit time64/large-file modes; glibc dynamic components and private imports; producer-derived compiler flag comparisons; kernel compiler/CFI observations.

All new Findings are UNKNOWN/observational and excluded from confirmed risk. Existing Finding ID/status/reason fields must remain unchanged. Missing evidence is not absence or compatibility. Reuse the existing structure, symbol, provider and debug-evidence engines. Tests use fabricated inputs, never native package identities.

Acceptance: both full source-suite modes pass; saved SR replay retains all original core records and 573 INCOMPATIBLE / 91 confirmed risks. Count new reasons independently. Explain substantial deviations from approximately 2503 build-ID losses and 634 hash losses. Update limitations and coverage mappings; report per-item commits, tests and validation boundaries.
