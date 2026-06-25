# -*- coding: utf-8 -*-
"""
第02课 · 智能体与工具协同  题库（50题）
单选 25 + 多选 15 + 判断 10
紧扣"军师+装备"类比、工具是代码工程、Function Calling、ReAct、多工具编排、避坑。
"""
import os
import sys
sys.path.append(os.path.dirname(__file__))
from _xlsx_common import build_workbook

CAT = "AI培训/初级/第02课-智能体与工具协同"


# ===================== 单选题 25 =====================
SINGLE = [
    {
        "stem": "下列哪一项最准确地描述了 Agent（智能体）？",
        "options": [
            ("一段写好的固定流程脚本", False),
            ("能感知输入、自主决策并调用工具去完成任务的程序", True),
            ("一种新的数据库系统", False),
            ("一种比大模型更大的模型", False),
        ],
        "analysis": "Agent = 大模型大脑 + 工具手脚 + 记忆 + 自主决策，能完成任务而不只是聊天。",
        "knowledge": "Agent 定义", "difficulty": "容易",
    },
    {
        "stem": "课程中用 \u201C军师 + 装备\u201D 类比 Agent，其中 \u201C军师\u201D 指的是：",
        "options": [
            ("工具（Tools）", False),
            ("大模型（LLM）", True),
            ("数据库", False),
            ("前端界面", False),
        ],
        "analysis": "军师 = 大模型，只会动嘴出主意；装备 = 工具，能真正做事。",
        "knowledge": "军师装备类比", "difficulty": "容易",
    },
    {
        "stem": "在 \u201C军师 + 装备\u201D 类比中，\u201C装备 / 技能卡\u201D 指的是：",
        "options": [
            ("数据库表", False),
            ("工具（Tools）", True),
            ("Prompt 模板", False),
            ("员工手册", False),
        ],
        "analysis": "装备/技能卡=工具，让只会动嘴的大模型真正能查、能算、能下单。",
        "knowledge": "工具定义", "difficulty": "容易",
    },
    {
        "stem": "下列对 \u201C工具\u201D 本质的描述，最准确的是：",
        "options": [
            ("工具是大模型自带的能力", False),
            ("工具是程序员把已有代码包装成大模型听得懂的 \u201C技能卡\u201D", True),
            ("工具是一种新的硬件设备", False),
            ("工具就是搜索引擎", False),
        ],
        "analysis": "工具本质是代码工程的产物——把已有API/函数加上规范描述，让模型按规则调用。",
        "knowledge": "工具本质", "difficulty": "容易",
    },
    {
        "stem": "为什么单独一个大模型不能直接帮员工 \u201C订一个明天的会议\u201D？",
        "options": [
            ("大模型不够聪明", False),
            ("大模型只会输出文字，不能真的操作日历、发邮件等系统", True),
            ("订会议的功能必须用手机", False),
            ("大模型没有联网", False),
        ],
        "analysis": "大模型只输出文本，要真正做事必须通过工具调用外部系统。",
        "knowledge": "为什么要 Agent", "difficulty": "容易",
    },
    {
        "stem": "下列哪个不属于 Agent 的核心组成：",
        "options": [
            ("大模型（决策大脑）", False),
            ("工具（执行手脚）", False),
            ("记忆（短期/长期）", False),
            ("打印机", True),
        ],
        "analysis": "Agent = 大脑（LLM）+ 工具 + 记忆 + 自主决策，与硬件无关。",
        "knowledge": "Agent 组成", "difficulty": "容易",
    },
    {
        "stem": "Function Calling（函数调用）的核心作用是：",
        "options": [
            ("让大模型自己编写新功能", False),
            ("让大模型按规范结构告诉系统 \u201C我要调用哪个工具、参数是什么\u201D", True),
            ("替代数据库查询", False),
            ("加速模型推理", False),
        ],
        "analysis": "Function Calling 让模型以结构化方式说出要调用的工具和参数，由外部代码真正执行。",
        "knowledge": "Function Calling", "difficulty": "容易",
    },
    {
        "stem": "ReAct 范式中，三个核心步骤是：",
        "options": [
            ("输入-输出-反馈", False),
            ("思考（Thought）→ 行动（Action）→ 观察（Observation）", True),
            ("理解-生成-润色", False),
            ("提问-检索-总结", False),
        ],
        "analysis": "ReAct = Reason + Act：先思考为什么、再选择动作、再观察结果，循环进行。",
        "knowledge": "ReAct", "difficulty": "容易",
    },
    {
        "stem": "下面哪个最符合 \u201C上下文获取类\u201D 工具的定位？",
        "options": [
            ("发送邮件", False),
            ("根据身份证号查保单信息", True),
            ("生成日报 PPT", False),
            ("提交工单", False),
        ],
        "analysis": "上下文获取类工具 = 把外部数据/事实拿进来给模型参考，如查保单、天气、政策。",
        "knowledge": "工具分类-上下文获取", "difficulty": "容易",
    },
    {
        "stem": "下面哪个属于 \u201C业务功能类\u201D 工具？",
        "options": [
            ("订会议室", False),
            ("理赔自动派单", True),
            ("查天气", False),
            ("发送 IM 消息", False),
        ],
        "analysis": "业务功能类 = 触发业务系统真实动作，如核保、理赔、工单等。",
        "knowledge": "工具分类-业务功能", "difficulty": "容易",
    },
    {
        "stem": "下面哪个属于 \u201C办公功能类\u201D 工具？",
        "options": [
            ("查询保单信息", False),
            ("调用风险模型打分", False),
            ("订明天 10 点的会议室", True),
            ("自动核保", False),
        ],
        "analysis": "办公功能类 = 通用办公协同动作：订会、发邮件、IM、生成附件等。",
        "knowledge": "工具分类-办公功能", "difficulty": "容易",
    },
    {
        "stem": "在多工具编排中，模型如何决定下一个调用哪个工具？",
        "options": [
            ("总是随机选择", False),
            ("根据当前任务进展与工具描述，结合提示词中的策略决定", True),
            ("永远按字母顺序", False),
            ("由用户每一步手动指定", False),
        ],
        "analysis": "模型依据任务状态、工具描述和提示词中的编排策略，自主决定下一步动作。",
        "knowledge": "多工具编排", "difficulty": "中等",
    },
    {
        "stem": "Agent 与 \u201C固定工作流（Workflow）\u201D 最大的区别是：",
        "options": [
            ("Agent 更慢", False),
            ("Agent 能根据中间结果自主决定下一步，工作流路径写死", True),
            ("工作流可以用大模型，Agent 不行", False),
            ("它们其实是同一个东西", False),
        ],
        "analysis": "工作流路径写死；Agent 是动态决策，路径由模型推理产生。",
        "knowledge": "Agent vs 工作流", "difficulty": "中等",
    },
    {
        "stem": "下列哪种场景最适合做成 Agent，而不是固定工作流？",
        "options": [
            ("每月固定生成同样格式的报表", False),
            ("根据客户随机提的问题，灵活查多个系统并给出综合回复", True),
            ("每天凌晨 2 点跑一次的数据备份", False),
            ("一段固定逻辑的合同模板生成", False),
        ],
        "analysis": "需要随机分支、灵活调用多种系统的场景适合 Agent；流程稳定的更适合工作流。",
        "knowledge": "Agent 适用场景", "difficulty": "中等",
    },
    {
        "stem": "下列哪一项不是 \u201C好工具描述\u201D 的特点？",
        "options": [
            ("名字清晰，能让模型一看就知道用途", False),
            ("参数说明详细，包括类型和示例", False),
            ("尽量用员工昵称、内部缩写以体现亲切", True),
            ("说明何时该用、何时不该用", False),
        ],
        "analysis": "工具描述要规范、清晰、对外可懂，不能使用模型看不懂的内部黑话。",
        "knowledge": "工具描述规范", "difficulty": "中等",
    },
    {
        "stem": "当工具调用失败（如网络超时）时，比较合理的 Agent 行为是：",
        "options": [
            ("立刻把异常堆栈原文返回给用户", False),
            ("捕获错误、重试或换一种方式，必要时向用户友好说明", True),
            ("把所有失败都视为成功", False),
            ("直接终止整次对话", False),
        ],
        "analysis": "Agent 需要做容错：重试、降级、对用户给出友好提示，而不是暴露技术细节。",
        "knowledge": "工具容错", "difficulty": "中等",
    },
    {
        "stem": "对于 \u201C查询客户保单\u201D 这种涉及敏感数据的工具，更合理的做法是：",
        "options": [
            ("允许任何用户随意调用", False),
            ("在工具内部做权限校验，按调用者身份限制可见数据", True),
            ("把数据存到大模型的训练集里", False),
            ("不做任何限制，因为模型会自己注意", False),
        ],
        "analysis": "权限/合规必须在工具（代码）侧严格校验，不能依赖大模型自律。",
        "knowledge": "工具安全合规", "difficulty": "中等",
    },
    {
        "stem": "员工对一个 Agent 提出请求：\u201C帮我查 A 客户最近三单理赔进度，并发邮件汇总给团队\u201D。这通常需要：",
        "options": [
            ("一次调用一个工具即可", False),
            ("多个工具协同：查询工具 + 邮件工具", True),
            ("只用大模型生成文字", False),
            ("把请求转给人工处理", False),
        ],
        "analysis": "这是典型的多工具编排：先查数据、再调用邮件工具发送。",
        "knowledge": "多工具编排", "difficulty": "中等",
    },
    {
        "stem": "ReAct 范式中 \u201CObservation（观察）\u201D 指的是：",
        "options": [
            ("用户在屏幕上看到的内容", False),
            ("模型调用工具后，从工具拿回来的真实结果", True),
            ("人工监督员的批注", False),
            ("模型自己脑补的内容", False),
        ],
        "analysis": "Observation = 工具返回的结果，是下一步思考的依据。",
        "knowledge": "ReAct", "difficulty": "容易",
    },
    {
        "stem": "下列哪种情况，应优先选择 \u201C走工具\u201D 而不是 \u201C让大模型直接回答\u201D？",
        "options": [
            ("需要查询实时业务数据（如保单状态）", True),
            ("解释一个常识性概念", False),
            ("帮员工润色一段邮件文字", False),
            ("把一段文字翻译成英文", False),
        ],
        "analysis": "凡是涉及最新业务/事实数据，必须走工具查询，避免幻觉。",
        "knowledge": "何时该用工具", "difficulty": "容易",
    },
    {
        "stem": "下列哪一项不是 Agent 在执行任务时合理的行为？",
        "options": [
            ("先想清楚再调用工具", False),
            ("无论问什么都先调用所有工具一遍", True),
            ("根据中间结果调整下一步", False),
            ("拿到关键信息后给出最终答复", False),
        ],
        "analysis": "盲目调用全部工具既低效又危险，Agent 应按需调用。",
        "knowledge": "Agent 行为规范", "difficulty": "中等",
    },
    {
        "stem": "在生产环境，下列哪类工具最需要严格的 \u201C人工确认\u201D 环节？",
        "options": [
            ("查询天气", False),
            ("发送对外公告/真实转账等不可逆操作", True),
            ("内部知识库检索", False),
            ("查公司组织架构", False),
        ],
        "analysis": "不可逆动作必须人工二次确认，避免模型误操作。",
        "knowledge": "人工确认", "difficulty": "中等",
    },
    {
        "stem": "课程中给出的 query_policy_by_idcard(id_card) 工具示例，本质是：",
        "options": [
            ("一段大模型自动生成的代码", False),
            ("由程序员开发并暴露给大模型调用的接口（含规范描述）", True),
            ("Excel 中的一个公式", False),
            ("一种新的数据库", False),
        ],
        "analysis": "工具是程序员开发好的 API 函数，并附带 schema 描述，模型按规范调用。",
        "knowledge": "工具是代码工程", "difficulty": "容易",
    },
    {
        "stem": "对 \u201CAgent 一定比直接用大模型更好\u201D 这个说法，正确的态度是：",
        "options": [
            ("绝对正确", False),
            ("视场景而定，简单任务直接用 LLM 更轻量", True),
            ("绝对错误", False),
            ("只看模型大小", False),
        ],
        "analysis": "Agent 适合需要工具/多步推理的任务；简单问答直接用 LLM 更便宜更快。",
        "knowledge": "适用边界", "difficulty": "容易",
    },
    {
        "stem": "下列做法中，最有可能导致 Agent \u201C跑飞 / 死循环\u201D 的是：",
        "options": [
            ("设置最大步数与超时", False),
            ("工具描述不清，模型来回试错且不限制步数", True),
            ("使用结构化 Function Calling", False),
            ("在关键节点加人工确认", False),
        ],
        "analysis": "缺少步数/超时限制 + 工具描述模糊，很容易把 Agent 困在循环里。",
        "knowledge": "避坑-死循环", "difficulty": "中等",
    },
]


