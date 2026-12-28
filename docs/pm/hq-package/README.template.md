# Tizen Image Compatibility Skill v@VERSION@

This is the **formal @VERSION@ static delivery**, not product compatibility certification.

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

Compare a baseline build with a candidate on Linux. The offline workflow examines what baseline consumers need, what the candidate supplies, and which conclusions the evidence supports. Run commands below from the extracted package directory.

## 1. Package contents

| Location | Use |
|---|---|
| `tizen-image-compatibility/` | Install this entire directory in the agent's skills folder, or use its CLI directly |
| `tizen-image-compatibility/examples/` | Sample configuration, observed synthetic results and an HTML overview |
| `demo/run_demo.sh` | Recreate twelve examples, including their complete reports |
| `SHA256SUMS` | Check every delivered file against its digest |

## 2. Requirements

Use Linux, Python 3.10 or later, and GNU readelf. RPM payload analysis additionally needs RPM query and extraction tools. The demo needs GCC, G++ and binutils with RELR fixture support. YAML configuration needs PyYAML. Optional tools include filesystem extractors, llvm-cxxfilt/c++filt for review priority, abidiff for DWARF evidence and a trusted host llvm-objdump at least version 14 for function/ISA byte analysis. Missing optional tools stay explicitly unverified. The offline comparison runs unprivileged.

### Optional demangler

Recommend `llvm-cxxfilt` for current constrained-template encodings. Discovery prefers `llvm-cxxfilt`, then numbered variants in descending version order, then `c++filt`. Set `tools.demangler` to an explicit executable path to override discovery; the existing `tools.c++filt` override is also honored. Returned names that remain encoded are counted, with a coverage note explaining that MANGLING_CHANGED may be incomplete. The selected path and version appear in provenance and the review-priority note.

## 3. Quick start

```bash
sha256sum --quiet -c SHA256SUMS
skill=tizen-image-compatibility
python3 "$skill/scripts/compat_workflow.py" doctor
bash demo/run_demo.sh demo-output
```

Use a fresh demo output directory. The first nine checks cover tool availability, static changes, partial workflow coverage, owner decisions, test scope, resource growth, candidate dependencies, module CRCs, and a batch with one blocked pair and verified stage reuse. Three additional synthetic scenarios show target-page/RELR contracts with a TEXTREL observation, declared-versus-observed toolchain labels, and a reviewed ARM decoder fixture producing UNKNOWN ISA candidates and unexecuted device plans. The last scenario explicitly uses recorded synthetic decoder evidence; it does not claim an actual decoder or target execution. Its hash-only plan, fake-device results and ingested counts are recreated by the same command; [three synthetic pasted blocks](tizen-image-compatibility/examples/hash-exchange/README.md) are also included. Expected: two ISA candidates, two plan-only follow-ups, two synthetic observations and zero target executions. Read the per-scenario reports or open the [packaged example overview](tizen-image-compatibility/examples/index.html).

## 4. Running on real inputs

Keep report and work directories separate from the inputs. Supply the old build as baseline. These commands use relative example locations.

```bash
engine="$skill/scripts/tizen_compat.py"
workflow="$skill/scripts/compat_workflow.py"
python3 "$engine" --baseline inputs/old-rpms --candidate inputs/new-rpms --rpm-mode payload --mode static --output reports/repository
python3 "$engine" --baseline inputs/old-root --candidate inputs/new-root --mode static --output reports/rootfs
python3 "$engine" --baseline inputs/old.tar.gz --candidate inputs/new.tar.gz --mode static --output reports/archive
python3 "$workflow" plan --baseline inputs/old-images --candidate inputs/new-images --output plans/current --work reports/batch
python3 "$workflow" batch --plan plans/current/plan.json --output reports/batch
```

Inspect the plan for ambiguous, unpaired or unsupported inputs. Repeat the last command with the same plan and output to verify and resume eligible stages. Open `reports/batch/batch-index.html` for completed reports and blocked pairs. For a single configured job, copy `examples/workflow.json` from the skill, set paths relative to the job file, then run `plan --config job.json`, `run --config job.json`, and `summary --output reports/job` through the workflow CLI.

