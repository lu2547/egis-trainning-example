# -*- coding: utf-8 -*-
"""
第01课 · 大模型基础与 Prompt 工程  题库（50题）
单选 25 + 多选 15 + 判断 10
"""
import os
import sys
sys.path.append(os.path.dirname(__file__))
from _xlsx_common import build_workbook

CAT = "AI培训/初级/第01课-大模型基础与Prompt工程"

# ===================== 单选题 25 =====================
SINGLE = [
    {
        "stem": "下列哪一项最准确地描述了大模型（LLM）？",
        "options": [
            ("一类专门用于人脸识别的人工智能算法", False),
            ("一类专门处理和生成人类语言的人工智能模型", True),
            ("一种比传统数据库更快的存储系统", False),
            ("一种自动写代码的编译器", False),
        ],
        "analysis": "LLM = Large Language Model，是一类处理和生成人类语言的AI模型。",
        "knowledge": "大模型定义", "difficulty": "容易",
    },
    {
        "stem": "课程中用 \u201C博学的厨师\u201D 来类比大模型，主要是想说明：",
        "options": [
            ("大模型擅长做菜", False),
            ("大模型把海量信息压缩进 \u201C大脑\u201D，凭直觉回答问题", True),
            ("大模型只能回答烹饪相关的问题", False),
            ("大模型必须连接互联网才能工作", False),
        ],
        "analysis": "厨师类比强调：大模型不是查数据库，而是把海量文本 \u201C压缩\u201D 成回答直觉。",
        "knowledge": "厨师类比", "difficulty": "容易",
    },
    {
        "stem": "在 \u201C厨师类比\u201D 中，Prompt 相当于：",
        "options": [
            ("厨师本人", False),
            ("厨房里的灶台和锅", False),
            ("你点的那道菜（你的要求）", True),
            ("一本菜谱", False),
        ],
        "analysis": "Prompt = 你给大模型的指令/问题，类比就是 \u201C你点菜\u201D。",
        "knowledge": "Prompt定义", "difficulty": "容易",
    },
    {
        "stem": "下面哪一种说法最贴近大模型的本质？",
        "options": [
            ("它是一个超级搜索引擎，按关键词查资料", False),
            ("它把海量文本的 \u201C规律\u201D 压缩进了模型参数里", True),
            ("它是一个有意识、会思考的人工大脑", False),
            ("它是一个一字不差地存了所有书的数据库", False),
        ],
        "analysis": "大模型不是数据库也不是搜索引擎，而是把统计规律 \u201C压缩\u201D 进参数。",
        "knowledge": "信息压缩", "difficulty": "中等",
    },
    {
        "stem": "下面哪个问题，单凭一个 \u201C裸\u201D 的大模型（没有任何工具）通常最难答好？",
        "options": [
            ("\u201C帮我写一封中秋邮件\u201D", False),
            ("\u201C用一句话解释什么是CPI\u201D", False),
            ("\u201C今天上证指数最新点位是多少？\u201D", True),
            ("\u201C把这段中文翻译成英文\u201D", False),
        ],
        "analysis": "实时数据超出了模型训练数据范围，需要工具调用而非裸模型。",
        "knowledge": "能力边界-实时数据", "difficulty": "容易",
    },
    {
        "stem": "为什么大模型有时候会 \u201C一本正经地胡说\u201D？这种现象通常叫：",
        "options": [
            ("过拟合", False),
            ("幻觉 (Hallucination)", True),
            ("溢出", False),
            ("缓存击穿", False),
        ],
        "analysis": "幻觉指模型生成看似合理但事实错误的内容，记不清时会 \u201C编一个版本\u201D。",
        "knowledge": "幻觉", "difficulty": "容易",
    },
    {
        "stem": "下列关于 \u201C知识截止时间\u201D 的描述，正确的是：",
        "options": [
            ("它是大模型可用的最大并发用户数", False),
            ("它是指模型训练数据的时间上限，之后发生的事模型本身并不知道", True),
            ("它是指模型一次回答最长能写多少字", False),
            ("它是大模型支持的最长上下文长度", False),
        ],
        "analysis": "训练数据有时间截止点，之后的新事件、新数据模型本身并不知道。",
        "knowledge": "知识截止", "difficulty": "容易",
    },
    {
        "stem": "你想让大模型帮你总结公司内部的某份合同，最合理的做法是：",
        "options": [
            ("只告诉它合同名字，让它自己上网搜", False),
            ("把合同正文粘到 Prompt 里，或通过知识库（RAG）喂给它", True),
            ("反复用 \u201C你必须\u201D 强调，让它自己回忆", False),
            ("用一句话 \u201C帮我总结合同\u201D，让它发挥", False),
        ],
        "analysis": "模型默认不知道企业内部资料，需要把正文作为上下文喂给它。",
        "knowledge": "企业上下文-RAG", "difficulty": "容易",
    },
    {
        "stem": "下列哪个不是 Prompt 四要素之一？",
        "options": [
            ("角色 (Role)", False),
            ("任务 (Task)", False),
            ("上下文 (Context)", False),
            ("成本 (Cost)", True),
        ],
        "analysis": "Prompt 四要素 = R 角色 / T 任务 / C 上下文 / F 输出格式。",
        "knowledge": "Prompt四要素", "difficulty": "容易",
    },
    {
        "stem": "Prompt 中 \u201C你是 EGIS 资深客户经理\u201D 这句话，属于四要素中的：",
        "options": [
            ("Role 角色", True),
            ("Task 任务", False),
            ("Context 上下文", False),
            ("Format 输出格式", False),
        ],
        "analysis": "\u201C你是...\u201D 是设定角色身份。",
        "knowledge": "Prompt四要素-R", "difficulty": "容易",
    },
    {
        "stem": "Prompt 中 \u201C不超过 200 字、分 3 点、表格输出\u201D 这种约束，属于：",
        "options": [
            ("Role 角色", False),
            ("Task 任务", False),
            ("Context 上下文", False),
            ("Format 输出格式", True),
        ],
        "analysis": "字数、结构、形态等输出要求都属于 Format。",
        "knowledge": "Prompt四要素-F", "difficulty": "容易",
    },
    {
        "stem": "把 \u201C帮我写个邮件\u201D 改造成结构化 Prompt，最关键的是补充：",
        "options": [
            ("更多惊叹号和加粗", False),
            ("角色、任务背景、客户信息、字数与口吻等约束", True),
            ("反复说 \u201C你必须务必一定要\u201D", False),
            ("尽量把问题问得很短", False),
        ],
        "analysis": "结构化 Prompt 的关键是把模糊变明确，补全 R/T/C/F。",
        "knowledge": "Prompt改造", "difficulty": "容易",
    },
    {
        "stem": "下列 Prompt 最有可能得到稳定、可用结果的是：",
        "options": [
            ("\u201C帮我分析一下\u201D", False),
            ("\u201C我饿了\u201D", False),
            ("\u201C你是市场分析师，用不超过 200 字总结附件中的销售数据，输出3条洞察+1条建议\u201D", True),
            ("\u201C你必须务必给我最好的答案，不许偷懒\u201D", False),
        ],
        "analysis": "明确的角色 + 任务 + 输入数据 + 输出格式，能稳定得到可用结果。",
        "knowledge": "Prompt设计", "difficulty": "容易",
    },
    {
        "stem": "下面哪一项不是典型的 Prompt 反模式？",
        "options": [
            ("一次性把 5 个不相关任务堆给模型", False),
            ("通篇都是 \u201C你必须 / 务必\u201D 等强迫式命令", False),
            ("先指定角色，再描述任务，最后规定输出格式", True),
            ("不给任何背景资料，让模型自己猜", False),
        ],
        "analysis": "R+T+F 的清晰指令是正确做法，不是反模式。",
        "knowledge": "Prompt反模式", "difficulty": "容易",
    },
    {
        "stem": "用大模型做精确财务计算（如复杂利息）时，最稳妥的做法是：",
        "options": [
            ("反复让它计算，直到结果一致", False),
            ("让它列公式与思路，然后用工具/Excel 真正算出数值", True),
            ("信赖它的回答，直接给客户", False),
            ("把数字写成中文给它", False),
        ],
        "analysis": "大模型对数值计算不稳定，需要让它配合计算工具。",
        "knowledge": "能力边界-数值计算", "difficulty": "中等",
    },
    {
        "stem": "如果你希望模型用 \u201C沉稳、不夸张\u201D 的口吻写文案，最好的做法是：",
        "options": [
            ("不写任何口吻要求，让它自由发挥", False),
            ("在 Prompt 里明确口吻，并给一两个范例段落", True),
            ("先让它写 10 版再挑", False),
            ("让它别用形容词", False),
        ],
        "analysis": "明示口吻 + Few-shot 范例，是最稳的口吻控制方法。",
        "knowledge": "Few-shot基础", "difficulty": "中等",
    },
    {
        "stem": "在 Prompt 中给一两个例子（\u201C示范一下\u201D），让模型照着做。这种技巧叫：",
        "options": [
            ("Few-shot（少样本）提示", True),
            ("Fine-tuning（微调）", False),
            ("Function Calling（工具调用）", False),
            ("RAG（检索增强）", False),
        ],
        "analysis": "Few-shot 就是在 Prompt 里给若干示范例子。",
        "knowledge": "Few-shot", "difficulty": "中等",
    },
    {
        "stem": "课程里讲到，大模型对 \u201C自家公司内部的合同/保单\u201D 是怎么个状态？",
        "options": [
            ("它能直接通过名字查到内容", False),
            ("默认它不知道，需要你把内容喂给它（粘贴或RAG）", True),
            ("只要重启会话，它就能记住", False),
            ("只要登录公司账号就能自动同步", False),
        ],
        "analysis": "企业内部资料不在模型训练数据中，需要主动提供。",
        "knowledge": "企业上下文", "difficulty": "容易",
    },
    {
        "stem": "下列对 \u201C上下文窗口\u201D 的理解，哪个最贴近业务直觉？",
        "options": [
            ("是模型脑袋里能 \u201C一次性看见\u201D 的最大内容长度", True),
            ("是模型的核心算法名字", False),
            ("是大模型的服务器机房编号", False),
            ("是模型显存大小的单位", False),
        ],
        "analysis": "上下文窗口 = 一次对话/请求中能塞进去的最大token长度。",
        "knowledge": "上下文窗口", "difficulty": "中等",
    },
    {
        "stem": "用大模型完成业务任务时，下列哪个观念最有问题？",
        "options": [
            ("先看场景适不适合 AI，再决定用不用", False),
            ("把任务拆清楚再让 AI 做，效果更好", False),
            ("不管啥任务都用 AI，反正能跑就行", True),
            ("AI 输出要做人工校验，特别是对外材料", False),
        ],
        "analysis": "\u201C为AI而AI\u201D 是常见误区，先看场景。",
        "knowledge": "业务判断", "difficulty": "容易",
    },
    {
        "stem": "下面哪类任务，大模型通常表现最稳定？",
        "options": [
            ("实时股价查询", False),
            ("复杂数学计算", False),
            ("文本改写、总结、翻译", True),
            ("精确财务报表勾稽校验", False),
        ],
        "analysis": "文本理解与生成是大模型的长项。",
        "knowledge": "能力强项", "difficulty": "容易",
    },
    {
        "stem": "下列哪种说法对 \u201C大模型回答的可信度\u201D 最公允？",
        "options": [
            ("它说的都是对的，不用核查", False),
            ("它说的都是错的，没有任何可信度", False),
            ("它通常说得很流畅，但事实层面可能错，需要核查", True),
            ("只要换不同模型问一遍就一定准了", False),
        ],
        "analysis": "大模型流畅 ≠ 正确，事实信息需要人工或工具核查。",
        "knowledge": "可信度", "difficulty": "容易",
    },
    {
        "stem": "下面对 \u201CPrompt 工程\u201D 的描述，最贴切的是：",
        "options": [
            ("通过编程修改模型内部参数", False),
            ("通过设计提示词的方式，让现成的大模型把活干好", True),
            ("通过收集数据训练一个新模型", False),
            ("通过买更贵的服务器加速模型", False),
        ],
        "analysis": "Prompt工程 = 在不动模型权重的前提下，通过精心设计输入让模型更好工作。",
        "knowledge": "Prompt工程定义", "difficulty": "容易",
    },
    {
        "stem": "你希望对话过程中模型 \u201C记住\u201D 你之前说过的话，靠的是：",
        "options": [
            ("模型有长期记忆，能记任何东西", False),
            ("每次请求时，把之前的对话内容一并放在上下文里发给模型", True),
            ("只要登录账号就能记住一辈子", False),
            ("模型自己悄悄写到硬盘上", False),
        ],
        "analysis": "大模型本身无 \u201C记忆\u201D，要靠把历史对话拼进上下文。",
        "knowledge": "对话记忆", "difficulty": "中等",
    },
    {
        "stem": "如果一个 AI 回答听起来很合理、但其中引用的法规条款查不到，最可能是：",
        "options": [
            ("法规系统坏了", False),
            ("是模型幻觉，需要核查后再用", True),
            ("说明模型比你专业，应该信它", False),
            ("法规过期了被删了", False),
        ],
        "analysis": "对外材料中的法规、条款、数据，遇到查不到的要立刻警惕幻觉。",
        "knowledge": "幻觉识别", "difficulty": "中等",
    },
]

