**WP-16 夜间交付报告**

本地 rc3 候选已封存，自动化与受限真实静态验收通过；部分新增层及设备闭环仍为 PARTIAL。正式产品兼容性保持 UNKNOWN。未推送、未联系设备、未执行目标二进制，未设置最终 1.9.0 版本。

代码与交付改动位于开发克隆 `.local-work/wp16-dev`；备份位于工作区 `.local-backups/wp16/`，临时证据保留在私有工作目录。主检出保持 `6c17cc4ec7d2578a37722e8c72fc0aa805020d85`；既有交接材料、旧报告和旧归档未改动。开始时开发树干净，不需要丢弃或恢复 WIP。

**提交与备份**

| 工作项 | 本地提交 | Subject |
| --- | --- | --- |
| 输入备份 | `f411d18b38f2a67f34b1182279a22e73bad267cf` | docs: preserve overnight scope and split-host verification specification |
| 1 检查点 | `966fca1e93a1205ddc6df5dccb0306480deed4f6` | docs: record clean overnight checkpoint and full source regression |
| 2 交换链路 | `551c7b8f42007e6d52e87e9f784eb21bfe2b420f` | feat: add bounded hash-only split-host observation exchange |
| 3 demo | `b459af39f70fb89581ad827537c7f256de346041` | test: demonstrate reproducible synthetic split-host observation chain |
| 4 预算及矩阵 | `869e41206233598ed88d6ab90e2650b8fbbc8487` | feat: bound additional analysis stages and complete prioritized matrix |
| 5 环境修正 | `851e7d502d58ce41e0a0c56008d6ec2c521b6cb1` | fix: isolate host debug discovery before qualified native validation |
| 5 真实核验 | `ef9bb1cb872b1a87361a2d407a844122a63aa0f0` | test: validate bounded native-scale static analysis and original tuple retention |
| 6 kit及留证 | `6b2c7cb196132533e27e2b47318103b322c5ba34` | fix: complete count-only handoff and retain bounded verification evidence |
| 7 封包语法修正 | `15f22c35b3db4b2d0e0ce036bfc21906abb85b5d` | fix: preserve paired auxiliary parsing without address-shaped syntax |
| 7 候选封存 | `413ec0bf3837fed5226bbe68c65fcd338a744a6d` | build: seal reproducible overnight candidate with bounded native evidence |
| 8 报告首版 | `3233e1563403e78d788e2c6001f116f248dc52b2` | docs: record overnight delivery and conservative acceptance boundaries |

每个绿色工作项均完成并验证工作区本地 bundle、状态/补丁和证据备份。报告末次元数据提交由 Git 记录，避免在文档中构造自引用 SHA。完整变更路径与摘要见 `OVERNIGHT_SOURCE_CHANGES.json`。

**测试与构建**

| 环境 | RUN | PASS | SKIP | FAIL / ERROR |
| --- | ---: | ---: | ---: | ---: |
| 最终源码 | 778 | 765 | 13 | 0 / 0 |
| 最终源码最小 PATH | 778 | 759 | 19 | 0 / 0 |
| 解包 A、B，各自普通环境 | 763 | 750 | 13 | 0 / 0 |
| 解包 A、B，各自最小 PATH | 763 | 744 | 19 | 0 / 0 |

源码阶段 1/2/4 的全量 RUN 分别为 757/769/776，均零失败；环境修正检查点为 777。源码与解包相差的 15 项为未随包交付的管理员环境辅助测试，已在源码回归执行。最后两套源码测试后 717 个快照文件哈希不变。compileall、bash 语法、git diff --check 通过。

每份构建都重复 12 个 demo、16 份 Markdown 清洁检查；另一次最终解包运行也通过。全部 110 个脚本等于固定构建提交的 Git 字节，校验和、锚点和披露 guard 通过。首次封包在切片语法被识别为地址时正确阻断，改为等价遍历后重建；未放宽 guard。

| 构建 | SHA-256 | 字节数 / 文件数 |
| --- | --- | --- |
| A | `dddbe59d38cd1ecb335b105c29e70023b86b2da302edc72b2ef8d1597d4280be` | 703231 / 245 |
| B | `dddbe59d38cd1ecb335b105c29e70023b86b2da302edc72b2ef8d1597d4280be` | 703231 / 245 |

