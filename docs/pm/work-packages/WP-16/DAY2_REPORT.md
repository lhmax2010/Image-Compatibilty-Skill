# WP-16 Day 2 本地交付报告

**结论：限定范围 CONDITIONAL PASS；1.9.0-rc4 已在开发克隆封存。B1、B2、B4 及 A1/A2 代码与相应验收完成；B3 / T1-6 按 DAY2 明确允许的后备范围保持 PARTIAL。正式产品兼容性 UNKNOWN。未推送、未联系设备、未执行目标二进制、未设置最终 1.9.0。**

开发与产物均在获准工作区的 `.local-work/wp16-dev`。主检出仍为 `6c17cc4ec7d2578a37722e8c72fc0aa805020d85`；既有 owner 文件、旧报告和旧归档未修改。DAY2.md 首先逐字备份并提交，输入 SHA256 `79fdd30d072b7835a79dcc722405541ad16f0704d3900d496f326f49035e4d72`。

## 提交与备份

| 工作项 | 本地提交 |
| --- | --- |
| docs: preserve day-two decisions and local candidate scope | `77347c1a5739a275ea84459d98c9d21bc4fe05cc` |
| fix: schedule cheap pair evidence before candidate-first bounded codegen | `6bc23f4b532857d2a46b6649542420cfafd2cc85` |
| fix: preserve plain layer differences as reconciled observations | `b3004cc397770bb36e0a879e52d37cfeccd7e154` |
| fix: bind owner-gated loader operations to userland identity | `dd5ddc0b6e7ae406f4098ad9af4b849fcfae41c3` |
| feat: expose phase budgets and explicit deferred refinement in bounded kit | `0a876f47a1364402d0c11a83a43349b8d7b86df3` |
| chore: prepare fourth local candidate with explicit evidence limits | `407b1a0ee1acec7b29af1dbfcc5d35a3cde9ced1` |
| test: bind synthetic exchange demonstration to loader ELF evidence | `efc077e8cc726fabd31851ea51e16e65e8fb4499` |
| fix: refuse auxiliary vector evidence from an unmatched userland reader | `50c380f74c178c3d440371c33b61d4619985b66a` |
| build: seal fourth local candidate with reproducible installed acceptance | `20942467332adef12758a633c719db40cadb4806` |
| test: reconcile prior added observations without recollection | `710ac5d23a5558c2d5562269d2e6f5b8b402f3ba` |
| test: verify fresh pair scheduling and original compatibility tuple retention | `4fa3d79e60c1c40d82a8ad09a681ec87cf3b5a84` |
| test: verify bounded kit against fresh and sealed native handoffs | `40f39c0ffff772e7db5a448be12e74fffa9e37d3` |
| test: reconcile final native observations artifacts and reuse scope | `1a112caf8d755543bec7b8c27a446cd84ddd9e23` |

每个绿色步骤均有已校验的工作区本地 bundle、状态/补丁及证据备份，保留在 `.local-backups/wp16/`。交付报告自身的最终提交由 Git 记录，避免自引用。完整构建源改动列表和 SHA256 见 DAY2_SOURCE_CHANGES.json。

## 自动化与封包验收

| 环境 | RUN | PASS | SKIP | FAIL / ERROR |
| --- | ---: | ---: | ---: | ---: |
| 源码普通 | 799 | 786 | 13 | 0 / 0 |
| 源码最小 PATH | 799 | 780 | 19 | 0 / 0 |
| 每份解包普通 | 784 | 771 | 13 | 0 / 0 |
| 每份解包最小 PATH | 784 | 765 | 19 | 0 / 0 |

相对夜间 778 项源码新增 21 项定向控制：调度 5、观察 4、设备 11、kit 1。解包与源码相差的 15 项为未随包交付的管理员辅助测试，源码已执行。普通与受限环境的逐项 SKIP 名称和原因列于候选目录 ACCEPTANCE.json；缺失真实编译器、匹配 ARM 包装器、libabigail、标准 EROFS 工具以及受限 PATH 下的 sandbox 集成均未冒充成功。735 个固定快照文件测试前后不变。

