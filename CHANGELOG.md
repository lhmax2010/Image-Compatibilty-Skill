# Changelog

## 1.11.0

Freeze the accepted input/report corrections and review fixes in a formal local package. No functional-code, test or kit change; no push or tag.

### Inputs and evidence scope

Supported input paths are Rootfs directories, image containers (trusted EXT4, EROFS, VDFS and explicitly declared multi-partition assembly), local RPM files/collections/repositories, and explicitly allowlisted HTTP RPM repository or snapshot-root URLs. A snapshot root with multiple architectures needs `rpm_repository.discovery_arch`; more than one remaining repository still requires an exact root. Trusted local extraction tools and the matching bootstrap are prerequisites, not bundled vendor tools. An implemented input path is distinct from native validation of every format/build.

### Requirements matrix

Of 114 requirements, 105 have implementation mappings: 99 are PARTIAL and six OPTIONAL. This is implementation coverage, not 105 complete acceptance claims. The six A-group and nine B-group requirements remain PARTIAL; the nineteen additional observation CSV families do not alter original Finding or CI grading. The remaining nine C/D-group requirements are NOT_EXECUTED for this release, with the specific prerequisites below. Historical implementation backlog labels are retained separately in the detailed matrix.

| Requirement | Group | Release validation | Missing prerequisite |
|---|---|---|---|
| `C01-04` | C | NOT_EXECUTED | Complete compiler/linker options require matching build logs or producer records; full optimization, macro and feature configuration is not supplied. |
| `C02-05` | C | NOT_EXECUTED | Matching build logs and build manifests identifying failed/excluded subpackages and mixed or prebuilt origins are not supplied. |
| `C03-06` | C | NOT_EXECUTED | A complete same-build installed file inventory and generated-file ownership ledger are needed for authoritative Rootfs-to-package reconciliation. |
| `C05-05` | C | NOT_EXECUTED | Matching linker maps and symbol/debug attribution are needed to explain section changes, padding and residual bytes completely. |
| `C07-06` | C | NOT_EXECUTED | Identity-matched debug packages or unstripped objects are not supplied for internal-symbol restoration across the native inputs. |
| `C08-01` | C | NOT_EXECUTED | An owner-authoritative public API/ABI contract, version script and external-consumer scope are not supplied; current image consumers cannot define the whole public contract. |
| `C11-06` | C | NOT_EXECUTED | Matching linker maps and complete build/disassembly evidence are needed to attribute ARM/Thumb thunk, ICF and section-GC changes. |
| `C14-06` | D | NOT_EXECUTED | Matched native/reference environments, SDK/probe identities, authorized devices and trusted cleanup evidence are missing for real four-quadrant execution. |
| `C15-05` | D | NOT_EXECUTED | Paired authorized device environments, identical inputs and agreed behavior/tolerance oracles are missing for differential execution. |

### Included corrections

- An installed RPM query returning no rows is EMPTY / RPM_DATABASE_EMPTY, not a verified zero-package image; provide a matching repository when needed.
- Automatically chosen system-root provenance is SYSTEM_ROOT_SELECTED; only explicit layout entries are OPERATOR_DECLARED, with their layout-file digest.
- Repository URL components accept an original literal colon after the first character. Both URLs and both metadata inventories are admitted before any RPM download. Failed runs publish concrete reason codes and final receipts.
- Bounded snapshot-root discovery recognizes standard repository layouts. Directory links may remove one dot-slash prefix and percent-decode once; unsafe or double-encoded names stay rejected and equivalent spellings are deduplicated. Explicit input URLs still require original literal spellings.
- Review fixes S1–S8 confine image links; compare unrounded coverage; preserve child resource/CI failures; reject contradictory complete-export manifests; report missing raw-TAR end markers; prevent HTTPS downgrade before transport; retain candidate-only ELF collection gaps; and align statically blocked plan inputs with run admission. Reports and replay retain their existing Finding semantics.

### Limits and security boundary

