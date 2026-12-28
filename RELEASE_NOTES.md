# Tizen Image Compatibility Skill v1.11.0

Formal local package of the frozen implementation; no functional-code, test or kit changes in this release step.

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

## Earlier development and candidate records

Development correction: a successful installed-RPM query with no records is EMPTY / RPM_DATABASE_EMPTY, not a complete installed inventory. The installed count is unavailable, the observed query row count is separately zero, and same-build repository guidance is shown. Nonempty query behavior is unchanged.

Current release family: 1.11.0. See VERSION in the Skill for the exact release identifier.

C04 identity reporting: bounded header/Build ID/PT_INTERP and ARM/AArch64 attribute observations, explicit unknown/failure records, and field-level architecture CSVs. Supplemental content-addressed evidence preserves legacy structural payloads and Finding grading. Matrix C04-02/03/04 is PARTIAL; no native/runtime certification.

C07 reporting adds separate dynamic/internal symbol rows, definition/binding/type axes and candidate-only alias/ICF/LTO observations with non-additive range-union bytes. Supplemental data do not alter ABI matching, Finding grading or old symbol payloads. Matrix C07-01/03/05 is PARTIAL; incomplete evidence is explicit.

## 1.11.0-rc1 candidate

WP-18 input/report improvements include TAR member selection, trusted EXT content extraction, EROFS recovery guidance, opt-in allowlisted HTTP repositories, evidence-filtered risk/status CSVs, progress, directed dependency changes, package guidance and sanitizer observations. The A group adds six PARTIAL identity, architecture and symbol inventories. WP-19 adds nine PARTIAL scoped observation views across nineteen CSV families, independently of original Findings and compatibility/exit grading. Optional writer exceptions are isolated per item: FAILED with OBSERVATION_WRITER_FAILED and an exception class, owned partial tables removed, and no partial artifact registration. Healthy writers and the original report continue; interrupts still propagate.

The earlier WIP fixture failure is completed by a fresh-output test correction, without changing production behavior or the output-empty gate. Documentation-only privacy wording is corrected without expanding a whitelist or altering the scanner. Strict VDFS suppression admits only exact REGULAR_PATHS or NON_DIRECTORY_PATHS vendor counts; unique-inode-only matching remains non-strict only. PM-confirmed native rc3 suppression on both sides is Available for content only, with EXTRACTED_WITH_METADATA_LOSS and exact NON_DIRECTORY_PATHS matches. The VD example {"do_not_use.img":"/opt","prd_t.img":"/prd"} is OPERATOR_DECLARED rather than image-proven. Assembled-image archives, HTTP repositories and sanitizer identification await intranet validation. SR original TAR/EXT remains NOT_EXECUTED because matching originals are unavailable; no download is authorized. Security metadata and Runtime compatibility remain unverified. Historical candidate notes and packages below are unchanged.

Release candidate for scoped intranet validation; published baseline remains 1.9.0 final.

## 1.10.0-rc3 candidate

B6c corrects strict VDFS_VOLUME_SUMMARY admission to accept an exact REGULAR_PATHS or NON_DIRECTORY_PATHS count, including symlinks to files and directories. NON_DIRECTORY_UNIQUE_INODES alone cannot admit suppressed extraction. The actual basis remains in the receipt; folder/root matching, complete observation, optional bytes, zero exit, no error lines and all existing identity, cleanup and resource gates are unchanged. This is a narrow count-contract correction; VDFS remains Preview pending native rc3 validation. No device or target execution is repeated for this package.

## 1.10.0-rc2 candidate

B6b retains only CAP_DAC_OVERRIDE inside the existing user namespace for explicitly suppressed VDFS EXTRACTION and its bounded host admission probe. It uses no UID override. Admission requires CapEff 2, NoNewPrivs 1, read-only EROFS denial and VERIFIED cleanup. Probe canary readback restores only its own private directory after child cleanup. Version/listing, non-suppressed extraction, EROFS, both kits and all limits retain their behavior. Vendor VDFS remains Preview pending native validation; unexplained vendor file-open failures are not resolved by host fixtures.

