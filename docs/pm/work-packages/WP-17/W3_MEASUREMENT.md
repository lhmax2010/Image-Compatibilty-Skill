# Structural efficiency measurement contract

The PM accepts the previous STOP and authorizes measurement before optimization.
All resource limits, validation and the default worker configuration stay fixed;
only the explicitly requested 500-pair comparison may use four workers. No
product collector or compatibility rule is changed during M1. Development stays
local at 1.10.0-dev, with no target execution, device access or push.

The opt-in diagnostic module is tools/profile_structural.py. It wraps the
existing functions, returns their unmodified values, and retains CRC, fsync,
timeout and process-group verification. Numeric object ordinals and side labels
replace input paths in snapshots. Actual input formats and TAR/RPM extraction
counts are observed; archive extraction is not assumed to be the bottleneck.

Stage totals are exclusive active thread seconds: archive recognition, payload
reads/hashing, external execution, parsing, evidence serialization/publication
and residual work. Inclusive submetrics break out each layer, tool spawning,
capture/drain/cleanup, compressed read-back and fsync. Inclusive submetrics must
not be summed with their parents. Eager-submission queue waits are reported
separately as count, total, P50/P95/max; they overlap running work and are not
added to elapsed time or the active-cost percentage denominator.

Object read accounting means actual logical Python read results, read sessions
and full-hash calls. External input passes and exact repeated invocations are
separate counters: they do not assert that an external tool consumed every byte,
or that an mmap fetched every page from disk. Physical disk/page-cache bytes are
not inferred from a file size or command count. All paths used for correlation
remain in memory, never in measurement snapshots.

The full run observes structural precollection and the entire original Phase 1,
then intentionally stops before comparison/codegen. This is measurement rather
than a compatibility verdict. Budget-censored observations stay incomplete.
Fresh, independently extracted inputs/caches are used for the deterministic
500-pair two-worker and four-worker reference runs; neither changes defaults.
All reports, caches, temporary files and original evidence stay in the workspace.

Projection must report the measured coverage and censoring, known repeat costs,
parallelism assumptions and uncertainty. It must not treat all waiting time as
removable work. If even an optimistic elimination of identified repeats leaves
Phase 1 above 1,200 seconds, stop before M2 and request the PM's decision.

Host controls verify exclusive timing, distributions, preserved byte reads,
absence of source paths in snapshots, unchanged nonempty findings CSV and
byte-identical derived artifacts with profiling enabled versus disabled. The
profiler must restore original static-method descriptors after use.
