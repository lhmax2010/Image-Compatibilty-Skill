# Day 3 本地交付报告

限定范围 CONDITIONAL PASS：D1、D2、D4、D4b 和 R16 的代码与相应验证完成；D3 按下面的实际指标单列。正式产品兼容性 UNKNOWN。未推送、未联系设备、未执行目标程序，未设置最终 1.9.0。

## 提交与备份

DAY3.md 首先逐字保存，SHA256 `a768cff3482840d62d9a3f26d987730ac71b8463fc3d6eda0a50c53fd359ec5f`。所有修改仅在获准工作区。绿色步骤有已校验的本地 bundle、状态/补丁和证据备份。源改动及哈希见 DAY3_SOURCE_CHANGES.json，完整八十四个变更路径见 DAY3_DELIVERY_FILES.json；审查文档自身最终提交以 Git 记录为准，避免自引用。

| 本地提交 | 用途 |
| --- | --- |
| `2bb467402b35f683e449d852c7b5cf193374a333` | docs: preserve third-day local candidate requirements |
| `f819485099b074867ea129da06e1165b3910c2bd` | fix: qualify added protection and replacement risks with candidate evidence |
| `91225b0747b74ae7256d0e201c65406f6442ab34` | fix: admit only reconciled known xattr loss with explicit security evidence gaps |
| `47b8eae5e5fd2caf74234c5c2014d3d5549d0150` | fix: bind bounded device observations to consumers and explicit static scope |
| `ff5dfbbc2c60c0d21910fa2481a34745c5cfaa26` | test: scale subprocess deadlines and protect whole CLI replays under load |
| `83b72ad213ef34447d6277999e6f00ac7636d365` | fix: bound plan retention and bind sampled observations to the complete source tuple set |
| `e57a6f87505179cccc3f7202ee42ab8f5d94bfb9` | test: expose bounded plan and extraction counters with offline admission controls |
| `f9f5f847e1bb7eee262c69e5de32ba9c8e2b60b0` | chore: prepare fifth local candidate with explicit deferred and publication boundaries |
| `3fdccdba6d754756ae300603887208a2e1a6573a` | fix: preserve partial codegen when optional debug geometry was budget deferred |
| `a969adfc6c74cbd1c2ff1b726ba93b0499c2f9a7` | build: seal fifth local candidate with explicit failed-native evidence and fixed budget handoff |
| `e1d0bf9bced28e877d261aab5021a80035555fa5` | docs: synchronize candidate extraction scope with the verified metadata loss policy |
| `eda5cc6c3196bc20d8d3cc9854fcd4bd284d4f90` | build: synchronize the held candidate archive with accurate extraction documentation |

独立主检出的 1.8.0 final 已先完成：源码 `ef71f7f85320048faeaf6af42aa2d51f711a264c`，封包 `c0ea025bfb031e28f5acf94b9351787ffc3ae39e`，归档 SHA256 `703edad20d89c532b199793cf62bcf994d6f54641866c1c1a19ca419e021ba57`。它仍在推送前等待明确批准；owner 原有十个未跟踪输入逐文件对照执行前备份未改变。R16 没有回写 1.8.0 final。1.8.0 源码 608 项 / 13 SKIP，解包 593 项 / 13 SKIP，最小 PATH 593 项 / 19 SKIP，均零失败/错误。其未改动的 vendor kit SHA256 为 `eac983ecdc97ee32f38fea15bd4e550d40a76d3ff039dec640ffc6ed482c573d`。

## 自动化与封包

| 环境 | RUN | PASS | SKIP | FAIL / ERROR |
| --- | ---: | ---: | ---: | ---: |
| 源码普通 | 831 | 818 | 13 | 0 / 0 |
| 源码最小 PATH | 831 | 812 | 19 | 0 / 0 |
| 每份解包普通 | 816 | 803 | 13 | 0 / 0 |
| 每份解包最小 PATH | 816 | 797 | 19 | 0 / 0 |

相对 day-two 源码 799 项增加 32 项：精度 6、R16 7、计划 12、全 CLI 假传输 1、超时帮助器 2、kit 1、预算/真实缺陷控制 3。数量增加不代替正反例证明。普通/受限环境的逐项 SKIP 原因在候选 ACCEPTANCE.json；可选 Clang/ARM、libabigail、标准 EROFS 工具及受限 PATH 下的 sandbox 集成未冒充通过。源码多出的 15 项管理员辅助测试未随包交付，已在源码套件执行。

