# Alternative-provider research — counts only

Research only; no grading or provider resolver behavior changes. Input is the saved accepted structural-coverage validation report; source identities are retained in workspace-local SR_SOURCE_IDENTITY.json. No device contact or target execution occurs.

| Population | Count |
| --- | ---: |
| INCOMPATIBLE | 573 |
| Export removals | 572 |
| Data-size increase, outside export-removal lookup | 1 |
| Removals with a same-symbol/version export in another candidate available object | 113 |
| Removals with observed baseline importers | 91 |
| Removals without observed baseline importers | 481 |
| Observed-importer removals with an alternative in at least one name-based dependency graph | 90 |
| Observed-importer removals with an alternative for every observed importer | 90 |
| Above with every graph uniquely resolved and complete by inventory | 1 |
| Observed consumer associations | 8672 |
| Associations with a possible alternative | 8669 |
| Distinct observed consumers | 179 |
| Associations whose consumer is a DSO without a proven root execution context | 8672 |
| Confirmed downgrades | 0 |

The observed-importer population independently reconciles to the source compact-summary count of 91. For each removed export, index candidate dynamic exports by exact normalized symbol/version and eligible binding/visibility; consider both unversioned and default-version lookup where applicable. Exclude the changed original provider. Build a transitive graph from each baseline consumer's dependencies using ABI-matched unique candidate SONAME/basename identities. Ambiguous or missing edges are recorded, never guessed. Across observed associations, 292 ambiguous-provider and 833 unobserved-provider edge occurrences remain; these are repeated association-level observations, not distinct objects. The inventory-complete graph count of one still lacks a proven root and Loader environment.

Both candidate Loader environment completeness and cache completeness are false. This graph is a possibility bound, not actual search-path resolution. It cannot establish startup scope, inherited search paths, namespace, interposition, preloads, dlopen, secure execution or provider selection. Name/version availability does not by itself prove calling convention, object/TLS layout or runtime behavior.

The existing resolver already requires the missing environment/root/security/version evidence before confirmation. Do not relax it or globally downgrade export-removal Findings. An export removed from its provider remains a provider contract change even when another object exports the same name. A future scoped feature could attach ALTERNATIVE_PROVIDER_OBSERVED evidence without changing that contract. Confirming consumer satisfaction requires a complete, unambiguous authorized Loader model, baseline consumer execution context, matched versions and ABI, and all relevant consumers resolved to the alternative. Any proposed provider-level downgrade needs a separate owner policy and must retain UNKNOWN when evidence is incomplete. This work implements no such policy.

Method implementation, raw names and full manifests stay local. Only aggregate counts and the method are committed.
