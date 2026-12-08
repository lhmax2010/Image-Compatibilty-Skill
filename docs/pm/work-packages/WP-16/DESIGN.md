# WP-16 设计文档：对齐必须功能清单 v1.1 + 工程化收尾（目标 1.9.0，12/11 周五交付）

| 项目 | 内容 |
| --- | --- |
| 作者 / 角色 | PM（只负责设计、规划、验收）；Codex 负责开发和测试；ClineSR 负责内网实测和设备执行 |
| 日期 | 2026-12-07 |
| 状态 | 草案，待 owner 确认后交给 Codex |
| 基线 | main `6c17cc4`（1.8.0-rc4，PM 本地验收通过） |
| 参考需求 | 仓库根目录 `Tizen_Image_Compatibility_Skill_Mandatory_Functions_v1.1.md`（owner 定位为**参考**，不是合同） |
| 差距分析 | `.local-work/pm-gap/mandatory_v1.1_gap.md`：114 条中已支持 36，部分支持 52，未支持 17，需配置 9 |
| 目标版本 | 1.9.0（rc1 周二晚、rc2 周三晚、rc3 周四晚、final 周五） |

---

## 1. 目标与完成标准

**目标：** 12/11（周五）交付 1.9.0。补齐清单中的缺口，C12 代码生成分析在本周内完成，并在真实设备上执行定向 runtime 验证；同时完成工程化收尾。

**"完成"的定义（周五验收口径）：**

1. **M 级条目**：每条都有能力实现。输入或工具不足时，报告必须显式给出 `NOT_EXECUTED` / `UNKNOWN` 和 reason code，不能静默当成通过。不允许只写在文档里而代码没有产出。
2. **CM 级条目**：具备能力。条件具备时执行；条件不足时标记"未验证 / 不可用"，并说明缺什么。
3. **合规矩阵**：每个清单 ID 在 `references/mandatory_v1.1_matrix.md` 里有状态、代码位置和测试名，并由测试保证每个 ID 都有条目（见 E6）。
4. **不回退**：已有判定不变。VD 系统分区的 INCOMPATIBLE 仍为 5,227（4,122 / 1,104 / 1），依赖失败仍为 0；任何变化都必须按 Finding ID 和对象逐条归因。
5. **真实验证**：ClineSR 在内网完成 VD 系统分区、全量仓库和 SR 镜像对的实测；设备上至少执行一轮由 Finding 生成的定向用例。
6. **资源预算**：VD 系统分区全流程（含 C12）≤ 60 分钟，峰值 RSS ≤ 8 GB。全量仓库在 C12 开启时允许整夜运行，但必须有进度回执，可以续跑。

## 2. 已定决策

| 编号 | 决策 | 来源 |
| --- | --- | --- |
| D16-ROLE | PM 只做设计、规划和验收。Codex 先写复现失败的测试，再实现，并报告提交、测试数、包 SHA；ClineSR 只下载、运行，并按计数回报 | owner |
| D16-DATE | 12/11 周五交付。工程化项最先做，允许 Codex 和 ClineSR 通宵 | owner |
| D16-REF | 清单是参考：按本设计取舍，不追求逐字满足；取舍写进合规矩阵 | owner |
| D16-C12 | C12 本周完成：函数清单、反汇编统计、ISA 检查、clone/inline/ICF 候选标记、高风险函数静态检查 | owner |
| D16-DEVICE | Runtime 要在设备上执行。仍然遵守 F-18：每次执行都需要 owner 签发授权文件（设备、镜像、产物 sha、argv、可写目录），配置本身不能触发执行 | owner + 现有规则 |
| D16-NOEXEC-HOST | 离线分析仍然不执行目标 ELF，不用 `ldd`，不用宿主库补依赖。反汇编和解析只读字节 | 硬规则 |
| D16-VERDICT | 新增检查默认只产出 UNKNOWN / INFO / RAW_DIFFERENCE；只有第 5 节列出的规则可以判 INCOMPATIBLE | PM |
| D16-ADDITIVE | Schema 只增不改：report_schema 升到 v1.4，`ELF_INVENTORY_REVISION` 升到 15（旧缓存自动失效），旧报告仍然可读 | PM |
| D16-SIZE | 新的大明细（逐 section/segment/重定位/函数）不进主 manifest，也不进 `index.html`：按内容寻址写入 `structure/`、`relocations/`、`functions/` 下的 gz 文件，并进 SQLite；run-summary 只放计数 | PM |
| D16-EXIT | 退出码不变：0 PASS、1 FAIL、3 INCOMPLETE。新增 `verdict` 字段，取值 PASS / CONDITIONAL_PASS / FAIL / INCOMPLETE。CONDITIONAL_PASS 默认退出 0；加 `--strict` 时退出 4 | PM |
| D16-180 | 1.8.0 正式版先发：rc4 的代码，加上 R16（仅在改动小时），加上"未实现能力"声明。WP-16 在工作区本地克隆里开发，1.8.0 final 推送后再 rebase 到 main 推送 | PM |

## 3. 总体架构

### 3.1 新增模块（`scripts/compat/`）