两包逐字相同。构建源提交：`15f22c35b3db4b2d0e0ce036bfc21906abb85b5d`。归档位于 `docs/pm/hq-package/v1.9.0-rc3/overnight-1/`，旧 rc3 归档保持原样。kit revision 3 SHA-256：`ad8ccd5d3a0c1e60eeb308ce08adeaa6eacad6cb3d19d47a48c4405f59c98790`。

**逐项 SKIP**

下列 13 项在普通与最小 PATH 环境均跳过，均不是模拟成功：

- `test_real_abidiff_embedded_and_split_layout_break (test_correctness.ExplicitToolIntegrationTests.test_real_abidiff_embedded_and_split_layout_break)`：Set COMPAT_TEST_ABIDIFF to run real libabigail integration。
- `test_real_clang_ast_and_arm (test_correctness.ExplicitToolIntegrationTests.test_real_clang_ast_and_arm)`：Set COMPAT_TEST_CLANG to run real Clang semantic/ARM integration。
- `test_explicit_probes_exact_matrix_ids_with_simulated_receipts (test_release_review.ReleaseReviewTests.test_explicit_probes_exact_matrix_ids_with_simulated_receipts)`：Needs real GCC/Clang compile tools。
- `test_real_arm_v6_v7_and_vfp_fixtures (test_release_review.ReleaseReviewTests.test_real_arm_v6_v7_and_vfp_fixtures)`：Needs actual Clang ARM compiler。
- `test_real_erofs_images_extract_and_collect_elf (test_rpm_payload.ErofsTests.test_real_erofs_images_extract_and_collect_elf)`：Standard EROFS extraction requires local mkfs.erofs and fsck.erofs。
- `test_real_hard_softfp_and_soft_pcs (test_v12.TargetAbiTests.test_real_hard_softfp_and_soft_pcs)`：Needs real Clang。
- `test_negative_llvm_marker_and_relocation_failure (test_wp1.WorkPackageTests.test_negative_llvm_marker_and_relocation_failure)`：BLOCKED: missing llvm-readelf (WP1_LLVM_READELF)。
- `test_t01_t03_and_cli_clang_x86 (test_wp1.WorkPackageTests.test_t01_t03_and_cli_clang_x86)`：BLOCKED: missing clang (WP1_CLANG)。
- `test_t01_t03_and_cli_sr_arm (test_wp1.WorkPackageTests.test_t01_t03_and_cli_sr_arm) (family='GCC')`：BLOCKED: missing SR ARM GCC fixture wrapper (WP1_ARM_GCC)。
- `test_t01_t03_and_cli_sr_arm (test_wp1.WorkPackageTests.test_t01_t03_and_cli_sr_arm) (family='CLANG')`：BLOCKED: missing SR ARM CLANG fixture wrapper (WP1_ARM_CLANG)。
- `test_t06_package_split_sr_arm (test_wp2.RepositoryFixtures.test_t06_package_split_sr_arm)`：BLOCKED: missing SR ARMv7 GCC fixture wrapper。
- `test_t08_clang_asan_confound_and_plain_control (test_wp2.RepositoryFixtures.test_t08_clang_asan_confound_and_plain_control)`：BLOCKED: missing Clang。
- `test_t08r_real_asan_and_minority_case (test_wp3.WP3Tests.test_t08r_real_asan_and_minority_case)`：clang unavailable。

最小 PATH 额外跳过以下 6 项：

- `test_extractor_failure_log_has_sanitized_stderr_stage_and_receipt (test_native_validation.NativeKitTests.test_extractor_failure_log_has_sanitized_stderr_stage_and_receipt)`：Host-only kit integration needs GCC, bubblewrap and readelf。
- `test_outside_and_symlink_work_are_refused_before_any_output (test_native_validation.NativeKitTests.test_outside_and_symlink_work_are_refused_before_any_output)`：Host-only kit integration needs GCC, bubblewrap and readelf。
- `test_real_host_extractor_kit_two_scopes_and_hash_checked_resume (test_native_validation.NativeKitTests.test_real_host_extractor_kit_two_scopes_and_hash_checked_resume)`：Host-only kit integration needs GCC, bubblewrap and readelf。
- `test_real_host_vdfs_metadata_loss_preserves_listing_and_scope (test_native_validation.NativeKitTests.test_real_host_vdfs_metadata_loss_preserves_listing_and_scope)`：Host-only kit integration needs GCC, bubblewrap and readelf。
- `test_two_partition_bootstrap_without_tmp_and_unavailable_reference (test_native_validation.NativeKitTests.test_two_partition_bootstrap_without_tmp_and_unavailable_reference)`：Host-only kit integration needs GCC, bubblewrap and readelf。
- `test_confined_extractor_command_and_evidence_with_host_tool_fixture (test_rpm_payload.ErofsTests.test_confined_extractor_command_and_evidence_with_host_tool_fixture)`：Requires bwrap and tar for command fixture。

