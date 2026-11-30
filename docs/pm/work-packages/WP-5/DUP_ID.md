# DUP-ID preparation

[The permanent fixture](../../../../.agents/skills/tizen-image-compatibility/tests/test_wp5.py)
builds a shared object with two defined exports and two undefined imports.
`test_duplicate_origin_fixtures_keep_current_grading` changes the names in
one real ELF64 dynamic symbol table to make three collision shapes. GNU
`readelf` and the normal collector are run on all three objects. The edit
intentionally leaves the symbol hash tables untouched. It exercises extraction
and grading only.

| Source | glibc lookup implication | ABI analysis |
| --- | --- | --- |
| Export + export, same unversioned name | Within one object, eligible definitions are visited in hash-chain order. The first matching eligible definition can win. Selection also depends on binding, scope, type, visibility and any version constraint. | Ambiguous when different eligible entries claim the same public identity. A manifest name alone cannot determine the selected definition. |
| Import + import, same name | Undefined rows express relocations and do not supply a definition for another object. Identical requests can resolve to the same acceptable definition. | Harmless for export identity by itself. Compare the full import contracts first. Changes in version, required provider, binding, relocation or lookup scope can matter. |
| Export + import, same name | The defined slot is eligible as a provider. The undefined slot is an input to resolution for its own referencing relocation. | Harmless for uniqueness of the defined export when it is the only eligible definition. Keep the import and its independent attributes. |

The lookup model refers to glibc `elf/dl-lookup.c` and its candidate checks
before accepting a definition. LOCAL symbols are excluded. Weak binding
policy, GNU unique binding, default and nondefault versions and loader
scope can alter a result. A matching display name is insufficient evidence
of a matching GNU version or provider.

All three controls still yield `DUPLICATE_DYNSYM_IDENTITY` and incomplete
inventory for a changed or unpaired object. For a separate byte-identical
pair, IDENT can prove zero ELF byte differences even when the symbol
inventory is incomplete. No fixture is loaded. Native hash-chain behavior,
relocation behavior and the distribution in actual VD packages remain
unmeasured. DUP-ID classification waits for revision 8 data and PM decision.