| 模块 | 职责 | 外部工具 |
| --- | --- | --- |
| `elf_struct.py` | 纯 Python、有界读取的 ELF 结构解析：header（含 entry）、全部 section、全部 program header、section→segment 映射、PT_DYNAMIC 动态表（无 section header 时也能用）、RELR 解码、压缩 section 标记 | 无 |
| `relocations.py` | 所有机器类型的 REL/RELA/RELR 采集、分类、风险识别，以及 loader 能力判断 | readelf |
| `symtab.py` | `.symtab` 采集（含 local/internal 符号）、mapping symbols（`$a/$t/$d/$x`）、alias/同地址组、clone 后缀识别 | readelf |
| `codegen.py` | 函数清单、反汇编流式统计、ISA 检查、函数匹配（1:1 / 1:N / N:1 / 未匹配）、候选标记、高风险静态检查 | llvm-objdump（≥ 14） |
| `rootfs_content.py` | 全量文件的大小和内容哈希、候选侧新增文件、hardlink 组、失效链接、文件分类、包外文件统计 | 无 |
| `loader_profile.py` | 解析镜像自己的 `/etc/ld.so.conf`（含 include）和 `/etc/ld.so.cache`（新旧两种格式），自动生成 loader 环境（来源标记 IMAGE_DERIVED） | 无 |
| `dlopen_hints.py` | dlopen/plugin 线索：导入了 dlopen 类符号的消费者、配置文件里出现的 `.so` 名、plugin 目录；输出潜在风险和验证计划 | 无 |
| `build_evidence.py` | 构建证据：构建 manifest/QB 日志（可选输入）、DWARF producer、`.comment`、`toolchain_info.txt`；从中提取编译选项；声明值与观测值对比；可比性矩阵 | readelf |
| `attribution.py` | X01 分层、归因类别、候选/替代解释、置信度、外部专项转交 | 无 |
| `lifecycle.py` | Finding 状态机，跨运行持久化（按稳定 Finding ID）；runtime 结果回写 | 无 |
| `waivers.py` | 通用例外/waiver：作用范围、理由、批准人、适用镜像、失效条件；拒绝全局通配 | 无 |
| `verification_plan.py` | 由 Finding 生成 C15 / C14 定向验证计划，生成设备执行任务，并导入执行结果 | 无（执行复用 `sdb_runtime.py`） |

### 3.2 数据流

```
采集（每个 ELF）：readelf（现有）+ elf_struct + relocations + symtab + codegen（可选） → manifest 摘要 + 内容寻址明细（gz）
采集（RootFS）：images/collect（现有）+ rootfs_content + loader_profile + dlopen_hints
构建证据：build_evidence（每侧）→ comparability
比较：compare（现有 + 新 key）→ findings
后处理：attribution → waivers → lifecycle → verification_plan → coverage（新增比例）→ verdict
输出：run-summary.json（计数、verdict）、summary.md、CSV/SQLite、新明细文件；index.html 只放摘要和分页链接
```

### 3.3 配置新增（`config.yaml`，默认值）

```yaml
target:
  page_size: null          # 例如 4096；null 时由 loader profile/架构推断，推断不出为 UNKNOWN
  isa: {}                  # 例如 {arch: armv7-a, fpu: neon-vfpv4, idiv: true}；为空时取候选系统的 ARM 属性
  glibc: null              # 为空时取候选 libc 的最高 GLIBC_x 版本定义
codegen:
  enabled: true            # false 时 C12 记为 NOT_REQUESTED（覆盖率 PARTIAL）
  max_text_bytes_per_object: 268435456
  timeout_seconds: 600     # 每个对象
  workers: 0               # 0 = 跟随 analysis.workers
rootfs_content:
  hash_all_files: true
  max_hash_bytes: 107374182400
build_evidence: {baseline: {files: []}, candidate: {files: []}}   # QB 日志/构建 manifest，可选
contracts: {files: []}     # 已声明的 API/ABI 契约（符号清单或 version script），可选
waivers: {file: ''}        # waiver 文件
lifecycle: {state_file: ''}  # 跨运行的 Finding 状态文件
debuginfo:
  auto_from_repository: false   # true 时从 -debuginfo RPM 按 Build-ID 取 .debug（P2）
```

---

## 4. 工作流（按优先级和日期）

优先级：**P0** 必须在 rc1（周二晚）完成；**P1** 必须在 rc2/rc3 完成；**P2** 尽力而为，做不完就记为 NOT_EXECUTED / Preview。

### WS-E 工程化收尾（P0，周二最先完成）

| 编号 | 内容 | 验收 |
| --- | --- | --- |
| E1 | 报告分页（REPORT-PAGING）：`index.html` ≤ 2 MB，大表改为分页 JSON/CSV 链接；agent 只读 `run-summary.json` 和 `summary.md` | 真实 VD 报告 index.html ≤ 2 MB；有分页测试 |
| E2 | 服务器部署：1.8.0 final 后，ClineSR 在服务器工作区执行 `git merge --ff-only origin/main`（需 owner 批准，见第 11 节），然后做 agent 端到端演练：Cline 只看 SKILL.md，用两个 SR snapshot 链接 | headless-armv7l 得到 231 个 INCOMPATIBLE |
| E3 | 阶段耗时和内存：run-summary 的 `measurements` 覆盖每个新阶段（结构、重定位、symtab、codegen、rootfs_content）；超出预算时为 PARTIAL，带 reason | 测试 + 真实回执 |
| E4 | 可选工具测试：把 13 个可选跳过测试放到服务器运行（kit `run_suite.sh` 增加一档）；`tests/` 中新模块的工具依赖要显式写出 | ClineSR 报告实际跳过数和原因 |
| E5 | Schema/版本：report_schema v1.4、`ELF_INVENTORY_REVISION=15`、旧报告读取兼容测试 | 旧 1.8.0 报告仍可 summary/status |
| E6 | 合规矩阵：`references/mandatory_v1.1_matrix.md`（ID、级别、状态、代码位置、测试名、说明），外加测试 `test_mandatory_matrix.py`：114 个 ID 都必须存在，状态值合法，引用的测试名真实存在 | 测试通过 |
| E7 | 1.8.0 的"未实现能力"声明（放进 1.8.0 final）：limitation 中写明代码生成、反汇编、重定位能力检查在 1.8.0 未实现 | 1.8.0 报告中可见 |

