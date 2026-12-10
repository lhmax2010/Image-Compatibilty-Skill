# Candidate device repair review

The packet's diagnostic status is PARTIAL, with a conservative producer mitigation.
Original shell-variant diagnosis was rejected: all four strip lengths were 3 and
all four split lengths were 64; both shell identities matched. The scratch-free
harness and fixed product operation static checks passed. The new launcher has
two byte-identical builds, changes cwd before irreversible identity drop, and was
measured with nonzero UID/GID, no groups, four zero capability sets and NNP=1.
Its digest and all raw target identity remain private.

## Native H diagnosis

INVENTORY echo: 786 sent/received bytes, identical; ADMIT control: 1472 bytes,
identical. Changed characters: none. These comparisons use the existing response
CRLF normalization, not an unqualified binary-channel guarantee. Fixed-file
metadata failed the post-drop context gate (IMAGE_MISMATCH, no BOOT/UID), before
producer replay. Original/a/b/c therefore remain NOT_EXECUTED. A planned
single-file directory-gate projection was never dispatched. This does not prove
which variant fixes the native symptom or establish an actual transport cause.
All three short diagnostic attempts cleaned their exclusive scratch independently;
no plan item or image consumer was executed, and connection state was unchanged.

## Code and regressions

- compat/device_protocol.py: producer-only splitting/strict digest validation,
  absolute nested shell; invalid entries emit UNREADABLE.
- compat/device_launch.py: fixed enrolled launch boundary, distinct session and
  process identities, explicit cache precondition, diagnostic-only byte verifier,
  and a dispatch flag distinguishing PIN errors from test dispatch.
- assets/device/zero_caps.c: fixed root/non-root identity boundary and cwd.
- compat/device_verify.py: strict incoming ENTRY parser, pre-execution failures
  remain NOT_EXECUTED, companion stage/counter/cleanup receipt, explicit missing
  result loader. The result schema does not admit ADMIT INCONCLUSIVE.
- compat/sdb_protocol.py and compat/sdb_runtime.py: actual armed-process fields
  and fail-closed identity/group/capability gate. The formal Runtime trust gate
  is not relaxed.
- tests/test_rc7_digest_receipt.py: old 103-character host control, invalid
  producer fields, attached-path parser rejection, pre-test transport/PIN errors,
  valid post-dispatch INCONCLUSIVE, explicit missing-receipt handling.
- tests/test_rc7_operation_integrity.py: percent/quote mutation rejected by the
  diagnostic byte verifier; identical bytes pass. Normal transport is unchanged.
- tests/test_rc7_session_identity.py and test_rc7_cache_layout.py: six identity
  and five cache/cwd cases. Prior adjacent fixtures retain strict observations.

Reproduce-first records are retained locally: D 4 tests had 2 failures/1 error;
operation integrity 3 errors; E six cases and F five cases were also red first.
Current targeted run: 61 tests, 60 PASS/1 named SKIP, zero failures/errors.
The additional SKIP is a non-root host's inability to remove supplementary
memberships; it is not a target success claim. Offline original native replies
remain byte-identical and yield 28 NOT_EXECUTED/ADMISSION_INVENTORY_PROTOCOL
records in each phase, with SYNTHETIC_ONLY attestation and zero current-policy
credit. Current rendered request maximum is 1831 bytes, below the unchanged
1900-byte service limit. Full source/installed/static/kit gates follow separately.

## Remaining limits

MITIGATED_ROOT_CAUSE_UNREPRODUCED is deliberate. The post-drop context failure
is not fixed or bypassed. No native replay/variant success, product Runtime
compatibility, complete headless matrix, independent supervisor or native VDFS
acceptance is inferred. The two-build launcher hash, raw evidence and target
addresses stay local. The old reports and earlier candidate archives remain
unchanged. Final acceptance must report the remaining session separately.


## Publication-only regex equivalence correction

The first complete package acceptance ran both installed suites successfully
(873 each, 14/20 SKIP) and all twelve demos, then correctly refused publication:
the new GID noncapturing-group punctuation resembled an unspecified IPv6 token.
The failed build remains non-acceptance evidence; no package was sealed or pushed.
Change only that group to a capturing group: the caller uses only fullmatch
truth, never captured groups. The disclosure guard and all process-identity
requirements are unchanged. A reproduce-first permanent regression fails on
the old pattern and checks boolean equivalence over 2401 combinations plus
wrong-count/newline controls. The formal Tools.run echo repeat also matched both
old operation bodies and retained the missing-context block. Fresh final gates
are required for the corrected source commit; prior gate receipts are retained
only as prior-version evidence.
