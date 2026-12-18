# Pair-wide scheduling failures and local detail gaps

The PM accepts the batch-durability implementation and authorizes the W1 pair
propagation correction. Only ANALYSIS_STAGE_TIMEOUT and
ANALYSIS_RSS_BUDGET_EXCEEDED are shared pair-stop reasons, matching the existing
analysis_budget.gate outputs. An explicit frozenset replaces prefix matching.
All layer-local detail, parse and collection gaps retain their layer and side;
none grants COMPLETE or compatibility credit to the affected layer. The
128-MiB detail ceiling, time/RSS/storage guards and effective two-worker job
configuration remain unchanged. VERSION stays 1.10.0-dev; local work only.

Four additional synthetic controls cover detail-cap locality, unlisted
ANALYSIS_ reasons, local parse errors, and genuine shared RSS propagation.
Existing controls retain symmetric deadlines, deterministic order, duplicate
isolation, source identity and traversal bookkeeping. The new cap-locality and
unlisted-prefix cases fail on the old implementation. Saved-input acceptance
uses original per-object COMPLETE preservation, existing intrinsic parse/detail
gaps without upgrading them, interface preservation, exact incompatible sets,
two-run core equality and independent report/ledger checks. No B6 changes are
included in this implementation.