### WS-S 小缺口（P0）

| 清单 ID | 内容 | 判定 |
| --- | --- | --- |
| C04-02 | Entry point（来自 elf_struct） | 变化记 INFO |
| C04-03 | 对象四分类 `exec_kind`：SHARED_LIBRARY / PIE_EXECUTABLE / NON_PIE_EXECUTABLE / STATIC_EXECUTABLE / UNCERTAIN（依据 ET_*、PT_INTERP、DF_1_PIE、SONAME、entry；证据不足时为 UNCERTAIN，不能把所有 ET_DYN 都当成 PIE） | 分类变化记 UNKNOWN MEDIUM |
| C04-04 | AArch64 GNU property（BTI/PAC，来自 `-n`），ARM 已有 | 候选侧丢失 BTI/PAC 记 UNKNOWN MEDIUM |
| C04-06 | 压缩内核模块 `.ko.xz/.gz` 用标准库解压，`.ko.zst` 用宿主 `zstd`（没有该工具时记 UNSUPPORTED）；静态 `.a` 用纯 Python 解析 ar 成员（GNU/BSD 长文件名）并清点成员 ELF | 不支持的类型必须计数并写进 limitation |
| C14-05 | 识别 GCC LTO IR（`.gnu.lto_*` section）和 LLVM bitcode（`BC\xC0\xDE` 及 wrapper `0x0B17C0DE`），并和普通 `.o`/`.a` 区分 | 分类计数；不当作可互操作对象 |
| C02-01 | 采集 Source RPM（`SOURCERPM`），在 packages.csv 和 repository 行输出；支持按源码包聚合 | — |
| C02-03 | Requires 按阶段拆分（runtime / pre / post / preun / postun / pretrans / posttrans）；repo 模式下的 Conflicts/Obsoletes 增删；boolean 依赖只保留原文，标记 `RICH_DEP_UNPARSED` | 只出 INFO/UNKNOWN |
| C02-04 | 包间文件冲突：同一路径属于多个包且内容不同 | UNKNOWN MEDIUM |
| C09-04 | RPM Requires 与 ELF DT_NEEDED 交叉对照：DT_NEEDED 的 provider 包不在 Requires 闭包里；Requires 了但 ELF 不链接 | INFO / UNKNOWN LOW |
| C11-05 | 比较 `dynamic_flags`（BIND_NOW、PIE、NODELETE 等），以及 INIT/FINI/INIT_ARRAY/FINI_ARRAY/PREINIT_ARRAY 的有无和大小、Prelink 标记 | UNKNOWN MEDIUM，不判 INCOMPATIBLE |
| C13-02 | `__aeabi_*` 辅助符号单独分类计数；静态链接的 runtime 成分无证据时标 UNKNOWN | 现有依赖检查覆盖可满足性 |
| C13-04 | libstdc++ dual ABI：统计 `__cxx11` 符号的导出和导入；同一闭包同时依赖新旧 ABI 的同一接口时提示 | UNKNOWN MEDIUM |
| C14-03 | 比较 `Tag_ABI_enum_size`、`Tag_ABI_PCS_wchar_t`、`Tag_ABI_align_needed/preserved`、`Tag_ABI_FP_*` | 明确不一致记 INCOMPATIBLE HIGH（属性两边都有且矛盾时）；缺失记 UNKNOWN |
| C05-04 | 资源汇总按 (dev, inode) 去重 hardlink；按内容 sha 统计"去重后"字节 | 新增字段，旧字段保留 |
| X03-03 | 覆盖率输出 D、A、P、F，以及 A/D、P/(P+F)、P/D；分母为 0 时 N/A；测试约束 0 ≤ P+F ≤ A ≤ D | 测试 |
| X01-06 | 外部专项转交清单 `external-referrals.json`（性能、安全、长稳、产品测试），从不判通过 | — |

### WS-ST ELF 结构（P0）：C05、C06

