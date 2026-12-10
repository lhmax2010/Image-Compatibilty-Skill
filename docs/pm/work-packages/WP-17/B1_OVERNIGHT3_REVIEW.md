# Original-layer coverage regression: reproduced, not yet closed

An independent streaming comparison of the two preserved fresh reports reproduces
216 missing UNKNOWN records: RELRO_REDUCED 211, RELRO_REMOVED 4 and
TLS_MODEL_CHANGED 1. All 216 source components have unchanged bytes in each image;
all changed candidate structure observations went from COMPLETE to PARTIAL with
ANALYSIS_STAGE_TIMEOUT. The original reports remain unchanged.

Both runs exhausted the same shared 1,200-second cheap-phase deadline. The phase
clock includes original interface collection and all other image work before the
candidate finishes. It is checked at the additional-analysis boundary and again
inside structure collection. Consequently an otherwise unchanged structure task
can be skipped when unrelated earlier work consumes that clock. The added
function observer runs later, in Phase 2; blaming its decoder for Phase 1 loss
would be unsupported. The exact source of the wall-time variation is not proved.

No budget increase, copied historical finding or inferred compatibility is used
as a fix. A new unchanged-input fresh comparison is required before claiming
zero loss. The new paired-codegen regression separately proves that Phase 2 does
not mutate already collected original interface and structure evidence; it alone
does not close this fresh-collection regression.