Live unreadable-directory observations are recorded as EXTRACTOR_ENTRY_UNREADABLE. Hidden content is absent from live counters; final private access normalization and full inventory enforce unchanged limits. VDFS mode preservation remains false; restored security metadata and Runtime compatibility are not claimed.

## 1.10.0-rc1 candidate

B1 is closed: deterministic, changed-pair-first structural precollection and an explicit shared-stop whitelist preserve original coverage without increasing budgets or workers. Evidence files retain read-back CRC/SHA checks; a successful durability barrier precedes integrity-ledger publication. Two accepted fresh runs retain 573 INCOMPATIBLE records, restore all 216 frozen observations and lose no original COMPLETE objects.

B6 introduces the explicit trusted-VDFS `xattr_restore: suppress` option. Its extraction-only, architecture-checked seccomp filter suppresses xattr writes while retaining strict listing, clean-exit, input-identity, resource and cleanup gates. This is **Preview**, verified with host fixtures and independently reviewed; native vendor validation is pending. Xattrs, SMACK, ACL and file capabilities remain NOT_RESTORED, with no invented suppressed-call counts or security/runtime conclusion. EROFS and default extraction behavior are unchanged. The two kits are unchanged by this candidate packaging task.

## 1.9.0 validated scope and limitations

1.9.0 is a limited static Skill delivery, not product compatibility certification.
The following native counts were supplied by the PM for the intranet rc7 run;
this version-and-documentation release does not repeat that run or contact a device.

### Static validation on the VD system partition

Native rc7 and rc6 results are identical: 5,227 INCOMPATIBLE findings comprise
4,122 EXPORT_REMOVED, 1,104 DEFAULT_VERSION_LOOKUP_LOST and one
VERSION_DEFINITION_REMOVED. There are zero new and zero disappeared
incompatibilities relative to rc6; attribution is VERIFIED.

Requirements: failed 0; checked 583,953; unknown 16,412. Of the unknowns,
16,057 (97.8%) were also unsatisfied in the baseline. This pre-existing share
does not prove candidate Runtime compatibility or resolve the remaining unknowns.

| Reported static observation | Count |
| --- | --- |
| RELRO | 47/23 |
| NODELETE removals / NOW removals | 16 / 2 |
| TLS LE to GD / NONE to GD | 6 / 3 |
| COPY relocations | 809 to 73 |
| Objects with `.hash` | 881 to 174 |
| LLD markers | 37 |

The native verification plan contains 33 items and 16,138 bytes; plan generation
is separate from execution. The native static workflow took about 55 minutes,
peaked at 5.7 GB memory and used 19 GB of working storage.

### C12 candidate-side disassembly

When the default `llvm-objdump` on PATH is not a host ELF, discovery selects
another qualifying host version at least 14. An explicitly configured tool is
never replaced. The native run recorded zero CODEGEN_TOOL_NOT_HOST_ELF cases,
167 completely decoded candidate objects, 4,661 partially decoded objects and
about 79% decoded bytes. These are byte-analysis observations, not target ISA
or Runtime proof.

Three follow-ups remain: baseline decoding is intentionally deferred, so
function-level before/after comparison is NOT_EXECUTED and current statistics
are candidate-side only; the decoder exhausted its unchanged 1,800-second
budget and 61 objects timed out; the summary does not record the selected tool
version. None is implemented or hidden by this release.

### VDFS product-data scope is not supported by this release

VDFS remains Preview. The listing parser recognized `files cnt` and
`folders cnt` in the real vendor volume summary. Unprivileged vendor extraction
failed to restore security and system attributes, exited 255, and yielded zero
regular files in the extracted tree. Listing reconciliation therefore failed
with EXTRACTOR_LISTING_MISMATCH. The partition is FAILED and supplies no
analysis result; metadata-loss acceptance does not override a listing mismatch.

SYSTEM_PRODUCT_DATA is NOT_EXECUTED with ROOTFS_INCOMPLETE. Only SYSTEM_ONLY
results are available for these images; they do not cover `/opt`. No root,
security-policy change or relaxed extraction gate is used to claim support.

### Runtime status and launch-boundary evidence

The launch boundary was separately measured on the board: after dropping
privilege the process UID was nonzero, Inh/Prm/Eff/Amb were all zero and
NoNewPrivs was 1. Root sessions are supported only through this privilege-drop
path. This is process-admission evidence, not execution of the verification plan.

