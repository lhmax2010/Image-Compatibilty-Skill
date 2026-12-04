# 1.7.0-rc2 candidate package acceptance

Pinned build commit: acff767f211d8d90136a51f3ba6124b7a971200c. Two independent builds produced byte-identical archives, SHA-256 `d5dfd2a71480b16e514875e627eaca9c9e9311e2dfe9e123533bdcde2ec5194d`, 492,670 bytes, 175 files. All 79 shipped scripts matched the pinned Git blobs byte for byte. Internal checksums, disclosure guards and every internal Markdown anchor passed.

The source suite ran 490 tests, zero failures/errors and 13 optional skips. Each unpacked package ran 475 tests, zero failures/errors and 13 optional skips. Both package builds ran all nine demonstrations, including default STATIC_REPORT with exit 1 and complete requested work. T-MARKDOWN-CLEAN passed across ten generated Markdown files. No target Runtime execution was performed.

The 15-test difference is the existing repository-only host-administration suite excluded by the established HQ builder policy. Raw build/test logs remain local. The count-only SR evidence and hardening finding table are maintained under the revised hardening work package. This is a release candidate; the final 1.7.0 version commit remains subject to PM authorization. Earlier archives are unchanged.

This archive supersedes the in-progress package in e13bd94 with the completed partition-limit propagation and requested-collection controls. That intermediate commit remains in normal history; earlier version archives are unchanged. The repository-only HQ builder suite passed all eight tests.

Final applicability control: actual Header paths determine whether lexical collection is applicable. The zero-target real runtime images retain their false legacy global completeness flag and UNKNOWN API coverage, while their completion check becomes NOT_APPLICABLE. Observed failed Headers remain PARTIAL. The earlier package and negative completion control remain in history/local evidence.
