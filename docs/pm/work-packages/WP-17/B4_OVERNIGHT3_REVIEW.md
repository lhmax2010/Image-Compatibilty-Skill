# Host demangler admission

Before invoking even --version, require a host-machine ELF header. Then require
a successful bounded version query, untruncated output and an unchanged binary
hash. LLVM must be at least 14; the existing GNU fallback retains its own
parseable GNU version contract (GNU 2.x is not an LLVM version). An invalid
explicit primary selection never falls back. Defaults try LLVM, highest
versioned LLVM names and then GNU; rejected scripts are never executed.

The selected identity, version, source and rejected counts are retained in
review-demangler provenance. Secondary tools go through the same admission.
Per-name decoding and fallback remain observations only, with explicit
undecoded counts; no finding ID, status or reason is upgraded.

ToolAdmissionTests independently test script-first fallback, script-only
unavailability, invalid explicit selection, target-machine rejection and bad
version output. Existing batching fixtures explicitly mock only the host-header
boundary and advertise a valid synthetic version; their protocol tests cannot
accidentally depend on an installed host demangler. The adjacent 22-test run
passed with no errors or failures.
