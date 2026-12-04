# 1.6.1 demangler fix-up

D-DEMANGLER is implemented at source commit `9e4e342c4557129b912294e9d1c3cb89e81b1ce2`. VERSION remains 1.6.1. The PM accepted the earlier reuse-to-reuse comparison and verified the preceding candidate checks. This package supersedes the candidate with digest beginning fdd0e68a; that archive remains in Git history.

## Selection and coverage

Discovery prefers llvm-cxxfilt, then executable numbered variants in descending numeric order, then c++filt. Explicit tools.demangler overrides discovery, including false to disable it. An explicit legacy tools.c++filt setting also takes precedence. The selected executable, version output, version collection status, name counts and decoding status are recorded under review.demangler and provenance.demangler. The priority note appears in Markdown and HTML.

Counts refer to distinct eligible encoded names. Candidate and removed counts are reported separately; a name present in both sets contributes only once to the combined count. A tool returning unchanged names produces the requested coverage note. Successfully decoded groups retain evidence-based priority; a group containing undecoded names stays in Tier 3. A missing or failed demangler leaves all groups in Tier 3.

Four new tests execute synthetic GNU/LLVM tools and cover an unchanged candidate, an unchanged removal, combined counts, the warning, a successful replacement match, discovery order, numeric version order, overrides, disablement, GNU fallback, persisted provenance and both human surfaces. A local fixture initially omitted the normal summary publication step; it was corrected to exercise the complete path before final validation.

## SR reuse evidence

Each of the three existing system-image Manifest pairs was reused twice into separate directories. One run explicitly selected GNU c++filt 2.42 and the other selected the retained trusted LLVM demangler 22.1.8. No archive extraction or target execution was performed. Raw report data and executable paths stay local.

Finding ID, status and reason columns, including ordering and multiplicity, match between the two demanglers and their corresponding previous 1.6.1 reuse controls. Fully decoded finding payloads match after excluding only review and mangling observations. Raw compact CSV indirection indexes may move when the review metadata changes; references resolve to the same payloads.

| Profile | Tool | Unchanged names total / candidate / removed | INCOMPATIBLE MANGLING_CHANGED exact / template_args | Review MANGLING_CHANGED exact / template_args |
|---|---|---:|---:|---:|
| tizen-headed-armv7l | gnu | 1,329 / 1,248 / 81 | 317 / 0 | 14,018 / 15 |
| tizen-headed-armv7l | llvm | 369 / 5 / 364 | 318 / 0 | 14,679 / 52 |
| tizen-headless-aarch64 | gnu | 322 / 318 / 4 | 171 / 0 | 4,595 / 10 |
| tizen-headless-aarch64 | llvm | 70 / 5 / 65 | 171 / 0 | 4,630 / 10 |
| tizen-headless-armv7l | gnu | 323 / 319 / 4 | 171 / 0 | 4,601 / 10 |
| tizen-headless-armv7l | llvm | 71 / 5 / 66 | 171 / 0 | 4,636 / 10 |

| Profile | Both tools, Tier 1 groups / symbols | Tier 2 groups / symbols | Tier 3 groups / symbols | INCOMPATIBLE | Review groups / symbols |
|---|---:|---:|---:|---:|---:|
| tizen-headed-armv7l | 4 / 254 | 0 / 0 | 490 / 35,748 | 495 | 494 / 36,002 |
| tizen-headless-aarch64 | 2 / 167 | 0 / 0 | 261 / 9,031 | 240 | 263 / 9,198 |
| tizen-headless-armv7l | 2 / 167 | 0 / 0 | 271 / 9,233 | 231 | 273 / 9,400 |

TC-40596bb311f94711 is untagged with GNU 2.42 and tagged MANGLING_CHANGED with LLVM 22.1.8, match exact, with nonempty candidate replacement evidence. Exact precedence follows the equal signatures produced by LLVM. Both tools leave some names encoded, and every real report exposes the incomplete-coverage warning. Installing LLVM improves this case while residual coverage limitations remain explicit.

## Rebuilt package

Two independent builds from the source commit produced byte-identical 469,152-byte archives. SHA-256 `b38f3d4b4613d3e30cd16677bca8a1a9ae5d21e46f553e1a32cbb01963cb0eb5`. The archive and SHA256SUMS replace the previous files under the existing 1.6.1 directory in a normal commit.

Both fresh installations passed 444 tests (431 PASS, 13 optional SKIP), nine demos, T-MARKDOWN-CLEAN on ten generated Markdown reports, internal checksums, the 77-script Git byte comparison and disclosure guards. An independent tar reader verified 170 internal checksums and all 77 scripts. Full source regression passed 459 tests (446 PASS, 13 SKIP). Compilation and Git whitespace checks passed. Optional skips require compiler tools, matching ARM fixtures, libabigail or EROFS utilities.

Historical 1.6.0 and earlier archives retain their recorded bytes. The original report data remains local. Formal runtime and product-compatibility conclusions are outside this maintenance verification.
