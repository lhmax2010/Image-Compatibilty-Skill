# Mandatory v1.1 matrix scaffold

This is the rc1 planning scaffold, not complete compliance or release acceptance. The owner-supplied root reference remains untracked. All 114 IDs and levels are represented. BASELINE_RETAINED means unchanged prior scope whose precise per-ID evidence mapping is still pending; it is not a new support certification. PARTIAL entries cite actual implemented controls and state remaining scope. NOT_EXECUTED means pending Tier 1 implementation. DEFERRED_POST_DEMO applies to new Tier 2 scope, without disabling older capabilities. Already implemented green helpers are explicitly retained as PARTIAL. No native or device result is inferred.

| ID | Level | Status | Code | Test | Reason / scope |
| --- | --- | --- | --- | --- | --- |
| C01-01 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C01-02 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C01-03 | CM | NOT_EXECUTED | - | - | PENDING_TIER1: implementation or complete evidence mapping required. |
| C01-04 | CM | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C01-05 | M | NOT_EXECUTED | - | - | PENDING_TIER1: implementation or complete evidence mapping required. |
| C01-06 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C02-01 | CM | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C02-02 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C02-03 | CM | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C02-04 | CM | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C02-05 | CM | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C02-06 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C03-01 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C03-02 | M | PARTIAL | scripts/compat/rootfs_content.py | tests/test_image_evidence.py::ImageEvidenceTests.test_content_compare_adds_observations_without_mutating_original_records | Bounded full-file hashing and added/changed/type/move candidates integrated with CSV/index and reuse; native scale pending. |
| C03-03 | M | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C03-04 | CM | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C03-05 | M | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C03-06 | CM | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C03-07 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C04-01 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C04-02 | M | PARTIAL | scripts/compat/elf_struct.py | tests/test_elf_structure.py::StructureTests.test_sections_segments_entry_and_mapping | Kept tested entry/geometry observation; no entry comparison. |
| C04-03 | M | PARTIAL | scripts/compat/elf_struct.py | tests/test_elf_structure.py::StructureTests.test_exec_kind_never_assumes_every_dyn_is_pie | Kept tested conservative role helper; no new grading. |
| C04-04 | M | PARTIAL | scripts/compat/elf_struct.py | tests/test_elf_structure.py::StructureTests.test_existing_gnu_property_helper_and_truncated_note | Kept existing tested note helper only; no BTI/PAC comparison. |
| C04-05 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C04-06 | CM | PARTIAL | scripts/compat/object_formats.py | tests/test_object_formats.py::ObjectFormatTests.test_regular_gnu_and_bsd_member_names_and_elf_magic | Static ar inventory; compressed module extension deferred. |
| C05-01 | M | PARTIAL | scripts/compat/structured_report.py | tests/test_structure_export.py::StructureExportTests.test_full_enhancement_reconciles_details_and_accounts_for_their_disk_budget | Sections, streamed CSV and full hashed SQLite projection; native acceptance remains pending. |
| C05-02 | M | PARTIAL | scripts/compat/elf_struct.py | tests/test_structure_export.py::StructureExportTests.test_sections_constructors_and_relr_are_classified_without_rel_confusion | Refined categories, including constructors and RELR; custom sections remain raw observations. |
| C05-03 | M | PARTIAL | scripts/compat/elf_struct.py | tests/test_elf_structure.py::StructureTests.test_nobits_outside_file_does_not_require_reading_it | NOBITS file/memory separation; compressed observations retained. |
| C05-04 | M | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C05-05 | CM | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C05-06 | M | PARTIAL | scripts/compat/elf_struct.py | tests/test_elf_structure.py::StructureTests.test_sectionless_dynamic_is_recovered_from_program_headers | PT_DYNAMIC and offsets; complete sectionless interface recovery not claimed. |
| C06-01 | M | PARTIAL | scripts/compat/elf_struct.py | tests/test_elf_structure.py::StructureTests.test_elf64_geometry | PH collection; ET_REL applicability retained. |
| C06-02 | M | PARTIAL | scripts/compat/structured_compare.py | tests/test_structured_compare.py::StructuredComparisonTests.test_actual_target_page_incongruence_needs_complete_geometry_and_known_page | Complete geometry and known target page check actual address/offset congruence; small alignment alone stays UNKNOWN. Native acceptance pending. |
| C06-03 | M | PARTIAL | scripts/compat/structured_compare.py | tests/test_structured_compare.py::StructuredComparisonTests.test_dynamic_flags_and_initializers_change_as_unknown_only | Program-header and flag/init changes appended without rewriting original records. |
| C06-04 | M | PARTIAL | scripts/compat/elf_struct.py | tests/test_elf_structure.py::StructureTests.test_sections_segments_entry_and_mapping | Existing collected geometry only; not a runtime memory measurement. |
| C06-05 | M | PARTIAL | scripts/compat/structured_report.py | tests/test_structure_export.py::StructureExportTests.test_streamed_structure_csv_retains_each_section_program_and_relocation | Section mappings and paired segment fingerprints; full records in verified detail and optional index. |
| C07-01 | M | PARTIAL | scripts/compat/symtab.py | tests/test_symtab.py::SymtabTests.test_dynsym_and_internal_symbols_are_kept_separate | Function-source prerequisite retained; no internal diff extension. |
| C07-02 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C07-03 | M | PARTIAL | scripts/compat/symtab.py | tests/test_symtab.py::SymtabTests.test_dynsym_and_internal_symbols_are_kept_separate | Kept tested internal/local row classification. |
| C07-04 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C07-05 | M | PARTIAL | scripts/compat/symtab.py | tests/test_symtab.py::SymtabTests.test_aliases_and_icf_are_candidates_without_double_counted_bytes | Kept green candidate helpers only; no equivalence/ICF proof. |
| C07-06 | CM | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C07-07 | M | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C08-01 | M | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C08-02 | CM | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C08-03 | CM | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C08-04 | CM | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C08-05 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C08-06 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C08-07 | M | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C09-01 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C09-02 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C09-03 | M | PARTIAL | scripts/compat/loader_profile.py | tests/test_image_evidence.py::ImageEvidenceTests.test_image_collection_hashes_all_regular_files_and_keeps_loader_facts_separate | Image-only old/new cache and config facts; no host cache or invented process context. Native attribution pending. |
| C09-04 | CM | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C09-05 | M | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C09-06 | M | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C10-01 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C10-02 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C10-03 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C10-04 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C10-05 | M | NOT_EXECUTED | - | - | PENDING_TIER1: implementation or complete evidence mapping required. |
| C10-06 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C11-01 | M | PARTIAL | scripts/compat/relocations.py | tests/test_relocations.py::RelocationTests.test_sectionless_dynamic_byte_count_needs_word_size_and_format | REL/RELA plus sectionless context and pure RELR collection. |
| C11-02 | M | PARTIAL | scripts/compat/relocations.py | tests/test_relocations.py::RelocationTests.test_relr_counts_encoded_and_expanded_separately | Object, package and image counts; streaming CSV and full SQLite rows tested; native scale pending. |
| C11-03 | M | PARTIAL | scripts/compat/structured_compare.py | tests/test_structured_compare.py::StructuredComparisonTests.test_library_namespace_maximum_does_not_prove_an_old_loader | Upstream RELR table only; namespace maxima are lower bounds, not proof of vendor loader capability. |
| C11-04 | M | PARTIAL | scripts/compat/relocations.py | tests/test_relocations.py::RelocationTests.test_irelative_textrel_and_unknown_types_are_not_assumed_supported | Class counts plus conservative TEXTREL/IRELATIVE observations; only explicit supported target contracts can confirm a break. |
| C11-05 | M | PARTIAL | scripts/compat/structured_compare.py | tests/test_structured_compare.py::StructuredComparisonTests.test_dynamic_flags_and_initializers_change_as_unknown_only | Dynamic/init changes are additional UNKNOWN observations; no runtime inference. |
| C11-06 | CM | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C12-01 | M | PARTIAL | scripts/compat/codegen.py | tests/test_codegen_collection.py::CodegenCollectionTests.test_real_read_only_split_debug_lookup_requires_build_id_and_keeps_aliases | Symtab, strict matched-debug and dynsym fallback; unattributed bytes, paired inventories and function layer retain verification gaps. Native scale pending. |
| C12-02 | M | PARTIAL | scripts/compat/codegen.py | tests/test_codegen_collection.py::CodegenCollectionTests.test_function_collection_streams_verified_ranges_and_preserves_legacy_evidence | Explicit mode/range streaming and decode-failure counts; real host LLVM with frozen synthetic Thumb bytes verified, no target execution. |
| C12-03 | M | PARTIAL | scripts/compat/codegen.py | tests/test_codegen_collection.py::CodegenCollectionTests.test_isa_candidate_requires_explicit_unsupported_feature_not_image_minimum | Explicit ISA constraints produce UNKNOWN candidates; object-minimum attributes do not prove physical HWCAP absence. Plans/device verification pending. |
| C12-04 | M | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C12-05 | M | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C12-06 | CM | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C13-01 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C13-02 | M | PARTIAL | scripts/compat/structured_report.py | tests/test_structure_export.py::StructureExportTests.test_runtime_helpers_and_dual_abi_are_observations_not_compatibility_credit | Dynamic helper name classes counted; statically linked components remain UNKNOWN. |
| C13-03 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C13-04 | M | PARTIAL | scripts/compat/structured_report.py | tests/test_structure_export.py::StructureExportTests.test_runtime_helpers_and_dual_abi_are_observations_not_compatibility_credit | Dynamic dual-ABI name observations; same-interface mixed closure not proven. |
| C13-05 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C14-01 | M | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C14-02 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C14-03 | M | PARTIAL | scripts/compat/structured_compare.py | tests/test_structured_compare.py::StructuredComparisonTests.test_extended_arm_contracts_distinguish_exact_abi_from_isa | Known enum/wchar representations compared; FP/align changes observed conservatively, existing PCS checks retained. |
| C14-04 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C14-05 | M | PARTIAL | scripts/compat/object_formats.py | tests/test_object_formats.py::RealArchiveRpmTests.test_real_rpm_payload_workflow_keeps_member_elf_separate_and_reuse_identity | Real synthetic RPM collection/reuse; IR signatures classified, compiler interoperability not claimed. |
| C14-06 | CM | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C14-07 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C15-01 | M | NOT_EXECUTED | - | - | PENDING_TIER1: implementation or complete evidence mapping required. |
| C15-02 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C15-03 | M | NOT_EXECUTED | - | - | PENDING_TIER1: implementation or complete evidence mapping required. |
| C15-04 | CM | NOT_EXECUTED | - | - | PENDING_TIER1: implementation or complete evidence mapping required. |
| C15-05 | CM | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| C15-06 | CM | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| C15-07 | M | NOT_EXECUTED | - | - | PENDING_TIER1: implementation or complete evidence mapping required. |
| C15-08 | M | NOT_EXECUTED | - | - | PENDING_TIER1: implementation or complete evidence mapping required. |
| C15-09 | M | NOT_EXECUTED | - | - | PENDING_TIER1: implementation or complete evidence mapping required. |
| X01-01 | M | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| X01-02 | M | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| X01-03 | M | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| X01-04 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| X01-05 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| X01-06 | M | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| X02-01 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| X02-02 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| X02-03 | M | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| X02-04 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| X02-05 | M | DEFERRED_POST_DEMO | - | - | ADDENDUM_A_TIER2: no new post-demo scope in the current candidate. |
| X02-06 | M | NOT_EXECUTED | - | - | PENDING_TIER1: implementation or complete evidence mapping required. |
| X03-01 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| X03-02 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| X03-03 | M | PARTIAL | scripts/compat/coverage.py | tests/test_structure_integration.py::StructureIntegrationTests.test_coverage_exposes_all_three_rates_with_no_zero_denominator_pass | D/A/P/F fractions additive; zero denominator null. |
| X03-04 | M | NOT_EXECUTED | - | - | PENDING_TIER1: implementation or complete evidence mapping required. |
| X03-05 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| X03-06 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
| X03-07 | M | BASELINE_RETAINED | - | - | Existing baseline behavior retained; exact evidence mapping pending before rc3. |
