# Tizen Image Compatibility Skill v1.7.0

Current release family: 1.7.0. See VERSION in the Skill for the exact candidate identifier.

**Internal production-readiness candidate**

The offline `compat_workflow.py` entry validates paired local inputs, an explicit objective and report destinations. It produces a bounded handoff with separate execution, objective, compatibility and coverage statuses. The original CLIs and schema 1.2 reports remain supported.

RPM manifests can be reloaded for analysis. Variant inventories retain unpaired ELF evidence and distinguish raw export observations, unique base names, per-library lookup identities and difference rows. Export CSV annotations cite the corresponding original Finding when available. The rootfs export workflow also generates per-library and per-symbol CSVs.

The release includes defensive changes to report output ownership, cache publication and evidence validation, tool capture, interrupt handling, TAR extraction and EROFS confinement. See the [independent review](docs/production-readiness/INDEPENDENT_REVIEW.md) for individual findings.

The bundled [workflow guide](.agents/skills/tizen-image-compatibility/references/workflow.md) and [Quick Start](QUICK_START.md) cover ordinary static runs. The [acceptance record](docs/production-readiness/PRODUCTION_READINESS.md) identifies the remaining external gates. Prior v1.5.0 and v1.5.1 archives and tags are retained.

## 1.6.0

Available-set requirements, resource accounting, compiler-runtime observations and resumable local batch preparation. Repository availability is distinct from installed image contents and runtime compatibility.

## 1.6.1

Static-executable export coverage, constrained-template mangling observations and selected-demangler provenance. Unchanged encoded names explicitly qualify review coverage.

## 1.7.0

Opt-in snapshot-directory discovery, exact profile pairing, metadata-only plans, verified resumable downloads and the existing static batch handoff. Hardening separates the integrity ledger from the agent summary, isolates pair failures, applies requested-work completion, bounds extraction headers and listings, protects the loopback browser with per-start tokens and validates packaged anchors. This candidate does not certify product runtime compatibility.
