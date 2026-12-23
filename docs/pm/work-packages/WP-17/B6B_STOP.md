# B6b — STOP before rc2

Baseline: `2dbb6cf26b09d7669f27ca6dbb79664f98c618c4`, clean main after an up-to-date fast-forward pull. No device or target program is accessed. The current work is unaccepted and must not be pushed.

Real host measurement with the existing seccomp filter and `--cap-drop ALL --cap-add CAP_DAC_OVERRIDE` succeeds without a UID override: CapEff `0000000000000002`, NoNewPrivs 1, creation inside the private mode-0644 directory succeeds, and the read-only canary rejects writes with EROFS. All observed capability masks contain only DAC_OVERRIDE; cleanup is VERIFIED. This is namespace admission evidence, not native vendor extraction evidence.

The draft confines the extra flag to suppressed VDFS extraction plus its dedicated host admission probe. Version/listing and non-suppressed sandbox arguments remain unchanged. Receipt fields record the expected/observed capability and the fail-closed admission status. No EROFS implementation, other-format rule, kit or limit was changed.

The first directed suite is 24 run / 21 PASS / 0 SKIP / 1 FAIL / 2 ERROR. The two errors are real suppressed-extraction/read-only controls; the native entrypoint control reports PARTIAL instead of READY because admission failed. All arise from the newly introduced host canary readback, not from evidence that another capability is needed.

After the bounded namespace process has exited, the ordinary host process attempts to read `dac/item` through its own deliberately mode-0644 probe directory. That directory has no owner execute bit. Host readback therefore raises PermissionError; EXTRACTOR_CAPABILITY_UNAVAILABLE correctly refuses extraction. The draft's finally block restores owner traversal for temporary-directory cleanup, but does so after the failed readback.

Minimal proposed correction, **not applied**: restore owner traversal on that newly created private probe directory after VERIFIED process cleanup and before host canary-content verification. Keep the in-sandbox 0644 test, exact capability/NoNewPrivs validation, read-only canary proof and every existing extraction guard unchanged. This requires neither another capability nor any change to an image, bootstrap or outside-workspace path.

The owner explicitly requires stopping on any test failure. No fix/retry, full-suite run, rc2 version bump, archive build or push followed the failed suite. VERSION remains 1.10.0-rc1. Earlier archives and both kits are untouched. Raw measurement, test logs and the count-only STOP.json remain under `.local-work/wp17-b6b-rc2/`.

## PM-authorized continuation

The original stop above is preserved as historical evidence. The PM independently accepts the namespace measurement and authorizes the one-directory readback fix: only after VERIFIED child cleanup and valid capability observation, restore the newly created private probe directory to 0700 before reading the canaries. No UID override or additional capability is introduced.

Directed continuation tests: normal 25 run / 25 PASS; optional-tools-absent 25 run / 21 PASS / 4 named SKIP; zero failures/errors. The real host fixture additionally holds a 0644 directory through live polls: EXTRACTOR_ENTRY_UNREADABLE is recorded, final normalization succeeds for allowed content, and hidden oversized content is refused by the unchanged final byte limit. These results supersede the readback stop for this authorized continuation; the initial failures and their raw evidence are not erased. Full release gates and any subsequent publication are recorded separately in the rc2 acceptance. Native vendor extraction remains Preview / NOT_VERIFIED.