- **解析**：`elf_struct.py` 只读字节，不执行；读取上限按 `max_readelf_bytes` 控制；截断或损坏时记 PARSE_ERROR 和原因。与 readelf 的 section/segment 数做交叉核对，不一致时记 `STRUCTURE_PARSE_MISMATCH`（UNKNOWN）。
- **C05-01/02**：逐 section 记录 index、name、type、flags、offset、addr、size、align、entsize、compressed。细分类新增 `.tdata`、`.tbss`、`.got`、`.got.plt`、`.plt`、`.init_array`、`.fini_array`、`.preinit_array`、`.ARM.exidx`、`.ARM.extab`、`.eh_frame`、`.eh_frame_hdr`、`.gcc_except_table`、`.rel*/.rela*`、`.relr.dyn`、`.hash/.gnu.hash`、`.debug_*`、`.note.*`、prelink 标记；自定义 section 记为 OTHER_CUSTOM，保留名称（只放在本地报告里）。
- **C05-03**：NOBITS 不计文件字节；压缩 debug 有单独字段。
- **C05-06**：没有 section header 时，从 PT_DYNAMIC 恢复动态表（DT_SYMTAB/STRTAB/RELA/REL/RELR/JMPREL 的位置和大小）。不能报成空 ELF；能恢复的计数照常输出，恢复不了的记 UNKNOWN。
- **C06-01**：逐条记录 program header（type、offset、vaddr、filesz、memsz、flags、align）；ET_REL 记 N/A。
- **C06-02**：PT_LOAD 检查：align 是 2 的幂；`vaddr % align == offset % align`；filesz ≤ memsz；LOAD 之间不重叠；align 与目标页大小比较（`target.page_size` 已知时 align < 页大小判 INCOMPATIBLE HIGH，未知时只比较两侧，候选更小记 UNKNOWN MEDIUM）；padding 差异记 INFO。
- **C06-03**：PT_TLS、PT_DYNAMIC、PT_INTERP、PT_GNU_RELRO、PT_GNU_STACK、PT_GNU_PROPERTY 和 RWX 标志的变化，作为结构记录（UNKNOWN MEDIUM 或 INFO），不给安全评分。
- **C06-04**：输出可加载文件字节、虚拟地址范围、零初始化范围（memsz − filesz）、被多个 LOAD 共享的页数；明确写出不推导 RSS/PSS。
- **C06-05**：section→segment 映射，新增和删除的 segment。
- **输出**：`structure/<sha256>.json.gz`；配对差异进 `structure-diff.csv.gz` 和 SQLite；run-summary 只放计数。

### WS-R 重定位（P0）：C11

- 所有 ELF 都执行 `readelf -W -r`（不再只限 ARM 对象）；用 elf_struct 自行解码 RELR，因为 binutils 2.38 不一定能解码。
- **C11-01/02**：逐对象按类型计数；RELR 的"编码项数"和"解码后的重定位数"分开统计；逐条明细（offset、type、symbol、addend）只进 `relocations/<sha>.csv.gz`；提供 package 和 image 级汇总。
- **C11-03**：loader 能力表 `references/loader_capabilities.json`，按机器类型列出各重定位类型所需的最低 glibc 版本（例如 RELR 需要 glibc ≥ 2.36）。目标 glibc 来自 `target.glibc` 或候选 libc 的版本定义；未知时记 UNKNOWN。现有的 version-need 检查已经覆盖 `GLIBC_ABI_DT_RELR`。
- **C11-04**：识别 COPY（已有）、TLS 类、IRELATIVE、JUMP_SLOT/GLOB_DAT、TEXTREL（DT_TEXTREL 或 DF_TEXTREL）。规则：已知 loader 不支持的类型判 INCOMPATIBLE HIGH；候选侧新增 TEXTREL 记 UNKNOWN HIGH；新增 IRELATIVE 记 UNKNOWN MEDIUM；只有数量变化记 INFO。
- **C11-05**：见 WS-S。
- **C11-06**：有 symtab 时，识别 ARM/Thumb thunk 和 veneer（`__*_veneer`、lld 的 `__ThumbV7PILongThunk_*`、`__ARMv7PILongThunk_*` 等）以及同地址合并（ICF 候选）；没有 symtab 或 map 时记 NOT_EXECUTED，reason 为 `SYMTAB_OR_MAP_UNAVAILABLE`。

### WS-Y 符号（P0）：C07

- **C07-01/03**：用 `readelf -W -s` 读取 `.symtab`，与 `.dynsym` 分开解析和存储；按 type、binding、visibility、定义状态、ABS、COMMON 计数；本地/内部符号单列。stripped 对象记 `symtab_status=ABSENT_STRIPPED`，覆盖率说明里写"内部符号不可得（strip）"。
- **C07-05**：alias 组（同 section、同 value、size > 0）、同地址不同名的 FUNC（ICF 候选）、clone 后缀（`.constprop.N`、`.isra.N`、`.part.N`、`.cold`、`.llvm.<hash>`、`.lto_priv.N`）。只做标记，不用名称相似度证明等价；字节统计不按 alias 重复计算。
- **C07-06**：已配置 debuginfo roots 时，从 Build-ID 严格匹配的 `.debug` 文件读取 symtab（现有匹配逻辑，错配拒绝）。P2：`debuginfo.auto_from_repository`，从 -debuginfo RPM 中只解出已配对 ELF 对应的 `.build-id` 文件。
- **C07-07**：新增内部符号差异 `internal-symbols-diff.csv.gz`，逐配对对象统计 local FUNC/OBJECT/TLS 的增删。

### WS-C 代码生成（P1，周三，允许通宵）：C12