- HTTP_UNVERIFIED uses repository-provided SHA-256 checksums for integrity, not source authentication. Owner-reported HTTP use is intranet-only; local acceptance uses loopback, not public servers. RPM signatures are checked only when a signed RPM and trusted public keys are provided. With no public key, signature checking is not performed.
- The existing total-download time check can be exceeded by a server continuously sending data slowly. It is not a hard wall-clock deadline. Existing count, byte, checksum and redirect boundaries remain enforced; no timeout fix is included in this frozen release.
- VDFS suppression is content-only and loses metadata: xattrs, SMACK, ACL and file capabilities are NOT_RESTORED, with unavailable ownership/mode evidence explicit. Native content extraction passed on both sides with exact listing matching; it proves neither restored security metadata nor Runtime compatibility.
- VD partition mappings are OPERATOR_DECLARED, not proven from the image. The reviewed example is `{"do_not_use.img":"/opt","prd_t.img":"/prd"}`. The selected system root is recorded separately. Failed required partitions still block complete assembly.
- This delivery does not run programs on a device or execute sanitizer binaries. Sanitizer classification is a static observation; relevant size comparisons are not directly comparable. Product Runtime compatibility remains unverified.
- Original SR flashing TAR and native EXT4-path validation are NOT_EXECUTED because matching original packages are unavailable. Synthetic extraction tests and saved-manifest replay do not replace that missing native test.
- Manifest reuse does not rerun DWARF ABI analysis: old per-object DWARF UNKNOWNs are not carried, and the dimension is DIMENSION_NOT_EXECUTED. Fresh collection is unaffected.

## 1.11.0-dev (local reporting fixes)

Separate selected system-root provenance from explicit operator-declared mounts, retaining explicit mapping digests and recording the selection basis.

Distinguish a successful zero-row installed-RPM query as EMPTY / RPM_DATABASE_EMPTY with unavailable installed count, partial inventory evidence and same-build repository guidance. Retain complete nonempty queries and existing guards. No package or push.

## 1.11.0-rc1 (candidate)

Package WP-18, the six PARTIAL A-group implementations and WP-19 with nineteen additive observation CSV families. Observation writer exceptions are isolated, partial owned tables and registrations discarded, and failure reason/class recorded without changing original Findings, reports or CI exits. Complete WIP 5fcc833 with a fresh-output CLI fixture; retain the output gate. Correct documentation privacy wording without changing scanner rules, identifiers or filenames. Clarify strict VDFS count bases and preserve OPERATOR_DECLARED VD layout {"do_not_use.img":"/opt","prd_t.img":"/prd"}. PM-confirmed native rc3 VDFS suppression is Available for content only; assembled, HTTP and sanitizer await intranet validation. SR original TAR/EXT remains NOT_EXECUTED. No guard, limit or kit change.

Keep unpaired non-ELF archive members explicitly unknown instead of presenting archive namespaces as installed-file changes.

Register all nineteen additive CSV families for existing fail-closed reuse integrity verification; retain legacy reports.

C03-03 explicitly reports absent tree metadata instead of allowing an empty CSV to suggest coverage.

C14-01: Add static-toolchain-edges.csv and static-toolchain-matrix.csv: four side contexts and four observed GCC/LLVM compiler-marker cells plus UNKNOWN, distinct related Finding counts and explicit evidence grades. Linker-only/image labels/conflicting or missing compiler markers never determine a toolchain. All edges remain available-set candidates, ABI is not regraded and Runtime is NOT_VERIFIED. Authenticated complete provenance and dynamic binding remain outside this PARTIAL scope.

C03-05: Add nonelf-change-observations.csv for configuration, script, systemd, IPC, firmware, loader and plugin candidates and potential startup/permission/search/load impact. Reuse existing four-byte reads and verified content hashes without new source I/O. Missing magic, content or inventories remain UNKNOWN; path-only classes are candidates, not format or Runtime assertions. Original filesystem Findings and CSVs remain unchanged.

C02-03: Expose RPM header Provides/Requires, versions, file/capability/rich expressions, Conflicts/Obsoletes and weak declarations in rpm-contract-declarations.csv and rpm-contract-differences.csv. Preserve numeric flags and distinguish runtime/script phases using recorded RPM flags; missing headers, unknown flags and parallel-version pairing remain UNKNOWN. Archive provenance is AVAILABLE, never installation proof. Existing package grading and script execution remain unchanged; dependency solving is not claimed.

C09-06: Add both available-set dependency graphs, edge changes, missing/ambiguous records and cycle-safe direct/transitive potential impacts in four separate CSVs. Preserve all provider candidates and existing linking Finding references. Search order, cache, namespace, secure execution and dynamic loading are explicitly unverified; graph reachability is not observed Runtime binding. Existing output and grading remain unchanged.

C03-03: Separate original mode, owner, special-bit, virtual-target and original link-topology observations in filesystem-metadata-observations.csv and hardlink-groups.csv. Resolve symlinks inside the image inventory only; incomplete/excluded scopes and lost ownership/link metadata remain UNKNOWN. Existing Findings and permissions are unchanged; access-policy and runtime behavior remain unverified.