compileall、shell 语法和 git diff --check 通过。两份构建各执行两次十二场景演示及十六个 Markdown 表面的清洁检查；原九场景和新增三场景通过。脚本与固定构建提交逐字相等；校验和、锚点、披露 guard 通过。文档同步不改变已采集/测试的脚本、测试或 VERSION，字节等价证明见候选验收记录。

| 产物 | 数值 |
| --- | --- |
| 构建提交 | `e1d0bf9bced28e877d261aab5021a80035555fa5` |
| SHA256 | `488ece7e3ae3be585fe31d5cd11ac786fffbc6094e50ee46092094d7c5f147cb` |
| 字节数 | `738607` |
| 文件数 | `262` |
| 脚本数 | `115` |
| 两次逐字一致 | `True` |
| kit revision 5 SHA256 | `7c1b49015996acdfdb586a025c09588d6fbb6492efecbd0a41192b78a039b7d0` |
| vendor wrapper SHA256 | `3e4156754f0162f2d52aa72269a4810b190bde3ed0f735cbe5e5e919ab889599` |

## D1：消费者计划及观测语义

原封包为 34 个针对导出损失库的 loader 项。新规则不把加载该库成功当作外部基线消费者风险未复现；导出损失只作 FILE_IDENTITY 聚合，作用域 EXTERNAL_BASELINE_CONSUMERS，实际基线消费者探针为 Tier 2 / DEFERRED_POST_DEMO。未知需求选择候选消费者，按原因轮转；新风险每原因最多三对象；ISA 使用候选实际解码特征并集，不要求配置目标 profile。

只读旧原生报告重建的保存计划经过独立校验，其生成器与封包脚本逐字相同。完整安装版 CLI 在当前负载下的另一次重建达到 180 秒监督线，明确 NOT_VERIFIED；不把保存计划的验证冒充该超时命令通过。

| 旧报告重建项 | 数量 |
| --- | ---: |
| CPU_REQUIREMENTS | 1 |
| EXPORT_IDENTITY | 1 |
| NEW_RISKS | 11 |
| UNKNOWN_REQUIREMENTS | 20 |

新旧证据重建及修复后新输出均为 CPU_FEATURES 1、LOADER_RELOCATE 21、LOADER_LIST 10、FILE_IDENTITY 1；不是三十四次库加载。

合计 33 项 / 16330 字节；未知需求 21 条，覆盖二十个消费者组。身份抽样 2/86 个对象，另 84 个未验证，不能称为整组设备已验证。按类别延后的数量及类型分布见 DAY3_PRIOR_REPORT_VALIDATION.json。

新鲜输出的实际计划统计见 DAY3_SR_COUNTS.json。每份计划都受 40 项 / 16 KiB 限制，并记录类别延后。源 ID/状态/原因摘要绑定完整记录集合，重放独立检查；不重写原静态判定。已加载观察、风险的实际复现、文件身份、指令类支持和正式兼容性分开记录。未知/混合 HWCAP、未观察特征、不可达性及解析不足保持不确定。

## D2：194 条风险精度

完整旧证据的只读重分类保留全部 194 条：RELRO_REMOVED 125、RELRO_REDUCED 6 均有候选声明中的可写且未覆盖的目标节；NOW_REMOVED 15；没有同 ABI/SONAME 替代的文件移除 46；TLS NONE→GD 1、GD→NONE 1。没有为了降低数量删除记录。此结论是静态声明/几何分类，不能证明运行时页保护或 TLS 行为。

六项字节形状控制覆盖真正未保护、无目标内容、保护合并/重排、不完整节证据、无关对象配对及同 SONAME 移动；应转为观察的记录保留原证据。初始失败及修复后的用例见 DAY3_RED_CONTROLS.json / test_day3_precision.py。

