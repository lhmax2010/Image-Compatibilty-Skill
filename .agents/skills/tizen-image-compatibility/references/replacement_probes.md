# Static replacement-scenario probes

These additive probes produce UNKNOWN/observational findings and eleven detail CSVs. They never change an existing Finding's ID, status or reason, never enter confirmed-risk, and do not certify Runtime compatibility. The replacement scope and display names are declarations, not causal or build-provenance evidence.

## Workflow job

```json
{
  "baseline": "inputs/old",
  "candidate": "inputs/new",
  "output": "reports/replacement",
  "objective": "STATIC_REPORT",
  "changes": ["compiler", "linker"],
  "engine_config": "engine.json"
}
```

Optional engine configuration:

```json
{
  "comparison": {
    "baseline_toolchain": "toolchain A",
    "candidate_toolchain": "toolchain B"
  }
}
```

`changes` is a list of distinct categories: `libc`, `cxx_runtime`, `compiler`, `linker`, `opt_level`, `kernel_compiler`. The CLI equivalent is `tizen_compat.py --reuse PRIOR_REPORT --changes compiler,linker --output NEW_REPORT`. The fixed conclusions and lightweight static replacement assessment come first. Declared changes focus the detailed check outcomes and unverified checks later in the report. Unconfigured display labels are baseline/candidate; legacy CSV column keys are retained.

## Evidence boundaries

- `section-presence.csv` retains paired section type, flags and sizes; `section-presence-summary.csv` aggregates normalized names. Per-function text/data/debug/linkonce suffixes are grouped, custom names retained. Complete paired tables are required for absence observations. Linker sets require observed baseline imports or recorded relocation references; resolved/stripped references may be unavailable.
- ELF-kind, interpreter and mitigation changes remain UNKNOWN. Missing import or stack evidence is partial. Fortified-import counts do not measure all optimized/inlined protections.
- ARM exception-table contents are read only within the original budget after prior structure parsing; optional failure cannot downgrade that parse. A ten-percentage-point CANTUNWIND ratio rise is an observation. Old manifests without the bytes cannot reconstruct those ratios.
- C++ boundary, exception-provider and 32-bit API-mode rows are side-scoped. They use the existing bounded SONAME/ABI traversal. Incomplete path inventories, ambiguous providers or missing evidence block closure evaluation. This available-set scope is not actual loading, search order, interposition or binding. Mangled standard-type tokens and imported wide APIs are hints, not full signature, macro or type-layout proof.
- NSS and conversion-module file presence does not prove dynamic search or successful initialization. NSS can implement services inside the core runtime. Legacy conversion text and binary caches/includes may be unavailable; locale files do not prove locale behavior. Private-import observations compare the same path on both sides. Only imports absent from a complete baseline inventory produce GLIBC_PRIVATE_IMPORT_ADDED (UNKNOWN/MEDIUM); shared imports are PRE_EXISTING CSV rows only. Core-runtime source-package ownership and conversion-module directories exempt runtime-owned objects. Missing or ambiguous baseline evidence stays NOT_VERIFIED; unknown ownership stays explicit.
- Producer flags are compared per object only when recorded; omitted switches are unknown and mixed translation units remain partial. Without recorded producers the whole check is NOT_EXECUTED.
- Image kernel configuration and module comments remain static evidence, independent of the booted kernel. Compressed modules, unavailable config and missing/mixed compiler evidence stay unverified.

Read `run-summary.json.replacement_checks` for the counts, check states and focused scope. Open the linked CSV for per-object evidence. Existing required-check/ABI/Linking/Runtime rules remain unchanged. Zero new findings from an unverified probe are not a clean result.

## Triage provider observations

triage.csv annotates alternative_provider as POSSIBLE only when every observed baseline-importer association for every confirmed risk in that library has a matching-type, symbol/version-compatible export in another candidate object reachable in the bounded observed DT_NEEDED name graph. Default lookups require a default/unversioned alternative. This graph may over-approximate ambiguous or missing search-path/namespace choices, and the original baseline consumer contract is retained. It is not actual loading or verified satisfaction; absent evidence is NOT_OBSERVED_OR_UNVERIFIED. Mixed coverage is PARTIAL. Uncovered confirmed-risk libraries rank first, all-association possible-alternative libraries next, and review-only libraries last; ordering within each group retains the original importer/risk sort. No Finding or confirmed-risk count is downgraded.

## Lightweight static assessment and diagnostics

Proven failures counts existing INCOMPATIBLE Findings and separately names importer-evidenced confirmed risks. Cannot determine reports unresolved required-check gap occurrences and evidence-requiring MEDIUM-or-higher UNKNOWN Findings by reason. These populations overlap and cannot be added. Replacement-probe observations and LOW/INFO UNKNOWNs remain collapsed Reference observations. Checked without issues counts COMPLETE coverage obligations with COMPATIBLE/IDENTICAL outcomes, not all informational Findings. Examples are limited to five per group; full reason counts are in run-summary.json. This is presentation only, not the deferred comparison-goal policy. Runtime behavior and external contracts remain unverified.

PRELINK_REMOVED/PRELINK_ADDED produce at most one performance observation per ELF. The former security duplicate is omitted. If both directions occur, the removal observation is retained and the section CSV still records both directions. Other Findings keep their decoded identities and content.

Failure summaries expose relative skill-script paths, line numbers and function names under errors[].frames. Standard-library paths are reduced to basenames and other external paths are masked. The owned run.log contains the same code positions. Public reason codes remain visible, while input-dependent exception messages, source lines and locals are omitted. Native-validator work receipts carry the same frames.
