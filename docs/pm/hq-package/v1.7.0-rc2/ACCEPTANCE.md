# 1.7.0-rc2 candidate package acceptance

Pinned build commit: 91013ea5a813040317307e6114e964436f004ddf. Two independent builds produced byte-identical archives, SHA-256 `112a7f660e5ace40c15cbd323132221ad73faa98fe050741b8a4afeb49451089`, 492,207 bytes, 175 files. All 79 shipped scripts matched the pinned Git blobs byte for byte. Internal checksums, disclosure guards and every internal Markdown anchor passed.

The source suite ran 490 tests, zero failures/errors and 13 optional skips. Each unpacked package ran 475 tests, zero failures/errors and 13 optional skips. Both package builds ran all nine demonstrations, including default STATIC_REPORT with exit 1 and complete requested work. T-MARKDOWN-CLEAN passed across ten generated Markdown files. No target Runtime execution was performed.

The 15-test difference is the existing repository-only host-administration suite excluded by the established HQ builder policy. Raw build/test logs remain local. The count-only SR evidence and hardening finding table are maintained under the revised hardening work package. This is a release candidate; the final 1.7.0 version commit remains subject to PM authorization. Earlier archives are unchanged.

This archive supersedes the in-progress package in e13bd94 with the completed partition-limit propagation and requested-collection controls. That intermediate commit remains in normal history; earlier version archives are unchanged. The repository-only HQ builder suite passed all eight tests.
