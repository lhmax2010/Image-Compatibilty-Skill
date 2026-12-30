# 设计稿：比较目标（Comparison Goal）

- 状态：第二版，作为储备，暂不实现。owner 于 2026-12-29 定下第 13 节的四项后，又决定完整版先不做（避免技能过于复杂），等出现发布门禁或 CI 的实际需求时再启用。本轮只做轻量版：在报告首屏把结果分为"已证明会失败 / 无法判断 / 已检查无问题"三类
- 基于：GitHub main eb3018f（1.12.0-dev），以及本地 WP-23（77d05ae）
- 修订：第二版采纳了 Codex 评审的 6 条意见：
  - 收紧"静态加载通过"的条件；
  - 明确保谁的兼容性；
  - 必需项绑定到具体检查；
  - 写清退出码的优先级；
  - 写准源码迁移和系统迁移的承诺；
  - 拆分回归验收和目标验收。

  第一阶段收窄为只交付显式的 `BINARY_REPLACEMENT`。

## 1. 要解决的问题

工具现在能报告导出删除、依赖是否满足、检查覆盖率，但不能直接回答"能不能换"。

以 SR 为例，报告给出的是 573 个不兼容、91 个确认风险、覆盖率 PARTIAL、退出码 3。读的人得自己判断：
- 自己关心的是旧程序能不能直接跑，还是重新编译能不能过；
- 573 条里哪些会影响自己；
- 缺了的证据是否要紧。

不同的人问"兼容吗"，可能在问三件事：

| 问题 | 名称 |
|---|---|
| 旧二进制不重编译，能否在新镜像上加载和运行 | 二进制替换 |
| 旧源码改用新 SDK，能否编译和链接成功 | 源码迁移 |
| 整套系统换成新镜像，服务、升级和数据是否照常 | 系统迁移 |

镜像也不一定是 GCC 对 LLVM，可以是 -O2 对 -Os、换内核编译器，或者只换 libc。

## 2. 设计要点

新增输入字段 `goal`，和现有字段的关系如下：

| 字段 | 作用 | 例子 |
|---|---|---|
| `goal`（新增） | 要回答哪个问题，以及承诺什么 | `BINARY_REPLACEMENT` |
| `objective`（已有） | 跑哪一组检查 | `STATIC_REPORT` |
| `changes`（WP-21 已有） | 声明变了什么，只用来调整报告的重点 | `compiler`、`libc` |

**原则：**
1. **目标验收是在现有结果上加的一层。** 不改变任何 Finding 的 ID、状态、原因码或严重度。
2. **不写 `goal` 时，行为完全不变。** 包括退出码和 CI 门禁。
3. **必需检查由目标和实际输入决定，不由 `changes` 决定。** 例如镜像里有 C++ 运行库，就一定检查 C++ 边界。用户漏填 `changes: [cxx_runtime]`，也不会跳过这项检查。`changes` 只影响报告首屏先展示什么。
4. **必需项必须绑定到具体检查和证据。** 某项检查没做，结论不能是"通过"。

## 3. 三个目标及承诺

### 3.1 BINARY_REPLACEMENT（二进制替换）：第一阶段交付

**承诺分两级：**
- **静态加载通过**：关键消费者在 candidate 上，按镜像自己的加载器配置，能解析到唯一的提供者，ABI 身份一致，所需的带版本符号都在。
- **运行通过**：还要在设备上实际运行过（第二阶段）。

首屏要写清楚达到了哪一级，例如"静态加载检查通过，运行未验证"。

**保谁的兼容性**，由 `contract_scope` 决定：

| 取值 | 含义 | 导出删除怎么算 |
|---|---|---|
| `IN_IMAGE`（镜像内） | 只保证镜像里自带的程序 | 有镜像内消费者用到的删除，阻断通过；没人用的不阻断 |
| `PUBLIC_ABI`（公开 ABI） | 还要保证镜像外基于 SDK 构建的程序 | 公开 ABI 里的删除一律阻断，不管镜像里有没有人用；私有导出的删除进入评审 |

`PUBLIC_ABI` 需要一份公开 ABI 的定义：
- 来源可以是 baseline 的 SDK（头文件加库），也可以是经过审核的公开 ABI 清单；
- 没有这份定义时，"外部契约"这项必需检查记为 `MISSING_INPUT`，结论为 `INCOMPLETE`；
- 不能拿"镜像里没人用"来代替公开 ABI 的判断。

### 3.2 SOURCE_MIGRATION（源码迁移）：后续阶段

**承诺：** 指定的源码在 candidate 的 SDK 上能编译、能链接成功。行为是否一致是另一项验证，要靠运行。

**现状：** 现在的工作流入口只支持 static 模式，提供了 SDK 也不会触发编译和链接。要先把已有的 SDK 编译矩阵接进工作流。在那之前，这个目标在 `plan` 阶段就返回 `UNSUPPORTED`。

### 3.3 SYSTEM_MIGRATION（系统迁移）：后续阶段

**承诺：** 按服务行为、升级和数据迁移的结果来验收。配置和内核选项可以不同，只要差异经过验证。

