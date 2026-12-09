# Plan-only dynamic-loading hints

Versioned and unversioned dynamic-loader imports, library literals from bounded collected configuration text, and plugin-directory objects produce additive, deduplicated hints. They do not resolve providers or infer call reachability, namespaces or execution. Unreadable/oversized configuration text and output-budget overflow have explicit counts. Overflow counts occurrences rather than claiming a complete distinct inventory.

Existing finding-derived plans retain their exact original IDs and remain first in the budget. Import hints already represented by such a plan are not duplicated. Additional hints have empty finding references, explicit UNVERIFIED_HINT / NOT_EXECUTED state, missing frozen-probe requirements and runtime_dispatch_allowed=false. Default display remains plan-only; admission or execution directly from an unreviewed hint is rejected before constructing a runner. No execution authority is added and no original finding is modified.

Four red controls failed before implementation. Final complete suite: 862 run, 848 pass, 14 skips, zero failures/errors. Three existing fixed-count planner assertions were updated to reconcile the additive hint rows while retaining original finding, pin, state, ingestion, SQLite and source-immutability assertions.

Read-only validation on each of two saved SR reports produces 686 hints: 372 import hints, 282 configuration-library hints and 32 plugin-directory hints. No output-budget deferrals; two oversized configurations remain unexamined and make hint collection PARTIAL. Runtime coverage remains NOT_VERIFIED. No device or target execution was used for this work. Raw names and complete reports remain private.