## 5. Reading the results

Start with `index.html` or `summary.md`. **Report complete. Analysis coverage: …** describes two distinct results. A complete report can document partial or absent verification.

| Question or measure | How to interpret it |
|---|---|
| Risk to prebuilt binaries | Which baseline interfaces a candidate can still supply. Inspect confirmed breaks, pending reviews and the covered scope. |
| Is the candidate itself complete? | The available-set check counts satisfied, failed and unknown requirements within the supplied input. `NOT_EXECUTED` means that the check did not run. Actual loader selection needs target environment evidence. |
| Coverage | Path coverage counts each eligible path. Unique-content coverage counts repeated identical bytes once. Compare numerators, denominators and omissions for both sides. |
| Resources | Read side totals, measured and unmeasured counts, paired deltas and the largest changes by object, package or directory. Size does not change the compatibility verdict. Package installed bytes describe the selected package scope. |
| Compiler runtimes | Counts describe observed C++ runtimes and unwinders. Mixed or missing evidence deserves inspection. Runtime correctness requires execution evidence. |
| Kernel modules | Compare vermagic and classic versioned import CRCs. A changed CRC flags a contract difference. Missing sections leave gaps. |
| Provenance | Check tool version, commit or packaged file digest, input identities, effective configuration digest, collector versions and times before comparing runs. |

Read the candidate self-consistency counts together. **Failed** counts requirements with a confirmed failure in the stated scope. **Satisfied** counts requirements for which the check found supporting evidence. **Not determinable** is the report wording for the `unknown` counter. It includes unresolved checks or incomplete object inventories. When failed is zero and unknown is positive, the readable candidate answer begins **No failures found** and states how many requirements could not be determined. Read **failed**, **satisfied** and **unknown** together. The machine status remains **UNKNOWN** until the unresolved requirements can be evaluated. Coverage remains partial. **NOT_EXECUTED** means the check did not run and has no measured counts.

`run-summary.json` records statuses, coverage, gates and artifact integrity. Use `findings.csv`, `results.json` and `evidence/` to trace individual findings. Resource, symbol, requirement and package CSVs support independent counting. Distinguish boot-package scope from a complete runtime filesystem.

Structured section/segment/relocation, function and full-file hash detail is content-addressed and available through independent compressed CSVs without SQLite. Large indexes use bounded navigation pages. Image loader cache/config facts cannot establish process namespaces, credentials or hardware capability. Read [finding verification plans](tizen-image-compatibility/references/verification_plans.md) for plan-only follow-up, the existing authorized SDB bridge and separate reviewed observation sidecars. No plan authorizes execution or rewrites a static Finding.

Exit 0 means the configured gate passed. Exit 1 can accompany a completed report with a confirmed break or failed gate. Exit 2 indicates invalid invocation or input. Exit 3 covers execution or integrity failures and partial workflow objectives. Read the reason before deciding whether to rerun.

## 6. Owner review

Start with `weak-export-review.csv`. Its detail file contains individual symbols. Tier 1 prioritizes public-package groups requiring individual review. In tier 2 all members of such a group have a `MANGLING_CHANGED` candidate. This tag records a different spelling with the same demangled label. It does not prove the old linker identity remains available. Other groups are tier 3. Check the coverage note when demangling evidence is missing.

Copy the review CSV, fill in decision, reviewer and rationale, then apply it to the collected manifests in a fresh report directory.

```bash
python3 "$engine" --reuse reports/repository --review-decisions decisions.csv --mode static --output reports/reviewed
```

Unresolved cases remain UNKNOWN. Review applies to eligible weak C++ copies, unique C++ data and executable exports. Test-scoped changes are listed separately. Check the remaining confirmed findings after applying decisions.

## 7. Feature status