# ===================== 多选题 15 =====================
MULTI = [
    {
        "stem": "下列哪些属于 Agent 的核心组成？（多选）",
        "options": [
            ("大模型作为决策大脑", True),
            ("工具作为执行手脚", True),
            ("记忆（短期/长期）", True),
            ("固定的 if-else 流程图", False),
        ],
        "analysis": "Agent = 大脑 + 工具 + 记忆 + 自主决策；不是写死的 if-else。",
        "knowledge": "Agent 组成", "difficulty": "中等",
    },
    {
        "stem": "下列说法符合 \u201C军师 + 装备\u201D 类比的是：（多选）",
        "options": [
            ("光有军师没有装备，只能动嘴", True),
            ("装备的好坏决定军师能做哪些事", True),
            ("装备就是工具，由工程师准备好", True),
            ("军师本人会自己造装备", False),
        ],
        "analysis": "军师=LLM，装备=工具，由程序员开发；模型不会自己造工具。",
        "knowledge": "军师装备类比", "difficulty": "容易",
    },
    {
        "stem": "下列哪些属于 \u201C上下文获取类\u201D 工具？（多选）",
        "options": [
            ("按身份证号查保单", True),
            ("查天气 / 查股价", True),
            ("RAG 知识库检索", True),
            ("提交核保工单", False),
        ],
        "analysis": "凡是把外部事实/数据查回来给模型参考的，都属于上下文获取类。",
        "knowledge": "工具分类-上下文获取", "difficulty": "容易",
    },
    {
        "stem": "下列哪些属于 \u201C业务功能类\u201D 工具？（多选）",
        "options": [
            ("自动核保", True),
            ("理赔派单", True),
            ("发送对外通知", False),
            ("生成工单", True),
        ],
        "analysis": "业务功能 = 触发业务系统真实动作；通知类更偏办公功能。",
        "knowledge": "工具分类-业务功能", "difficulty": "中等",
    },
    {
        "stem": "下列哪些属于 \u201C办公功能类\u201D 工具？（多选）",
        "options": [
            ("订会议室", True),
            ("发送邮件 / IM 消息", True),
            ("生成 PPT/Word 附件", True),
            ("查询保单详情", False),
        ],
        "analysis": "办公协同动作属于办公功能；查询业务数据属于上下文获取/业务功能。",
        "knowledge": "工具分类-办公功能", "difficulty": "容易",
    },
    {
        "stem": "为大模型设计一个好的工具描述，应包含：（多选）",
        "options": [
            ("工具用途的清晰说明", True),
            ("每个参数的名字、类型、含义", True),
            ("适用 / 不适用场景的说明", True),
            ("一段冗长的代码实现", False),
        ],
        "analysis": "工具描述要清晰、规范、面向调用方；不需要把实现代码塞进去。",
        "knowledge": "工具描述规范", "difficulty": "中等",
    },
    {
        "stem": "ReAct 范式中常见的步骤包括：（多选）",
        "options": [
            ("Thought 思考", True),
            ("Action 行动（调工具）", True),
            ("Observation 观察工具返回", True),
            ("Compile 编译代码", False),
        ],
        "analysis": "ReAct = Thought → Action → Observation 循环。",
        "knowledge": "ReAct", "difficulty": "容易",
    },
    {
        "stem": "下列哪些情景适合用 Agent（而非纯 LLM）？（多选）",
        "options": [
            ("需要查询实时业务数据", True),
            ("需要触发外部系统动作（订会、发邮件、提单）", True),
            ("需要根据中间结果灵活决定下一步", True),
            ("仅做日常闲聊", False),
        ],
        "analysis": "Agent 的价值在于跨系统/多步任务；纯闲聊用 LLM 即可。",
        "knowledge": "Agent 适用场景", "difficulty": "中等",
    },
    {
        "stem": "下列做法可以降低 Agent \u201C失控\u201D 风险的有：（多选）",
        "options": [
            ("设置最大步数和超时", True),
            ("对不可逆操作加人工确认", True),
            ("在工具侧做权限和参数校验", True),
            ("把所有工具一次性全开给模型", False),
        ],
        "analysis": "步数/超时/确认/校验都是常用护栏；盲目开放全部工具会增加风险。",
        "knowledge": "避坑", "difficulty": "中等",
    },
    {
        "stem": "下列说法关于 \u201C工具调用\u201D 正确的是：（多选）",
        "options": [
            ("由大模型决定调哪个、传什么参数", True),
            ("真正执行工具的是后端代码，不是大模型本身", True),
            ("工具返回结果会再喂给大模型，影响下一步推理", True),
            ("大模型可以绕过权限校验直接读数据库", False),
        ],
        "analysis": "模型只输出调用意图；执行由代码完成；权限由代码强制实施。",
        "knowledge": "Function Calling 机制", "difficulty": "中等",
    },
    {
        "stem": "Agent 与固定工作流相比，下列说法正确的是：（多选）",
        "options": [
            ("Agent 路径动态、由模型推理决定", True),
            ("工作流路径写死，便于稳定可控", True),
            ("Agent 更适合多分支、不确定流程", True),
            ("工作流不能调用大模型", False),
        ],
        "analysis": "Agent 灵活、工作流稳定；二者并非互斥，工作流里也可以嵌入 LLM 节点。",
        "knowledge": "Agent vs 工作流", "difficulty": "中等",
    },
    {
        "stem": "在 \u201C查保单 + 发邮件\u201D 多工具任务中，Agent 应当：（多选）",
        "options": [
            ("先调用查询工具获取数据", True),
            ("根据查询结果生成邮件正文", True),
            ("调用邮件工具完成发送", True),
            ("直接回复 \u201C已发送\u201D 而不真的调用工具", False),
        ],
        "analysis": "多工具编排要按顺序真实调用，不能假装完成。",
        "knowledge": "多工具编排", "difficulty": "中等",
    },
    {
        "stem": "下列对 \u201C工具是代码工程产物\u201D 的理解正确的是：（多选）",
        "options": [
            ("工具背后是已有的 API/函数", True),
            ("工具的描述（schema）需要程序员书写", True),
            ("工具的权限/合规由代码保证", True),
            ("工具是大模型训练后自动获得的", False),
        ],
        "analysis": "工具是工程团队开发并维护的；大模型只是 \u201C会用\u201D 工具。",
        "knowledge": "工具是代码工程", "difficulty": "容易",
    },
    {
        "stem": "在企业中推广 Agent，需要业务和工程一起做的事包括：（多选）",
        "options": [
            ("业务梳理高频场景与所需工具", True),
            ("工程封装工具并写好描述/权限", True),
            ("共同定义评测指标，迭代提示词与工具", True),
            ("一次性把所有系统都接到 Agent 上", False),
        ],
        "analysis": "Agent 落地是业务+工程协同的过程，应先聚焦高价值场景，分阶段推进。",
        "knowledge": "落地协同", "difficulty": "中等",
    },
    {
        "stem": "下列关于 Agent 记忆的描述，正确的是：（多选）",
        "options": [
            ("短期记忆通常指当次对话上下文", True),
            ("长期记忆可借助向量库等外部存储实现", True),
            ("记忆有助于 Agent 跨会话保持用户偏好", True),
            ("记忆越多越好，无需任何清理", False),
        ],
        "analysis": "记忆要分层管理，过多反而带来噪声和合规风险，需有清理与权限策略。",
        "knowledge": "Agent 记忆", "difficulty": "中等",
    },
]