Add C05-04 measured ELF/package/image deltas and ratios with union ranges, evidenced unique-file accounting and explicit unknown identity/coverage; preserve existing resource gates and CSVs.

Add C07-07 separate export, import, internal-difference, type and gap observations using the existing A-group inventories; incomplete/stripped data and name ambiguity remain unknown.

Add X02-05 independent exception files with exact selectors, input identities, approval records and expiry. APPROVED_EXCEPTION observations never suppress original Findings; invalid/unmatched records remain visible.

Add X01-06 specialist-referral observations and a separate CSV; never grant specialty PASS or change original Finding grading.

C04 identity reporting: bounded header/Build ID/PT_INTERP and ARM/AArch64 attribute observations, explicit unknown/failure records, and field-level architecture CSVs. Supplemental content-addressed evidence preserves legacy structural payloads and Finding grading. Matrix C04-02/03/04 is PARTIAL; no native/runtime certification.

C07 reporting adds separate dynamic/internal symbol rows, definition/binding/type axes and candidate-only alias/ICF/LTO observations with non-additive range-union bytes. Supplemental data do not alter ABI matching, Finding grading or old symbol payloads. Matrix C07-01/03/05 is PARTIAL; incomplete evidence is explicit.

Explicit TAR payload selection, independently verified EXT extraction, trusted EROFS recovery guidance and opt-in HTTP repository transport. Add evidence-filtered risk/status CSVs, bounded previews, observable progress, directed dependency counters, package inventory guidance and independent sanitizer observations. Existing compatibility grading and analysis limits are retained. The earlier rc1 packaging task stopped before building; its record is retained and this candidate resumes acceptance on subsequent commits. PM-confirmed native rc3 VDFS suppress extraction is Available for content only: both sides EXTRACTED_WITH_METADATA_LOSS, exact NON_DIRECTORY_PATHS listing matches. Assembled-image archives, HTTP and sanitizer identification await rc1 native validation. SR original TAR/EXT4 remains NOT_EXECUTED with originals unavailable and no download. Document the complete OPERATOR_DECLARED VD layout and preserve metadata-loss boundaries.

## 1.10.0-rc3

Correct strict VDFS volume-summary file counts: accept exact regular paths or exact non-directory paths including file/directory symlinks, but never a unique-inode-only match. Keep folder/root, byte, complete-tree, clean-exit, error, identity, cleanup and resource gates unchanged. Record the matched basis. VDFS remains Preview pending native rc3 validation; kits and other formats are unchanged.

## 1.10.0-rc2

Confine namespace CAP_DAC_OVERRIDE to opted-in VDFS suppressed extraction and its admission probe, requiring capability-only, NoNewPrivs, read-only and cleanup evidence. Correct private probe canary readback ordering. Count live unreadable-entry observations and retain final limits. VDFS remains Preview; no other-format, kit, UID-map or budget changes.

## 1.10.0-rc1

Candidate for intranet validation. Close B1 with deterministic paired structural scheduling, layer-local failure isolation and batch evidence durability before verified ledger publication, retaining unchanged limits. Add explicit VDFS-only `xattr_restore: suppress` for content extraction; Preview pending native validation, with strict listing/exit/cleanup gates and NOT_RESTORED security metadata. No behavior changes in this packaging step; kits remain unchanged.

## 1.9.0

Version and documentation release from rc7; no functionality, tests or kit changes.
The PM-reported VD system run retains 5,227 INCOMPATIBLE findings (4,122 / 1,104 / 1),
zero rc6 transitions with VERIFIED attribution, requirements failed 0 / checked
583,953 / unknown 16,412, and a 97.8% baseline-pre-existing unknown share.
Layer observations: RELRO 47/23; NODELETE/NOW removals 16/2; TLS LE-to-GD 6 and
NONE-to-GD 3; COPY 809-to-73; .hash 881-to-174; LLD markers 37.
The generated plan has 33 items / 16,138 bytes; the static run took about
55 minutes / 5.7 GB peak memory / 19 GB working storage.

C12 host-tool discovery retains explicit overrides and defaults to a qualifying
host tool at least version 14: zero non-host-tool failures, 167 complete / 4,661
partial candidate objects, about 79% decoded bytes. Baseline function comparison
is NOT_EXECUTED; the unchanged 1,800-second budget left 61 object timeouts and
summary tool-version provenance remains a follow-up. VDFS listing parsing works,
but extraction exits 255 with attribute failures and zero regular files:
EXTRACTOR_LISTING_MISMATCH, no partition result, SYSTEM_PRODUCT_DATA NOT_EXECUTED /
ROOTFS_INCOMPLETE; only SYSTEM_ONLY is validated, with VDFS Preview.