# ===================== 多选题 15 =====================
MULTI = [
    {
        "stem": "大模型（LLM）有以下哪些特点？（多选）",
        "options": [
            ("能生成连贯的自然语言文本", True),
            ("能直接获取你公司的所有内部数据", False),
            ("回答可能存在 \u201C幻觉\u201D，事实性需要核查", True),
            ("有 \u201C知识截止时间\u201D，最近发生的事可能不知道", True),
        ],
        "analysis": "大模型能生成流畅文本，但有幻觉、有时间截止、且默认不知企业内部数据。",
        "knowledge": "大模型特点", "difficulty": "容易",
    },
    {
        "stem": "下面哪些属于 Prompt 四要素？（多选）",
        "options": [
            ("Role 角色", True),
            ("Task 任务", True),
            ("Context 上下文", True),
            ("Format 输出格式", True),
        ],
        "analysis": "R/T/C/F 四要素全部入选。",
        "knowledge": "Prompt四要素", "difficulty": "容易",
    },
    {
        "stem": "下面哪些场景，单凭一个 \u201C裸\u201D 大模型一般表现不稳定？（多选）",
        "options": [
            ("查询今天上证指数的最新点位", True),
            ("做大额账务的精确利息计算", True),
            ("回忆 5 年前的一次公司全员邮件全文", True),
            ("把一段中文翻译成英文", False),
        ],
        "analysis": "实时数据 / 精确计算 / 私域回忆 都是弱项；翻译是强项。",
        "knowledge": "能力边界", "difficulty": "中等",
    },
    {
        "stem": "下面哪些做法，属于 \u201CPrompt 反模式\u201D？（多选）",
        "options": [
            ("一句话里同时让它写邮件、做PPT、出周报", True),
            ("只说 \u201C帮我分析\u201D，不交代输入数据", True),
            ("通篇 \u201C你必须务必绝对\u201D 等强迫词", True),
            ("先指定角色，再说任务，最后约束输出格式", False),
        ],
        "analysis": "前三项都是反模式，最后一项是规范做法。",
        "knowledge": "Prompt反模式", "difficulty": "容易",
    },
    {
        "stem": "针对 \u201C大模型不知道企业内部数据\u201D 这件事，下列哪些是常见解决思路？（多选）",
        "options": [
            ("在 Prompt 中直接粘贴相关资料正文", True),
            ("接入知识库做 RAG（检索增强）", True),
            ("通过工具（Function Calling）查企业系统", True),
            ("把 Prompt 写得更夸张，让它自己回忆", False),
        ],
        "analysis": "前三种是把外部信息喂给模型的标准做法；夸张提示对私域知识无效。",
        "knowledge": "企业上下文方案", "difficulty": "中等",
    },
    {
        "stem": "下面哪些说法符合 \u201C厨师类比\u201D 中的对应关系？（多选）",
        "options": [
            ("训练数据 ≈ 厨师吃过/做过的所有菜谱", True),
            ("模型参数 ≈ 厨师脑子里的做菜直觉", True),
            ("Prompt ≈ 你点的那道菜", True),
            ("响应延迟 ≈ 服务器机房空调温度", False),
        ],
        "analysis": "前三个都是核心映射，最后一项属于不相关项。",
        "knowledge": "厨师类比映射", "difficulty": "容易",
    },
    {
        "stem": "下面哪些是优化 Prompt 效果的常见动作？（多选）",
        "options": [
            ("加一两个示范例子（Few-shot）", True),
            ("明确输出格式（字数、结构、表格）", True),
            ("指定角色，让模型 \u201C入戏\u201D", True),
            ("不断换不同模型，但 Prompt 不变", False),
        ],
        "analysis": "Few-shot、明确格式、角色化都是核心技巧；只换模型不优化 Prompt 收益有限。",
        "knowledge": "Prompt优化", "difficulty": "中等",
    },
    {
        "stem": "下面哪些说法关于 \u201C上下文窗口\u201D 是对的？（多选）",
        "options": [
            ("它决定了一次请求最多能塞多少内容", True),
            ("不同模型上下文窗口大小可能不同", True),
            ("它是无限大的，可以塞任意长文本", False),
            ("超出窗口的内容会被截断，模型看不到", True),
        ],
        "analysis": "上下文窗口有限，不同模型差异较大，超出部分会被丢弃。",
        "knowledge": "上下文窗口", "difficulty": "中等",
    },
    {
        "stem": "下面哪些做法，能降低大模型 \u201C幻觉\u201D 风险？（多选）",
        "options": [
            ("把权威资料贴进 Prompt，作为上下文", True),
            ("要求模型在不确定时回答 \u201C我不知道\u201D", True),
            ("对外发布前进行人工核查", True),
            ("默认模型说的都是对的，不再校验", False),
        ],
        "analysis": "给资料 + 允许它说 \u201C不知道\u201D + 人工核查，是降幻觉三件套。",
        "knowledge": "降幻觉手段", "difficulty": "中等",
    },
    {
        "stem": "下列对 \u201CPrompt 工程\u201D 的理解，哪些是对的？（多选）",
        "options": [
            ("属于 \u201C不改模型本身、只改输入\u201D 的优化方式", True),
            ("和 \u201C模型微调（Fine-tuning）\u201D 是同一回事", False),
            ("写好 Prompt 能显著提升输出质量", True),
            ("是业务同事最容易上手的 AI 能力", True),
        ],
        "analysis": "Prompt工程 ≠ 微调；它是业务最容易上手、性价比最高的 AI 优化方式。",
        "knowledge": "Prompt工程定位", "difficulty": "中等",
    },
    {
        "stem": "下面哪些情形，应该慎用大模型直接输出？（多选）",
        "options": [
            ("对外发出的法律函件", True),
            ("精确财务数据的最终核算", True),
            ("个人草稿的头脑风暴", False),
            ("正式合同条款的最终版", True),
        ],
        "analysis": "对外、精确、合规相关的场景，慎用直接输出，需要人工把关。",
        "knowledge": "合规使用", "difficulty": "中等",
    },
    {
        "stem": "下面哪些是大模型的 \u201C常见误解\u201D？（多选）",
        "options": [
            ("它能像人一样真的 \u201C理解\u201D 含义", True),
            ("它能直接调用你公司的所有系统", True),
            ("把数据扔给它，它就能自己 \u201C学到\u201D 并越用越懂你", True),
            ("它有 \u201C知识截止时间\u201D，不知道近期发生的事", False),
        ],
        "analysis": "前三项都是常见误解；\u201C知识截止时间\u201D 是事实，不是误解。",
        "knowledge": "误解辨析", "difficulty": "中等",
    },
    {
        "stem": "下面哪些做法，能让 \u201C一次性问答\u201D 类任务的效果更稳定？（多选）",
        "options": [
            ("给清晰的角色与任务", True),
            ("给具体的输出格式约束", True),
            ("一次只问一件事", True),
            ("尽量把背景信息隐藏起来", False),
        ],
        "analysis": "明确 + 聚焦 + 给上下文，是稳定输出的三件套。",
        "knowledge": "稳定输出", "difficulty": "容易",
    },
    {
        "stem": "下面哪些信号提示你 \u201C这个回答可能有幻觉，要核查\u201D？（多选）",
        "options": [
            ("引用了具体法规条款编号", True),
            ("提到了具体的人名、数据、时间点", True),
            ("使用了 \u201C据某某2024年10月研究表明\u201D 这类断言", True),
            ("只是对概念做了通俗解释", False),
        ],
        "analysis": "具体到数字/条款/时间点的断言，是幻觉高发区，必须核查。",
        "knowledge": "幻觉识别", "difficulty": "中等",
    },
    {
        "stem": "面向业务，下面哪些是 \u201C大模型擅长\u201D 的事？（多选）",
        "options": [
            ("把一段冗长文字浓缩成要点", True),
            ("把英文邮件翻译成中文", True),
            ("根据用户描述拟一份会议纪要框架", True),
            ("精确计算季度财报的勾稽差异", False),
        ],
        "analysis": "文本理解/转换/生成是强项；精确计算是弱项。",
        "knowledge": "能力强项", "difficulty": "容易",
    },
]

