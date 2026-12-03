# Status, severity and CI policy

Statuses and severity are separate. Different does not imply incompatible.

| Status | Meaning |
|---|---|
| IDENTICAL | Measured interface surface equals the baseline; no conclusion about unmeasured dimensions |
| COMPATIBLE | Evidence supports the specific change/test, such as an added export, release-only metadata or successful deterministic probe |
| INCOMPATIBLE | Confirmed missing/changed exposed contract or observed regression against a valid baseline |
| UNKNOWN | Missing tools/debug info/SDK/environment, incomplete input, ambiguous semantic change or unexecuted check |
| NOT_APPLICABLE | No detected userspace subsystem for a scoped check; does not infer physical hardware absence |

Default CRITICAL findings: ELF class/endian/machine mismatch; missing required dynamic loader when collection is complete. HIGH: missing export/version, changed data/TLS size/type, removed public header/unconditional prototype, missing command, missing DT_NEEDED provider, incompatible D-Bus contract, confirmed header/behavior regression. MEDIUM: ambiguous configuration/SDK/interface differences. LOW: environment provenance and optional binary-size budget. INFO: additions, normalization and explicit coverage limitations. File metadata or policy changes remain unknown without effective access-control evidence.

`severity_overrides: {abi: CRITICAL, performance: MEDIUM}` changes severity by dimension. `ci.fail_on: HIGH` fails only INCOMPATIBLE findings at HIGH or CRITICAL. `--strict` additionally fails **every UNKNOWN**, regardless of severity; offline runs normally have unknowns. Excluded dimensions do not contribute severity failures, but a configured minimum-coverage threshold on an excluded dimension fails. Global report status remains UNKNOWN when coverage is incomplete, even if CLI exit is 0. Performance size-budget failures remain their own dimension, never ABI/API failures.

The finding confidence is high for direct complete symbol/contract evidence, medium for static contextual changes, low where tool/type coverage is insufficient. Explain evidence and recommended verification instead of treating confidence as a probability.

Collector execution is reported independently of image compatibility and verification coverage. By default, a failed critical collector returns exit 3 after writing reports. Examples include failure on every detected ELF for a side or failure to query a recognized installed RPM database. Partial ELF collection keeps per-object UNKNOWN, records the failures and keeps the configured compatibility, strict and coverage thresholds in force. A missing RPM database, SDK, runtime adapter or optional debug tool leaves the corresponding coverage unavailable. To reproduce earlier exit semantics, set `ci.fail_on_collector_failure: false`. The report still records execution failures.

## WP-1 dynamic symbol change reason codes

| Observed change | Status | Severity | Reason code |
| --- | --- | --- | --- |
| FUNC and GNU indirect function transition | UNKNOWN | LOW | IFUNC_TRANSITION |
| NOTYPE and FUNC or OBJECT transition | UNKNOWN | MEDIUM | NOTYPE_ANNOTATION |
| OBJECT and function-kind transition | INCOMPATIBLE | HIGH | KIND_CHANGED |
| Transition into or out of TLS | INCOMPATIBLE | HIGH | TLS_KIND_CHANGED |
| Existing OBJECT or TLS size decreases | INCOMPATIBLE | HIGH | DATA_SIZE_DECREASED |
| Existing OBJECT or TLS size increases | INCOMPATIBLE | HIGH | DATA_SIZE_INCREASED |
| GNU_UNIQUE or UNIQUE becomes GLOBAL | UNKNOWN | MEDIUM | GNU_UNIQUE_DROPPED |
| Other binding or visibility changes | UNKNOWN | HIGH | SYMBOL_BINDING_CHANGED or SYMBOL_VISIBILITY_CHANGED |

Indirect function transitions need resolver and target evidence. Clang does not emit GCC's STB_GNU_UNIQUE binding; a GLOBAL replacement can change identity and lifetime with RTLD_LOCAL and dlclose. The observed binding change does not establish a runtime failure. Duplicate decorated identities are UNKNOWN with `DUPLICATE_DYNSYM_IDENTITY`. Incomplete candidate inventories keep symbol absence unconfirmed.

## WP-2 repository severity

A SONAME removed from a fully covered repository is HIGH INCOMPATIBLE. Incomplete evidence or competing providers leave a MEDIUM UNKNOWN. Unpaired executables are LOW UNKNOWN. Available-set requirement failures use the baseline control and candidate disclosure before they can be HIGH INCOMPATIBLE. A weak versioned reference or a need already unsatisfied on the baseline is LOW UNKNOWN. An unversioned import outside the observed closure is MEDIUM UNKNOWN.

Only repository payload comparisons downgrade OBJECT/TLS size changes across mismatched instrumentation profiles to MEDIUM UNKNOWN. The original sizes remain evidence. Instrumentation symbol additions carry INFO and an explicit reason code. A split debug pair's export surface is INFO NOT_APPLICABLE.
## Resource and additional metadata outcomes

Static resource budgets are reported under `resource_gate` as
`NOT_CONFIGURED`, `PASS` or `FAIL`. Size measurements contribute no
compatibility Findings or review decisions. Performance coverage units
are informational. `resource.ci_gate: true` adds a measured resource
failure to the CI gate and causes exit 1. Execution-integrity failures
retain exit 3 and take priority.

| Reason | Status | Severity |
| --- | --- | --- |
| `WEAK_DEPENDENCY_CHANGED` | COMPATIBLE | INFO |
| `SCRIPTLET_CHANGED` | UNKNOWN | LOW |
| `TRIGGER_CHANGED` | UNKNOWN | LOW |
| `MIXED_CXX_RUNTIME` | UNKNOWN | MEDIUM |
| `MIXED_UNWINDER` | UNKNOWN | MEDIUM |

Compare script hashes and interpreter settings before install or upgrade
validation. The compiler-runtime mixed checks require a complete closure.

Image available-set requirements use repository obligation grading, including
the baseline control and incomplete-inventory gate. Module import CRC and
version magic changes are HIGH UNKNOWN. The module finding records import
counts and the kernel/module pairing action.