| 风险 | Day 2 | 修复后新运行 | 新细分 |
| --- | ---: | ---: | --- |
| RELRO_REMOVED | 125 | 125 | 目标节未覆盖 |
| RELRO_REDUCED | 6 | 6 | 目标节未覆盖 |
| DYNAMIC_FLAGS_RISK | 15 | 15 | NOW_REMOVED |
| ROOTFS_ENTRY_REMOVED | 46 | 46 | 无同 ABI/SONAME 替代 |
| TLS_MODEL_CHANGED | 2 | 2 | NONE→GD / GD→NONE 各一 |

新采集若有预算缺口，其风险数量只能结合覆盖阅读，不能将未分析到的风险称为已消除。实际细分与方向计数见新原生摘要。

## D3：性能与失败保留

十二对象剖析为 4.098 秒，其中 54 次 fsync 为 1.753 秒；publish 累计 2.463 秒、26 次工具调用累计 1.136 秒。累计时间有嵌套，不能相加当作独立墙钟分摊。未发现结构层重复调用 readelf；重定位使用独立必要数据。没有放宽 durability、1200/1800 秒阶段上限、3600 秒监督线、8 GB 进程树或 40 GB 空间保留。两个 worker 的采样曾等待 jbd2 日志提交；完整 I/O 归因 UNKNOWN。共享环境和单次计时不能证明对其他输入的性能承诺。

第一次新运行在 2312.109 秒遇到 budget-deferred geometry 的 KeyError，报告保持 INCOMPLETE / FAILED；没有计作性能成功。manifest checkpoint 9293 个 gzip 独立校验通过，源输入前后不变。最小修复只在可选调试查找前检查完整几何；原函数采集保留 PARTIAL / FUNCTION_GEOMETRY_UNAVAILABLE。修复前反例、修复后流水线、二个真实清单对象控制均保留。首份归档保留本地并由后续封包替代。

| 阶段/指标 | Day 2 成功运行 | 修复后新运行 | 目标 |
| --- | ---: | ---: | ---: |
| 整轮秒 | 3528.393 | 3033.596 | ≤2700 |
| PHASE1_CHEAP 秒 | 1061.520292 | 846.317371 | ≤840 |
| PHASE2_CODEGEN 秒 | 1802.189508 | 1800.539012 | 预算1800 |
| 采样进程树 RSS 字节 | 4074295296 | 4175372288 | ≤8000000000 |

C12 的 0.539 秒差额是阶段上下文内的在途任务/收尾，未延长 1800 秒工作预算。

D3 实测状态：**PARTIAL**。未应用未经证明的性能补丁；没有把失败的短运行当作优化效果。完整阶段/worker/RSS、磁盘和代码/输入/配置指纹见 DAY3_SR_COUNTS.json。

## 实际数据与报告对账

| 状态 | Day 2 | 修复后新运行 |
| --- | ---: | ---: |
| COMPATIBLE | 22920 | 22920 |
| IDENTICAL | 464 | 464 |
| INCOMPATIBLE | 231 | 231 |
| NOT_APPLICABLE | 2 | 2 |
| UNKNOWN | 17511 | 17511 |

原 1.8.0-rc4 引擎的 40934 条 ID/状态/原因/组件逐条保留，未解释变化为零；追加原因计数见原生 JSON。新 JSON/CSV 唯一 ID 对账通过，Evidence 引用错误为零；观察 CSV 与完整详情逐条一致。已独立校验 GZIP_CRC_SHA_LENGTH_PASS=19877; PLAIN_SHA_LENGTH_PASS=5。输入不变性限于可读内容及已观测元数据：两侧各七个既有不可读文件，未改权限，不宣称所有原始字节已验证。

同一失败清单的 reuse-to-reuse 单列：旧 38800 条，新增 46 条文件移除风险。全部旧 ID/状态/原因/组件及解引用公共 CSV 载荷不变；92 个 text_ref 只是本地词典序号移动，实际引用值逐项相等。完整 JSON/CSV、Evidence、gzip 和观察对账通过。这不是新采集成功的替代。八个更小的旧报告、十六次 summary/status、旧报告哈希均另行通过。