**Tier 1 状态**

DONE 表示本轮限定功能与测试完成，不代表产品运行时认证；PARTIAL 明示真实数据或信任门禁仍有缺口。测试位置均相对 Skill 的 tests 目录。

| 项 | 状态 | 回归证据与剩余原因 |
| --- | --- | --- |
| T1-1 段 | PARTIAL | test_elf_structure.test_sections_segments_entry_and_mapping；test_structured_compare.test_actual_target_page_incongruence_needs_complete_geometry_and_known_page；原生后段有 ANALYSIS_STAGE_TIMEOUT，未知目标页不确认失败。 |
| T1-2 节 | PARTIAL | test_elf_structure.test_sectionless_dynamic_is_recovered_from_program_headers；test_nobits_has_no_file_bytes；原生预算缺口保留。 |
| T1-3 重定位 | PARTIAL | test_relocations.test_all_architectures_preserve_offsets_names_and_addends；test_structure_export.test_package_and_image_relocations_reconcile_and_diff_preserves_ids；真实 Loader 能力及部分采集未验证。 |
| T1-4 动态标志 | PARTIAL | test_structured_compare.test_dynamic_flags_and_initializers_change_as_unknown_only；变化保留 UNKNOWN，原生 ANALYSIS_STAGE_TIMEOUT 限制附加层。 |
| T1-5 构建证据 | DONE | test_build_evidence.test_image_toolchain_label_is_declared_and_conflict_is_unknown；test_absent_build_or_source_proof_remains_unknown；已区分声明、观察与未知归因。 |
| T1-6 Loader 配置 | PARTIAL | test_loader_profile.test_complete_image_profile_never_invents_process_context_or_default_dirs；配置/缓存不证明 Namespace、AT_SECURE 或实际 Provider 选择。 |
| T1-7 ARM 属性 | DONE | test_structured_compare.test_extended_arm_contracts_distinguish_exact_abi_from_isa；test_arm_attribute_conflict_without_complete_collection_stays_unknown；完整证据才支持表示契约冲突，不推断硬件。 |
| T1-8 IR/容器 | DONE | test_object_formats.test_bitcode_is_not_misrepresented_as_ordinary_elf；test_thin_archive_is_never_followed_into_host_files；静态成员库存完成，压缩模块延期。 |
| T1-9 函数/ISA | PARTIAL | test_codegen.test_streamed_disassembly_separates_unknown_bytes_and_isa_candidates；test_unknown_target_profile_does_not_turn_instruction_features_into_confirmed_risks；candidate 1413 个对象含超时原因，硬件能力未知。 |
| T1-10 文件哈希 | PARTIAL | test_image_evidence.test_content_compare_adds_observations_without_mutating_original_records；test_analysis_budget.test_stopped_hashing_retains_path_and_never_claims_a_digest；每侧 7 个文件不可读。 |
| T1-11 交换/回写 | PARTIAL | test_plan_exchange.test_end_to_end_ingest_keeps_static_records_history_and_synthetic_scope 等全部 12 项通过；真实 LOADER_RESOLVE 为 NOT_EXECUTED / TARGET_CODE_NONEXECUTION_UNPROVEN；没有独立可信设备证明。 |
| T1-12 工程 | DONE | test_mandatory_matrix 两项；test_analysis_budget 六项；test_layer_summary 四项；114 ID、分页、预算、旧报告和比率控制通过。 |
| T1-13 demo | DONE | test_structured_demo.test_hash_exchange_demo_is_explicitly_synthetic_and_preserves_source 等两项及解包 12 场景；交换链为明确的 SYNTHETIC，不是 Runtime PASS。 |