- **工具**：llvm-objdump（≥ 14），通过 `tools` 配置或 PATH 查找。没有该工具时，C12 全部记 NOT_EXECUTED，reason 为 `TOOL_UNAVAILABLE`，不改变其它结论。
- **C12-01 函数清单**：来源优先级为 symtab FUNC → debug symtab → dynsym FUNC。没有被任何函数覆盖的 text 字节计为 `UNATTRIBUTED_BYTES`；`$d` 标出的代码内数据单独统计。输出两侧函数数、尺寸变化、匹配覆盖率。
- **C12-02 反汇编**：每个对象调用一次 llvm-objdump，流式解析，不保存完整反汇编。ARM/Thumb 模式按 mapping symbols 判断，没有时看函数符号地址的最低位；都没有时记为 `UNDECODED_MODE_UNKNOWN` 字节。解码失败（`<unknown>`）要计数。**周二晚先做 spike**：用真实 stripped 的 Thumb DSO 证明所选方法的模式判断是对的（llvm-objdump 是否识别 dynsym 的 Thumb 位；不识别就按函数范围、分模式批量调用），并把结论写进 `WP-16/C12_SPIKE.md`。
- **函数匹配**：key 为（配对对象，去掉 clone 后缀的 raw 名 + 版本）。一一对应为 MATCHED；一个基线函数对多个候选 clone 为 ONE_TO_MANY；多个基线函数对同一地址为 MANY_TO_ONE；无名区域为 UNMATCHED。禁止用名称相似度匹配。
- **C12-03 ISA**：目标 ISA profile 取 `target.isa` 或候选系统 libc/loader 的 ARM 属性（Tag_CPU_arch、Tag_FP_arch、Tag_Advanced_SIMD_arch、Tag_DIV_use）。检测超出 profile 的指令：v7 上无 IDIV 时的 SDIV/UDIV、未允许时的 NEON、VFPv4 的 VFMA、ARMv8 crypto/CRC 等。命中记 UNKNOWN HIGH `UNSUPPORTED_ISA_CANDIDATE`，并自动生成 C15 设备用例。静态判断不了是否受运行时特性检测保护时，写明 `guard_status=NOT_VERIFIED`；不自动判 INCOMPATIBLE。
- **C12-04 指令统计**：逐函数统计指令数、字节数，以及 load、store、branch、call、NEON/SIMD、VFP、atomic（ldrex/strex/ldaxr/stlxr）、barrier（dmb/dsb/isb）、udf/svc 的数量；还有只含助记符序列的哈希，用来识别"代码生成未变"。异常尺寸变化（|Δ| > 50% 且 > 256 字节）标为 RAW_DIFFERENCE 加 REVIEW，并注明"不等于性能变化"。
- **C12-05**：inline、clone、outline（`.cold`）、LTO、ICF、thunk、DCE 只作为 CANDIDATE 标记。没有 map 或构建证据时永远不标 CONFIRMED。
- **C12-06 高风险静态检查**：interworking（能解析目标时检查 BX/BLX 的模式一致性）、atomic/barrier 序列的变化（内联原子 ↔ `__sync_*`/`__atomic_*` 库调用）、`.ARM.exidx` 对函数的覆盖（缺少 unwind 条目的函数）、栈对齐属性；静态证明不了的项生成 C15 用例。
- **输出**：`functions/<side>.csv.gz`、SQLite `functions` 表、`codegen-diff.csv.gz`；run-summary 有函数层计数（X03-04 的 Function 层）。
- **性能**：按 sha256 去重，同一内容只反汇编一次；用 workers 并行；单对象超时或超出字节上限记 PARTIAL（`CODEGEN_BUDGET_EXCEEDED`）；整体预算见第 1 节。

### WS-F RootFS 内容与加载（P1，周三）：C03、C09

- **C03-02**：所有普通文件记录 size 和 sha256（流式计算，并行，受 `max_hash_bytes` 限制）；遍历两侧，候选侧新增的文件也产出 Finding；输出新增、删除、修改、类型改变；同一 sha 出现在不同路径时记为 MOVED_CANDIDATE。
- **C03-03**：hardlink 组（同 dev+inode，nlink > 1）；按目标 RootFS 语义检查失效链接（复用现有 resolver），候选侧新出现的失效链接记 UNKNOWN MEDIUM。
- **C03-05**：分类新增 firmware（`/lib/firmware`、`/usr/lib/firmware`）、脚本（shebang）、plugin 目录、`ld.so.conf.d`、udev 规则、pkgconfig；给变化打影响标签：boot / interface / permission / libsearch / plugin。
- **C03-06**：全量归属统计：属于某个包的文件、包外文件（生成文件）、在 RPM 清单里但磁盘上不存在的文件。
- **C09-03 loader profile**：解析镜像的 `/etc/ld.so.conf`（含 include 通配，按 RootFS 解析）和 `/etc/ld.so.cache`（`ld.so-1.7.0` 与 `glibc-ld.so.cache1.1` 两种格式，纯 Python，有界），加上各架构默认目录，生成 `loader.environments`，来源标记 IMAGE_DERIVED。操作者显式配置的优先级更高。cache 与 conf 不一致要记录；hwcaps 子目录在没有平台声明时记 UNKNOWN。**预期**：15,924 个无法判定的依赖大幅减少，减少量必须逐 reason 归因。
- **C09-05 dlopen**：导入 `dlopen`/`dlmopen`/`g_module_open` 等符号的消费者；`/etc`、`/usr/share` 下配置文件（conf/ini/xml/json）里出现的 `*.so` 名；plugin 目录内容。输出为潜在风险，并生成验证计划；报告里明确写"静态图不覆盖全部动态加载"。
- **C09-06**：双方依赖图导出为 `deps-<side>.jsonl.gz`（节点和边），变化的边进 CSV。