**现状：** 这些证据要靠设备上的启动、服务和升级测试。在用例定义好之前，只输出"缺哪些证据"，不给出 `ACCEPTABLE`。

## 4. 证据等级

| 等级 | 含义 |
|---|---|
| `OBSERVED` | 在镜像里看到了，例如库文件存在、SONAME 相同 |
| `AVAILABLE_SET` | 镜像里某处能找到满足依赖的库和符号，但不知道加载器实际会选哪一个 |
| `LOADER_RESOLVED` | 按镜像自己的加载器配置（解释器、搜索路径、ld.so.cache）解析到唯一的提供者，ABI 身份一致，符号版本满足 |
| `TARGET_VERIFIED` | 在设备上实际运行验证过，并且在 baseline 上做过对照运行 |

- "静态加载通过"要求关键消费者达到 `LOADER_RESOLVED`。只到 `AVAILABLE_SET` 时，结论最多是 `INCOMPLETE`。
- 加载器模型现在只支持 glibc。遇到其他 libc 时，相关必需项记为 `UNSUPPORTED`，结论保持 `INCOMPLETE`。

采集时已经会从镜像读出加载器配置（`collect_loader_profile`），第一阶段要确认它能按消费者给出解析结果。如果做不到，就需要补上。

## 5. 必需检查

每项检查有一个稳定的 ID。结果按"检查 × 对象"记录，每条包括：
- 检查 ID；
- 被验证的对象：消费者路径或接口；
- 结果：`PASS`、`FAIL`、`NOT_VERIFIED`、`MISSING_INPUT` 或 `UNSUPPORTED`；
- 证据引用；
- 缺失原因码。

一项检查"跑完了"（现在 `checks` 里的 COMPLETE），不等于每个对象都通过。

### 5.1 BINARY_REPLACEMENT 的必需检查（第一阶段）

| 检查 ID | 内容 | 现有基础 |
|---|---|---|
| `BR.INVENTORY` | 文件和路径清单齐全，采集器全部成功，没有读不出的 ELF | `path_inventory`、`collectors`、`ELF_HEADER_UNREADABLE` |
| `BR.CONSUMERS` | `key_consumers` 在两侧都解析到唯一的对象；选不到或有歧义，就不能通过 | 新增；依赖 WP-23 的统一配对 |
| `BR.EXPORTS` | 关键消费者用到的导出、版本和默认版本仍然存在 | `EXPORT_REMOVED`、`DEFAULT_VERSION_LOOKUP_LOST` 等 |
| `BR.CONTRACT` | 按 `contract_scope` 检查外部契约，也就是公开 ABI 的删除 | 新增；需要公开 ABI 的定义 |
| `BR.LOADER` | 关键消费者达到 `LOADER_RESOLVED` | `loader_resolution`、加载器配置；需要确认能按消费者给出结果 |
| `BR.ELF_ABI` | ELF 头、ARM EABI 和浮点 ABI 一致；可执行类型和解释器没有变坏 | `elf` 维度、WP-23 的 ABI 身份、`elf_kind` |
| `BR.LOADER_CAPS` | 加载器支持新出现的重定位类型、RELR 等 | `relocation_inventory`、加载器能力表 |
| `BR.DATA` | 数据对象的大小、TLS、COPY 重定位没有出问题 | `DATA_SIZE_INCREASED` 等 |
| `BR.CXX` | 镜像里有 C++ 运行库时，检查 C++ 边界、unwinder 和嵌入的运行库 | `cxx_boundary`、`unwinder`、WP-23 的嵌入运行库观察 |
| `BR.RUN` | 第二阶段：关键消费者在 candidate 上运行通过，并且在 baseline 上做过对照 | verification plan 和 SDB 流程 |

以下检查只作参考，影响报告内容，但不阻断：
- hardening 回退、DT_HASH、prelink、section 变化、build-id；
- 类型布局（DWARF，需要 debuginfo）。

`key_consumers` 不填时，默认把镜像里所有可执行程序都当作关键消费者。这样 `BR.LOADER` 会覆盖全部程序，耗时更长。

## 6. 目标结论

| 结论 | 条件 |
|---|---|
| `ACCEPTABLE` | 所有必需检查都是 PASS，达到要求的证据等级 |
| `NOT_ACCEPTABLE` | 有必需检查是 FAIL，而且没有被有效的豁免覆盖 |
| `NEEDS_REVIEW` | 没有 FAIL，但有需要人看的项，例如私有导出的删除 |
| `INCOMPLETE` | 有必需检查是 `NOT_VERIFIED`、`MISSING_INPUT` 或 `UNSUPPORTED` |

**同时出现时的优先级：** 有 FAIL 就是 `NOT_ACCEPTABLE`，因为已经证明的失败不会因为别处证据不全而消失。缺的证据仍然全部列出。

**豁免：** 现有规则不变，豁免不会改变 Finding。计算结论时，会把在有效期内、范围匹配的豁免算进去。报告里分别写出豁免前和豁免后的结果。

## 7. 退出码

