# WP-8 v1.5.3-rc7

## 1. Step 0

Main matched the requested RC6 base
`7d5259dbcfd189497e850c926d78c499a4af755e`. The prompt was copied
byte-for-byte and the PM's native RC6 acceptance and Kit 13 diagnosis
were recorded, backed up and pushed first in
`0e90930faa53783f70b206263e145beb6e631a18`.
[Native result and decision](../../DECISIONS.md#wp-8-step-0-and-native-rc6-acceptance)

## 2. Changes

- The RC7 commit containing this report implements D-LOCAL-UND in the
  ELF collector and the two report modules, and sets ELF inventory
  cache revision 11.
- The parser continues to omit nameless rows from both symbol inventories.
  The new exemption applies to the name check for qualifying local
  placeholders. Physical row count and index sequence, symbol type
  and visibility, version evidence and the exact sh_info-only warning
  gate remain required.
- The report records `DYNSYM_LOCAL_PLACEHOLDER_ROWS` as an informational
  diagnostic and sums both rows and affected objects by side. RC6's
  valid defined-section anchor rule remains in force.
- `ca7489bb4df407038d4411de5d9bd1b75252c672` publishes Kit 14.

## 3. Tests

| Test | Verified behavior |
| --- | --- |
| `test_t_local_und` | The import-only exception applies to valid LOCAL UND placeholders with the exact warning. The placeholders are absent from both symbol inventories. GLOBAL, WEAK, UNIQUE, ABS, COM, unsupported type or visibility, other warnings and duplicate exports remain blocked. |
| `test_t_local_und_e2e` | A real pair of patched ELF libraries contains placeholders on both sides. RC7 reports the missing export as `INCOMPATIBLE/EXPORT_REMOVED` and counts one placeholder row and one affected object per side. RC6 rejected collection in this fixture and produced no confirmed export-removal result. |
| RC6 anchor tests | Still pass with defined-section anchors and the retained structural controls. |
| Full RC7 suite | 417 run, 404 passed, 13 skipped, 0 failures, 0 errors. Compileall and diff checks passed. |
| Kit 14 suite | 8 passed. Synthetic RC7 in `summary` and `detail` shows the new fields. Saved RC6 and older reports across RC1 through RC5 show `not recorded`. |
| Packaged installation | Archive checksums, byte-identical rebuild, unpacked `doctor`, both new tests, manifest reuse and the packaged Kit 14 on an unpacked RC7 report passed. |

The Ubuntu 2.38 readelf fixture with a defined-section anchor, an UND
placeholder and a duplicate export per side moved from one applied and
two blocked in RC6 to two applied and one blocked in RC7. The remaining
blocker was the duplicate defined entry. No analyzed ELF was executed.

```bash
python3 -m unittest discover -s .agents/skills/tizen-image-compatibility/tests -v
python3 -m unittest discover -s docs/pm/clinesr/tests -v
python3 -m compileall -q .agents/skills/tizen-image-compatibility
git diff --check
```

## 4. Kit 14

SHA-256 `68e66adac02c5c86f109ed558f7828e43e053e00255281253d8c849a086a585f`.
[Usage](../../clinesr/VD-1_PROMPT.md#revision-14)

## 5. RC7 package

The release commit is the commit containing this report. The standalone
`tizen-image-compatibility-v1.5.3-rc7.tar.gz` remains workspace-local.
Its SHA-256 is `35fc07ca2b0defe751f71d055b13612361b5a307d3e1c2358a1411d18be322dc`.

## 6. Deviations and native follow-up

The RC6 negative control reached the general collection gate (exit 3)
because each side contained only the incomplete comparison library.
RC7 reached the normal export decision and exited 1. ClineSR still
needs to measure how many native objects receive the exception and
reconcile any resulting Finding changes.

The first local full suite overlapped the VERSION bump, so the version
test compared an already-imported RC6 value with the RC7 VERSION file.
The acceptance count is from the fresh run on the fixed RC7 tree.