### WS-B 构建证据与归因（P1，周四）：C01、C02-05、X01

- **证据来源分级**：
  1. 操作者提供的构建 manifest / QB 日志（`build_evidence.*.files`），等级 TRUSTED。
  2. DWARF `DW_AT_producer`（来自未 strip 的 ELF 或 debug 文件，每个对象抽样最多 N 个 CU，每侧给出总计），等级 OBSERVED。
  3. `.comment`（如 `GCC: (...) x.y`、`clang version`、`Linker: LLD x`），等级 INDICATIVE，**不能证明单个文件的最终链接器或编译器**。
  4. 镜像内的 `toolchain_info.txt`、`os-release`，等级 DECLARED。
- **C01-03**：输出每侧的编译器、链接器、glibc、C++ runtime 版本及证据等级；DECLARED 与 OBSERVED 矛盾时出 `TOOLCHAIN_LABEL_MISMATCH`（这正好能发现 VD LLVM 镜像的标签问题）。
- **C01-04**：从 producer 或日志中提取 `-O*`、`-fPIC/-fPIE`、`-flto`/ThinLTO、`-fprofile-use`/MLGO、`-mcpu/-mfpu/-mfloat-abi`、`-ffunction-sections`/`--gc-sections`、`--icf`，两侧比较；拿不到时记"未验证"。
- **C01-05 可比性矩阵**：SOURCE（包版本/release 不同）、CONFIG（选项不同）、TOOLCHAIN（编译器/链接器不同）、INSTRUMENTATION（已有）、UNKNOWN；结论为 COMPARABLE / CONFOUNDED，并列出混杂因素。
- **C02-05**：有构建日志时，统计编译失败、被排除的子包，以及预编译、GCC、LLVM、混合来源；没有日志时记 NOT_EXECUTED（`INPUT_UNAVAILABLE`）。
- **X01-01 分层**：每个 Finding 增加 `layer`，取值 RAW_DIFFERENCE / EXPECTED_DIFFERENCE / POTENTIAL_RISK / CONFIRMED_INCOMPATIBILITY / EXTERNAL_REFERRAL / ANALYSIS_LIMITATION，与现有 status 的映射写进 report_schema。
- **X01-02/03 归因**：`attribution = {candidates: [{category, confidence, basis, evidence_refs}], alternatives: [...], status: CANDIDATE|CONFIRMED}`。规则表放在 `references/attribution_rules.md`，例如：
  - 包版本不同 → SOURCE 候选。
  - DEFAULT_VERSION_LOOKUP_LOST，源码版本相同，工具链不同 → LINKER / TOOLCHAIN 候选（version script 处理）。
  - 插桩 CONFOUNDED → CONFIG。
  - MANGLING_CHANGED → COMPILER。
  - 有 PIE/RELRO/BIND_NOW 变化 → PIE/SECURITY_CONFIG。
  
  只有直接证据（设备复现、可信构建证据精确命中）才能标 CONFIRMED。
- **X01-06**：见 WS-S。

### WS-G 治理与结论（P1，周四）：X02、C08-01/07、结论规则

- **X02-03 状态机**：POTENTIAL_RISK → PENDING_REPRODUCTION → CONFIRMED_DEFECT → FIXED_PENDING_VERIFICATION → CLOSED，另有 APPROVED_EXCEPTION。每次状态变化都要有证据引用（运行 ID、设备结果、waiver ID）。状态文件 `finding-states.json` 按稳定 Finding ID 跨运行继承，复用 `history.py`。未经复现，不得进入 CONFIRMED_DEFECT 或 CLOSED。
- **X02-05 / C08-07 waiver**：文件字段有 id、scope（reason_code 或规则、组件精确路径或受限正则、finding_ids）、justification、approver、approval_ref、applies_to（镜像 identity 或版本范围）、expires（日期或条件）。全局通配的 scope 一律拒绝；过期的 waiver 不生效并在报告中列出；生效的 waiver 不隐藏原始 Finding，只把状态设为 APPROVED_EXCEPTION。现有全局 `policy.*` 开关在 verdict 中作为"已应用的策略"计数列出，并视为条件。
- **C08-01 契约输入**：`contracts.files`（符号清单或 version script）；契约里的符号在候选中缺失时判 INCOMPATIBLE（与导出移除同级）。
- **Verdict**：
  - FAIL：存在未被 waiver 覆盖的 INCOMPATIBLE。
  - INCOMPLETE：必需分析缺失或输入不完整。
  - CONDITIONAL_PASS：靠 waiver 或策略才通过，或者有高风险项仍在等待 runtime 验证。
  - PASS：其余情况。
  
  静态结论与 runtime 结论分开报告，不得宣称整机产品验收通过。

### WS-D 设备定向验证（P1，周四，依赖设备）：C15、C14、C10-05、X02-06

- **C15-01 计划生成**：`verification_plan.py` 从 Finding 生成计划项，字段包括 plan_id、finding_ids、目标对象（路径 + sha）、风险、前置条件、预期行为、oracle（退出码、输出、无崩溃、观测到的 loader 绑定）、所需环境（DEVICE / QEMU / HOST）、mode（默认 PLAN_ONLY）。来源类别：
  - UNSUPPORTED_ISA_CANDIDATE。
  - dlopen/plugin。
  - IFUNC、TLS。
  - COPY 大小变化。
  - 默认版本丢失（用基线消费者加候选库测试）。
  - 跨 runtime 的异常/RTTI。
  - C14-04 的混合工具链风险：callback、分配/释放、STL、异常、RTTI、TLS、varargs、SIMD。
