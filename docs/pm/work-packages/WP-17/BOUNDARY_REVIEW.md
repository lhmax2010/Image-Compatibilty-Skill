# Additional boundary controls

Two concrete regressions were reproduced after the feature commits and corrected without expanding scope:

- A non-string input-kind field in a waiver scope could raise TypeError instead of the declared input-validation error. A permanent negative control now requires the named rejection. A naive expiry is also permanently tested.
- Adding a source-RPM header to an ambiguous multi-version installed-package record could change the legacy finding payload and therefore its ID, although the diagnostic semantics were unchanged. The collector now tags this metadata extension. The existing ambiguity comparison uses the legacy view only for tagged new collections, keeping the source header in the manifest and additive attribution. Untagged older/operator manifests retain their original payload contract. A red-then-green control proves the complete finding remains byte-equivalent, while source metadata is retained. No compatibility criterion changes.

Binary/source associations also retain ambiguous package-level metadata without pretending the owner is unique. Final source suite: 868 run, 854 pass, 14 skips, zero failures/errors. The original source-package and annotation-only waiver controls remain green. Raw SR data and device identities are not included.