The separately measured launch boundary supports root sessions only after a
nonzero-UID drop, zero Inh/Prm/Eff/Amb and NoNewPrivs=1. ENTRY remains
MITIGATED_ROOT_CAUSE_UNREPRODUCED. Formal Runtime is UNKNOWN, zero plan items
executed. Manifest reuse omits prior per-object DWARF UNKNOWNs and reports
DIMENSION_NOT_EXECUTED without rerunning DWARF; fresh collection is unaffected.
This is a limited static Skill delivery, not product compatibility certification.

## 1.9.0-rc6

Rebase onto the published, independently verified 1.8.0 baseline. Preserve existing detectors, offline tool isolation, bounded consumer-first verification plans and all rc5 artifacts. Publish accurate 1.9.0 report limitations with per-declaration rendering tests. Accept D3 PARTIAL without budget, durability or resource changes; cancel B3 and retain R16 Preview until native confirmation.

## 1.9.0-rc5

Target bounded device plans at unknown-requirement consumers, aggregate observed ISA classes and confirm sampled export-loss library identities without treating library loading as consumer reproduction. Classify candidate RELRO protection, retain risk directions, and expose count-only selection and metadata-loss evidence. Ship an offline runbook, synthetic CLI rehearsal and scalable test deadlines. Accept only listing-reconciled trusted VDFS xattr loss with verified cleanup; native VDFS acceptance remains Preview. Runtime headroom is measured separately; image-default refinement stays deferred. This local candidate needs re-sealing after the authorized final-baseline rebase before publication.

## 1.9.0-rc4

Separate cheap pair collection from candidate-first bounded decoding. Preserve plain new-layer differences in lossless observation tables without inflating compatibility histograms. Split owner-authorized loader list/relocation contracts and bind userland architecture to loader bytes. Expose phase budgets and deferred image-default refinement explicitly. This local candidate does not claim device validation or product compatibility; publication remains held.

## 1.9.0-rc3

Add finding-bound, default-off verification plans, separate reviewed observation import and checked SQLite plan relations. Add three reproducible synthetic demos and a complete 114-ID source/test or deferred mapping. Extend count-only layer summaries, bound loader/toolchain previews, preserve operator cache evidence and decode a broad ARM superset separately from target capability. Display confirmed structured contract failures without changing export populations or original findings. Device/native acceptance and final-baseline publication remain held.

## 1.9.0-rc2

Integrate declared versus observed compiler/linker evidence, image-only loader facts, bounded full-file RootFS hashes and additional content findings. Add bounded explicit-mode host disassembly, strict Build-ID debug fallback, function/ISA inventories, independent CSV/SQLite projections and unverified Function-layer counts. Confirm page failures by actual target-page address/offset congruence and require complete ARM attribute evidence. Preserve original findings and Runtime authorization gates. Native/device acceptance, finding-derived plans and the expanded demo remain pending; this local candidate is held for the separately authorized final baseline.

## 1.9.0-rc1

Add bounded ELF sections/segments, sectionless dynamic facts, all-machine relocation inventories, separate internal/static-container observations and conservative explicit target contracts. Preserve original findings while appending attributed structural observations. Stream detailed CSVs independently of enhanced indexing, retain full SQLite projections, bound HTML navigation and detail publication, measure collection stages, and expose additive report schema 1.4 and analysis ratios. Function/ISA, image loader/content and finding-derived device plans remain subsequent candidate scope; no target execution or final release is claimed.

## 1.8.0

Seal the validated system-only release with isolated debuginfod subprocess settings and explicit feature/metadata limitations. Native system evidence is count-only; product-data VDFS and final remote publication remain gated. Compatibility grading is unchanged.

## 1.8.0-rc4

Package the PM-accepted R17/R18 fixes: report actual unknown coverage reasons, reserve export-inventory guard counts for guarded observations, retain unit-level causes, and classify proved unrequested rootfs RPM database absence as informational. Keep actual database queries and failure gates. Document real validated trusted EROFS system extraction separately from Preview VDFS; retain system-only scope on required partition failure. R16 and final 1.8.0 remain pending.

## 1.8.0-rc3