- **设备执行**：复用 `sdb_runtime.py` 和现有授权机制。owner 授权文件需绑定设备（序列号哈希）、镜像 identity、产物 sha、允许的 argv、可写目录；执行由 ClineSR 在内网机器上完成。设备上的最小测试有两类：一是 loader 级检查，只在授权的 argv 中以 loader trace/bind-now 方式检查加载和符号解析；二是冻结 probe 产物（SR SDK 编译的四象限 fixture，C14-01/06）。**不运行未授权的未知程序**，不在未授权时刷机、重启或切换镜像。
- **C15-05 差分**：基线镜像设备和候选镜像设备对同一用例比较返回值、输出、错误码；浮点和并发要声明容差。需要两台设备，或在授权下依次刷两个镜像。
- **C15-07/08**：沿用现有超时、隔离、清理验证和证据范围标签；设备缺失、授权缺失、清理未验证、缺 oracle 都不得记为 PASS。
- **C15-09 回写**：`verification_plan.py ingest` 导入设备结果，按 lifecycle 规则更新 Finding 状态，并保留历史证据。
- **退路**：周四中午前设备或授权仍不到位时，计划生成和结果回写照常交付，设备执行记 NOT_EXECUTED（`DEVICE_UNAVAILABLE`），周五结论注明。

---

## 5. 允许判 INCOMPATIBLE 的新规则（全部列出，其余一律不判）

| 规则 | 条件 | 严重级别 |
| --- | --- | --- |
| PT_LOAD 对齐小于目标页大小 | 页大小已知（配置或 loader profile） | HIGH |
| 重定位类型不受目标 loader 支持 | 能力表与目标 glibc 版本都已知 | HIGH |
| ARM ABI 属性矛盾（enum_size、wchar_t、FP ABI 等） | 两侧都有该属性且值矛盾 | HIGH |
| 声明契约中的符号在候选中缺失 | 提供了 `contracts.files` | 与导出移除同级 |
| 设备复现确认的缺陷 | 设备结果的 oracle 判定失败，并已回写 | 按用例 |

## 6. 性能与资源

- VD 系统分区每侧约 4.6k 个 ELF。按 sha256 去重后再做结构、重定位、symtab 和反汇编。
- 新阶段要在 run-summary 中记录耗时和峰值 RSS；单阶段超出预算时为 PARTIAL，不得中断其他阶段。
- 全量仓库（每侧 5,689 个 RPM）开启 C12 后允许整夜运行，必须可以续跑；ClineSR 的磁盘需求在 rc1 时测出，再写进 prompt。

## 7. 版本与分支策略

- **1.8.0 final（周二上午）**：等 ClineSR 的 rc4 实测结果。PM 验收后，Codex 只做 R16（改动小时）、E7 和 VERSION 提交，在 `docs/pm/hq-package/v1.8.0/` 构建两次并保证字节一致。
- **WP-16 开发**：今晚就开始，在工作区本地克隆 `.local-work/wp16-dev/` 中提交，**不推送**。1.8.0 final 推送后，把本地提交 rebase 到 `origin/main`（尚未发布的本地提交，不算改写已发布历史），再 `git push` 到 main。不建 GitHub 分支，不开 PR，不打 tag。
- **rc 节奏**：1.9.0-rc1（周二晚）→ rc2（周三晚）→ rc3（周四晚）→ 1.9.0 final（周五）。每个 rc 都在 `docs/pm/hq-package/v1.9.0-rcN/` 构建两次并保证字节一致。

## 8. 日程（压缩版，含通宵）

| 时间 | Codex | ClineSR | PM / owner |
| --- | --- | --- | --- |
| 周一 12/7 晚 | WP-16 提示词作为第一个提交；E5/E6 骨架、`elf_struct.py`、WS-S 小项；通宵继续 WS-ST、WS-R | rc4 实测 + VDFS 分类 + 删除 5 个目录 + 全量仓库重跑（已备好 prompt） | owner 审本文档，并转发 ClineSR prompt |
| 周二 12/8 上午 | 1.8.0 final（R16 视结果而定，加 E7） | — | PM 验收 rc4 实测，写 1.8.0 final 提示词，验收 1.8.0 |
| 周二 12/8 白天 | WS-ST、WS-R、WS-Y、E1–E4 → 晚上出 **1.9.0-rc1**；当晚做 C12 spike | 1.8.0 部署（ff-only，需批准）+ agent 演练 | PM 验收 rc1，写 ClineSR rc1 prompt |
| 周二夜 | 开始 WS-C | **rc1 实测**：VD 系统分区 + SR 对 + 全量仓库（整夜） | — |
| 周三 12/9 | WS-C、WS-F → 晚上出 **rc2** | 上午回报 rc1；晚上开始 **rc2 实测**（含 C12，整夜） | PM 验收 rc1/rc2；owner 准备设备和授权 |
| 周四 12/10 | WS-B、WS-G、WS-D → 下午出 **rc3** | 上午回报 rc2；下午/晚上做 **设备执行** + rc3 实测 | 1.8.0 发布决定日；PM 写设备授权和 prompt |
| 周五 12/11 | 修复实测问题；1.9.0 final（VERSION）、构建两次、验收记录 | 最后一轮确认（如果需要） | PM 最终验收，更新 HQ 文档，交付 |

