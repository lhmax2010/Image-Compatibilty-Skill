# PM acceptance and 1.7.0 release authorization

PM accepted 1.7.0-rc2 at main `7535f52fd93837ba9e43136b2bf9919c4929bc42` and package SHA-256 `d5dfd2a71480b16e514875e627eaca9c9e9311e2dfe9e123533bdcde2ec5194d`.

PM checks: archive SHA-256 and SHA256SUMS passed; shipped scripts matched main byte for byte; the unpacked suite had zero failures; all demos passed; tracked and packaged files passed the personal-account-path checks; the A1 through F5 findings table was reviewed; the C1 NOT_REQUESTED list was accepted.

PM authorized the normal 1.7.0 version commit and two reproducible HQ builds, with package acceptance repeated. Production scripts and tests remain unchanged. Earlier package directories and history are retained. Publication is ordinary main push only, without tags, Releases, Actions or API operations.

## 1.7.0 package acceptance

Local release-package acceptance: PASS. Build input is `fb7e4f58ec9647ef5253f82729e1fc1f134cb753`. VERSION and release-status documentation are the only changes from the accepted candidate; production scripts and tests remain byte-identical.

Two separate builds produced byte-identical archives: `tizen-image-compatibility-1.7.0.tar.gz`, 492,653 bytes, SHA-256 `8fcabdbab18a069ac348a5c537fb97775837ee47fc5678a0f19ae0f4379be61e`. The delivery is under `docs/pm/hq-package/v1.7.0/`; its SHA256SUMS is authoritative for the outer archive.

| Check | First build | Second build |
|---|---:|---:|
| Unpacked suite run | 475 | 475 |
| PASS | 462 | 462 |
| Optional SKIP | 13 | 13 |
| FAIL / ERROR | 0 / 0 | 0 / 0 |
| Demo scenarios passed | 9 | 9 |
| Generated Markdown files passing T-MARKDOWN-CLEAN | 10 | 10 |
| Shipped script files matching pinned Git blobs | 79 | 79 |

Both builds passed internal checksums, script byte-equality, internal Markdown anchor validation and disclosure guards. Independent gzip and tar audits confirmed 175 regular package files, all 174 internal checksum entries and all 79 production scripts against both the release commit and accepted rc2. The independent extracted-tree anchor and disclosure checks also passed. All 14 tracked earlier package files retain their pre-release SHA-256; older folders were preserved.

Reproduction uses `docs/pm/hq-package/build_hq_package.sh --commit <build-commit> --output <workspace-local-output>` twice with separate outputs, followed by a byte comparison. Each build freshly extracts the package, runs its installed tests and demos, and refuses publication if checks fail. No target ARM execution or real-image reanalysis occurred. Raw local logs and the independent machine receipt remain in the workspace.

The 13 optional skips retain the accepted rc2 tooling/fixture limitations listed in ISSUE_REGISTER.md. They do not certify optional SDK or Runtime capabilities. The established package policy omits 15 repository-only host-administration tests; this explains the source/package count difference.


## Repository release checks

The final source suite ran 490 tests: 477 PASS, 13 optional SKIP, zero FAIL and zero ERROR. The eight HQ builder tests passed, including the anchor, publication and Markdown-clean negative controls. The two targeted version/documentation checks passed. Python compileall, Git whitespace checks and the tracked-file publication guard passed.

Source command: `python3 -m unittest discover -s .agents/skills/tizen-image-compatibility/tests -v`. Builder command: `python3 -m unittest discover -s docs/pm/hq-package -p test_hq_builder.py -v`. Temporary files, complete logs and raw receipts remain workspace-local. No compatibility detectors, production scripts, permanent tests or prior package files changed during release preparation.