Guard export-derived incompatibilities with both inventory completeness records, retain the original reason and expose counted execution/coverage gaps. Attribute optional reference Finding-ID transitions to anonymous object inventories. Admit only listing-reconciled VDFS security-xattr loss while preserving explicit security-metadata limitations and all failure/resource gates. Include the rc2 hermetic tests and receipts. Native vendor revalidation and final 1.8.0 authorization remain separate.

## 1.8.0-rc2

Unblock native validation with a shared bounded CSV reader, nonblocking reference reports, durable attempt receipts, optional-input scope and explicit operator layout provenance. Build private extractor namespaces without bootstrap mount-point edits, expose bounded phase diagnostics, preserve original modes while making private copies readable, and count individual copy failures. Treat VDFS usage probes as informational. Include the T1 hermetic-test and minimal-PATH acceptance fixes. Native product validation remains separate.

## 1.8.0-rc1

Add opt-in confined host extractors, verified partition assembly and offline native validation. Bound agent presentation, require external legacy Runtime authorization, share per-name demangler fallback, and persist workflow exit receipts and requested-evidence reasons. Image Header completion is explicitly requested; importer populations are separately labeled. Vendor native assembly and structural-parser acceptance remain pending. No final 1.8.0 release is authorized.

Apply the supplied native readelf diagnosis: multi-token numeric bindings, requirement-backed defined symbols independent of binding, clean optional attribute/notes retries, and proved malformed-object export applicability. Preserve real interface deletion checks and keep unknown binding/security/runtime evidence unverified. Native coverage targets still require server acceptance.

## 1.7.0

Publish the PM-authorized 1.7.0 HQ package from the accepted candidate. Version and release documentation only; production scripts and compatibility grading are unchanged.

## 1.7.0-rc2

Harden requested-work completion, external integrity ledgers, batch failure isolation and exit codes, remote transfer bounds, archive extraction limits and browser access. Refresh publication hygiene, user-facing guides and reproducible package anchor checks. Compatibility grading remains unchanged.

## 1.7.0-rc1

- Add opt-in snapshot-directory inventory, exact profile pairing, verified resumable downloads and existing batch handoff with source provenance.

## 1.6.1

- Observe constrained-template encoding replacements, identify static executable export scope, and clarify partial candidate self-consistency answers.

## 1.6.0

- Publish the PM-authorized HQ package following rc9 verification.

## 1.6.0-rc9

- Display mixed compiler runtimes, transitions, closure coverage and other structured report fields as readable text. CSV, manifest and run-summary data formats are unchanged.

## 1.6.0-rc8

- Render prebuilt binary risk and candidate self-consistency as readable answers in Markdown, HTML and batch reports. Machine-readable verdicts and compatibility rules are unchanged.

## 1.6.0-rc7

- Plan paired release archives, verify reusable preparation stages and index per-profile reports. Rank owner review groups by public-interface and demangled replacement evidence. Report writing and analysis coverage have separate statuses.

## v1.6.0-rc6

- Bound requirement closure memory and publish separate prebuilt and candidate verdicts, content coverage, boot partition scope and run provenance.

## v1.6.0-rc5

- Compare image available-set requirements and module import CRCs. Reuse ELF facts by content and verify the distributed version title.

## v1.6.0-rc4

- Preserve numeric CSV cells, including negative resource deltas, while retaining formula protection for text.

## v1.6.0-rc3

- Sum measured resource sizes and report measurement coverage, paired deltas, and bytes from added or removed objects.

## v1.6.0-rc2

- Handle missing `stderr_truncated` metadata when collecting ELF resource sizes.

## v1.6.0-rc1

- Move ELF growth from compatibility Findings to static resource reports and an optional independent CI budget gate.
- Report ELF file, segment and section sizes, RPM sizes and measured partition footprints.
- Record RPM weak dependencies, script fingerprints and triggers, and compare those header fields across builds.
- Group direct compiler-runtime dependencies and flag mixed families only with verified static closure evidence.
- Publish count-only measurement kit revision 15.

## v1.5.3-rc7

- Recognize nonzero nameless LOCAL UND dynsym rows as placeholders while retaining row, version and diagnostic checks and the RC6 relocation-anchor rule.
- Report placeholder row and object totals by side. Kit revision 14 also shows the placeholder rows among duplicate-identity objects and identifies older reports without these counters.

## v1.5.3-rc6

- Recognize nameless LOCAL SECTION/NOTYPE dynsym rows with a valid defined section index as relocation anchors. Keep the physical row and all collector, version and warning checks.
- Report anchor rows per object and per side. Allow the existing import-only duplicate exception when these anchors are the only additional observation.
- Publish measurement kit revision 13 with recorded exception outcomes and anchor counts.