不写 `goal` 时，规则完全不变：0 通过，1 不兼容或门禁失败，2 输入或配置错误，3 未完成。

写了 `goal` 时，按下面的顺序取第一个成立的：

1. 输入或配置错误，包括 `goal` 和 `objective` 不匹配：**2**
2. 执行失败或报告没有生成：**3**
3. `goal_verdict` 是 `INCOMPLETE`：**3**
4. `goal_verdict` 是 `NOT_ACCEPTABLE`：**1**
5. `goal_verdict` 是 `NEEDS_REVIEW`：默认 **1**，可以配置为 0
6. 现有的 CI 或资源门禁失败，例如体积超出预算：**1**
7. 否则：**0**

**`goal` 和 `objective` 的组合：** `BINARY_REPLACEMENT` 要求 `objective: STATIC_REPORT`。不写 `objective` 时自动补上，写了别的就在 `plan` 阶段报输入错误。

## 8. plan 命令

`plan` 在开始分析前给出：
1. 目标、承诺的证据等级，以及 `contract_scope`；
2. 必需检查的清单，以及每项缺哪些输入，例如没有公开 ABI 定义、没有设备授权；
3. `key_consumers` 在两侧解析到的对象；选不到或有歧义的会单独列出；
4. 结论的上限。例如："没有公开 ABI 定义，`PUBLIC_ABI` 范围下结论最多是 INCOMPLETE。"

`plan` 推荐使用 `BINARY_REPLACEMENT`，但不会替用户自动打开。

## 9. 报告首屏

```
目标：二进制替换（BINARY_REPLACEMENT）  范围：PUBLIC_ABI  要求等级：LOADER_RESOLVED
结论：NOT_ACCEPTABLE
  已证明失败：BR.EXPORTS 12 个消费者，BR.CONTRACT 公开 ABI 删除 40 个
  无法判断：BR.LOADER 3 个消费者的提供者有歧义
  静态加载检查通过的消费者：1,204 / 1,219；运行未验证
声明的变更：compiler, linker
```

下面依次是：失败项、无法判断项（以及要补什么输入）、需评审项、参考观察项。

## 10. 范围外

- 跨 libc：加载器模型只支持 glibc，其他 libc 标为 `UNSUPPORTED`。
- 非 RPM 系统（Debian、Alpine）：ELF 层可以复用，包和系统层要另外采集。
- 源码迁移和系统迁移：见第 3 节，后续阶段做。

## 11. 分期

| 阶段 | 内容 | 前置 |
|---|---|---|
| 1 | `BINARY_REPLACEMENT`，做到 `LOADER_RESOLVED`：`goal`、`contract_scope`、`key_consumers`、必需检查 ID、`goal_verdict`、退出码、`plan` 展开、报告首屏 | WP-23 推送并在内网验证 |
| 2 | `BR.RUN`：关键消费者在设备上运行，baseline 对照作为必需项 | 设备授权流程（已有） |
| 3 | `SOURCE_MIGRATION`：先把 SDK 编译和链接接进工作流 | SDK 输入 |
| 4 | `SYSTEM_MIGRATION`：服务、升级、数据迁移的用例 | 设备、用例定义 |

## 12. 第一阶段的验收

**回归部分**：确认新功能没有改动旧行为。
- 不写 `goal` 的旧配置：确定性产物逐字节不变。回执里的运行 ID、耗时等不在比较范围内。
- SR 重放：原有 Finding 解码后全部一致。

**目标验收部分**：每种情形都用人工构造的数据测，不能拿 573/91 当正确答案。
- 库存在，但加载器解析不到，或解析有歧义，结论为 `INCOMPLETE`；
- 公开 ABI 里有删除，但镜像里没人用：`PUBLIC_ABI` 下为 `NOT_ACCEPTABLE`，`IN_IMAGE` 下不阻断；
- 私有导出删除：`NEEDS_REVIEW`；
- `key_consumers` 选不到或有歧义：`INCOMPLETE`；
- 已经证明有失败，同时还缺证据：`NOT_ACCEPTABLE`，并列出缺的证据；
- 非 glibc 加载器：`UNSUPPORTED`，结论为 `INCOMPLETE`；
- `goal` 和 `objective` 不匹配：退出码 2；
- 全部满足：`ACCEPTABLE`，退出码 0。

**真实数据部分**：用 SR 和 VD 的数据各跑一次，只看结论是否合理、能否说清理由，不和旧统计逐条对数。

## 13. owner 决定（2026-12-29）

1. **`contract_scope` 默认为 `IN_IMAGE`。** 报告首屏写明"未检查外部契约"。`PUBLIC_ABI` 在第一阶段也要实现，但只接受用户提供的、经过审核的公开 ABI 清单文件。从 SDK 自动提取放到后续阶段。
2. **`key_consumers` 不填时，默认为镜像里的所有可执行程序。**
3. **`NEEDS_REVIEW` 的退出码默认为 1**，可以配置为 0。
4. **第一阶段放进 1.12**，排在 WP-23 和 assembled 修复之后，编号 WP-24。
