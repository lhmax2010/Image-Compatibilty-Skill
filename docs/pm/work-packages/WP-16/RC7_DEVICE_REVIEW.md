# rc7 device review: owner decisions and bounded scope

The PM accepted the overnight implementation only as local WP-17 development. It is not part of this release. The PM classifies the 216 lost fresh structural observations as a WP-17 coverage regression: a new layer must not reduce existing-layer coverage on identical inputs. That defect is reserved for the next development cycle; no WP-17 source or document is changed here.

## Part A

Result: CASE_NO_SAFE_CHANNEL. The shell has zero effective and permitted capabilities; both the exec child and the user transient-scope child have nonzero effective and permitted capabilities, and zero ambient capabilities. The image has neither of the approved capability-dropping tools. The transient command is only the existing image status reader, exits zero, and the diagnostic scope is independently confirmed absent afterwards. No test ELF or Loader observation is executed. No device identity, raw status, selector or build value is included here.

The fixed bounded device-verification flow launches Loader operations directly through SDB. The separate runtime adapter uses user scopes and an actual-probe identity gate. They cannot be treated as interchangeable. Even the scope child is nonzero in this observation, so measuring the shell instead would incorrectly weaken admission. No capability fix or zero-gate relaxation is made. Existing actual-process checks are kept.

## Ported fixes only

Three modules and their four synthetic regression tests are ported byte-for-byte from the two PM-accepted commits. They resolve only recorded image Loader links, accept a bounded OWNER consent annotation while retaining all pins and external consent, and keep the twenty Loader-header bytes on a single protocol line. No WP-17 grouping, package, codegen, hint or waiver implementation is included. VERSION is 1.9.0-rc7; static detector code is unchanged.

Parts C execution and authorization are not attempted. The later Part D exception specifically permits a fast-forward push after all five gates when CASE_NO_SAFE_CHANNEL occurs and the release contains only these accepted ports. Until those gates pass, publication remains blocked. The package must retain explicit zero execution and UNKNOWN formal compatibility.

Raw diagnostic observations and gate logs remain in the workspace-local private task directory. The capability values in the final owner report are summaries, not device attestation. No root, software installation, policy change, other device selection or SDB state change occurs.