完整回归曾发现合成设备缺少新增 Loader ELF 头的适配遗漏，已补充假证据再全量重跑；门禁没有放宽。SQLite 新观察表曾在追加对账测试中暴露哈希函数参数约定错误，修复后真实小型报告/CSV/SQLite 构建通过。compileall、shell 语法、git diff --check 通过。

两份构建各执行普通/最小 PATH 解包套件及两次 12 个 demo，16 份 Markdown 清洁检查；原九场景与新增三场景均通过。全部 112 个脚本逐字等于固定构建提交，校验和、锚点及披露 guard 通过。

| 产物 | 数值 |
| --- | --- |
| 构建提交 | `50c380f74c178c3d440371c33b61d4619985b66a` |
| A / B SHA256 | `5f84a15c03c83c9931c604272b5eede0eeafd198424af3b39affb3fb936e2175` |
| 大小 / 文件 / 脚本 | 716630 字节 / 250 / 112 |
| 两次逐字一致 | PASS |
| kit revision 4 SHA256 | `e6c562ca3ccbfe3d34bc54df61d9d5f7e1015a645bf8cf98c1f4a4ef3a89f879` |
| 存放位置 | `docs/pm/hq-package/v1.9.0-rc4/` |

## B1：调度与预算

先写失败反例，再实现独立 1200 秒 Phase 1 和 1800 秒 C12 Phase 2。候选风险/计划对应对象优先，同级按大小；基线只用剩余时间，预算不足是 NOT_EXECUTED / BASELINE_CODEGEN_DEFERRED，非采集失败。完整节表确认无静态符号表时直接 ABSENT_STRIPPED。单包重开和 ELF/RPM 摘要校验保持隔离；不会把仓库合并为 RootFS。

| 层 / 侧 | 夜间状态 | Day 2 状态 |
| --- | --- | --- |
| structure/baseline | {'COMPLETE': 2133, 'PARSE_ERROR': 2} | {'COMPLETE': 2133, 'PARSE_ERROR': 2} |
| structure/candidate | {'PARTIAL': 1413, 'COMPLETE': 788, 'PARSE_ERROR': 2} | {'COMPLETE': 2201, 'PARSE_ERROR': 2} |
| relocations/baseline | {'COMPLETE': 2135} | {'COMPLETE': 2135} |
| relocations/candidate | {'PARTIAL': 1413, 'COMPLETE': 790} | {'COMPLETE': 2203} |
| symtab/baseline | {'ABSENT_STRIPPED': 2132, 'COMPLETE': 3} | {'ABSENT_STRIPPED': 2132, 'COMPLETE': 3} |
| symtab/candidate | {'PARTIAL': 1413, 'COMPLETE': 3, 'ABSENT_STRIPPED': 787} | {'ABSENT_STRIPPED': 2200, 'COMPLETE': 3} |

状态字典仅为计数，详细原因和各阶段墙钟/worker 时间、RSS 高水位见 DAY2_SR_COUNTS.json。结构两侧各两个真实解析错误保留；重定位完整；没有廉价层因 C12 预算丢失。不可读源文件没有修改权限。

| Phase | 预算秒 | 实测墙钟秒 | 剩余秒 |
| --- | ---: | ---: | ---: |
| PHASE1_CHEAP | 1200 | 1061.520292 | 138.479708 |
| PHASE2_CODEGEN | 1800 | 1802.189508 | 0 |

C12 1800 秒工作预算未延长；实测阶段上下文多出的约 2.19 秒包含在途任务终止/收尾。两个在途基线任务记真实超时，42 个后续对象明确延后；候选没有阶段超时。


| C12 侧 | 夜间函数层状态 | Day 2 函数层状态 | 夜间 / 本轮函数数 | 本轮已解码字节 |
| --- | --- | --- | ---: | ---: |
| baseline | PARTIAL 2135 | PARTIAL 2093；NOT_EXECUTED 42 | 282623 / 129869 | 32148200 |
| candidate | PARTIAL 2203 | PARTIAL 2203；阶段超时 0 | 71046 / 302134 | 109378282 |

