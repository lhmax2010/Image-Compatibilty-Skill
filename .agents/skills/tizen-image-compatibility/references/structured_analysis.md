# Structured static observations

The additive report schema is 1.4; existing manifest `schema_version` stays 1.2. ELF inventory revision 15 invalidates earlier collector caches. Earlier reports remain readable; absent detail is never treated as successful collection.

## Collection and evidence

Every observed ELF has independent `structure`, `symtab` and `relocations` summaries. Complete records are canonical JSON in content-addressed `structure/`, `symbols/` and `relocations/` gzip files. Publication uses the existing atomic write, CRC, length, SHA-256 and read-back contract; reuse and cache restoration verify them. Original ABI collector evidence remains separate so adding collectors cannot change old Finding IDs.

Structure covers ELF32/ELF64, both byte orders, extended table counts, every section and program header, entry, LOAD geometry, section mappings, NOBITS file/memory separation, compressed-section flags, and PT_DYNAMIC with absent section headers. Geometry parsing does not establish export, loader or runtime completeness. Partial parsing retains independently observed records without granting completeness.

`.symtab` is separate from dynamic interfaces. Stripped objects remain explicitly `ABSENT_STRIPPED`; missing tools or malformed tables remain unverified. Existing alias/clone and GNU-property observation helpers are retained as tested auxiliary observations, without equivalence or security claims. No new internal-symbol comparison is enabled.

REL and RELA records cover all machine types accepted by readelf. Pure-byte RELR decoding separates encoded words from expanded relocation offsets. Sectionless readelf tables advertise bytes, which are reconciled against word size and REL/RELA format. COPY, TLS, IRELATIVE, PLT/GOT and relative classes are observations. Unrecognized or inconsistent rows remain PARTIAL.

GNU/BSD static archives and LLVM bitcode/GCC IR signatures are classified separately. Member paths are never extracted or executed. Thin archives are not followed. A magic signature is not proof of a valid, interoperable IR module. Container members are not installed ELF providers.

## Target contracts and finding changes

- `target.page_size`: positive power-of-two base page up to 1 MiB, or null. Complete candidate geometry and known target page can confirm address/file-offset page incongruence. Small p_align alone is an UNKNOWN observation.
- `target.glibc`: explicit numeric target loader contract, or null. The maximum version namespace observed in a complete candidate C library is recorded as a **lower bound**. A low namespace alone cannot prove an old loader or absence of a vendor backport.
- `target.isa`: reserved target-profile data for the next function-analysis stage; not an executed hardware test.
- `analysis.structure_timeout_seconds`: 60 seconds by default; `analysis.max_readelf_bytes` also bounds byte parsing and tool output. Resource exhaustion produces a named PARTIAL observation.

The initial loader capability table contains the upstream RELR baseline only. Other relocation types and unknown loader evidence remain UNKNOWN. Explicitly contradictory known enum/wide-character ABI representations may confirm a break; CPU instruction levels, FP behavior and alignment attribute changes remain observations when no contradictory interface contract is proved. Existing calling-convention checks are retained.

Dynamic flags, initializers, changed segments/sections, new TEXTREL and IRELATIVE produce additional UNKNOWN observations with severity reflecting the risk. They do not establish runtime failure. New observations use `analysis_origin=structured_analysis_v1_4`, preserve the old records and reference full detail. Repository package associations are added to their existing IDs, without equating available packages to installed ownership. Test scope and configured dimension/severity filtering still apply.

## Outputs

With CSV enabled, bounded streaming projections are available without SQLite:

- `structure-sections.csv.gz`, `structure-segments.csv.gz`, `structure-dynamic.csv.gz`;
- `structure-relocations.csv.gz`, `structure-internal-symbols.csv.gz`, `structure-static-members.csv.gz`;
- `structure-package-summary.csv.gz`, `structure-diff.csv.gz`.

Each observation includes image side, scope, logical object path, source/detail identity and collection status. Package relocation totals distinguish observed objects, unique content and complete collections. They are inventory statistics, not runtime closure coverage.

Optional enhancement stores full detail in `analysis_objects` and `analysis_records` with payload hashes and relational keys. Its disk budget includes uncompressed content-addressed input; existing resource limits are unchanged. Source immutability covers those nested files as well as the original top-level report files. Database construction can fail independently without removing the ordinary report or compressed CSVs.

Large HTML reports use offline pages of 100 bounded navigation records. The index has a 2 MiB hard ceiling. Display clipping does not remove records from original JSON/CSV or evidence. No complete results JSON is fetched by a browser. Markdown links to complete compressed detail; enhanced serving retains its existing evidence-root restrictions.