| Feature | Status and conditions |
|---|---|
| ELF, RPM payload and metadata, resource summaries, owner review, local images and resumable batches | Available |
| Known standard EROFS layouts | Preview. Fixture-tested. Real-image validation is pending. Requires matching local extraction tools. |
| VD flashing images: system partition (EROFS) via trusted extractor | Available, validated on the real VD images. |
| /opt (VDFS) via trusted extractor | Available for explicitly suppressed content-only extraction. PM-confirmed native rc3 passed on both sides as EXTRACTED_WITH_METADATA_LOSS with exact NON_DIRECTORY_PATHS and folder listing matches, clean exit and verified cleanup. Xattrs, SMACK, ACL and capabilities are NOT_RESTORED. Other failures retain system-only fallback. |
| Permission and security metadata fidelity in non-root batch extraction | Per-entry mode and input-bound original ownership when evidenced; unavailable fields stay explicit. Capabilities, ACL and security labels need independent evidence. |
| HTTPS archive inputs | In development. Provide local verified inputs. |
| Loader simulation and on-device runtime probes | Preview. Require matched loader evidence or separately authorized device execution. |

The fallback is the native kit's independent system-only report, excluding /opt. Required partition failure still blocks the assembled-image comparison. The accepted 1.9.0 delivery retains its recorded scope. Native rc3 content-only suppression is accepted; original SR TAR/EXT native validation remains NOT_EXECUTED. Use the complete operator-declared VD layout in the user guide with the suppression preparation configuration. The separately frozen 1.8.0 scope remains system-only. No vendor tools are shipped.

## 8. Known limitations

Incomplete inventories cannot establish that an interface was removed. Consumers outside the input, loader search order, interposition and dynamic loading can remain UNKNOWN. RPM repositories describe available archives. Confirm the installed set against the product image. Resource measurements cover artifacts. Device memory consumption, boot timing and package transaction effects need other evidence.

DWARF comparison requires matching debug data. Large enhanced SQLite reports need independently verified disk capacity. Full-size SQLite acceptance, a matched two-image runtime matrix and independent target supervision remain open. Linux is the verified platform. SDKs, target access and vendor extractors are optional external inputs.

## 9. More documentation and tests

Read [Quick start](tizen-image-compatibility/references/QUICK_START.md), [Workflow](tizen-image-compatibility/references/workflow.md), [Correctness rules](tizen-image-compatibility/references/correctness.md), [Image preparation](tizen-image-compatibility/references/image_preparation.md), and [Report schema](tizen-image-compatibility/references/report_schema.md).

Run the installed unit suite and retain the skip reasons for optional toolchains.

```bash
python3 -m unittest discover -s tizen-image-compatibility/tests -v
```

## 1.8.0 scope limitations (historical; applies only to 1.8.0)

The following feature absences describe 1.8.0 only; they do not assert missing implementations in 1.9.0.

Code generation / disassembly analysis (C12), relocation-type loader-capability checks, segment/RELRO/section structure comparison, image loader-profile use and device-targeted verification are **not implemented in 1.8.0**. They are planned for 1.9.0.

The VD `/opt` VDFS trusted extractor remains **Preview**. Native extraction fails during extended-attribute restoration: per side 11,760 `security.SMACK64` EPERM errors and one `system.*` EINVAL. Version-probe exit 122 is informational. SYSTEM_PRODUCT_DATA is NOT_EXECUTED; the validated VD scope is SYSTEM_ONLY. Security-label and ACL fidelity are not established.


## 10. Structured static observations

See [structured analysis](tizen-image-compatibility/references/structured_analysis.md). Sections, segments, dynamic tags, relocations and separate internal/container inventories have compressed detailed CSVs independently of enhanced SQLite. Unknown target contracts stay unverified; only specified, complete evidence can establish a new incompatibility. Large reports use bounded offline pages without fetching complete results JSON. Bounded Function/ISA evidence is Preview and needs a trusted host decoder for actual decoding. Missing or partial bytes stay explicit; decoding does not prove target capability. [Finding-scoped plans](tizen-image-compatibility/references/verification_plans.md) default to NOT_EXECUTED and require separate owner authorization and independently reviewed target evidence. The static fixture demonstration never dispatches a target.


## 1.9.0 validated scope and limitations (historical; not the current candidate)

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

### VDFS product-data scope in 1.9.0 (historical)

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
