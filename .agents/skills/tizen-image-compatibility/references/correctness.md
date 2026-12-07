# Correctness contract (1.2)

Read this before interpreting a migration gate or comparing instrumented builds. Static symbol differences must not be dismissed because names are C++, generated, GCOV or ASAN-related. Equal export counts do not prove equal exports/contracts. Correlate exact baseline imports with candidate providers and retain unresolved type/runtime coverage. Do not invent Tizen validation from synthetic examples.

## Offline loader model

`linker.py` implements a bounded glibc model: absolute DT_NEEDED paths, RPATH with ancestor inheritance, direct-only RUNPATH, `$ORIGIN`, explicit library paths, operator-supplied ordered target-cache entries, default directories, virtual symlinks and transitive dependencies. DT_NEEDED order is preserved. Imported symbols are matched against the dependency scope with their version, binding, visibility and type; version requirements are also checked against the named dependency's definitions. An unversioned export cannot automatically satisfy a versioned import.

Example only — populate from the **actual target configuration** before claiming completeness:

```yaml
loader:
  environments:
    candidate:
      model: glibc
      symbol_scope: startup # Declared executable startup scope only
      namespace: base
      environment_complete: true
      cache_complete: true
      default_dirs: [/lib, /usr/lib]
      library_path: []
      cache:
        libexample.so.1: [/opt/product/lib/libexample.so.1]
```

These assertions mean the supplied search environment is complete, uses the glibc model, and cache entries reflect the **ordered effective choices for the target architecture/hardware**. Empty cache with `cache_complete: true` asserts a disabled/empty cache; it must not be used just to turn unknowns into passes. The host loader, environment, cache and `ldd` are never consulted. `/etc/ld.so.conf` and snippets are inventoried as evidence; glibc uses the generated cache, so config-directory presence alone does not prove resolvability. Binary cache decoding, arbitrary include directives, hwcaps selection, `$LIB`/`$PLATFORM`, relative/CWD paths, audit/filter namespaces, preloads and secure-execution semantics are not fully modeled. Preload/set-ID/unsupported-token cases remain UNKNOWN. Supply a target-specific snapshot or validate through an authorized adapter; do not claim those unsupported cases passed.

`resolution` distinguishes `missing_provider`, `unresolvable_provider`, `unknown_search_environment`, `verified`, `missing_symbol`, `missing_version`, `symbol_type_mismatch` and scope/semantic unknowns. Verified means proven **within the declared offline model**, not executed. Incomplete inventory/search environment prevents definitive missing-provider conclusions. A standalone DSO closure does not prove its process-wide lookup scope and remains UNKNOWN. Multiple eligible providers retain ordered lookup candidates but do not receive verification credit. Unsupported dynamic flags, non-base namespaces, PROTECTED/IFUNC/GNU UNIQUE and weak references require runtime evidence. Versioned imports with unversioned interposition candidates stay UNKNOWN; glibc can support such interposition, so bare-name fallback is not automatically a confirmed missing symbol. Weak absence, IFUNC and GNU unique behavior require runtime evidence. Export-surface removals remain separately reported even when no shipped consumer uses them; external consumers may exist.

Different libgcc_s/compiler-rt/libstdc++/libc++/libc++abi/libunwind implementations are not intrinsically incompatible. Check required versions, ABI, exception/unwind/TLS behavior and actual consumer probes. ARM probe verification uses configured SDK target ABI with provenance, then selected loader/libc objects as supporting evidence. A conflicting authoritative object prevents acceptance; unrelated missing optional attributes do not. It requires an ET_REL compiler probe with matching machine/class/endian, EABI and PCS. CPU architecture tags describe ISA requirements separately; unequal tags are UNKNOWN without suitability evidence, not an automatic ABI break. Mixed/unknown other objects are reported individually. `soft` denotes base PCS, including softfp, not a promise of software-only instructions. Explicit conflict and insufficient evidence have different diagnostic statuses; either prevents an unproven matrix pass. CPU feature support and every ARM attribute are not proven. aarch64 retains machine/class/endian checks; architectural extension support needs target probes.

## DWARF and split debuginfo