两种需求总体也独立对账一致，见 DAY3_REQUIREMENT_RECONCILIATION.json：基线消费者在候选 available set 中的需求为 273802 satisfied / 0 failed / 1744 unknown；其中 ALSO_UNSATISFIED_IN_BASELINE 1737、CONSUMER_INVENTORY_INCOMPLETE 7。候选自身需求为 278841 / 0 / 1750，旧、新及重放均相同。曾把两种总体并列比较而疑似发现差异，已以旧报告逐项归因，未修改统计/判定代码。原 Linking UNKNOWN Finding 仍为 1256，是另一计数单位，不能与要求相加。

## D4 / D4b / R16 与未验证项

英文 DEVICE_RUNBOOK.md 和随包 references/device_runbook.md 说明每个授权字段、实际 CLI、双重摘要、退出/原因、故障处理、结果回传和假传输排练。CLI --dry-run 的测试证明不会构造 SDB；结果 SYNTHETIC_ONLY。历史错误的库 loader 计划可读但禁止作为消费者风险复现执行。

测试超时统一由 COMPAT_TEST_TIMEOUT_SCALE 缩放，默认1；whole-CLI 最小180秒。生产预算、原生参考优先、文件 SHA 和正式目标清理门禁未放宽。

R16 仅接受 security.* EPERM 或 system.* EINVAL/EOPNOTSUPP，且无 OTHER、listing 同常规文件数/有声明时同字节数、cleanup VERIFIED。准确到达输出上限、信号、超时、guard、未知错误仍失败。两类丢失计数保留；Smack/xattrs/ACL NOT_RESTORED，不能由 operator 声明提升。缺少可选 bytes 显式 NOT_PROVIDED；byte/file guards不取消。版本122只作信息，-g关闭。七项新控制、十二项旧 metadata 控制及六项真实宿主假提取器控制通过；没有本机厂商 VDFS 验证，仍 Preview。

未执行设备接触、真实目标程序、正式 Runtime、外部基线消费者探针、全量原生 SQLite、B3 image-default refinement。可选缺失工具保持具名 SKIP。源码及报告契约限定范围验收不等于 GCC/LLVM 双镜像产品兼容性认证。

## PM_DECISIONS_NEEDED

1. 先由 owner 转达精确的 PUSH 1.8.0 APPROVED。获批后才普通推送主检出，在开发克隆按授权同步/重基、完整回归并重新封存，之后才能发布当前候选。此前封存的 SHA 不能冒充重基后的 SHA。
2. D3 按上述实际结果决定后续优化优先级；没有批准更改资源或完整性保护。共享环境的等待证据不等于已确定根因。
3. 按后续 owner 决策，B3 本轮取消，不再等待原因分布决定；历史决策语境见原提交。
4. R16 需要内网同构建 listing/提取/metadata-loss/SYSTEM_PRODUCT_DATA 真实复核，成功前 VDFS不改Available。
5. 实际设备观察需要新的 owner 外部授权、精确计划摘要及安全准入。基线消费者探针为后续 Tier 2；普通 loader 结果不替代它。
6. 1.8.0 原生统计中较早与最新 requirement totals 的差别仍由 PM 归因，本轮没有编造解释。

本轮停止在本地候选与审查材料，保留当前目标板镜像和全部历史成果。

## Superseding D1 owner note

The later DAY3_D1_NOTE.md supersedes this sealed-run snapshot's B3 pending/deferred statement and alphabetic unknown-reason rotation. B3 is CANCELLED FOR THIS RELEASE. Full VD unknowns are 16,057 / 16,412 baseline-preexisting (97.84%, approximately 98%), with 327 closure-symbol gaps; these owner-relayed counts are distinct from the local SR population above. Updated device selection prioritizes closure/inventory gaps and permits at most five baseline-preexisting samples. The historical run and package evidence above remain unchanged; the D1 follow-up validation and any replacement local seal are recorded separately.

D1 replacement seal: build `a63dbff66b2bf6938294e0f4a77e94f5ae0720b8`; archive SHA256 `68df15d7a2b7ccb52a5ff1db8ebfc177fd4d7163bf67dfe92b7a830004ae34c7`, 741390 bytes. Two accepted builds are byte-identical. Source 836 tests; installed 821 per suite with 13 normal / 19 restricted-PATH skips and zero failures/errors. Each build repeats twelve demos twice and sixteen clean Markdown surfaces. See DAY3_D1_SEAL.json. No new native static collection or device execution; prior D3 PARTIAL and product UNKNOWN remain unchanged.