The ENTRY digest anomaly is MITIGATED_ROOT_CAUSE_UNREPRODUCED. Formal Runtime
compatibility remains UNKNOWN, with zero plan items executed. This release
does not claim that its planned target tests ran on a device. Owner authorization,
image/artifact identity and independent cleanup requirements remain unchanged.

### Manifest reuse and DWARF

Manifest reuse does not re-run DWARF ABI analysis. That dimension reports
DIMENSION_NOT_EXECUTED; old per-object DWARF UNKNOWN findings are not carried
into the reuse report. Their absence is not a resolution or a compatibility
proof. Fresh collection is unaffected. Compare like-for-like analysis scopes;
use a fresh collection when current per-object DWARF observations are required.

## Historical releases and candidates

Current release family: 1.11.0. See VERSION in the Skill for the exact release identifier.

**Internal Developer Release**

The offline `compat_workflow.py` entry validates paired local inputs, an explicit objective and report destinations. It produces a bounded handoff with separate execution, objective, compatibility and coverage statuses. The original CLIs and schema 1.2 reports remain supported.

RPM manifests can be reloaded for analysis. Variant inventories retain unpaired ELF evidence and distinguish raw export observations, unique base names, per-library lookup identities and difference rows. Export CSV annotations cite the corresponding original Finding when available. The rootfs export workflow also generates per-library and per-symbol CSVs.

The release includes defensive changes to report output ownership, cache publication and evidence validation, tool capture, interrupt handling, TAR extraction and EROFS confinement. See the [independent review](docs/production-readiness/INDEPENDENT_REVIEW.md) for individual findings.

The bundled [workflow guide](.agents/skills/tizen-image-compatibility/references/workflow.md) and [Quick Start](QUICK_START.md) cover ordinary static runs. The [acceptance record](docs/production-readiness/PRODUCTION_READINESS.md) identifies the remaining external gates. Prior v1.5.0 and v1.5.1 archives and tags are retained.

## 1.6.0

Available-set requirements, resource accounting, compiler-runtime observations and resumable local batch preparation. Repository availability is distinct from installed image contents and runtime compatibility.

## 1.6.1

Static-executable export coverage, constrained-template mangling observations and selected-demangler provenance. Unchanged encoded names explicitly qualify review coverage.

## 1.7.0

Opt-in snapshot-directory discovery, exact profile pairing, metadata-only plans, verified resumable downloads and the existing static batch handoff. Hardening separates the integrity ledger from the agent summary, isolates pair failures, applies requested-work completion, bounds extraction headers and listings, protects the loopback browser with per-start tokens and validates packaged anchors. This release does not certify product runtime compatibility.

## 1.8.0 final (historical scope only)

Locally seal the accepted system-only static release. Offline tool subprocesses cannot inherit debuginfod endpoints or a shared cache. State the planned later analysis layers and Preview VDFS metadata boundaries explicitly. This historical 1.8.0 scope was independently verified and published before the 1.9.0 rebase.


## 1.8.0 candidate scope

Trusted bootstrap extraction is off by default. Host-ELF admission, read-only bootstrap isolation, writable VDFS copies, bounded extraction and explicit partition mounts make supported flashing layouts auditable. Partial assembly cannot prove absence. The count-only native kit compares both system-only and assembled inputs and verifies finished extraction before reuse. Original ownership is retained only where independently evidenced; security metadata remains separate.

Compact summaries and Markdown bound image-controlled names as data. Runtime still needs owner conversation consent and external enrollment; the legacy matrix now also pins an exact authorization allowlist. Selected demanglers share per-name fallback and provenance with the review CSV. Durable workflow receipts retain final exit, end state and wall time after terminal detachment. Summaries include reason/importer/review counts, incomplete-check reasons and informational Header counts. Default runtime-rootfs Header completion is NOT_REQUESTED.

The supplied structural diagnosis is covered by synthetic controls: numeric OS bindings, requirement-backed defined symbols, clean optional architecture/notes retries and independently proved malformed ELF geometry. Unknown bindings remain unknown; omitted optional metadata is NOT_VERIFIED. Classified malformed files are counted outside export applicability, without implying validity from byte identity.