```yaml
debuginfo:
  roots:
    baseline: [/artifacts/gcc-debuginfo-root]
    candidate: [/artifacts/llvm-debuginfo-root]
```

Roots are directories, including already extracted debuginfo RPM trees. Search the image and supplied roots for `usr/lib/debug/.build-id/xx/rest.debug`, `.build-id/xx/rest.debug` and `usr/lib/debug/<binary-path>.debug`. Split files must contain DWARF and exactly match the binary's Build-ID. No match or no abidiff yields a per-binary UNKNOWN, not silent omission. The tool stages copies under report `abi-inputs/` and passes separate `--debug-info-dir1/2`; sources remain read-only. Direct RPM extraction, CRC-only `.gnu_debuglink` matching, debuginfod downloads, DWZ alternate files and split `.dwo/.dwp` are not implemented. Extract RPM payloads offline with an approved safe extractor before supplying a root; never install packages into the images.

abidiff bit 8 is a confirmed breaking change; bit 4 alone is an ABI difference requiring review, and bits 1/2 or truncated/error output are UNKNOWN. Existing implementation already distinguished these exit bits correctly. Coverage applies to externally reachable types available to libabigail, not all code behavior or proof that every exported type had DWARF.

## APIs, matrix and coverage

Runtime-image `public_headers` and SDK `sdk_headers` have separate provenance. Lexer equality is evidence only and now stays UNKNOWN for semantic/API compatibility. `cross_compilation.semantic_headers: true` adds configured Clang AST signatures, preprocessor macro evidence, SDK and target metadata. AST comparison remains UNKNOWN for whole-API equivalence: template/inline behavior, layouts and untested preprocessing configurations are not fully compared. Successful header compilation is a narrowly scoped compile check.

Each compiler needs explicit `cross_compilation.builds` SDK, native reference environment and build provenance. Compiler names do not select image roles. Read [execution.md](execution.md) for deterministic expected IDs, mandatory stages, artifact identity, adapter receipts and own-reference requirements. Count equality never proves completion. Read [packages.md](packages.md) for ownership and package aggregation.

`coverage` counts baseline component contracts, not finding rows or all possible external consumers. ABI has separate export-surface and type-layout obligations for each baseline ELF. Other dimensions generally use one baseline component per inventory entry; runtime uses configured matrix cells/custom probes; headers use the expected SDK header test IDs, including unexecuted IDs. An unassessed component stays UNKNOWN. No inventory creates an UNKNOWN discovery obligation, not an empty 100% score. Compatibility outcome is independent of completeness: an INCOMPATIBLE obligation can be PARTIAL. Each obligation lists mandatory checks, evidence and missing-check reasons. No unknown mandatory check earns complete-verification credit.

- applicable = compatible + incompatible + unknown
- verified = completely_verified = number of COMPLETE obligations
- applicable = completely_verified + partially_verified + unexecuted
- NOT_APPLICABLE obligations are excluded; all-N/A and excluded ratios are null
- coverage_percent = 100 × verified / applicable
- compatibility_percent = 100 × compatible / applicable (UNKNOWN remains in denominator)

Both percentages are null for excluded dimensions. `ci.minimum_coverage: {abi: 90, linking: 95}` fails exit 1 below either threshold; a threshold on an excluded dimension also fails. Empty thresholds mean no coverage gate requested, not full compatibility. Adding finding rows cannot inflate coverage. Runtime checks unavailable means runtime coverage is unverified. Static UNKNOWN is still a normal result.

Manifest schemas 1.0 and 1.1 remain readable. Legacy successful tests/matrix cells are explicitly downgraded to UNKNOWN with recorded original statuses because their completeness/expected-test semantics do not satisfy 1.2. Recollect old manifests to obtain version relationships, loader inventory and ARM attributes; missing fields are not inferred as verified. This change is intentional and must not be hidden when comparing reports across versions.

## Reference specifications

