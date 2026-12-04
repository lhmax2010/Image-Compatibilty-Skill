FOR CODEX ONLY — WP-13 / v1.6.1 maintenance (three small fixes). Put this message at docs/pm/work-packages/WP-13/PROMPT.md.
Rules: no package, library or symbol names in commits (use synthetic C++ fixtures); main only; GitHub git push / git pull only —
no Releases, no tags, no Actions, no API. Commit and back up after each step. Record each decision in DECISIONS.md.

1. D-MANGLE-LOOSE (review_priority.py). Your SR check showed the [native constructor] removal (TC-40596bb311f94711) is not tagged:
   its demangled text ends in "…, 0>(…&&)" and the clang export encodes the enable_if template argument differently, so exact
   demangled equality never matches. Keep the exact match as is (tag MANGLING_CHANGED, match "exact"). Add a second match key:
   the demangled text with the function's own template-argument list removed (the balanced <...> immediately before the top-level
   parameter list), keeping the qualified name, class template arguments, parameter types and cv/ref qualifiers. A removed symbol with
   no exact match but one or more candidate exports with the same loose key gets tag MANGLING_CHANGED, match "template_args",
   and the candidate names in evidence. Tier 2 then counts both match kinds. Never change status, reason code or finding IDs.
   Tests: synthetic GCC-style vs clang-style manglings of the same constrained template constructor (match template_args);
   two different overloads (no match); exact case unchanged; no c++filt -> tier 3 note unchanged.

2. D-STATIC-EXEC (elf.py / coverage). ET_EXEC objects with no PT_INTERP, no PT_DYNAMIC/DT_NEEDED and no .dynsym are static
   executables: export inventory NOT_APPLICABLE (reason STATIC_EXECUTABLE), not DYNSYM_ROWS_INCONSISTENT, and excluded from the export
   coverage denominator; still listed in elf-symbol-summary with role. A static-pie or anything with a dynamic section is unchanged.
   Test with a synthetic static ET_EXEC readelf fixture, and one with .dynsym present but inconsistent (still inconsistent).

3. D-SELF-WORDING (rendering only). When candidate self-consistency has failed 0 and unknown > 0, the readable answer says
   "No failures found — N requirements could not be determined; coverage partial." instead of leading with UNKNOWN.
   run-summary.json status values stay unchanged. Update README "Reading the results" and T-VERDICT-RENDER.

4. Validation on your SR 20261127 v1.6.0 batch with --reuse (no new extraction): per system image, report INCOMPATIBLE and review
   counts (must be unchanged), export coverage before/after, MANGLING_CHANGED counts by match kind, tier counts, and yes/no that
   TC-40596bb311f94711 is now tagged (match template_args, with its replacement in evidence). findings.csv may differ only in the
   new tag/evidence fields; status/reason/ID columns byte-identical.

5. VERSION 1.6.1, CHANGELOG. Build the HQ candidate twice (byte-identical) under docs/pm/hq-package/v1.6.1/, keep older archives,
   run the package acceptance (checksums, script byte-equality, guards, suite from the unpacked package, 9 demos, T-MARKDOWN-CLEAN).
   Report commit SHAs, tests, the validation table and the archive SHA-256.

Publication redaction: the native constructor name is omitted in item 1.
