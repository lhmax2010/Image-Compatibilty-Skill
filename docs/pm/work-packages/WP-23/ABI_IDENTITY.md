# Shared provider ABI identity

The common `elf.abi_key` uses class, machine and endianness; ARM adds EABI and floating-point calling convention from the existing ARM metadata parser. Missing or conflicting components cannot establish a match. `target_abi_matches` (including loader checks), repository fallback indices and available-set providers share that function. Explicit same-path repository comparisons remain comparisons, so ABI changes can still be diagnosed; SONAME fallback requires complete identity.

Unknown-ABI potential providers are retained as uncertainty, including alongside a known matching provider. They cannot yield SATISFIED or use the byte-identical-provider shortcut. An unknown consumer remains UNKNOWN. This does not establish actual loader selection or Runtime compatibility. Non-ARM key shape is unchanged.

Synthetic tests: `test_wp23_abi.AbiIdentityTests` (8 methods) cover hard/soft SONAME collisions, missing/conflicting float and EABI, attribute-derived PCS, unknown consumers, unknown candidate providers, non-ARM stability, repository fallback identity and the identical-provider shortcut.