- [Linux dynamic linker search rules](https://man7.org/linux/man-pages/man8/ld.so.8.html)
- [GNU ld symbol version nodes and default versions](https://sourceware.org/binutils/docs/ld/VERSION.html)
- [ARM ELF ABI specification](https://github.com/ARM-software/abi-aa/blob/main/aaelf32/aaelf32.rst)
- [libabigail abidiff debug directories and exit status](https://sourceware.org/libabigail/manual/abidiff.html)
- [Clang AST introduction](https://clang.llvm.org/docs/IntroductionToTheClangAST.html)

- [glibc symbol lookup implementation](https://github.com/bminor/glibc/blob/master/elf/dl-lookup.c)

Release-candidate lookup credit requires an explicit boolean resolution_metadata_complete on every relevant collected consumer/provider/loader. The collector establishes it from successful untruncated readelf output with complete dynamic-symbol rows and dynamic-section evidence. Missing/false markers, warnings, malformed or unavailable observations remain UNKNOWN. The flag attests collection coverage within the bounded model, not complete glibc semantics.

## Phase 7A static correctness and manifest reuse

Collector policy `1.3.1-phase7a` retains manifest schema 1.2 and invalidates older content caches through their collector-version key. Recollect inputs to establish the following evidence; missing fields are UNKNOWN, including when reusing schema-1.2 manifests.

- `header_inventory_complete` means the installed include-path header inventory was traversed and decoded without collection failures. It does not attest full SDK availability or C/C++ semantics. A missing header can prove removal only with this evidence and no applicable collection limitation.
- `simple_declarations_complete` and literal `include_directives` enable a bounded (256 files, depth 64) include closure. Only unchanged built-in C prototypes in a fully observed unconditional closure prove declaration availability through the original entry. `declaration_reachability` records PROVEN_PRESENT, POSSIBLE_MIGRATION, PROVEN_ABSENT or UNKNOWN. Typedefs, macros, include guards/conditions, C++ constructs, cycles, unresolved includes and parse gaps require compiler evidence. Angle includes need explicitly recorded `header_include_roots`; no roots are guessed. This scoped COMPATIBLE result is not whole-API or ABI equivalence.
- `export_inventory_complete` requires successful untruncated readelf output without warnings, all advertised dynsym rows, supported attributes and reconciled observed symbol versions. ELF-header `complete` alone cannot prove export/default-version absence or earn export inventory coverage. Observed type/data-size breakage remains actionable when both symbol records exist. ET_REL without dynsym is explicitly NOT_APPLICABLE for collection, not verified dynamic ABI equality.
- Loaded requested names and SONAMEs are reused only within the same proven root/base namespace and load order. An unproven first selection cannot become verified on alias reuse. Isolated DSOs lack caller/loaded-object scope and remain UNKNOWN. Preloads, other namespaces and unsupported loader features remain outside the verified model.
- Baseline-consumer checks receive the baseline manifest explicitly; candidate checks use candidate metadata. Per-object `execution_metadata` is refreshed outside the ELF content cache. Missing permissions/capability observations, setuid/setgid, file capabilities or archive metadata loss cannot establish a normal secure-execution context. Actual credentials, mount policy and AT_SECURE still require target evidence.

The v1.3 report schema, APIs, role definitions and raw findings remain unchanged. Its existing symbol completeness gate now requires the new export marker: old/incomplete manifests retain observed counts but complete totals become null. Rebuilding an old report projection never recomputes detector conclusions. To obtain corrected conclusions, recollect/recompare into a new analysis directory and then build a separate enhanced report. New finding payloads/statuses can produce new content-derived IDs; historical IDs/reports are never rewritten and no equal-count guarantee applies across policies.

## Rootfs linking context and instrumentation

DT_NEEDED analysis preserves per-process loading order. Resolution is reused
only for the same requiring object, effective expanded search inputs, observed
loaded-object evidence and completeness. Import checking also includes the
ordered observations for that symbol, the required provider and version
constraints. Findings with different effective contexts retain separate IDs.
A root count is a relation count, independent of compatibility or coverage.
An indexed group can report a lower bound from root examples when its
underlying root relations are truncated. Comparison of install-tree metadata,
including set-ID and file capabilities, does not prove runtime AT_SECURE.
Linking collects this evidence even when standalone security findings are excluded.

Rootfs and repository reports use the same per-side instrumentation profiles.
An instrumentation share of at least 20% on one side and at most 2% on the other
flags a CONFOUNDED comparison. A particular pair with different instrumentation
can downgrade an OBJECT or TLS size change even below the image-wide threshold.
Complete evidence for a removed ordinary export still supports INCOMPATIBLE.

## WP-3b reason-code vocabulary

Reason codes explain observed results. They do not grant completeness or change
the severity. Historical reports may omit these fields.

| Codes | Status | Meaning | Next action |
| --- | --- | --- | --- |
| `EXPORT_REMOVED` | INCOMPATIBLE | Complete candidate dynamic inventory lacks a previously observed export. | Review the required export/version and affected consumers. |
| `EXPORT_NOT_OBSERVED`, `EXPORT_INVENTORY_INCOMPLETE`, `DUPLICATE_DYNSYM_IDENTITY` | UNKNOWN | Collection or duplicate identities prevent an absence proof. | Repeat or repair collection before treating an export as removed. |
| `VERSION_DEFINITION_REMOVED`, `VERSION_DEFINITION_NOT_OBSERVED` | INCOMPATIBLE, UNKNOWN respectively | GNU version node is absent or not observed with incomplete evidence. | Check the provided GNU version nodes and inventory evidence. |
| `DEFAULT_VERSION_LOOKUP_LOST` | INCOMPATIBLE or UNKNOWN | Unversioned lookup no longer finds a default export, conditional on completeness. | Restore or verify the default symbol version. |
| `DEFAULT_VERSION_CHANGED`, `DEFAULT_SYMBOL_VERSION_CHANGED` | UNKNOWN | The observed default version differs. | Verify unversioned consumers with the matching loader. |
| `DT_NEEDED_CHANGED` | UNKNOWN | Declared dependency list differs. | Inspect the candidate dependency and loader environment. |
| `ELF_AVAILABILITY_UNVERIFIED`, `EXECUTABLE_NOT_FOUND`, `OBJECT_UNPAIRED`, `LIBRARY_NOT_FOUND_INCOMPLETE_INVENTORY`, `PROVIDER_AMBIGUOUS` | UNKNOWN | A unique candidate object or provider has not been established. | Reconcile identities, aliases and complete inventories. |
| `LIBRARY_REMOVED` | INCOMPATIBLE | Complete available RPM payload comparison proves the library absent. | Restore the provided contract or validate the replacement and consumers. |
| `KIND_CHANGED`, `TLS_KIND_CHANGED`, `DATA_SIZE_DECREASED`, `DATA_SIZE_INCREASED` | INCOMPATIBLE | An observed export type, TLS classification or data size violates the retained ABI rule. | Verify the contract and rebuild or restore the provider as appropriate. |
| `IFUNC_TRANSITION`, `NOTYPE_ANNOTATION`, `GNU_UNIQUE_DROPPED`, `SYMBOL_BINDING_CHANGED`, `SYMBOL_VISIBILITY_CHANGED` | UNKNOWN | Dispatch, annotation, binding or visibility differs with unresolved behavior. | Use matching consumer and loader probes. |
| `INSTRUMENTATION_MISMATCH` | UNKNOWN | Instrumentation can account for a data-size change. | Compare like instrumented or plain builds. |
| `INSTRUMENTATION_SYMBOL` | COMPATIBLE or UNKNOWN | An observed additional instrumentation-related symbol. | Keep the instrumentation context with the comparison. |
| `DWARF_ABI_CHANGED`, `DWARF_ABI_UNAVAILABLE` | INCOMPATIBLE, UNKNOWN respectively | Type/layout analysis found an ABI break or lacks conclusive evidence. | Inspect abidiff evidence and matching debug files. |
| `DIMENSION_NOT_EXECUTED`, `COVERAGE_LIMITATION`, `LOADER_ENV_MISSING` | UNKNOWN | A check was not executed or its coverage is incomplete. | Review limitations and configure the required collector or loader profile. |
| `UNKNOWN_COLLECTION`, `UNKNOWN_SEARCH_ENVIRONMENT`, `UNKNOWN_LOADER_ABI`, `UNKNOWN_LOADER_FEATURE` | UNKNOWN | Collection, loader identity, search proof or supported feature set is incomplete. | Supply actual loader, namespace, search and execution metadata. |
| `UNKNOWN_VERSION_REQUIREMENT`, `UNKNOWN_SYMBOL_SCOPE`, `UNKNOWN_SYMBOL_SEMANTICS` | UNKNOWN | Required node, scope, symbol selection or special lookup rules are unverified. | Record the complete scope and verify actual binding on the matching target. |
| `MISSING_PROVIDER`, `UNRESOLVABLE_PROVIDER` | INCOMPATIBLE or UNKNOWN | Required library is absent or unusable in its search context. | Inspect the proof and restore the expected library or search path. |
| `MISSING_VERSION`, `MISSING_SYMBOL`, `SYMBOL_TYPE_MISMATCH` | INCOMPATIBLE | A proven scope lacks the required node/symbol or gives a mismatched type. | Restore the versioned provider and repeat the check. |
| `VERIFIED` | COMPATIBLE | The offline requirements were satisfied in the recorded context. | Use separate runtime evidence for interposition, behaviors or dynamic loads. |
| `NEEDED_SONAME_UNAVAILABLE`, `VERSION_NODE_UNAVAILABLE`, `VERSIONED_SYMBOL_UNAVAILABLE` | INCOMPATIBLE | A baseline-satisfied available-set requirement fails in the complete candidate inventory. | Reconcile the candidate repository and required version/provider. |
| `ALSO_UNSATISFIED_IN_BASELINE`, `UNVERSIONED_SYMBOL_NOT_IN_CLOSURE`, `WEAK_REFERENCE_UNSATISFIED`, `VERSION_PROVIDER_UNAVAILABLE`, `REQUIREMENT_INVENTORY_INCOMPLETE`, `CONSUMER_INVENTORY_INCOMPLETE` | UNKNOWN | Available-set evidence cannot confirm a new failure. | Read CSV detail and collect complete runtime or repository evidence. |
| `TOOL_TIMEOUT`, `OUTPUT_LIMIT` | UNKNOWN when used on a finding | Collection timed out or hit a capture cap. | Inspect the bounded tool evidence and verify resource limits before retrying. |
| `CONTRACT_DIFFERENCE`, `CONTRACT_UNVERIFIED` | INCOMPATIBLE, UNKNOWN respectively | Other dimension-specific comparison outcomes without a narrower code. | Use the finding interface, detection method and evidence. |
| `LINKING_STATIC_DIFFERENCE` | UNKNOWN summary fallback | Legacy linking observation lacks a producer code. | Review the retained original evidence. |

An UNKNOWN export inventory includes its primary `export_inventory_reason_code`
and all observed `export_inventory_diagnostics`. Diagnostics preserve the
collector gates and can report more than one failure.

| Export inventory codes | Meaning | Next action |
| --- | --- | --- |
| `READELF_DIAGNOSTIC` | Stderr warnings or errors prevent completeness. | Inspect retained raw evidence and fixed `readelf_diagnostic_classes`. |
| `DYNSYM_ROWS_INCONSISTENT` | Advertised rows, indexes or symbol attributes do not reconcile. | Verify the source ELF and complete GNU readelf output. |
| `VERSION_RECORDS_INCONSISTENT` | Definitions, needs records or versioned symbols do not reconcile. | Inspect GNU version sections alongside dynsym. |
| `HEADER_FIELDS_MISSING` | Required machine, class, type or encoding is unavailable. | Inspect the ELF header and collector output. |
| `OBJECT_INCOMPLETE` | Object collection failed or legacy data omits an explanation. | Recollect from the original ELF for a specific diagnosis. |
| `TOOL_TIMEOUT`, `OUTPUT_LIMIT`, `DUPLICATE_DYNSYM_IDENTITY` | Bounding or ambiguous identity prevents a complete inventory. | Review the same constraints described above. |

Removal context records the binding, type, version flag and the C++ category
inferred from Itanium name markers. Importer counts describe the analyzed set.
A zero count includes the possibility of unsampled consumers.


## WP-4 export and copy relocation policy

### Weak C++ symbols no longer exported — pending owner review

C++ template instantiations, inline functions, and the vtables, typeinfo and thunks of classes without a key function have *vague linkage*. Every object file that uses one emits its own weak copy, and the dynamic linker binds all users to one of the available copies. A program compiled against the same headers therefore normally carries its own copy and does not need this library to export it. Clang and GCC make different inlining, instantiation and visibility decisions, so a library built with Clang often exports fewer of these copies. No analyzed program or library imports any of the listed symbols. The remaining risk is a consumer outside the analyzed set that was built to import the library's copy instead of emitting its own, for example through `extern template` declarations or explicit instantiation in the library. That cannot be checked statically here, so each entry waits for owner review.

Both export inventories must be complete. A weak C++ export with zero observed
importers on either side is `UNKNOWN LOW` with
`WEAK_CXX_EXPORT_REMOVED_UNREFERENCED` until the owner reviews it. C exports,
GLOBAL or UNIQUE exports and observed imports retain their applicable grading.
Owner decisions change only an eligible matching review ID. The CSV retains the
original export and decision evidence.

### Defined dynamic binding

Default glibc lookup treats a weak definition as global. GLOBAL to WEAK and
WEAK to GLOBAL give `COMPATIBLE INFO` with `SYMBOL_BINDING_WEAKENED` and
`SYMBOL_BINDING_STRENGTHENED`. A recorded `ld_dynamic_weak: true` profile gives
`UNKNOWN MEDIUM` and `DYNAMIC_WEAK_SEMANTICS`. GNU UNIQUE to WEAK or GLOBAL
gives `UNKNOWN MEDIUM` and `GNU_UNIQUE_DROPPED` because the process-wide
identity guarantee can matter to RTLD_LOCAL users.

### Versioned copy relocations

A defined dynamic object with a verneed index can be consumer storage for a
copy relocation. Static collection cross-checks the relocation and keeps the
raw readelf version suffix in Evidence. Matching the provider's exact version
and copied size satisfies this requirement. A proven mismatch gives
`COPY_RELOC_SIZE_CHANGED`. Missing or ambiguous provider and loader evidence
use the existing conservative requirement rules. Recollect old incomplete ELF
inventories to obtain the new relocation evidence.


## WP-6 export policies

GCC uses `STB_GNU_UNIQUE` for vague-linkage data such as template static
members, function-local statics in inline functions, guard variables and
some typeinfo. The dynamic linker keeps a single instance per process.
Clang emits weak copies for these entities in the compiler transition
covered by this policy. The GNU unique C++ review rule applies only to
removed exports with complete inventories and zero observed importers
on either side. Review outside consumers and `RTLD_LOCAL` plugins that
could rely on the shared instance.

Executables are ET_EXEC, DF_1_PIE objects, or ET_DYN with an interpreter
and no SONAME. Plugins loaded by a program can call back through its
dynamic exports. Unimported export removals and default-version lookup
losses on these objects enter review. An observed importer keeps the
confirmed incompatibility. Shared-library lookup loss retains ordinary
grading.

The dynsym collector accepts the narrow readelf sh_info warning for an
otherwise validated inventory when every duplicate identity consists of
undefined imports. The loader resolves each relocation through its own
symbol-table entry. Identical undefined entries can resolve to the same
definition. ld.so uses the dynamic segment's symbol hash tables for lookup.
The section header's `sh_info` is irrelevant to that process. The raw
undefined rows and diagnostics remain available. Extra diagnostic classes,
truncation, export duplicates and mixed duplicates keep their existing
completeness gates. Older manifests require recollection for this exception.

A nonzero `.dynsym` row with an empty name, `STB_LOCAL` binding,
`STT_SECTION` or `STT_NOTYPE` type, and a numeric index for a defined
section is a relocation anchor. glibc's `ld.so` skips `STB_LOCAL` in
symbol lookup. GNU ld's ARM backend uses section dynamic symbol indices
for relocations against local sections, and the ELF linker emits
nameless `STB_LOCAL/STT_SECTION` entries for those output sections.
[glibc lookup](https://github.com/bminor/glibc/blob/master/elf/dl-lookup.c)
[GNU ARM relocations](https://gnu.googlesource.com/binutils-gdb/+/refs/tags/binutils-2_38/bfd/elf32-arm.c#12605)
[GNU ELF section-symbol emission](https://gnu.googlesource.com/binutils-gdb/+/refs/tags/binutils-2_38/bfd/elflink.c#12845)

The collector counts these anchors in `local_anchor_rows` and records
`DYNSYM_LOCAL_ANCHOR_ROWS` on each affected object. The anchors contribute
to the advertised physical row count and index sequence. They require no
interface name and contribute no export, import or duplicate identity.
An unnamed GLOBAL or UND row still makes the inventory incomplete, as
does an invalid type, section index or malformed table. The run summary
totals recorded anchor rows by side. Its informational diagnostic
counter counts objects.

A nameless LOCAL `UND` row at a nonzero index is a local placeholder
when the type and visibility pass the existing row checks. The dynamic
linker looks up named GLOBAL, WEAK or GNU unique definitions. A
placeholder has no lookup name and defines nothing, so it supplies
neither an export nor an import. A linker can leave a zeroed slot
when it later localizes a dynamic symbol, for example after applying
a version script or hidden visibility. GNU readelf's warning about a
local symbol beyond `.dynsym` `sh_info` is consistent with that shape.

The row still counts toward physical table reconciliation. It is recorded
under `DYNSYM_LOCAL_PLACEHOLDER_ROWS`. The run summary counts rows and
affected objects separately by side. The import-only duplicate exception
still requires its existing complete evidence and exact warning class.
Unnamed GLOBAL, WEAK or UNIQUE rows, invalid LOCAL section indices,
other warnings and duplicate exports retain their existing gates.
## Static resource budgets

File size and static PT_LOAD measurements are resource observations.
They contribute no compatibility Finding. A data-symbol size that
forms part of an interface contract retains the existing ABI rules.
Load memory sums segment memory sizes, and allocated NOBITS contributes
to the bss category. Only the resource gate applies optional resource
limits. Historical manifests retain file and package measurements where
available, with uncollected section or load data reported as unknown.

## Numeric bindings and requirement-backed definitions

Some readelf versions print a numeric binding as `<OS specific>: N` or
`<processor specific>: N`. Both are one binding column, not visibility.
Value 10 is GNU_UNIQUE and follows the existing UNIQUE policy. Other values
are retained as BINDING_N with unknown lookup semantics; a syntactically valid
row does not prove a complete interface inventory for an unknown binding.
The ordinary symbol table is not a dynamic export source. Relocation rows
have no binding column and retain their existing parser.

A defined symbol whose version index belongs to version requirements is
consumer-side storage or a definition of an imported version, independent of
GLOBAL versus WEAK binding. Record the requirement file and defined-in-object
observation. Proven COPY relocations use the existing copy requirement channel
once, without an additional duplicate ordinary import. A required version
without a COPY relocation remains an import observation. Only an unambiguous
requirement can supply a missing printed index, and an actual export still
needs its own version definition. Preserve raw symbol and relocation evidence.

## Optional readelf exits and malformed applicability

Only exit 1 with completely empty stderr and no error or truncation permits
an interface retry without optional architecture attributes, then without
notes if needed. A clean successful retry can recover the interface inventory;
omitted attributes and notes remain NOT_VERIFIED. Every attempt and diagnostic
is retained. A retry warning, timeout, truncation or other error never proves
complete negative export evidence.

MALFORMED_ELF requires an unknown ELF type, relevant structural diagnostics and
independently checked raw header/table geometry outside the actual file size
or with invalid fixed entry widths. Ambiguous extended counts, plausible
geometry, missing tools and tool timeouts are not that proof. A classified
malformed file has no applicable export inventory, is counted separately as
malformed_elf_files and is outside the export denominator. Its raw error stays
available; classification is not a successful runtime-ELF parse. Byte-identical
pairs remain IDENTICAL observations, not proof that either file is valid.