基线两个在途任务触发 ANALYSIS_STAGE_TIMEOUT；42 个未开始对象标为 BASELINE_CODEGEN_DEFERRED。候选未遇到阶段超时，但仍存在函数归属、大小、解码或几何证据不足，因此不是完整 ISA 验证。每项原因和字节计数保留在 DAY2_SR_COUNTS.json；不把 PARTIAL 计作全部可解码。

## B2：风险与观察分离

纯重分类另以旧数据只读核对：原新增 10145 条 UNKNOWN 中，10099 条普通观察、46 条限定文件移除风险。见 DAY2_OLD_ADDITION_RECLASSIFICATION.json。此结果未重新采集，不能与新原生数据因证据更完整而产生的新增细分类风险混为一谈。

仅新引入分析来源使用封闭风险清单；原核心记录不改。普通内容、布局与采集差异保留为 observations.csv、内容寻址分页、各层 CSV 和 SQLite observations 表，不再进入 Finding 状态直方图和退出门禁。过大观察详情不能静默丢失。风险子类单独拆出栈执行、RELRO、页大小未知的对齐降低、指定动态标志及 TLS 模型变化。既有确认性页/重定位/ARM 表示规则没有降级。

八份旧报告的 ID/状态/原因和直方图重放一致，十六次 summary/status 读取通过，输入哈希不变。同一合成输入原新增七条 UNKNOWN 全部成为观察，本次零新增风险 Finding；逐条原 ID、合成对象和位置见 DAY2_SYNTHETIC_DELTA.json。该合成移除文件既非 ELF 也无包归属；独立控制验证真正 ELF/包归属文件移除仍是风险。

| 状态 | 原引擎 | 夜间 | Day 2 |
| --- | ---: | ---: | ---: |
| IDENTICAL | 464 | 464 | 464 |
| COMPATIBLE | 22920 | 22920 | 22920 |
| INCOMPATIBLE | 231 | 231 | 231 |
| UNKNOWN | 17317 | 27462 | 17511 |
| NOT_APPLICABLE | 2 | 2 | 2 |

新增风险 Finding 原因计数：{'DYNAMIC_FLAGS_RISK': 15, 'RELRO_REDUCED': 6, 'RELRO_REMOVED': 125, 'ROOTFS_ENTRY_REMOVED': 46, 'TLS_MODEL_CHANGED': 2}。

新观察总数 19768；原因如下：

| 观察原因 | 数量 |
| --- | ---: |
| DYNAMIC_FLAGS_CHANGED | 15 |
| DYNAMIC_LOAD_INTERFACE_OBSERVED | 370 |
| INITIALIZATION_CHANGED | 2078 |
| PROGRAM_HEADER_CHANGED | 10993 |
| RELOCATION_COUNTS_CHANGED | 1729 |
| ROOTFS_CONTENT_CHANGED | 2160 |
| ROOTFS_ENTRY_ADDED | 224 |
| ROOTFS_ENTRY_REMOVED | 23 |
| ROOTFS_FILE_CONTENT_INCOMPLETE | 7 |
| SECTION_LAYOUT_CHANGED | 2099 |
| STRUCTURE_EVIDENCE_INCOMPLETE | 70 |

新原生数据因为候选廉价层更完整，或 C12 两侧得到不同预算，新的派生风险/观察数量允许变化。没有要求保留已不适用的旧派生错误结论；历史报告和 Evidence 原样保存。原核心元组对账是验收门禁。

## B3 / T1-6：明确延后

按 DAY2 允许的 B1/B2/B4 后备范围交付：IMAGE_DEFAULT_CONTEXT_REFINEMENT_DEFERRED，NOT_EXECUTED。镜像配置与缓存采集不是已完成 Provider 收窄；`target.loader_context=IMAGE_DEFAULT_ASSUMED` 尚未作为可用功能实现，不应据此配置并声称生效。kit 明示未执行，不能把不存在的 refinement 记录当作零失败或成功覆盖。原 Linking UNKNOWN 保留数：1256。没有将任何 UNKNOWN 批量提升。

后续须完整覆盖方向性消费者、共享对象调用作用域、RPATH/RUNPATH 和 token、缓存 HWCAP 分支、默认目录来源、歧义及计划关联后，才能提供条件式 satisfied/unsatisfied/still_unknown 记录。不能用 AT_SECURE、命名空间或 dlopen 的推测替代实际证据。