114 个 ID 无增删：72 PARTIAL、36 DEFERRED_POST_DEMO、6 OPTIONAL。C04-02/03/04、C07-01/03/05 从 PARTIAL 调整为 DEFERRED_POST_DEMO；C15-03 从 OPTIONAL 调整为 PARTIAL。C04-06 保留必需的静态归档部分，压缩模块扩展延期。已绿色的内部符号/角色/属性辅助代码保留，没有开展 Tier 2 扩展。

**真实规模核验**

| 引擎 | Wall 秒 | 抽样进程树 RSS 字节 | 退出 | Findings / INCOMPATIBLE / UNKNOWN |
| --- | ---: | ---: | ---: | --- |
| legacy | 361.944 | 1453666304 | 1 | 40934 / 231 / 17317 |
| current | 2146.027 | 2103537664 | 1 | 51079 / 231 / 27462 |

原 40934 个 ID/status/reason/component 元组全部保留；新增 10145 个 UNKNOWN，没有新增确认不兼容。JSON/CSV 唯一 ID、状态、原因、组件及汇总计数一致；解开紧凑引用后 Evidence 缺失/越界为 0。

C12 观测函数 baseline/candidate 为 282623/71046；解码字节 114709640/19793376，解码失败字节 379312/85292，未解码字节 61592/1866。仅已采集范围的未知模式字节为 0，不代表跳过对象无缺口。静态匹配 A=66521；D 未知，P=F=0，比率为 null，未伪造函数行为验证。

入口 6986 字节，849 个 HTML 文件，最大 51153 字节。交换块 34 项、197 项延期、16262 字节，校验通过；合成块 2 项、1266 字节。kit 块外敏感标记为 0，块本身与导出文件逐字及 SHA 一致。

全部阶段时间、worker 时间、RSS 高水位和逐层计数见 `SR_DRYRUN.md`、`SR_LAYER_COUNTS.json`。RSS 为 0.5 秒抽样的进程树求和，可能重复共享页；阶段 RSS 是进程高水位，不是阶段独占分配。两引擎功能范围不同，不把耗时差异宣称为同功能性能回归。

本次使用 1800 秒附加阶段预算、3600 秒总运行停止线、8 GB 内存和 40 GB 磁盘余量门禁；没有降低保护。candidate 的附加层跳过 1226 个对象，函数汇总有 1413 个超时对象，计数有重叠，不能相加。报告/核心执行 COMPLETE，覆盖 PARTIAL；未通过丢失证据换取成功。

可读内容及可观察元数据前后不变；每侧 7 个历史文件不可读，全部输入字节不可声称 VERIFIED。合格运行隔离网络。首次尝试遗漏继承的调试网络设置，是否实际请求外部服务 UNKNOWN；随后设备/进程挂载的失败准入均已保留，不冒充有效性能基线。全量原生 SQLite 仍 NOT_VERIFIED；真实设备/目标程序执行均为 0。

**与 1.8.0-rc4 的合成差异**

最终安装包完成 8 个旧报告双方复用对账：原 ID/状态/原因和退出码全部保持，另有 16 次 summary/status 读取通过。相同冻结输入首次采集仅追加下列 7 个 UNKNOWN：

| Finding ID | 合成对象 | 原因 |
| --- | --- | --- |
| `TC-1bbfc4c713609cbf` | `/usr/share/dbus-1/interfaces/synthetic.xml` | ROOTFS_CONTENT_CHANGED |
| `TC-1c5bfa853d2db35e` | `/usr/lib/libsynthetic.so.1` | SECTION_LAYOUT_CHANGED |
| `TC-23f7bfd962740552` | `/etc/synthetic.conf` | ROOTFS_CONTENT_CHANGED |
| `TC-4a0c08c5118cc603` | `/usr/lib/systemd/system/synthetic.service` | ROOTFS_CONTENT_CHANGED |
| `TC-76f86d6e83bf2928` | `/usr/lib/libsynthetic.so.1` | ROOTFS_CONTENT_CHANGED |
| `TC-86e08715db47e91d` | `/usr/include/synthetic.h` | ROOTFS_CONTENT_CHANGED |
| `TC-ec3bd83de4b51f58` | `/usr/bin/synthetic` | ROOTFS_ENTRY_REMOVED |

