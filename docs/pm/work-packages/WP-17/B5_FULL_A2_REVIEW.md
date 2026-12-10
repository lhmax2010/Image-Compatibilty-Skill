# Full saved A2 package attribution

Read both entire saved manifests through the bounded streaming reader, retaining
only recorded installed packages and object paths. Build the same
package_attribution.Index used by production enrichment. Count a single recorded
owner as assigned, no owner as unassigned and multiple recorded owners as
conflict. Independently stream every finding's component through each side's
index; no sampling, merged RootFS inference or grade changes.

Each side contains 1,248 installed packages and 3,041 ELF paths: 2,983 assigned,
49 without a recorded owner and 9 conflicting. The 116,662 saved findings divide
into baseline 115,385 assigned / 1,098 unassigned / 179 conflicting and candidate
114,871 / 1,612 / 179. A side's finding count is an association count, not a new
finding population, and role counts must not be added across images.
Unassigned entries have NO_RECORDED_OWNER; conflicts have
MULTIPLE_RECORDED_OWNERS. Both ownership inventories are COMPLETE. Byte identities
and count reconciliation are in B5_FULL_A2_COUNTS.json. Inputs and raw names stay
private and unchanged; installed ownership is not Runtime loading proof.
