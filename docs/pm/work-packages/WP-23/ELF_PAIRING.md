# Unified image ELF pairing

The workflow computes one ordered image pairing plan and passes it to comparison, coverage and resource aggregation. Same-path objects are compared first, including ABI changes. Remaining runtime objects require complete one-to-one SONAME plus shared ABI identity on both sides. Duplicate identities or already-consumed candidates are ambiguous and remain unpaired. Missing identities cannot establish a fallback pair. No source manifest is renamed or modified.

`elf-pairing.csv` records both paths, component, match basis, candidate count and both ABI keys. `run-summary.json` links the CSV and reports counts by basis. Standalone consumers use the same deterministic pairing function. RPM repository pairs, safe-pair handling and isolated package ownership remain authoritative; the shared ABI correction also applies to their existing fallback indices.

Tests: `test_wp23_pairing.SharedPairingTests` (7 methods): moved SONAME library shared by comparison/coverage/resources; explicit path priority; ambiguity on either side; ABI gaps, split debug and one-sided objects; deterministic audit; authoritative repository pairs; full report registration.