# ===================== 判断题 10 =====================
JUDGE = [
    {
        "stem": "Agent 只需要大模型，不需要工具就能完成订会议、发邮件等动作。",
        "correct": False,
        "analysis": "大模型只能输出文字，要真正执行动作必须通过工具调用外部系统。",
        "knowledge": "为什么要 Agent", "difficulty": "容易",
    },
    {
        "stem": "工具本质上是程序员把已有 API/函数包装成大模型能理解和调用的 \u201C技能卡\u201D。",
        "correct": True,
        "analysis": "工具是工程产物：代码 + 规范描述（schema），模型按描述调用。",
        "knowledge": "工具本质", "difficulty": "容易",
    },
    {
        "stem": "Function Calling 让大模型可以以结构化方式输出 \u201C我要调哪个工具、传什么参数\u201D。",
        "correct": True,
        "analysis": "Function Calling 标准化了模型与工具之间的调用约定。",
        "knowledge": "Function Calling", "difficulty": "容易",
    },
    {
        "stem": "ReAct 范式中，模型不需要观察工具返回，直接给最终答案就行。",
        "correct": False,
        "analysis": "ReAct 的关键是 Observation：根据工具实际返回继续推理。",
        "knowledge": "ReAct", "difficulty": "容易",
    },
    {
        "stem": "查询天气、查保单这类工具属于 \u201C上下文获取类\u201D 工具。",
        "correct": True,
        "analysis": "上下文获取 = 把外部事实/数据取回供模型参考。",
        "knowledge": "工具分类", "difficulty": "容易",
    },
    {
        "stem": "对涉及客户数据的工具，权限和合规可以完全交给大模型自己判断。",
        "correct": False,
        "analysis": "权限/合规必须在工具代码侧严格实施，不能依赖模型自律。",
        "knowledge": "工具安全合规", "difficulty": "中等",
    },
    {
        "stem": "在生产环境，凡是不可逆操作（如真实转账、对外发文）都应当有人工确认环节。",
        "correct": True,
        "analysis": "对高风险动作设置 human-in-the-loop 是 Agent 工程必备实践。",
        "knowledge": "人工确认", "difficulty": "容易",
    },
    {
        "stem": "Agent 比固定工作流总是更好，所有场景都该改成 Agent。",
        "correct": False,
        "analysis": "稳定、重复的流程更适合工作流；Agent 适合多分支、不确定任务。",
        "knowledge": "Agent vs 工作流", "difficulty": "中等",
    },
    {
        "stem": "给工具写清晰的描述（用途、参数、何时用）能显著提升大模型选对工具的概率。",
        "correct": True,
        "analysis": "工具描述就是模型的 \u201C说明书\u201D，描述好坏直接影响调用准确率。",
        "knowledge": "工具描述规范", "difficulty": "容易",
    },
    {
        "stem": "为防止 Agent 死循环/跑飞，应设置最大步数、超时和必要的人工确认。",
        "correct": True,
        "analysis": "步数限制 + 超时 + 关键节点确认是 Agent 工程的基本护栏。",
        "knowledge": "避坑", "difficulty": "中等",
    },
]


def main():
    # 补 category
    for q in SINGLE + MULTI + JUDGE:
        q.setdefault("category", CAT)

    assert len(SINGLE) == 25, f"single={len(SINGLE)}"
    assert len(MULTI) == 15, f"multi={len(MULTI)}"
    assert len(JUDGE) == 10, f"judge={len(JUDGE)}"

    out_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    out_path = os.path.join(out_dir, "第02课_智能体与工具协同_题库.xlsx")
    build_workbook("第02课·智能体与工具协同", SINGLE, MULTI, JUDGE, out_path)


if __name__ == "__main__":
    main()