## v1.5.3-rc5

- Report test-path ELF and consumer Findings outside compatibility and coverage gating by default.
- Extend owner review to unimported GNU unique C++ and executable export removals.
- Keep structurally verified export inventories complete for import-only duplicates accompanied solely by the dynsym sh_info warning.
- Publish measurement kit revision 11 with count-only policy and inventory diagnostics.

## v1.5.3-rc4

- Durably publish and stream-verify gzip manifests, coverage details and evidence. Record each compressed artifact in the run summary.
- Retry a failed gzip publication once and report persistent write or reuse corruption as exit 3 with `ARTIFACT_INTEGRITY_FAILED`.
- Publish measurement kit revision 10 with gzip pass/fail counts and recovery of unaffected sections.

## v1.5.3-rc3

- Checkpoint reusable manifests before analysis and recover duplicate or failed coverage checks without discarding findings.
- Recognize byte-identical ELF objects and preserve independently satisfied requirements when the exact provider set is shared.
- Add library-level weak export decisions with per-symbol overrides and retain a separate symbol detail CSV.
- Share repeated report text and evidence, compress detailed repository coverage, and omit already-unsatisfied requirement rows by default.
- Publish ClineSR kit revision 8 and retain duplicate-origin fixtures for independent review.

## v1.5.3-rc2

- Surface pending weak C++ owner review in the console, report headlines and the separate `review_gate` field.
- Store copy-relocation names separately from their versions. Keep RC1 records readable.
- Pack collected repository symbol inventories per ELF object in memory and emit the original manifest arrays.
- Update the ClineSR measurement kit to read RC reports and share fixed diagnostic categories.

## v1.5.3-rc1

- WP-1 reconciles complete GNU dynsym tables, handles large symbol sizes and bounds raw tool capture.
- WP-2 compares RPM repository providers across package changes, checks available-set requirements and identifies instrumentation confounds.
- WP-3 isolates loader context, preserves incomplete security evidence, aggregates repeated requirements and uses compact machine JSON.
- WP-3b adds reason codes, export removal context and disk-backed directional linking details.
- WP-4 distinguishes versioned copy relocations from exports, applies the defined binding rules and records weak C++ removals for owner review.
- WP-4 groups non-breaking dependency observations and compresses evidence and manifests. Default symbol CSV output omits size-only code observations while retaining their counts.
- WP-4 adds the older Bubblewrap disk-scratch path for standard EROFS and the ClineSR archived suite runner.

## v1.5.2

- Added a configuration-driven offline controller and bounded Agent handoff.
- Retained RPM variant symbol evidence and enabled scoped repository manifest replay.
- Hardened output ownership, tool capture, cache evidence, TAR budgets and image isolation.
- Added real ARMv7 RPM fixture validation and a repeatable synthetic HQ demo.

## v1.5.1 — RPM payload and EROFS

- Analyze ELF imports, exports, versions and ABI attributes directly from an offline RPM repository. Keep package scopes independent.
- Compare available package inventory, versions and Provides/Requires. Produce complete repository detail CSVs before any SQLite index build.
- Inspect EROFS feature bits and optional devices, support read-only extraction with capable host tools, and allow explicit paired RPM fallback.

## v1.5.0 — Internal Developer Release

- Ship a reproducible standalone Skill archive with English Quick Start, Cline installation and optional SDK/Runtime guides.
- Include read-only image input, ELF/ABI/API/Linking/RPM evaluation, coverage and evidence, Impact, History, and optional bounded SQLite indexing.
- Include the Phase 8K SDB workflow, reviewed bundles, precise dynamic binding and planned-test reconciliation. Preserve target admission and cleanup gates.
- Freeze the validated Linux offline developer workflow and scope the LLVM headed reference and remaining product acceptance separately.
- Build enhanced indexes when the installed RPM total is unknown. Preserve the unknown total while reconciling every observed assessment.

Prior project and independent review evidence remains in [docs](docs/).

## 1.12.0-dev

- Add collapsed library triage from existing risk, importer and review evidence; retain existing compatibility decisions.
- Store object evidence in lossless verified shards with an object-ID reader and an explicit legacy file mode.
- Prioritize observed risks and reviews within the existing decoder budget; skip identical content.
- Share a bounded repository download pool after both metadata preflights and enforce absolute response-body deadlines against trickled transfers.
