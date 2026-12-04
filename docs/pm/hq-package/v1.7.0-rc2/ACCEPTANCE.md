# 1.7.0-rc2 candidate package acceptance

Pinned build commit: d836f9c76c3a546461ce54ef7c692f48873cdafa. Two independent builds produced byte-identical archives, SHA-256 `fa4df1fb67b1dd434c62bf53f47617d5f73b198e25de479cd2189045ea5a6d5c`, 491,604 bytes, 175 files. All 79 shipped scripts matched the pinned Git blobs byte for byte. Internal checksums, disclosure guards and every internal Markdown anchor passed.

The source suite ran 490 tests, zero failures/errors and 13 optional skips. Each unpacked package ran 475 tests, zero failures/errors and 13 optional skips. Both package builds ran all nine demonstrations, including default STATIC_REPORT with exit 1 and complete requested work. T-MARKDOWN-CLEAN passed across ten generated Markdown files. No target Runtime execution was performed.

The 15-test difference is the existing repository-only host-administration suite excluded by the established HQ builder policy. Raw build/test logs remain local. The count-only SR evidence and hardening finding table are maintained under the revised hardening work package. This is a release candidate; the final 1.7.0 version commit remains subject to PM authorization. Earlier archives are unchanged.
