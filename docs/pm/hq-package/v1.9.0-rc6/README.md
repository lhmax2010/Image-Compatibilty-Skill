# 1.9.0-rc6 candidate seal

This is the unchanged fixed-build archive. Its two local builds remain byte-identical: SHA256 `8d347d7297f092d9422e9e14a4ffa7affcdbec1da4d94d5be200170c54513be4`, 744108 bytes, 266 files and 116 Git-equal scripts. Source and installed ordinary/minimal-PATH suites, demos, Markdown, checksum, anchor and disclosure checks passed previously; their exact evidence is retained in ACCEPTANCE.json. No code, test or packaged document changed for this seal.

The original replay gate correctly stopped when fresh-collection DWARF UNKNOWN records were absent under manifest reuse. The PM amended the gate to compare like-for-like reuse outputs and independently validate the saved plan, artifacts and JSON/CSV. G4a/G4b now pass under that ruling, without rerunning analysis. The 2135 per-object DWARF_ABI_UNAVAILABLE UNKNOWN findings were not resolved or proved compatible. See the full original wording, failure and ruling in ACCEPTANCE.json.

G4a reconciles 38800 records on both sides, zero differences and 231 INCOMPATIBLE each. G4b retains 25 items, categories 1/12/11/1, test types 1/14/9/1 and unknown reasons 7/5, within 40 items and 16 KiB. All saved replay gzip artifacts and JSON/CSV are independently verified. G5 rehearses kit revision 7 against the frozen installed tool and saved native output.

The preceding candidate is superseded by this record only; its directory and every earlier archive remain unchanged. D3 PARTIAL is accepted, B3 is cancelled, and R16 remains Preview. Formal product Runtime is UNKNOWN. No device contact or target execution occurred. Normal main publication is conditional on the final fast-forward and disclosure checks; no tag, PR, Release, workflow or API is used.
