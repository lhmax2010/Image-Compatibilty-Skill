# Load-robust subprocess tests

A shared test-only helper multiplies each subprocess deadline by positive finite COMPAT_TEST_TIMEOUT_SCALE (default 1). Whole-CLI calls have a 180-second base minimum before scaling. Forty-four subprocess call deadlines in eighteen test files now use the helper; URL socket deadlines, fake-transport framing and production timeout/cleanup assertions are not replaced.

The helper has two negative/positive tests. The native-repository manifest-replay regression passes with the 180-second minimum. Default grading, source tuples, production resource limits and Runtime cleanup gates are unchanged. This does not claim to reproduce the PM's unrelated loaded-host contention locally; it removes the fixed thirty-second whole-CLI deadline and gives an explicit test-runner scale. Final full ordinary/restricted suites are recorded separately.