三个新 demo 按双方复用同一输入的口径，旧记录也全部保留；新增明细如下。结构 demo 从退出 0 变为 1，仅由明确目标页/RELR 契约的两条新规则触发；其余 demo 仍退出 0。

| Finding ID | 合成对象 | 状态 / 原因 |
| --- | --- | --- |
| `TC-1c6e60635c502c77` | `/usr/lib/fixture.so` | UNKNOWN / DYNAMIC_FLAGS_CHANGED |
| `TC-32ce3232d32c0f49` | `/usr/lib/fixture.so` | UNKNOWN / ROOTFS_CONTENT_CHANGED |
| `TC-484a4ad054d390d7` | `/usr/lib/fixture.so` | UNKNOWN / PROGRAM_HEADER_CHANGED |
| `TC-4ea69256e476fcc8` | `/usr/lib/fixture.so` | INCOMPATIBLE / PT_LOAD_PAGE_SIZE_UNSUPPORTED |
| `TC-60a3be32913c9959` | `/usr/lib/fixture.so` | UNKNOWN / RELOCATION_COUNTS_CHANGED |
| `TC-629685420e1c8cde` | `/usr/lib/fixture.so` | UNKNOWN / INITIALIZATION_CHANGED |
| `TC-6f1da5e88a570815` | `/usr/lib/fixture.so` | UNKNOWN / PROGRAM_HEADER_CHANGED |
| `TC-7b60fa616cb41b44` | `/usr/lib/fixture.so` | UNKNOWN / SECTION_LAYOUT_CHANGED |
| `TC-90ba6b180f5d73b4` | `/usr/lib/fixture.so` | INCOMPATIBLE / LOADER_RELOCATION_UNSUPPORTED |
| `TC-aab71cfb5110e891` | `/usr/lib/fixture.so` | UNKNOWN / PROGRAM_HEADER_CHANGED |
| `TC-e34c3842b1f500ed` | `/usr/lib/fixture.so` | UNKNOWN / TEXTREL_ADDED |
| `TC-ca358dd6a4c439a0` | `candidate` | UNKNOWN / TOOLCHAIN_LABEL_MISMATCH |
| `TC-430b3f49d976a91e` | `/usr/lib/fixture` | UNKNOWN / UNSUPPORTED_ISA_CANDIDATE |
| `TC-47364a4e002a217a` | `/usr/lib/fixture` | UNKNOWN / UNSUPPORTED_ISA_CANDIDATE |

最初混用旧引擎复用与新引擎首次采集的比较已作废；它产生的是复用提示差异，不是通过修改检测器“修复”的回归。最终使用上述双方复用控制，原始报告哈希保持不变。

**PM_DECISIONS_NEEDED**

- LOADER_RESOLVE 的急绑定模式无法对所有目标 Loader 证明不运行解析器/目标代码，因此保持 NOT_EXECUTED；未选择直接调用以获得表面成功。
- 尚无加密签名/独立设备证明的信任根；外部 OWNER 文件不是自证真实的签名。保留 UNATTESTED/SYNTHETIC_ONLY，未选择提升为 DEVICE_REPRODUCED 或改变兼容性结论。
- 验证写回采用可追溯侧车，保留原始 Finding。历史达到 100 条时拒绝追加，不静默截断；未选择重写大型静态报告或丢弃历史。
- 架构、构建、Loader、CPU 或不可读输入缺证据时保持 UNKNOWN/NOT_EXECUTED；未选择猜测硬件能力或修改原始权限。
- 真实规模工作允许带原因的预算 PARTIAL；未选择提高上限或把未采集对象当作已验证。若需要更完整 C12，需另行评审限定批次安排。
- 新候选保存在旧 rc3 目录的 overnight-1 子目录，旧归档不覆盖。保留发布等待，未选择推送或设置最终版本。

**早晨推送计划：以下命令今晚未运行**

仅在 PM 确认最终 1.8.0 已在 origin/main 后，先核验远端目的地、备份和干净状态，再在开发克隆执行：

```bash
git pull --rebase origin main
# 如有冲突，先审查解决并重新运行完整回归、双构建和安装验收。
# 固定提交及包摘要会随 rebase 改变，必须重建并更新记录。
git push origin main
```

不得强推或沿用失效的构建提交证明。今晚没有创建分支、PR、标签、Release、Actions 或使用 GitHub API；没有修改主检出、设备或系统配置。到此停止。
