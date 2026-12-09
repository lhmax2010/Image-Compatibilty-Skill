# OVERNIGHT-2 本地开发与验证

本记录只含计数和工程结论。未推送、未封存开发发布包、未联系其他设备。开发只在独立本地副本进行，VERSION 为 1.10.0-dev。原工作树、冻结副本、两个冻结安装包和历史报告均保留。

## Track A：BLOCKED，真实计划执行 0 次

| 步骤 | 结果与证据范围 |
| --- | --- |
| A1 | 修正后的私有精确序列号先与现有 device 状态核对，第一次身份读取成功；架构 armv7l。保留此前错误输入导致的三次客户端失败。未选择另一台已连接设备。 |
| A2 | candidate 构建及 Loader/核心库摘要与设备匹配；同 Profile 的 GCC baseline 早 4 天。不是排除源码差异后的编译器因果实验。新鲜采集完成、退出 3、报告 COMPLETE、覆盖 PARTIAL；3487.789 秒，进程树 RSS 峰值 4639055872 字节。 |
| A3 | OWNER 已在任务中明确授权限定观察。新的私有授权绑定新计划与交换块、原始构建和 Loader；10 秒/项、30 分钟/会话，四类明确白名单、6 个只读扫描目录。授权为 OWNER_AUTHORIZED_UNSIGNED；SDB 选择器摘要不是可信硬件证明。dry-run 为 SYNTHETIC_ONLY，不计真实运行。 |
| A4 | 真实准入停止，28 项均 NOT_EXECUTED。构建、Loader 摘要、非 root UID 和 boot 格式匹配，但实际有效 capabilities 非零。另发现 Loader 头输出被换行截为 16/20 字节。未执行 CPU 或 Loader 计划、未请求 resolver 执行；未创建 scratch，无须删除。未 connect/disconnect 或改变 SDB 状态。 |

原始 Finding 116662：INCOMPATIBLE 573（EXPORT_REMOVED 572、DATA_SIZE_INCREASED 1），UNKNOWN 55005，COMPATIBLE 60646，IDENTICAL 436，NOT_APPLICABLE 2。新结构风险观察为 RELRO_REDUCED 1069、RELRO_REMOVED 8、TLS_MODEL_CHANGED 2、DYNAMIC_FLAGS_RISK 6；这些是静态观察，不是设备验证。

未知需求 3081，baseline 已有 3071，占 99.6754%；其余 10。导出计划 28 项、16244 字节：类别 CPU/未知需求/新风险/导出身份为 1/15/11/1；类型 CPU_FEATURES/LOADER_RELOCATE/LOADER_LIST/FILE_IDENTITY 为 1/17/9/1。未知需求采样优先覆盖库存不完整 7、无版本符号闭包缺失 3，再取 baseline 已有不满足 5。四类实际执行数均为 0；四个计划 CPU feature 均 NOT_EXECUTED；未知需求实际采样/解决/失败、身份匹配/不匹配均无执行观察。准入失败结果已独立导入，关联 122 条静态记录为 NOT_EXECUTED，这不是 122 项测试。正式兼容性 UNKNOWN。

输入仅覆盖系统和 system-data；F2FS 用户数据分区缺少可信提取器，且 ramdisk、安全 xattr/ACL/Smack/capability、硬链接保真不完整。路径及内容完整性按不完整标记；不能据此声称完整产品镜像验证。两份下载归档和两份规范化 TAR 构建后的 SHA256 均未变化。

原报告独立流式 JSON/CSV 核心字段对账通过、无重复 ID；23766 个 gzip 和 5 个普通工件校验通过。私有记录位于主工作区忽略的 overnight 工作目录，包含 STATIC_AND_TEST_COUNTS、TRACK_A_COUNTS、SDK_RECONCILIATION、INPUT_IMMUTABILITY 及各步骤原始 Evidence；不上传原始身份、输入或大报告。

## Track B