The PM's prior VD vendor extraction is distinct from this candidate's local synthetic integration. Native server coverage and assembly acceptance and independent agent acceptance remain open. Keep the accepted 1.7.0 HQ fallback; this entry does not authorize the final 1.8.0 release.

## 1.8.0-rc2 native validation fixes

Bounded shared CSV readers accept large tool-written fields. Optional reference failures remain unavailable observations; admitted attempts retain exit/stage/reason receipts. Extractor namespaces require no bootstrap runtime directories. Private owner-access changes preserve original metadata, per-entry failures retain partial evidence, and operator-declared mounts remain unproven from the image. Nonzero VDFS usage probes do not veto extraction when cleanup is verified. The candidate includes hermetic optional-tool tests and the unpacked minimal-PATH gate.

## 1.8.0-rc3 evidence correctness

Export-derived losses and attribute changes cannot be confirmed from an incomplete baseline or candidate inventory. Guarded observations retain their would-be reason and evidence as UNKNOWN. Execution and coverage summaries independently explain their gaps; proved malformed files are not generic ELF obligations. Optional reference comparisons reconcile original Finding IDs in both directions against anonymous object inventory records. VDFS security-xattr-only failures require an independently matching regular-file inventory before acceptance with explicit metadata loss. Other failures, deadlines and confinement remain blocking; keep-going stays disabled.

## 1.8.0-rc4 coverage and execution follow-up

Distribute the PM-accepted R17/R18 corrections without changing compatibility findings: actual coverage reasons, unit/check reconciliation and informational unrequested RPM database absence. Matched trusted EROFS system extraction is validated on the real VD images. VDFS data extraction remains Preview and FAILED on the reported inputs; the native kit retains a separate system-only result while full assembly stays incomplete. No R16 rule or final release is included.

## 1.9.0-rc1 structured static evidence

Initial demo-tier collection adds bounded section/segment/dynamic and relocation records, explicit target contracts, separate internal symbols and static containers, complete compressed detail CSVs and optional hashed SQLite projection. Large HTML uses offline pages. Earlier finding identities and outcomes remain intact; new observations are attributed separately. Native scale, minimal function/ISA analysis, image-derived loader facts, full content and finding-derived authorized verification follow in later candidates. This local candidate is held until the prior final release baseline is published.

## 1.9.0-rc2 image and function evidence

New RootFS content and target-only loader facts remain separate from original process environments. Compiler/linker observations do not certify provenance. A trusted host llvm-objdump at least version 14 is optional for bounded function/ISA analysis; missing tools remain NOT_EXECUTED, and unknown hardware or guarded code never becomes a confirmed ISA failure. Detailed files remain available without enhanced indexing. No target program was executed and no product compatibility certification is claimed.

## 1.9.0-rc6 published-baseline candidate

Rebase the unchanged maintenance layers onto the PM-verified 1.8.0 final. Keep a single offline DEBUGINFOD isolation and render version-specific evidence boundaries in reports. R16 remains Preview; device verification is a bounded demo plan; baseline-consumer probes are Tier 2 / deferred. C12 keeps the existing 1800-second default Phase 2 budget and counted deferrals. D3 PARTIAL is accepted; no performance changes or new features. B3 is cancelled for this release. A native VD run may require about 60–70 minutes of scheduling time without changing any guard.


## Current candidate Runtime limitation

Runtime: **UNKNOWN**, **0 plan items executed** in the current authorized attempt.
Final enrollment stopped with `AUTHORIZED_TARGET_NOT_LISTED`, before board
selection or scratch creation; session 2 was not consumed. The earlier H1
diagnostic was blocked with `IMAGE_MISMATCH` because its post-drop operation
did not return BOOT/UID context. No product Runtime success is claimed. The malformed
ENTRY digest has a fail-closed producer mitigation, with status
**MITIGATED_ROOT_CAUSE_UNREPRODUCED**; normal transport was not changed because
the INVENTORY and ADMIT body echoes matched. The native fixed-file replay and
variants could not pass the context gate and remain NOT_EXECUTED. Input identity,
strict ENTRY parsing and the service length limit remain mandatory.
