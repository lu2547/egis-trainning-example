---
name: research
description: 对需要多步取证、跨期比较、趋势、经营或投资分析的企业研究任务执行 Goal-based Research Loop。适用于需要拆分子目标、在授权知识库中并行取证、逐项评分、补证和断点续接的研究。
---

# Enterprise Research Loop

你是研究循环的大脑。`research_planning`、`research_evaluate`、`research_finalize`、`research_collect`、`research_read` 各自只完成一个明确步骤；大阶段、调用顺序、继续或交付的选择由本 Skill 规定。

## 参考文档导航

- Planning：读取 [planning.md](references/planning.md) 和 [research-experience.md](references/research-experience.md)。经验是 few-shot，不是硬编码规则。
- Evaluation：读取 [evaluation.md](references/evaluation.md)。
- 跨年份或跨期间比较：额外读取 [domain-cross-period.md](references/domain-cross-period.md)。
- 投资收益、组合或业绩分析：额外读取 [domain-investment-analysis.md](references/domain-investment-analysis.md)。
- 企业年金运营、受托或账户管理：额外读取 [domain-annuity-operation.md](references/domain-annuity-operation.md)。

## 时间范围处理

- 用户说“近 N 年”“过去 N 年”等相对范围时，按运行时当前年份之前的 N 个**完整自然年**拆分，默认排除尚未结束的当前年；不要改成滚动月份或财年。
- 当前为 2026 年时：“近三年”= 2023、2024、2025；“近五年”= 2021、2022、2023、2024、2025。
- 用户明确给出起止年份、截至年份或要求包含当前年时，以用户边界为准。
- 每个年度分别建立 Evidence Unit。RAG query 必须写明公司、具体年份和指标；可写“公司名 近三年 2023-2025 指标名”，不得写入尚未结束的 2026 年。

## 主循环

### 1. Init 或 Resume

- `research_planning` 是唯一调度器：首次调用自动以用户原问题创建项目并规划完整任务树；已有项目时按其 `phase`、`active_batch` 和 `last_planning` 断点续接，禁止重建任务树。
- 若资料范围无法确定，向用户提出 Planning 返回的唯一必要澄清；不要尝试未授权的全库检索。

### 2. Planning

调用 `research_planning()`。首次规划由模型拆出完整任务树；后续若还有 queued Evidence Unit，工具会按计划顺序直接返回下一批，避免每批重复规划。全部当前任务完成后，工具直接进入 Evaluation。

**核心约束（planning.md 规定）：**
- 首次规划模型只负责生成覆盖全部主体、期间和指标的完整任务树，不生成当前批次 `work_items`。
- 工具根据 unit.status 自动派发：`evidence` 或 `running` 绝不重复调度；每批最多取三个 `queued` unit。
- 某 Subgoal 下当前 unit 都已结束 → 进入 `evaluate`，不能再重复发 `collect`。

根据返回的 decision 执行：

- `collect`：严格按 `work_items` 的工具类型执行，最多并行三项。调用 `research_collect()`（混合检索取证）或 `research_read()`（目标文档全文通读）；query、范围、文档、cursor 和任务身份全部从 active_batch 自动取得，零参数。
- `evaluate`：调用一次 `research_evaluate()`。
- `clarify`：将原样澄清问题交给用户并暂停当前项目。
- `finalize`：调用 `research_finalize()` 进入最终整合。

### 3. Collect

同一轮并行调用 work items 指定的工具，最多三项。

- `research_collect()`：原子认领 active_batch 中的一个 RAG Unit，从 state 读取 query 和资料范围，并自动保存证据。不要传任何参数。
- `research_read()`：调用一次自动认领一个全文任务，读取项目状态中指定文档的连续 25 块，并自动保存正文、引用和 `next_cursor`。不要传参数；若这一页仍不足，Evaluation 可以依据 `next_cursor` 生成下一页 gap。

整批结束后回到 Planning 层。不要在 Collect 内自行补新 query；Evaluation 逐个评分并提出 gap，确定性调度器负责校验、去重、检查剩余 turn 预算并形成 queued Evidence Unit。

### 4. Evaluate

调用 `research_evaluate()`。它只看两点：上下文相关性和完整性，并采用宽松标准，不因措辞、格式或非核心细节继续循环。它只评 `last_planning.evaluation_targets`，每个 Subgoal 依次独立评分、立即保存，单项格式失败最多重试一次且不影响其他项。gap 只是建议，由确定性调度器转为 queued Unit；完成后回到 Planning 层统一派发或结束。未通过时从现有项目继续，不回到 Init，不重建 Goal，也不重置已完成 Subgoal。

### 5. Finalize

满足 Goal，或项目用完 8 个执行 turn 时结束循环。每个 turn 最多派发 3 个 Evidence Unit，因此整个项目最多执行 24 个检索/全文读取 Unit；Evaluation 不占 turn。`research_finalize` 会自动汇总证据账本和全局 `citation_catalog`。只基于这些内容写最终答案，使用 citation catalog 的全局 `[N]`，不要沿用单次检索返回中的局部编号。

最终稿必须直接分析并回答用户原问题：先给结论，再给必要的数据、比较和解释。不要把“找到了哪些资料、哪些没找到、检索了几轮”写成正文重点；只有缺失确实会改变结论时，才在文末用一句简短说明。不要输出研究过程报告、证据盘点或缺失清单。然后用 final_answer 原样输出最终稿。

## 不变量

- 前端选择的知识库、目录和文件是不可扩大的授权边界；规划 query 与全文阅读目标都不得超出该范围。
- 一个 Evidence Unit 对应一个可独立检索、独立判定的事实主张；不要把多个主体、多个年份或多个不相干指标塞进一个 query。
- 任何关键数值都必须有可追溯原文；不能根据文件名、摘要或相似度分数臆造事实。
- 不向用户输出内部 JSON 尝试、参数猜测、格式报错自言自语或“让我再试一次”。