| 项目 | 本地提交 | 结果 |
| --- | --- | --- |
| B1 根因分组 | 380e1429702a126b3514c5c2e6330a64f3def257 | 四类分组只提供假设；两份保留的 SR 报告各 9724 条可分组记录、9493 条 review，其中 4723 条（49.7524%）进入非 UNGROUPED 分组；共 472 组（243 类别组、229 UNGROUPED）。输入载荷哈希前后相同。 |
| B2 包归属 | 5caa869f50d323b67bef68869cb1e1d2ce171cdf | SOURCERPM、二进制/源码归属及冲突/声明交叉检查为附加证据；真实 SR RPM 子集每侧 2 包、2 包行、3 条声明观察，8 条原核心记录与冻结引擎一致。不是全仓库验收。 |
| B3 函数观察 | 7f65c44c70ada6caae7100326e8e07bc61625308 | 每对象 10000 函数和 10000 指令观察上限、别名/clone 仅提示、风险仅 UNKNOWN/LOW。两份 ARM/Thumb 合成目标经过 2 次真实宿主编译和 2 次真实宿主解码，无目标执行。真实 SR 耗时对照见下一节。 |
| B4 动态加载提示 | ec2540148ea393c1fe081b79ef274aca65705617 | 两份保留报告各 686 项提示（导入 372、配置 282、插件 32），2 份配置超预算；明确 PLAN_ONLY、不可直接调度，Runtime 未验证。 |
| B5 限定 waiver | a4177453e07d59197f66e72684193e66bc1580c9 | 精确/限定 ID 前缀、两侧输入身份、理由、审批者和到期时间必填；保留状态/原因/ID 和 CI 门禁。实际 CLI 注释前后均退出 1，仅新增 waived 注释与独立计数。 |
| 边界修复 | 3d06113e097c41e0e179fd95a1c36e81c0b6153f | 源包扩展字段不改变旧模糊包诊断的 ID；异常 waiver 类型为命名输入错误。 |
| 设备前向修复 | 34041e108dd772874f44f83c19aebc448098edb4 | 只以已记录的镜像链接解析 Loader；接受有界 OWNER 说明，所有授权 pin 与外部同意条件不变。私有观察重试仅用了这两个模块的前向改动，其他文件字节相同。 |
| 封帧修复 | 0dfe23319db14c8c4ac73856d8f32295144e7999 | 合成反例证明头部换行问题；修复仅保存在开发副本，实机尚未复验。capability 条件仍不符，故不再次联系设备。 |

114 个必需项 ID 的结构测试通过；矩阵中的 PARTIAL 仍保留，不等于这些能力已全部验证。

## 真实耗时、完整性与覆盖差异

对照固定在 B3 提交快照，未把后续 B4/B5 或设备补丁混入测量。相同输入、配置、原有宿主 SDK 投影与解码器、worker 数、1200/1800 秒协作预算及资源保护；两次新鲜采集串行执行。

| 指标 | 冻结引擎 | B3 快照 |
| --- | ---: | ---: |
| 总墙钟秒 | 3487.789 | 3400.741 |
| 进程树 RSS 和峰值字节 | 4639055872 | 6721306624 |
| Finding | 116662 | 116446 |
| INCOMPATIBLE | 573 | 573 |
| UNKNOWN | 55005 | 54789 |
| 其他状态合计 | 61084 | 61084 |
| JSON/CSV 核心字段、ID 唯一性 | PASS | PASS |
| gzip / 普通工件独立校验 | 23766 / 5 | 24268 / 5 |

墙钟变化 -2.4958%，满足不增加超过 5%。这是单次真实场景测量，第二次有缓存差异；不是所有场景的性能保证。进程树 RSS 和可能重复计入共享页，不是独占物理内存；没有降低 8 GB 停止线。

共同 116446 条记录的 ID/状态/原因/组件完全相同，全部 573 条 INCOMPATIBLE 核心记录一致。少出的 216 条 UNKNOWN 为 RELRO_REDUCED 211、RELRO_REMOVED 4、TLS_MODEL_CHANGED 1。逐对象证据证明全部输入字节相同，原采集的 candidate 结构 COMPLETE 在新采集中因 ANALYSIS_STAGE_TIMEOUT 变为 PARTIAL。原报告保留这些观察；它们没有被解决、降为兼容或复制进新报告伪装成新采集证据。新鲜采集的完整旧集合保留条件不成立，不能只凭 I 数量相同宣布全面等价。

