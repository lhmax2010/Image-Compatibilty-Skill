# Codex checkpoint

WP-5 prepares v1.5.3-rc3 on `main`. The work package starts from
`c34ec353eb7b10ffe5602293d1b441ca7eeff4ff`.

- Kit revision 8 was pushed as `65990ec7ca994e1a96d030ec9e0f9250c70c6b99`.
  Published SHA-256 is
  `2b7e11529940345f71476b7ec37fcec8714e2e0aeac7111935ff1b09f24b0263`.
- Addendum A was pushed separately as `abce5c5a4ee24da3007164b963ba27daf3825785`.
  ClineSR can repeat the full VD dry run using that commit.
- RC2 acceptance and native evidence were pushed at `cced16d760e6b4e34765604ce9335ed2b4811ac2`.
- IDENT, grouped review, report compaction and DUP-ID preparation are covered
  in the [WP-5 report](work-packages/WP-5/REPORT.md). The 61-RPM-per-side
  control and compact reports reconciled. Verified backups are workspace-local.
  The final backup is selected by `.local-backups/LATEST`.
- Native P0 replay, native RC3 volume and RSS, real EROFS tool validation and
  DUP-ID grading remain open. No native VD-2 job was started here.