## A1/A2 与 B4：设备协议

LOADER_LIST 使用准入绑定的镜像 Loader；LOADER_RELOCATE 还需显式 resolver-code 开关。两者清除 preload/audit/搜索环境，非 root、不可写 cwd、timeout -k 2。重定位变量只作用 Loader，不污染 timeout。非零 Loader 返回按其 oracle 分类；未知输出或不适用 oracle 保留 inconclusive。

用户态由 Loader ELF class/machine 绑定，内核架构另记；CPU auxv 读取器 ABI 不匹配时不做特性确认。不可读文件计数后继续，未找到目标且扫描不完整时不证明不存在。缺少 machine identity 明确拒绝。

F18 owner 文件是本版接受的 unsigned trust root。真实授权观察可标 OWNER_AUTHORIZED_UNSIGNED，并在 sidecar 给出 DEVICE_REPRODUCED / DEVICE_NOT_REPRODUCED；假传输仍为 SYNTHETIC_ONLY。旧回执兼容且不补写成功/attestation。原 verdict、退出码、Finding、100 条历史拒绝和正式 Runtime 独立监督门禁不变。所有设备控制均为合成，未联系设备，也未产生实际 device PASS。

## Tier 1 与能力矩阵

114 个能力 ID 的矩阵保持原样：72 PARTIAL、36 DEFERRED_POST_DEMO、6 OPTIONAL；没有通过改名或删项把限制隐藏。原有矩阵两项自动化控制仍通过。

| 项 | 本轮状态 | 边界 |
| --- | --- | --- |
| T1-1 段 / T1-2 节 | 静态采集 DONE；条件判定保留边界 | 仅真实解析错误；目标页未知不确认失败。 |
| T1-3 重定位 / T1-4 动态标志 | 静态采集 DONE；设备验证 PARTIAL | 不再被 C12 饿死；Loader 实测未执行。 |
| T1-5 构建证据 / T1-7 ARM 属性 / T1-8 格式容器 | DONE（限定既有范围） | 声明不等于来源认证，IR/压缩模块扩展仍按矩阵延期。 |
| T1-6 Loader 上下文 | PARTIAL | B3 条件收窄明确未执行。 |
| T1-9 函数 / ISA | PARTIAL | 独立预算、候选优先；不保证全部解码，不推断目标硬件。 |
| T1-10 RootFS 内容 | PARTIAL | 七个不可读文件/侧，原安全元数据边界保留；普通差异保留观察。 |
| T1-11 设备闭环 | PARTIAL | 新增十一项假传输控制；真实设备未接触。 |
| T1-12 工程 / T1-13 demo | DONE（限定范围） | 预算、旧报告、kit、分页、包字节校验及十二场景；不等于 Runtime PASS。 |

## 原生复验、完整性与资源

复用既有本地输入，未下载、提取或执行目标。只读主机投影、独立网络命名空间、私有 dev/proc、清空 debuginfod；GNU 读取器与可信宿主 LLVM 解码器先在实际隔离条件下通过版本预检。首次新 harness 预检遗漏固定快照 VERSION，启动分析前即失败；补齐同提交 VERSION 后使用全新目录。失败证据保留，不作验收数据。

| 引擎 | Exit | 墙钟秒 | 采样进程树峰值字节 | 资源停止 |
| --- | ---: | ---: | ---: | --- |
| current | 1 | 3528.393 | 4074295296 | none |
| legacy | 1 | 988.095 | 2146574336 | none |

采集代码固定于 `b3004cc397770bb36e0a879e52d37cfeccd7e154`，分析逻辑与封包一致；其后的更改为版本、设备/交换协议及小摘要展示。封包本身另用这份新清单只读重放，并以固定旧代码作同模式对照：38994 条复用 Finding 的 ID/状态/原因/对象一致，变化为 0。fresh 与 reuse 不是同一输入契约：2135 条仅在实体 RootFS 路径检查产生的 DWARF_ABI_UNAVAILABLE / UNKNOWN 在复用模式不重做，另新增一条 manifest-reuse 信息。它们未被当作兼容或风险消失。其余 fresh 元组全部保留。新原始报告哈希重放前后不变。fresh phase 与 replay 计量分开，不伪造重放阶段耗时。

