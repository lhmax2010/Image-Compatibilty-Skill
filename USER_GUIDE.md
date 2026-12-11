# User Guide

Current release family: 1.10.0. See VERSION in the Skill for the exact release identifier.

The complete [v1.9.0 User Guide](.agents/skills/tizen-image-compatibility/references/USER_GUIDE.md) ships inside the Skill directory at `references/USER_GUIDE.md`. It covers project and user Cline installations, CLI configuration, report browsing and querying, Impact, History, optional SDK builds, SDB authorization, exact binding and expected-test reconciliation.

Use the [Quick Start](QUICK_START.md) for an independent CLI install or follow the [Cline installation steps](.agents/skills/tizen-image-compatibility/references/USER_GUIDE.md#install-for-cline-or-use-the-cli).

The v1.6 [resource and runtime report guide](.agents/skills/tizen-image-compatibility/references/USER_GUIDE.md#resource-budgets-and-runtime-families)
describes resource CI, RPM header changes and compiler-runtime closure coverage.

### Images without loader configuration

For a static image comparison, read `statistics.requirements` in
`run-summary.json`. The `IMAGE_AVAILABLE_SET` scope compares baseline consumer
requirements against the observed ELF providers in each input. The `by_kind`
counters include satisfied, failed and unknown requirements. Use
`requirement-findings.csv` for individual changes and the per-side closure
counters in `compiler_runtime_summary` for mixed-runtime observations.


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


### Cheap-phase deadline and structural coverage

When `analysis_phases.PHASE1_CHEAP.remaining_seconds` is zero, some objects'
structural conclusions may be PARTIAL with `ANALYSIS_STAGE_TIMEOUT`. Inspect
the corresponding per-object coverage gaps; an unmeasured structure is not a
compatible structure. The local development scheduler collects both sides'
structure, relocations, symtab and build evidence before interface/DWARF work
and applies deadline disposition to both members of a pair. Later slow
interface collection does not retroactively invalidate accepted structural
evidence. Existing resource limits and compatibility rules are unchanged.