# ===================== 判断题 10 =====================
JUDGE = [
    {"stem": "大模型本质上是一个 \u201C一字不差\u201D 存了所有书的数据库。", "correct": False,
     "analysis": "大模型不是数据库，是把信息压缩成参数。",
     "knowledge": "大模型定义", "difficulty": "容易"},
    {"stem": "大模型可能 \u201C一本正经地胡说\u201D，这种现象叫幻觉。", "correct": True,
     "analysis": "幻觉是大模型固有的现象，需要识别与防范。",
     "knowledge": "幻觉", "difficulty": "容易"},
    {"stem": "大模型可以直接读到你公司内网的合同和保单。", "correct": False,
     "analysis": "默认不知道企业内部资料，需要通过粘贴/RAG/工具喂给它。",
     "knowledge": "企业上下文", "difficulty": "容易"},
    {"stem": "Prompt 写得越清楚（角色、任务、上下文、格式），通常输出越稳定。", "correct": True,
     "analysis": "R/T/C/F 是稳定输出的基本功。",
     "knowledge": "Prompt四要素", "difficulty": "容易"},
    {"stem": "大模型回答问题的时候，是真的 \u201C理解\u201D 了你的需求。", "correct": False,
     "analysis": "更准确地说，它是基于统计规律给出最可能的回答，与人类 \u201C理解\u201D 不同。",
     "knowledge": "理解辨析", "difficulty": "中等"},
    {"stem": "实时数据（如当前股价、天气）大模型直接就能查到。", "correct": False,
     "analysis": "实时数据需要工具调用，裸模型本身不知道。",
     "knowledge": "能力边界-实时", "difficulty": "容易"},
    {"stem": "在 Prompt 中给一两个示范例子，能显著提升模型按你期望格式输出。", "correct": True,
     "analysis": "这就是 Few-shot 提示，非常有效。",
     "knowledge": "Few-shot", "difficulty": "容易"},
    {"stem": "大模型的输出可以直接用于对外的法律文书，不需要人工审核。", "correct": False,
     "analysis": "对外/合规场景必须人工把关，避免幻觉与措辞风险。",
     "knowledge": "合规使用", "difficulty": "容易"},
    {"stem": "Prompt 工程的目标是优化输入，而不是改动模型本身的参数。", "correct": True,
     "analysis": "这是 Prompt 工程区别于微调的关键。",
     "knowledge": "Prompt工程定位", "difficulty": "中等"},
    {"stem": "大模型每天会自动学习互联网新内容，越用越懂最近发生的事。", "correct": False,
     "analysis": "默认它的知识停留在训练截止点，不会自己持续学习。",
     "knowledge": "持续学习误解", "difficulty": "中等"},
]


def main():
    for q in SINGLE: q.setdefault("category", CAT); q.setdefault("score", 2)
    for q in MULTI:  q.setdefault("category", CAT); q.setdefault("score", 2)
    for q in JUDGE:  q.setdefault("category", CAT); q.setdefault("score", 2)

    assert len(SINGLE) == 25, f"单选题数量={len(SINGLE)} 应该25"
    assert len(MULTI)  == 15, f"多选题数量={len(MULTI)} 应该15"
    assert len(JUDGE)  == 10, f"判断题数量={len(JUDGE)} 应该10"

    out = os.path.abspath(os.path.join(os.path.dirname(__file__), "..",
                                         "第01课_大模型基础与Prompt工程_题库.xlsx"))
    build_workbook("第01课 · 大模型基础与 Prompt 工程",
                    SINGLE, MULTI, JUDGE, out)


if __name__ == "__main__":
    main()
