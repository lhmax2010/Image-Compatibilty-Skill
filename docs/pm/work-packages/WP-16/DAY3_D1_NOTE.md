# DAY3 D1 priority clarification

The owner supplied the VD unknown-requirement population: 16,057 of 16,412 are ALSO_UNSATISFIED_IN_BASELINE (97.84%, approximately 98%). UNVERSIONED_SYMBOL_NOT_IN_CLOSURE accounts for 327; the remaining 28 are not assigned a more specific reason by this note. These are owner-relayed counts, not a new local VD run.

D1 device items prioritize closure-symbol and inventory-incomplete consumers, then other non-baseline-preexisting reasons, then at most five baseline-preexisting items. The existing twenty unknown-consumer, forty total-item and sixteen-KiB exchange limits still apply. Deferred items remain counted. Available space does not authorize more than five baseline-preexisting samples. Native findings and their IDs, statuses and reason codes are unchanged.

B3 is CANCELLED FOR THIS RELEASE, superseding the earlier pending/deferred wording. Its execution status remains NOT_EXECUTED with IMAGE_DEFAULT_CONTEXT_REFINEMENT_CANCELLED_FOR_RELEASE. Do not implement it or use this note to upgrade unknown requirements.

Full-population counters and device sample counters are separate. Baseline-consumer requirements evaluated in the candidate available set are also separate from candidate-own self-consistency. Report the full baseline-preexisting share using complete aggregate counters; absent/invalid counters yield UNKNOWN, never a percentage from bounded finding examples. Regenerated plans have new hashes and require new owner authorization. Old plans, reports, packages and observations remain historical, without silent rewriting.

No device contact, target execution, new static collection or remote operation is authorized. Publication remains held under the existing baseline gate.

## Observed validation

Five new controls reproduced three assertion failures and two missing-contract errors before the patch, then all passed. Full source regression runs 836 tests with zero failures/errors (13 normal and 19 restricted-PATH skips). Script/test bytes equal the immutable restricted-PATH snapshot for 242 files. Compileall, shell syntax and diff checks pass. DAY3_D1_VALIDATION.json records exact names and counts.

Read-only regeneration of the existing SR report takes 22.50 seconds: 33 to 25 items, 16,325 compact bytes, twelve unknown-consumer items (seven inventory-incomplete and five baseline-preexisting), eleven new-risk items, one CPU item and one aggregate identity item. Freer packet space permits 27 of 86 identity objects; 59 remain unobserved. Source hashes and the all-record source identity are unchanged. Full SR unknowns remain 1,737 of 1,744 baseline-preexisting (99.60%), distinct from the owner-relayed VD 97.84%. This does not re-run static analysis or establish runtime results.
