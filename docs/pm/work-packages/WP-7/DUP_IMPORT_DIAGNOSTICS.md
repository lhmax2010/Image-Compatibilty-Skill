# WP-7 duplicate-import diagnostics

RC5 recorded 343 duplicate-identity objects per native side and accepted
zero through the informational import-duplicate exception. Kit 12
replays the RC5 checks for those objects from the existing report. It
uses the manifest diagnostics, the exact decorated symbol identities,
the readelf command receipts in `collection.log`, and the content-addressed
stderr evidence. For an inconsistent table it also reads the associated
stdout to count row-check failures. It streams manifests one object
at a time and reads evidence one bounded line at a time.

| Output | Meaning |
| --- | --- |
| `outcomes` | One outcome per object. Observed blockers take precedence over missing evidence. An eligible object passed the replay checks. |
| `blocked_by` | Each observed failed condition counts at most once per object. An object can have several blockers. |
| `top_blocker_combinations` | Up to 12 most frequent sets of blockers. |
| `unverified_by` | Missing, corrupt or ambiguous supporting evidence. A missing receipt can occur in a regenerated report. |
| `row_details` | Failed raw dynsym row checks for objects marked `ROWS_INCONSISTENT`, including an unnamed nonzero LOCAL row. |
| `first_unmatched_warning_templates` | First rejected diagnostic per object, primary before relocations. Uses fixed vocabulary only, with numbers and other terms replaced by placeholders. |

`READELF_TEXT_UNMATCHED` means a line resembles the expected warning
but fails the exact RC5 match. `OTHER_DIAGNOSTIC` means a different
diagnostic was present. `DUPLICATE_DEFINED_ENTRY` means a duplicate
identity includes a defined row. `DUPLICATE_VERSION_MISMATCH` identifies
a duplicate row that failed the version reconciliation within an object
already marked `VERSION_RECORDS_INCONSISTENT`. The kit reports a defined
row, unsupported table structure or incomplete evidence even when the
warning matches exactly.

## GNU binutils warning comparison

Ubuntu 22.04 (Jammy) publishes binutils in the 2.38 series. The exact
installed ClineSR package revision and captured warnings remain to be
checked from the native output. [Ubuntu source package](https://packages.ubuntu.com/source/jammy/binutils)

The C-locale message with decimal fields masked is
`readelf: Warning: local symbol <n> found at index >= .dynsym's sh_info value of <n>`.

| Source | Format of the first numeric field | English warning body |
| --- | --- | --- |
| [GNU binutils 2.38 source](https://gnu.googlesource.com/binutils-gdb/+/refs/tags/binutils-2_38/binutils/readelf.c) | `%lu` | Same template, also observed with Jammy's packaged binary |
| [GNU binutils 2.42 source](https://gnu.googlesource.com/binutils-gdb/+/refs/tags/binutils-2_42/binutils/readelf.c) | `PRIu64` decimal | Same template, also observed with the local Ubuntu binary |
| [GNU binutils 2.44 source](https://gnu.googlesource.com/binutils-gdb/+/refs/tags/binutils-2_44/binutils/readelf.c) | `PRIu64` decimal | Same template |

Jammy's packaged 2.38-4ubuntu2.14 and the local Ubuntu 2.42 binary
emitted byte-identical stderr on the same synthetic ELF when run with
`LC_ALL=C readelf -W --dyn-syms`. The Jammy package was extracted
locally after verifying its SHA-256 against the amd64 package index
authenticated by the Ubuntu archive signature. The stderr SHA-256
was `02eadcdb5c9b7c3d75916a8ba44af8112aaa89d0baad5de5356e7e44d21b338d`.
[Signed Jammy security index](https://mirrors.edge.kernel.org/ubuntu/dists/jammy-security/InRelease)

The saved native warning shapes, row details and blocker counts will
determine whether a D-DUP-IMPORT change is warranted.

## Local verification

The synthetic RC5 engine report contained three duplicate objects per
side. The kit identified one eligible import-only object per side and
blocked the two with a defined entry, matching the engine. The focused
tests cover a near-match warning, a separate relocation diagnostic with
truncation, an unnamed LOCAL row, a duplicate version mismatch, a
defined entry, a bad evidence digest, a symlink and a missing receipt.
Run `python3 -m unittest discover -s docs/pm/clinesr/tests -v`.
