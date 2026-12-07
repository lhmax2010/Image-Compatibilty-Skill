# T1 test hermeticity acceptance

DONE. Fix commit: 025a80abb157d7ede3cfffaec33255aa4932d454. VERSION remains 1.8.0-rc1. No production script, compatibility rule or Runtime gate changed. Do not rebuild the HQ package until native server validation and PM release authorization.

## Reproduction and root cause

The existing 21 trusted-preparation/demangler tests reproduce the PM result exactly: eight failures and four errors. The local reproduction removes default bubblewrap discovery and exposes a synthetic ambient LLVM decoder. Eleven argv/state tests mock process capture but previously still required the actual host bubblewrap path. The primary-only GNU decoder fixture accidentally used the new automatic fallback discovery and therefore changed its expected residual count on LLVM-equipped hosts.

TrustedExtractorTests now enrolls an explicit argv-only executable that fails if executed; extraction calls remain mocked. Actual isolation is tested separately by NativeKitTests with named prerequisites. A new missing-bubblewrap control proves the production extractor still refuses execution before process capture. Primary-only demangler fixtures explicitly disable fallback; a new control fails on any ambient discovery. The separate two-tool fallback tests retain their original scope. All 23 targeted controls pass, including with absent default bubblewrap and an ambient decoder.

## Full suite observations

| Environment | Run | PASS | SKIP | Failures | Errors | Seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixed source, existing HQ isolation | 539 | 526 | 13 | 0 | 0 | 50.700 |
| Unpacked rc1 test overlay, bubblewrap and host LLVM available | 524 | 511 | 13 | 0 | 0 | 51.886 |
| Same unpacked test overlay, neither on PATH | 524 | 508 | 16 | 0 | 0 | 49.892 |
| Builder controls | 10 | 10 | 0 | 0 | 0 | 15.252 |

The available-LLVM observation uses the existing real x86-64 LLVM 22.1.8 decoder in its read-only bootstrap, exposed through a host-only wrapper; it is not a simulated tool receipt. Only host tools execute. The normal-source suite has its ordinary tool discovery environment. Restricted acceptance removes bubblewrap, unversioned LLVM demangler and every numbered variant from PATH, verifies their absence, then executes full unittest discovery. The outer test isolation still uses host bubblewrap; this does not install or remove software on the machine.

All 18 trusted-preparation and five demangler unit tests run without host bubblewrap. Three extra restricted-environment skips are explicit existing prerequisites:

- NativeKitTests.test_outside_and_symlink_work_are_refused_before_any_output — host integration needs GCC, bubblewrap and readelf.
- NativeKitTests.test_real_host_extractor_kit_two_scopes_and_hash_checked_resume — same host integration prerequisites.
- ErofsTests.test_confined_extractor_command_and_evidence_with_host_tool_fixture — needs bubblewrap and tar.

The other thirteen named optional-tool skips are unchanged. No synthetic test is promoted to real confinement success.

## Builder acceptance and guards

The builder now executes both the ordinary unpacked suite and a second full suite through MISSING_TOOLS_SUITE with a curated executable PATH. It preserves ordinary command precedence and removes all relevant optional-tool basenames. The outer sandbox remains confined and network-isolated. Failed discovery, missing-tool assertions or any unittest failure stops acceptance before archive publication. New builder tests verify exclusions/precedence and execute a small actual host unittest through success, failure and leaked-tool refusal. This is a local CI-style gate; no GitHub workflow or Action is introduced.

## Artifact immutability and evidence

No archive was rebuilt. Both full installed checks extract the accepted rc1 archive, verify all 185 internal checksums, and overlay only tests/test_trusted_preparation.py and tests/test_demangler.py with the fixed source. All other unpacked files, including all 86 production scripts, remain unchanged. The overlay hashes and count receipts are in T1_HERMETICITY.json. The distributed rc1 archive still contains its original tests; its fixed successor will be built with authorized final 1.8.0, not silently substituted now.

Archive SHA256 remains d620d0a7ae52ea74e6640397b504ce4709ba99d510b554e82224fa1da0a957a3. Kit SHA256 remains 4c2197b1f54ade1d0ecd29a1b27ebf7164fd12e028facf4d0ca755202a929dba. VERSION and every production script have zero Git diff from the accepted candidate. Compileall, publication guard and git diff --check pass. Raw logs and copied environments remain private workspace-local data. No image or target program executed. Native VD/G9 and final-release authorization remain separate pending gates.