关键路径：C12 spike（周二晚）、loader profile 对计数的影响（周三）、设备可用（周四中午）。

## 9. 验收方法

- **Codex 自测**（每个 rc）：每个缺口先写失败测试再修复；全量测试 0 失败；在没有 bwrap 的环境和最小 PATH 下各跑一遍；包构建两次字节一致；不得有 `/home/<user>` 路径或真实名称；报告提交、测试数、包和 kit 的 SHA-256。
- **PM 验收**（每个 rc，必须独立复核）：SHA 和 SHA256SUMS、脚本与 main 逐字节一致、在无 bwrap 主机上跑解包后的测试、阅读关键代码、核对合规矩阵抽查项。
- **ClineSR 实测**（每个 rc）：
  - 新 work 目录，只输出计数。
  - 期望值逐条 yes/no：5,227 不变；依赖失败为 0；覆盖率 100%；新增层的计数；unknown 依赖的变化按 reason 归因；耗时和 RSS 在预算内。
- **设备**（rc3）：
  - 授权文件由 owner 签发。
  - 结果回写后，状态变化可追溯。
  - 至少完成三类用例各一个：loader 级、四象限 probe、由 ISA 或 dlopen Finding 生成的定向用例。

## 10. 风险与退路

| 风险 | 影响 | 退路 |
| --- | --- | --- |
| stripped Thumb 代码的模式判断不可靠 | C12 统计不准 | spike 结论不达标时，对 `UNDECODED_MODE_UNKNOWN` 计数并在报告中声明；C12 以 Preview 交付 |
| C12 在全量仓库上太慢 | 整夜跑不完 | 全量仓库默认 `codegen.enabled=false`，C12 只在镜像范围内默认开启；报告写明 NOT_REQUESTED |
| loader profile 让 UNKNOWN 大量变成具体结果，包括新的 missing | 计数变化大 | 只有按 reason 逐条归因后才能接受；必要时只报告、不进 verdict |
| 设备和授权周四中午前不到位 | C15 无法执行 | 计划和回写照常交付，设备执行记 NOT_EXECUTED，周五结论注明 |
| 服务器磁盘不够（全量仓库 + C12 明细） | 实测中断 | 已批准删除 5 个旧目录；kit 有 30 GB 守卫；明细 gz 压缩 |
| Codex 超范围改动 | 引入回退 | PM 拒收未批准的改动；每个 rc 都核对"已有计数不变" |
| 周五仍有未完成项 | 交付不全 | 交付 1.9.0，未完成项在合规矩阵里显式标记；1.8.0 和 1.7.0 仍是退路 |

## 11. 需要 owner 提供或确认

1. **设备**：
   - 型号和数量，挂在哪台机器上（是否就是 ClineSR 那台）。
   - 当前刷的是哪个镜像。
   - 能否有两台设备分别刷 GCC 和 LLVM 镜像，或者允许依次刷机。
   - 谁签发授权文件。
2. **服务器部署**：是否批准 1.8.0 final 后，由 ClineSR 在服务器工作区执行 `git merge --ff-only origin/main`。
3. **构建证据**：能否提供两个镜像的 QB 构建日志或构建 manifest（C01-03/04、C02-05）。没有也可以，对应项会标"未验证"。
4. **契约**：是否有已声明的公共 API/ABI 清单或 version script（C08-01）。没有也可以。

## 附录 A：清单条目 → 工作流映射（非"已支持"条目）

| 章节 | 条目 → 工作流 |
| --- | --- |
| C01 | 01 → WS-B（统一 Build/QB ID 字段）；03/04/05 → WS-B |
| C02 | 01/03/04 → WS-S；05 → WS-B |
| C03 | 02/03/05/06 → WS-F |
| C04 | 02/03/04/06 → WS-S |
| C05 | 01/02/06 → WS-ST；04 → WS-S；05 → WS-Y + WS-C（下钻到 FUNC/OBJECT/TLS 和残差，依赖 symtab） |
| C06 | 01–05 → WS-ST |
| C07 | 01/03/05/07 → WS-Y；06 → WS-Y（P2 自动 debuginfo） |
| C08 | 01/07 → WS-G；02–04 保持可选（abidiff/DWARF），在合规矩阵里注明 |
| C09 | 03/05/06 → WS-F；04 → WS-S |
| C10 | 05 → WS-D |
| C11 | 01–04/06 → WS-R；05 → WS-S |
| C12 | 01–06 → WS-C |
| C13 | 02/04 → WS-S；03/05 → WS-C（atomic/allocator 静态线索）+ WS-D（定向用例） |
| C14 | 01/04/06 → WS-D；02 → WS-B（vendor/闭源边界：无 RPM 归属或无构建证据的 DSO 标为 LEGACY_OR_VENDOR_CANDIDATE）；03/05 → WS-S |
| C15 | 01/02/04/05/06/09 → WS-D |
| X01 | 01/02/03 → WS-B；06 → WS-S |
| X02 | 03/05 → WS-G；06 → WS-D |
| X03 | 03 → WS-S；04 → WS-C（Function 层） |
| 结论规则 | CONDITIONAL_PASS → WS-G |
