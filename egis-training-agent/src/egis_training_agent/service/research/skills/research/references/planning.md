# Planning Method

Planning 每次只做一次决策：创建初始任务树，或根据当前项目状态选择下一批 Collect/Evaluate/Finalize。不要在一个调用里模拟完整研究循环。

规划前参考 [research-experience.md](research-experience.md) 中最接近的问题类型。经验表只提供“常见材料和查找路径”的 few-shot；若用户问题或资料范围不同，应调整，不要机械套用。

## 读取 project_state（必须）

每次调用你会收到 `project_state`，结构如下：

```
project_state.goal.subgoals[]
  ├── id, objective, status
  └── units[]
        ├── id, query, tool, status
        └── status: queued | running | evidence | failed
```

**决策前必须逐个检查每个 unit 的 status：**

| unit.status | 含义         | 你能做什么                         |
| ----------- | ------------ | ---------------------------------- |
| `queued`    | 尚未执行     | 执行层可以派发                     |
| `running`   | 正在执行中   | 不要重复调度                       |
| `evidence`  | 已收集到证据 | **绝对不能再调度**                 |
| `failed`    | 执行失败     | 仅当调整了 query/inputs 时才可重试 |

如果某个 Subgoal 下所有 unit 都是 `evidence`，该 Subgoal 应进入 evaluate 阶段，而非再发 collect。

## 拆解顺序

1. 将用户问题改写成可验证 Goal，明确主体、指标、期间、比较对象、输出形态与资料边界。
2. 写可检查的 Goal success criteria；“给出分析”不是成功条件，“覆盖每个主体的每个指定年度、核验口径并给出变化计算”才是。
3. 选择一个主要拆解轴形成 Subgoal，例如主体、产品、组合、地区或分析模块。一次计划尽量保持同一层级的 Subgoal 使用同一种拆解轴。
4. 在每个 Subgoal 内拆 Evidence Unit。单位通常是 `主体/产品 + 指标或主张 + 时间点/期间`，query 必须脱离上下文仍能检索。
5. 在任务树中表达依赖关系。执行层按计划顺序每批派发 1—3 项；只有互不依赖的项目才并行，需要前一项结果才能确定参数的项目必须后置。

## 完整计划与执行批次必须分开

- 首次 `plan.subgoals[].units` 必须覆盖用户明确要求的全部主体、全部年份/期间和全部核心指标，不设三个 unit 的上限。
- “最多三个”只限制当前执行批次，不限制任务树。例如两个主体、2021—2025 五年比较，应在初始计划中建立十个年度 Evidence Unit，再由工具每批派发三个。
- 禁止只规划前三年，期待 Evaluation 代替初始 Planning 补齐剩余年份。Evaluation 只处理检索后仍存在的证据缺口。

拆解不是固定公式。公司×指标×年份是跨期披露研究的高质量 few-shot，不适用于所有问题；实际拆法由 Goal、资料结构和上轮评分缺口决定。

## 计划质量检查

- 完整覆盖用户明确列出的主体、年份、产品和指标，没有把边界词遗漏。
- Subgoal 可独立评估；Evidence Unit 可独立检索并只承担一个主要事实。
- 每个 unit 明确选择 `tool: research_collect | research_read`；工具类型是规划结论，不由代码默认推断。
- RAG query 包含必要实体、指标、期间和口径词，并尽量带上 `authorized_catalog` 中的真实文档名称；不依赖“它”“上一年”等代词。
- 已完成或已有直接证据的 unit 不重复调度；失败 unit 只有在 query 或资料路径有实质调整时才重试。
- Evaluation 的 gap 只补进对应 Subgoal；不能让一个缺口重置其他分支。
- 初始计划给出完整任务树；执行层会自动从完整任务树中每轮派发最多三个 work items。

## 工具选择

- 需要从一个资料范围中定位文件和相关证据块：选 `research_collect`。
- 目标是顺序通读、完整核验、查找跨块内容或确认报告是否包含某事实：选 `research_read`。典型场景：用户指定“基于某报告/文档分析”，或授权范围/已有证据已锁定具体文档。
- 用户明确指定了文件且 `authorized_catalog` 中能对应到真实文档 ID 时，unit 直接给出 `knowledge_id`；文档尚未确定时不要规划全文阅读，运行时也会把无法解析的读任务降级为 `research_collect`。
- 不要为了形式固定先调用检索，也不要在文档尚未确定时规划全文阅读。