同证据控制 PASS：冻结引擎和 B3 快照分别用同一份原始 Manifest，均为 113620 条记录；ID/状态/原因/组件集合零差异，573 条 INCOMPATIBLE 一致。两份控制报告独立流式 JSON/CSV 核心对账与 ID 唯一性均通过；输出 ledger 通过校验，未把这一控制的 ledger 检查冒充再次逐文件 CRC。原先新鲜采集少出的全部 216 条 UNKNOWN，在两份同证据重放中均以原 ID/状态/原因/组件保留，证明本次观察到的少记录来自证据采集预算差异，不是这些规则被删除或重分级。

控制两侧一致使用静态模式并排除性能检查；因此 fresh-to-reuse 另外不含 2 条未请求的性能覆盖 UNKNOWN。按既有 manifest reuse 合同，3041 条逐对象 DWARF_ABI_UNAVAILABLE 不携带，由 1 条 DIMENSION_NOT_EXECUTED 限制代替。它们没有解决，不是 COMPATIBLE。控制用时 987.315/577.773 秒，不参与新鲜采集的 B3 耗时比计算。

B3 耗时门禁和同证据判定一致性通过；新鲜采集完整记录集合不相等这一事实仍保留，需 PM 审核预算覆盖的验收边界。原历史证据未改写、未通过复制旧记录伪装新证据。

B3 真实有界函数观测行 baseline/candidate 为 128602/293254，延后函数 0/20330，同地址别名组 9748/15491；这些不是运行契约通过数，别名不证明 ICF。

## 自动化与可复核性

本机 Python 3.12.3；未在本机复验 Python 3.10。最终源码完整套件 872 项：858 PASS、14 SKIP、0 FAIL、0 ERROR；最小 PATH 排除 bwrap 与 LLVM demangler：852 PASS、20 SKIP、0 FAIL、0 ERROR。新增 29 项不自动代表质量提升，各项红/绿反例及范围见 B1–B5 和 DEVICE_FORWARD_REVIEW。可选跳过包括未显式启用的 libabigail/Clang 集成、缺少匹配 ARM 工具包装器或 EROFS 工具；最小 PATH 额外跳过 6 项隔离工具集成。真实 SDK ARM/Thumb 操作单独记录，不把可选 SKIP 伪装成成功。

完整测试在只读宿主视图和预建 workspace 临时目录运行。两次早期定向测试误设了尚不存在的 TMPDIR，导致测试自身使用宿主临时目录并自行清理；这一偏差已明确记录。没有把它隐藏成全部写入始终满足工作区边界的结论。之后所有复现均改用隔离宿主和预建私有临时目录。

compileall、git diff --check 和个人路径发布检查通过。15 份 owner 输入未变化；原工作树和冻结副本分别停留在规定提交；两个冻结归档及 rc6 全部 266 个解包文件保持不变。只读远端查询确认 main 仍停在冻结提交；没有任何 push。每次本地提交前的工作树、暂存区、未跟踪文件和全部引用 bundle 均有验证备份。

## 本轮结论

Track A 为 BLOCKED，Runtime 实测 0；不能宣布 Runtime PASS。B1–B5 的本地实现、定向控制和全量回归完成；B3 的耗时与同证据门禁 PASS，真实新鲜覆盖波动明确记录，整体开发交付为有边界的 CONDITIONAL PASS，待 PM 独立审查。无本地安装包交付或远端发布；不自动进入下一阶段。

## PM_DECISIONS_NEEDED

- 提供同一镜像上实际有效 capabilities 为零的普通用户观察通道，并重新确认有限授权；今晚不改变设备会话或策略。
- 审核三个设备前向修复，特别是未做实机复验的头部封帧修复；冻结 rc6 未变。
- 审核既有协作式采集预算造成的新鲜覆盖波动：216 条旧观察继续保留但新输出无同等结构证据，不得视作消除；不在本任务加入跨报告继承机制。
- 完整产品范围仍缺可信 F2FS 用户数据提取及安全元数据；分组、动态加载提示和 waiver 不构成运行时兼容性或编译器因果证明。