独立 JSON/CSV 唯一 ID、状态、原因、对象对账 PASS；核心原元组缺失/变化 0。19768 条观察 CSV 与详情分页对账 PASS；Evidence 缺失或越界引用 0。750 个 HTML 页面中最大 50574 字节，入口 7006 字节。新类型交换有 34 项 LOADER_RELOCATE，另延后 197 项；仅摘要块 16296 字节，脱敏检查 PASS。

完整性账本本身与其引用均已独立验证：19881 个 gzip 工件 CRC/SHA 通过，5 个非压缩工件校验通过，失败 0。报告逻辑大小 568720692 字节、已分配 617529344 字节；缓存逻辑大小 669524083 字节、已分配 709103616 字节。完整 native SQLite 未在此计数中冒充通过。

原要求汇总在 fresh、封包 reuse 和旧代码同模式控制间保持一致：273802 satisfied、0 failed、1744 unknown。UNKNOWN 原因为 ALSO_UNSATISFIED_IN_BASELINE 1737 和 CONSUMER_INVENTORY_INCOMPLETE 7。原 Linking UNKNOWN Finding 为 1256；它与要求记录是不同统计单位，不能相加，也不代表已完成 B3 refinement。

GNU time 另记录 fresh 用户/系统 CPU 为 1162.54 / 617.62 秒，最大单进程 RSS 1859694592 字节；legacy 为 146.22 / 56.35 秒、1546969088 字节。该口径不同于上表采样进程树求和，不将差异解释为分配归因。完整 sealed replay 墙钟 1007.409 秒；旧代码同模式控制 777.556 秒。

新生成文件的完整性清单保留，原始 Evidence 引用及旧报告不改。输入身份与先前已核验检查点及结束扫描一致：可读内容和已观察元数据；两侧各七个不可读常规文件的字节仍 NOT_VERIFIED。未改变原权限。墙钟包含同时进行的隔离验收负载，不是独占机器吞吐基准；进程树 RSS 为采样共享页求和，阶段 RSS 为进程高水位或边界快照，不是分配归因。总监督 3600 秒、进程树 8 GB、磁盘预留 40 GB；未绕过任何保护。

## 保持的限制

- 首次私有后处理包装预算 900 秒触发停止，输出保留；其后沿用本轮既有 3600 秒独立停止线，生产阈值、8 GB 和 40 GB 门槛不变。完整重放产物成功，但初始 fresh/reuse 全等断言因既有 DWARF 检查模式差异被拒绝；固定旧代码同模式控制证明这不是本轮代码回归。原始失败与纠正记录均保留。
- manifest 复用不重新执行依赖实体 RootFS 的 DWARF 可用性检查；跨模式 History 不可把这些 UNKNOWN 的缺席解读为风险消失。
- 当前本机完整鲜采样 3528 秒接近 3600 秒监督线；不由这个有限输入推断更大仓库在同预算内必然完成。
- C12 仍受字节、对象时间、独立阶段预算和工具语义约束；不保证两侧全部函数可解码。
- T1-6 条件加载上下文收窄未执行；原有静态 UNKNOWN 与 Runtime UNKNOWN 不等于兼容。
- 实际设备 oracle、owner-unsigned 流程、进程/清理及 Loader 策略未实测；无产品 Runtime 结论。
- 原近九十万条 Finding 的全量 SQLite 仍 NOT_VERIFIED；本轮没有重复大型建库。观察 SQLite 仅有独立真实小型报告回归。
- 当前仅为限定本地 RootFS 对照，不替代不同快照/Profile 的正式 GCC/LLVM 产品验收。

## PM_DECISIONS_NEEDED

本轮没有等待回答的授权事项：已按 DAY2 的明确后备范围完成并保留 B3 PARTIAL。后续是否安排 B3 完整实现以及真实设备授权，由 PM 另行决定。远端发布仍等待“基线已准备好”的明确通知；本轮不推送、不整合主检出、不开始下一阶段。
