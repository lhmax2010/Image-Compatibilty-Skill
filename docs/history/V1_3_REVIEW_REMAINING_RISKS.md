> Historical record; not current release acceptance. See [history index](README.md).

# PR #2 整改剩余风险

本轮交付为代码整改、合成回归及小型证据；PM 已授权提交和正常推送到 Draft PR #2。真实增强报告保持原样，尚未迁移，不能将历史报告宣称为整改后报告。不合并、不重写已有提交。

## 真实报告需要后续派生重建

现有增强器只有 build/serve，没有经过校验的增量更新入口。不是只修改 133702 个标签即可：需要同步 differences 的列和 JSON、pair/package 汇总及嵌套 gcc/llvm 汇总、group_counts/group_package_counts 与 group summary、证据存在性缓存、全部相关 CSV、overview、HTML/JS 和验证记录。直接编辑 SQLite 会使其他产物过期；本轮不增加未经要求的迁移工具。

因此建议在明确授权后，用修正代码对原 Phase4 报告构建**新的独立派生目录**，保留旧报告与证据。此操作只读取原报告，不做 Tizen Static、ELF/RPM 采集或目标执行。历史成本为约 38 分 43.5 秒生成、350.01 MiB 峰值 RSS、6.578 GiB 输出，另有 27.758 秒导航索引修复；新运行可能因 I/O、额外字段和缓存不同而变化，不能承诺相同成本。授权前未执行。

新派生报告必须再次核对 898342 Finding 的 ID/状态/载荷、855522 Linking 全量成员、11111 unassigned、722/736 Package 及原包评估，并核对每个分类前后行数守恒。当前只读审计已经确认旧索引计数和 133702 条尺寸记录的分类，不等于新报告生成验收。

## 语义与覆盖限制

- CODE_SIZE_CHANGED、DATA_SIZE_CHANGED 和潜在 ABI 属性计数是报告观察。兼容性状态仍来自原始 Finding；不能由代码大小或标签推导兼容/不兼容。
- 完整角色包计数采用保守门槛：任一必要角色 ownership 不完整时，四个完整计数均 UNKNOWN，单独显示 observed 计数。它可能低估“可确认完整”的覆盖范围，但不会把局部观察提升为完整。
- 角色之间可重叠；不同 Image 的同名 Package 是不同身份。旧 affected_package_count 保留并集语义并明确废弃，外部消费者应迁移到新字段。
- 合法路径只说明记录的 Image/路径规范，不能证明该 ELF 已执行或 loader 环境完整。缺失/异常路径保留在原载荷中。
- 本轮复用已有 HTML/API 安全回归并执行 JS 语法检查，未在真实 6 GiB 报告上进行新的 Chromium 端到端验证。历史浏览器证据不冒充本轮新证据。
- 5 个可选真实编译器/libabigail 集成仍跳过；原因见回归文档。缺 SDK、debug、loader、硬件与运行时证据继续 UNKNOWN。

独立审查结论请求：代码整改已进入 Draft PR 交付流程，等待第二轮审查；真实派生报告迁移仍需单独授权，本次未执行。
