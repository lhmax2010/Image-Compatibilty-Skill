# Overnight item 1 checkpoint

The development clone began clean at 091c3d66be5691182b25ff49fc2cf89ff69fbd72. The earlier verification-plan/integration changes were already committed and sealed with their passing local candidate; no restoration, reset, discarded work or WIP recovery patch was necessary. The two new instruction files were copied byte-identically and committed first at f411d18b38f2a67f34b1182279a22e73bad267cf.

A fresh immutable source regression after that checkpoint passes 757 tests: 744 PASS, 13 named optional SKIP, zero failures/errors. The snapshot hash ledger confirms no source modification. It does not claim the subsequent split-host changes are already covered. Raw logs remain private. Main checkout is read-only; no push, SDB discovery/admission/contact, target execution or network download occurs.

The new split-host module tests first fail with nine missing-module errors and then pass nine directed controls. Remaining CLI/integration and full regression belong to item 2. Conservative decisions, including the difference between a local owner allowlist and a cryptographic signature, and the inability to guarantee target-code-free eager loader tracing, will be recorded in the overnight report.
