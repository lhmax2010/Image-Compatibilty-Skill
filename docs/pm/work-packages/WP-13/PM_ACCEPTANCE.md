# PM acceptance of 1.6.1

The PM accepted the package with SHA-256 `b38f3d4b4613d3e30cd16677bca8a1a9ae5d21e46f553e1a32cbb01963cb0eb5` on main commit `fc95b6899dbb2117c200d6423a20237801ca35d6`.

The PM verified the archive SHA-256 and SHA256SUMS, shipped-script byte identity against main, the unpacked-package suite (444 run, zero failures) and all four test_demangler tests.

The real-tool check used a synthetic constrained-template encoding. Automatic selection chose llvm-cxxfilt, decoded the name and reported COMPLETE. Forced GNU c++filt 2.42 reported PARTIAL with one undecoded name and the coverage note. Forced llvm-cxxfilt reported COMPLETE.

The accepted archive and packaged README retain their accepted bytes. VERSION remains 1.6.1. The root README now points to that archive and checksum. Two future tasks are deferred to v1.7 in the existing issue register: per-name demangler fallback, and sharing that selection/fallback with the weak-review demangled column.

## Committed evidence

- PROMPT.md records the maintenance scope with the native constructor identity redacted.
- REPORT.md records the initial implementation, synthetic tests, counts-only SR validation and reuse qualification.
- DEMANGLER_FIXUP.md records discovery, tool coverage, counts-only GNU/LLVM SR validation, priorities, package verification and the accepted replacement digest.
- PM_ACCEPTANCE.md records the final independent PM verification.
- docs/pm/DECISIONS.md records the maintenance decisions and D-DEMANGLER.
- docs/pm/hq-package/v1.6.1/ contains the accepted archive and SHA256SUMS.
- Permanent synthetic tests are retained in tests/test_wp13.py, tests/test_demangler.py and tests/test_verdict_render.py under the Skill.

These evidence files and summaries are tracked on main. Raw SR reports, native names, private tool paths and executable inputs stay in local storage. Workspace-local backups preserve the Git history and PM documents.
