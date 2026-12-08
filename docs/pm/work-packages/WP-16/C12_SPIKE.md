# Stripped Thumb DSO mode-selection spike

**PASS WITH EXPLICIT MODE.** Actual compile, strip and disassembly were performed using the retained ARMv7 SDK's x86-64 LLVM 22.1.8 host tools. No target instruction was executed. The reviewed synthetic source is `tests/fixtures/codegen/stripped_thumb.c`; binaries and full logs remain private local evidence.

## Experiment

Compile two visible noinline functions as an ARMv7-A Thumb softfp shared object with no startup objects or runtime libraries:

```sh
clang --target=armv7l-tizen-linux-gnueabi -march=armv7-a -mthumb \
  -mfloat-abi=softfp -O1 -fPIC -nostdlib -shared -fuse-ld=lld \
  -Wl,--build-id=sha1 fixture.c -o unstripped.so
llvm-strip --strip-all -o stripped.so unstripped.so
readelf -W -h -S -s stripped.so
llvm-objdump -d --print-imm-hex stripped.so
```

Readelf independently proves ELF32 ARM, two defined dynamic FUNC entries, both with odd values; `.symtab` and mapping symbols are absent. The source SHA256 is `a1b1ae373733fe3432662e014436c18e3b5d71cf56659f5c723ecf89c9c8ad7f`. The frozen stripped synthetic DSO SHA256 is `a6db869fe2411848a04eaf58516e566fcf2ba6ed8464511aa0f81fe086d41dab`.

The automatic objdump command **does not** reliably select Thumb from those dynamic symbols: it interprets the first Thumb pair as a four-byte ARM instruction and produces unknown instructions in the second function. Therefore selecting `-d` alone is not acceptable for this fallback.

Compute start as `min(st_value & ~1)` and stop as `max((st_value & ~1) + st_size)` for the two contiguous, proved Thumb function ranges. Run a bounded read-only disassembly:

```sh
llvm-objdump -d --triple=thumbv7-none-linux-gnueabi \
  --start-address=66084 --stop-address=66098 stripped.so
```

This produces the expected Thumb ADD, BX LR, call and return instructions, with zero unknown function instructions. The ARM PLT/padding is outside this proved function range and is not silently decoded as Thumb. The original ELF bytes remain unchanged.

## Implementation consequence

C12 must batch only compatible proved ranges/modes. Mapping symbols take precedence, including DATA ranges; otherwise ARM function low bits establish mode. A zero-sized/no-symbol/unproved region remains UNDECODED_MODE_UNKNOWN or UNATTRIBUTED_BYTES. Do not force an entire mixed object into Thumb or infer equivalent behavior from this spike. Range boundaries and tool availability require their own controls in the production codegen stage. The spike does not mark the as-yet unfinished C12 engine complete.

## Host tool identities

| Tool | SHA256 |
| --- | --- |
| Clang 22.1.8 | 0dcc0f03b64ab388393d4382e0ff8bca2e7147408b1ecf3740e854e9514d3ba1 |
| LLD 22.1.8 | e0b02fac429d2365b7034095f305a92b00eb1b4a915dbfa87d48501774ecceae |
| LLVM strip 22.1.8 | 1b090e2cf50bacbb260e366e986adf39e64fba3bada8007df68c15003cc12568 |
| LLVM objdump 22.1.8 | cd628a7ff5d057fbfdc3237c67a438144aab705351e719ced18c4ee8f9b20c91 |

The host-tool ELF64/x86-64 headers were checked before use. They ran in a network-isolated namespace with read-only SDK inputs, dropped capabilities and a workspace-private writable work directory. The successful follow-up mounted that directory read-only. Tool invocation return codes and raw stdout/stderr are retained locally. No installed SDK, frozen product probe, source image or device was modified.
