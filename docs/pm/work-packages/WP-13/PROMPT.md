# WP-13 / v1.6.1 maintenance

Owner task, with the native constructor name omitted to follow the publication rule. Use synthetic C++ fixtures. Main only. GitHub access uses git push / git pull only, without Releases, tags, Actions or API. Commit and back up after each step. Record each decision in DECISIONS.md.

1. D-MANGLE-LOOSE (review_priority.py). The constrained constructor removal TC-40596bb311f94711 is not tagged: its demangled text ends in "…, 0>(…&&)" and the candidate export encodes the enable_if template argument differently, so exact demangled equality never matches. Keep exact matching with tag MANGLING_CHANGED and match "exact". Add a second key removing the function's own balanced template arguments immediately before the top-level parameter list, retaining qualified name, class template arguments, parameter types and cv/ref qualifiers. A removal without an exact match but with candidate exports sharing that key gets MANGLING_CHANGED, match "template_args" and candidate names in evidence. Tier 2 counts both kinds. Preserve statuses, reason codes and IDs. Test synthetic compiler encodings of the same constrained template constructor, different overloads, exact matching and missing demangler.

2. D-STATIC-EXEC (elf.py / coverage). ET_EXEC objects without PT_INTERP, PT_DYNAMIC/DT_NEEDED or .dynsym have export inventory NOT_APPLICABLE, reason STATIC_EXECUTABLE. Exclude these from export coverage but retain their role in elf-symbol-summary. Static PIE and objects with dynamic sections are unchanged. Test static ET_EXEC and inconsistent existing .dynsym.

3. D-SELF-WORDING (rendering only). For zero failed and positive unknown candidate requirements, say "No failures found — N requirements could not be determined; coverage partial." Keep run-summary.json statuses. Update README Reading the results and T-VERDICT-RENDER.

4. Validate through --reuse of the existing SR 20261127 v1.6.0 batch, without extraction. Report per system image unchanged INCOMPATIBLE/review counts, export coverage before/after, matching counts by kind, tiers and whether TC-40596bb311f94711 has the template_args tag and replacement evidence. Finding status/reason/ID columns must remain byte-identical. Only new tag/evidence fields may differ.

5. VERSION 1.6.1 and CHANGELOG. Build twice with byte identity, commit the candidate under docs/pm/hq-package/v1.6.1/, keep older archives and verify checksums, script equality, guards, unpacked tests, nine demos and T-MARKDOWN-CLEAN. Report commit SHAs, tests, validation table and archive SHA-256.
