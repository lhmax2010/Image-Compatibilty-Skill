# HQ package 1.6.0 acceptance

The PM authorized version 1.6.0 after verifying the rc9 candidate. Build input is commit `8bcfc50c819ce773038086c8674e8663de355c63`. Version, changelog and authorization metadata were updated. The Skill title was synchronized to satisfy the existing version-header test. Production scripts match rc9.

Two independent builds produced byte-identical archives, each 463,628 bytes, with SHA-256 `f3063f3cdcc32b8ed366da4023069d2a6b53a14966fd39c81d2ffb62e7b5119c`.

Both fresh installations passed internal checksums, the 77-script comparison with pinned Git blobs, disclosure guards, 435 tests (422 passed, 13 optional skips), all nine demos and T-MARKDOWN-CLEAN across ten generated Markdown reports. An independent tar reader verified all 168 internal checksums and script bytes. The full source suite passed 450 tests (437 passed, 13 optional skips). Python compilation and Git whitespace checks passed.

Skipped checks require optional compiler tools, matching ARM fixtures, libabigail or EROFS utilities. Earlier HQ archives retain their original bytes. Local build and test evidence is retained in the workspace.