Stage measurements include active wall intervals, worker-seconds, object outcome counts and process RSS high-water marks. The RSS field is explicitly a process peak, not a per-stage allocation measurement. Timing stays outside deterministic manifests.

## Validation boundary

Synthetic controls prove parser behavior, resource and integrity failures, source immutability, CSV/SQLite projection and old-record retention. Native migration coverage and resource targets still need the matching authorized inputs and server. Function decoding, image-derived loader profiles, full RootFS hashing and finding-derived execution plans are subsequent demo-tier work; no target execution is implied by this collection stage.

## Added-stage resource ceilings

The current candidate integrates function/ISA, image loader facts, full regular-file hashes and finding-derived exchange plans. Earlier paragraphs describing later candidate work are historical implementation order, not a claim that these stages are absent. Device evidence and native acceptance remain separate.

`analysis.stage_timeout_seconds` defaults to 3600 and cannot be raised above that ceiling. `analysis.max_rss_bytes` defaults to 8000000000 and also cannot be raised. The cooperative guard applies to additional analysis stages and retains original readelf interface evidence. Exhausted stages return PARTIAL with ANALYSIS_STAGE_TIMEOUT or ANALYSIS_RSS_BUDGET_EXCEEDED. Function range subprocess time is clipped to the remaining stage budget; original per-object byte/time limits remain. Hashing stops assigning new work and retains unmeasured paths. Budget-exhausted derived objects are not persisted as reusable successful cache entries. Cache implementation revision is 6; inventory revision remains 15.

The memory guard measures the main process's current RSS, not a sum of allocations or a device memory prediction. It is not an OS-wide hard limit and does not retrofit interruption into legacy compatibility detectors. Measurements explicitly retain process high-water semantics. The controlled native dry-run supervisor additionally monitors total wall time, sampled process-tree RSS and the workspace free-space reserve; any stop is incomplete evidence, never a successful performance acceptance. Full legacy-pipeline hard resource enforcement remains outside this narrow additive change.


## Pair scheduling and observations

Fresh pair analysis finishes cheap collection on both images under analysis.phase1_budget_seconds (default 1200) before function decoding. codegen.budget_seconds (default 1800) is independent: candidate finding targets precede other candidate objects, ordered by size; baseline uses the remainder. BASELINE_CODEGEN_DEFERRED is NOT_EXECUTED, not a collector failure. Known stripped section geometry avoids a redundant static-symbol tool call. Each phase reports wall time, configured budget, remaining seconds and process RSS snapshots. RSS snapshots are not phase-attributed allocation.

Plain new-layer differences are separate observations: observations.csv, verified content-addressed detail, structured-layer tables and an optional SQLite observations table. They are excluded from finding histograms and exits. A closed set of qualified risk reasons remains UNKNOWN or retains an existing confirmed-contract rule. Original core finding identities and classifications are untouched. Image-default provider refinement is cancelled for this release and remains NOT_EXECUTED / IMAGE_DEFAULT_CONTEXT_REFINEMENT_CANCELLED_FOR_RELEASE; image cache facts alone do not prove a process context.


## Additive identity and symbol inventories

The structured-detail links in summary.md and index.html include structure-elf-identity.csv.gz, structure-architecture-fields.csv.gz and structure-architecture-diff.csv.gz. Identity records carry Class, numeric Machine, encoding, Type, OSABI, ABI version, Flags, Entry and Build ID plus decoded PT_INTERP and role. Field status is explicit; absent ARM attributes or AArch64 BTI/PAC declarations are UNKNOWN. ARM file-scope attributes are bounded, with unknown vendors/tags/scopes reported rather than inferred. Architecture differences are per-field observations, never new compatibility Findings.

structure-symbol-inventory.csv.gz keeps dynsym and symtab distinct, including physical NULL/local/unnamed rows, FUNC/IFUNC/OBJECT/TLS/NOTYPE and raw names, value, size, binding, visibility, section and definition state. structure-symbol-counts.csv.gz contains non-exclusive classification axes; public-export matches use the existing ABI inventory, not every symtab GLOBAL. Counts describe observed rows; PARTIAL inventories cannot establish absence. Missing legacy evidence stays UNKNOWN/partial.

structure-symbol-candidates.csv.gz labels alias/same-address/ICF and compiler/LTO suffix hints as CANDIDATE only. No name-based identity equivalence is created. Function bytes are virtual range unions per table and section; dynsym and symtab are not summed. These are not physical file-byte/RSS measurements or proof of compiler ICF/LTO behavior. Existing ABI matching, grading, legacy detail payloads and source Evidence remain unchanged. Supplemental hashes are verified and restored/cacheable independently.
