# -*- coding: utf-8 -*-
"""
第01课 · 大模型基础与 Prompt 工程  题库 v2（70题）
单选 30 + 多选 20 + 判断 20
严格基于 PPT 课件内容出题，含大量案例场景题（20+道），面向业务及IT。
"""
import os
import sys
sys.path.append(os.path.dirname(__file__))
from _xlsx_common import build_workbook

CAT = "AI培训/初级/第01课-大模型基础与Prompt工程"

# ===================== 单选题 30 =====================
SINGLE = [
    # --- 概念题 ---
    {
        "stem": "同事小刘把一份产品手册发给大模型后说\u201c你学习一下这个资料，以后我问你就按这个回答\u201d，根据课件，实际发生的是：",
        "options": [
            ("模型不会\u201c学习\u201d这份资料，但可以在当前对话中把它作为背景信息参考", True),
            ("模型已经学会了手册内容，下次对话也能记住", False),
            ("模型会把这份资料加入自己的训练数据，永久掌握", False),
            ("模型会自动更新参数，进化出新的能力", False),
        ],
        "analysis": "课件明确：模型不会因为投喂材料就自我学习。发送材料只是作为当前对话的背景信息（Context），不会改变模型本身。",
        "knowledge": "投喂≠学习", "difficulty": "困难",
    },
    {
        "stem": "大模型（LM/FM）与大语言模型（LLM）的关系是：",
        "options": [
            ("大语言模型是大模型的一个子集", True),
            ("两者完全相同", False),
            ("大模型是大语言模型的子集", False),
            ("两者没有任何关系", False),
        ],
        "analysis": "课件明确指出：大模型 ⊃ 大语言模型。LLM 是专注于语言处理的一类大模型。",
        "knowledge": "LM与LLM关系", "difficulty": "容易",
    },
    {
        "stem": "课件中强调，大语言模型与搜索引擎的本质区别是：",
        "options": [
            ("大语言模型在\u201c想\u201d答案，不是在\u201c查\u201d答案", True),
            ("大语言模型比搜索引擎速度更快", False),
            ("大语言模型可以连接互联网", False),
            ("搜索引擎不能处理文本", False),
        ],
        "analysis": "课件原文：大语言模型不是搜索引擎，它在\u201c想\u201d答案，不是在\u201c查\u201d答案。",
        "knowledge": "LLM vs 搜索引擎", "difficulty": "容易",
    },
    {
        "stem": "大语言模型回答问题的本质过程是：",
        "options": [
            ("根据用户输入的N个词，预测第N+1个词", True),
            ("从数据库中检索最匹配的段落", False),
            ("将用户问题翻译成SQL后查询", False),
            ("从训练语料中复制原文", False),
        ],
        "analysis": "课件原文：本质是根据用户输入的N个词，预测第N+1个词的过程。",
        "knowledge": "生成原理", "difficulty": "中等",
    },
    {
        "stem": "大语言模型产生幻觉的原因是：",
        "options": [
            ("文字接龙有概率，即使低概率的词也可能被选中", True),
            ("服务器网络不稳定", False),
            ("用户输入的语言不标准", False),
            ("模型版本太旧", False),
        ],
        "analysis": "课件指出：大语言模型是文字接龙游戏，接龙有概率，即使概率小也可能被选中。",
        "knowledge": "幻觉成因", "difficulty": "中等",
    },
    {
        "stem": "关于大语言模型的记忆能力，正确的说法是：",
        "options": [
            ("模型没有记忆，多轮对话通过工程手段在指令中加入历史内容实现", True),
            ("模型具有永久记忆，能记住所有对话", False),
            ("模型记忆储存在云端数据库中", False),
            ("每个用户有独立的模型副本", False),
        ],
        "analysis": "课件原文：模型没有记忆，通过代码工程实现在模型接收的指令中加入记忆内容。",
        "knowledge": "LLM记忆", "difficulty": "中等",
    },
    {
        "stem": "课件中关于 Temperature 参数的实践建议是：",
        "options": [
            ("通常优先调整 Temperature 或 Top-P 中的一个即可", True),
            ("必须同时调整 Temperature、Top-P、Top-K 才有效", False),
            ("Temperature 设置越高效果越好", False),
            ("这些参数无法调整", False),
        ],
        "analysis": "课件建议：通常优先调整Temperature或Top-P中的一个，很少同时大幅调整三个参数。",
        "knowledge": "参数调整", "difficulty": "中等",
    },
    {
        "stem": "Prompt 的四个组成部分中，唯一必需的是：",
        "options": [
            ("任务（Task）", True),
            ("系统指令（System Instruction）", False),
            ("样本示例（Examples）", False),
            ("背景信息（Context）", False),
        ],
        "analysis": "课件标注：任务（必需），系统指令/样本示例/背景信息均为可选。",
        "knowledge": "Prompt组成", "difficulty": "容易",
    },
    {
        "stem": "思维链（CoT）的核心思想是：",
        "options": [
            ("让大模型先打草稿、分步推导，不再直接给出答案", True),
            ("让模型同时处理多个任务", False),
            ("将长文本分成多段输入", False),
            ("让模型自行搜索互联网", False),
        ],
        "analysis": "课件原文：CoT就是通过提示词，让大模型做题时先打草稿、分步推导，不再直接给出答案。",
        "knowledge": "CoT定义", "difficulty": "中等",
    },
    {
        "stem": "课件指出代码生成是大模型的基础能力，但其主要问题是：",
        "options": [
            ("输出存在显著随机性与不可控性", True),
            ("只能生成Python代码", False),
            ("生成速度太慢", False),
            ("完全无法运行", False),
        ],
        "analysis": "课件原文：代码生成是大模型的基础能力，但其输出存在显著随机性与不可控性，需要工程化解决。",
        "knowledge": "代码生成", "difficulty": "容易",
    },
    # --- 案例/场景题 ---
    {
        "stem": "以下哪个 Prompt 写法最可能获得高质量输出？",
        "options": [
            ("你是资深客户经理，请写一封给王总的端午问候邮件，中文、不超过200字、温暖不夸张", True),
            ("帮我写个邮件", False),
            ("写东西", False),
            ("你必须给我最好的邮件", False),
        ],
        "analysis": "课件对比：模糊提示结果随机性大；明确角色、对象、字数、口吻的提示结果可控。",
        "knowledge": "Prompt清晰度", "difficulty": "容易",
    },
    {
        "stem": "小李想让大模型写一份会议纪要，以下哪个 Prompt 最规范？",
        "options": [
            ("Role：会议总结专家；Task：整理决议、待办、风险、议题；Format：Markdown短句条目", True),
            ("帮我整理一下会议", False),
            ("写个纪要，越长越好", False),
            ("你必须认真写", False),
        ],
        "analysis": "课件RTF框架示例即为会议总结场景，包含Role/Task/Format三要素。",
        "knowledge": "RTF框架应用", "difficulty": "容易",
    },
    {
        "stem": "\u201c你是养老险年金专家，只能回答年金相关问题\u201d这段文字在 Prompt 中属于：",
        "options": [
            ("系统指令（System Instruction）", True),
            ("任务（Task）", False),
            ("样本示例（Examples）", False),
            ("背景信息（Context）", False),
        ],
        "analysis": "课件示例：这是在用户输入之前传递给模型的角色和行为约束，属于系统指令。",
        "knowledge": "系统指令识别", "difficulty": "容易",
    },
    {
        "stem": "用户在 Prompt 中提供了一张数据表格并问\u201c绿色弹珠有多少个？\u201d，这张表格属于 Prompt 的：",
        "options": [
            ("背景信息（Context）", True),
            ("系统指令", False),
            ("样本示例", False),
            ("任务描述", False),
        ],
        "analysis": "课件定义：在提示中添加供模型引用的信息属于背景信息/上下文。",
        "knowledge": "背景信息识别", "difficulty": "容易",
    },
    {
        "stem": "以下 Prompt 中，哪个使用了少样本示例（Few-shot）技术？",
        "options": [
            ("请分类：<examples>\\nChardonnay→白葡萄酒\\nCabernet→红葡萄酒\\n</examples>\\nRiesling→？", True),
            ("帮我分类一下葡萄酒", False),
            ("你是品酒师，请回答问题", False),
            ("请用表格输出结果", False),
        ],
        "analysis": "课件定义：在提示中添加输入输出示例以向模型示范想要的结果，就是Few-shot。",
        "knowledge": "Few-shot识别", "difficulty": "中等",
    },
    {
        "stem": "以下哪个场景最适合使用思维链（CoT）提示？",
        "options": [
            ("预测未来6个月服务器资源需求，需要多步数据分析和推算", True),
            ("将一段中文翻译成英文", False),
            ("写一首简短的诗歌", False),
            ("用一句话介绍公司", False),
        ],
        "analysis": "课件CoT示例即为资源预测场景，需要数据提取→趋势计算→峰值预留等多步推导。",
        "knowledge": "CoT应用场景", "difficulty": "中等",
    },
    {
        "stem": "小王对大模型说\u201c帮我写个邮件\u201d，得到的结果不满意。根据课件，问题最可能是：",
        "options": [
            ("没有说明写给谁、什么内容、什么口吻，模型只能猜", True),
            ("模型版本太旧了", False),
            ("服务器负载太高", False),
            ("需要付费才能获得好结果", False),
        ],
        "analysis": "课件原文：AI不知道写给谁、写什么内容、什么口吻，只能猜，结果随机性大。",
        "knowledge": "模糊Prompt问题", "difficulty": "容易",
    },
    {
        "stem": "业务同事问\u201c我把材料给AI，它能自我学习后帮我干活吗？\u201d根据课件，正确回答是：",
        "options": [
            ("不能，模型不会因为你喂了材料就自我学习，需要工程化手段", True),
            ("可以，给材料就能学", False),
            ("只要数据量够大就行", False),
            ("重启一下模型就能学了", False),
        ],
        "analysis": "课件Slide2将此列为常见错误观点，模型不会因投喂材料就自我学习。",
        "knowledge": "常见误解", "difficulty": "容易",
    },
    {
        "stem": "以下哪个 Prompt 体现了\u201c明确输出格式\u201d的最佳实践？",
        "options": [
            ("请用Markdown格式，分4个小标题，全部用短句条目罗列", True),
            ("随便写写就行", False),
            ("内容越多越好", False),
            ("你看着办吧", False),
        ],
        "analysis": "课件RTF示例中Format部分：「严格使用Markdown排版，分成4个小标题，全部用短句条目罗列」。",
        "knowledge": "Format最佳实践", "difficulty": "容易",
    },
    {
        "stem": "在多轮对话中，用户第二次提问时，大模型实际收到的信息是：",
        "options": [
            ("当前问题 + 上一轮的问答历史 + 用户记忆（偏好/习惯）", True),
            ("只有当前这一句话", False),
            ("整个互联网的最新信息", False),
            ("模型自己长期积累的经验", False),
        ],
        "analysis": "课件图示：第二轮模型实际收到 = 用户问题 + 记忆（偏好/习惯）+ 历史Q&A。",
        "knowledge": "多轮对话机制", "difficulty": "中等",
    },
    {
        "stem": "以下哪个属于课件中展示的\u201c任务（Task）\u201d类 Prompt？",
        "options": [
            ("创作一首单节诗歌，主角是巴思洛缪船长", True),
            ("你是养老险年金专家", False),
            ("偏好：简洁风；习惯：中文回答", False),
            ("严格使用Markdown排版", False),
        ],
        "analysis": "课件示例将「创作一首诗」归为任务类案例；角色设定属系统指令，排版要求属Format。",
        "knowledge": "Task识别", "difficulty": "中等",
    },
    {
        "stem": "在 Prompt 中给模型提供了3个分类示例（Few-shot），以下哪个说法正确？",
        "options": [
            ("模型只是参照示例格式完成当前任务，并没有被\u201c训练\u201d或\u201c学会\u201d新技能", True),
            ("模型已经通过这3个示例完成了训练，永久学会了分类", False),
            ("示例越多模型就进化得越快", False),
            ("这等同于对模型做了微调（Fine-tuning）", False),
        ],
        "analysis": "课件定义Few-shot是在提示中添加示例让模型参照，属于Prompt工程，不等于训练或微调，不改变模型参数。",
        "knowledge": "Few-shot≠训练", "difficulty": "困难",
    },
    {
        "stem": "小张给大模型写了这样的 Prompt：\u201c你是资深产品经理+前端架构师。用户会口语化描述功能需求，你需要：1.理解意图 2.拆解模块 3.补全细节 4.生成工程级提示词\u201d。这个 Prompt 体现了：",
        "options": [
            ("将复杂任务拆解为清晰步骤，并指定角色", True),
            ("让模型自由发挥", False),
            ("只给了一个模糊指令", False),
            ("没有任何结构化设计", False),
        ],
        "analysis": "课件应用案例展示了角色设定+任务分步拆解的提示词设计方法。",
        "knowledge": "Prompt结构化设计", "difficulty": "中等",
    },
    {
        "stem": "关于闭源模型和开源模型，以下哪种场景更适合选用开源模型？",
        "options": [
            ("企业对数据安全要求极高，不能将数据传给第三方", True),
            ("企业没有任何IT资源和算力", False),
            ("只是临时试用，不需要定制", False),
            ("预算为零，无法投入任何成本", False),
        ],
        "analysis": "课件指出开源模型特点：数据不外传（安全合规），适合对数据安全要求高的场景。",
        "knowledge": "开源vs闭源选型", "difficulty": "中等",
    },
    {
        "stem": "以下哪个选项正确描述了大语言模型推理过程中\u201c注意力机制\u201d的作用？",
        "options": [
            ("计算每个词与前面所有词的关联程度", True),
            ("让模型自动搜索互联网", False),
            ("控制模型的运行速度", False),
            ("存储用户的个人数据", False),
        ],
        "analysis": "课件示例：「吃的」对各词的注意力——春节(0.8)、推荐(0.7)、点(0.1)...",
        "knowledge": "注意力机制", "difficulty": "中等",
    },
    {
        "stem": "小张每天和同一个大模型对话，一个月后发现模型回答质量提高了，最可能的原因是：",
        "options": [
            ("小张的提示词写得越来越好，模型本身并没有因为与他对话而进化", True),
            ("模型通过一个月的对话完成了自我学习和进化", False),
            ("模型自动收集了小张的数据进行了重新训练", False),
            ("模型记住了小张所有偏好并永久优化了自己", False),
        ],
        "analysis": "课件指出模型不会因投喂材料或交互而自我学习/进化，质量提升只能是用户Prompt能力提升的结果。",
        "knowledge": "进化误解", "difficulty": "困难",
    },
    {
        "stem": "部门经理说\u201c我把过去3年的客户投诉数据都喂给AI，让它自己总结出规律，以后就能预测投诉了\u201d。根据课件，这种做法的问题是：",
        "options": [
            ("模型不能通过\u201c喂数据\u201d自主学习规律，投诉数据只能在当次对话中作为背景信息引用", True),
            ("数据量不够大，至少需要10年数据", False),
            ("需要把数据转换成PDF格式才能喂", False),
            ("这个思路完全正确，喂够数据就行", False),
        ],
        "analysis": "课件Slide2明确：把海量数据扔给大模型就能做数据分析是错误观点。数据只能作为Context在当次对话中使用。",
        "knowledge": "数据投喂误解", "difficulty": "困难",
    },
    {
        "stem": "小王和大模型聊了10轮，感觉模型\u201c越来越懂他了\u201d。根据课件，这是因为：",
        "options": [
            ("工程化手段将前面的对话历史拼接在了每次指令中，模型本身并没有\u201c记住\u201d", True),
            ("模型通过和小王的交互进行了自我进化", False),
            ("模型的参数因为这10轮对话已经发生了改变", False),
            ("模型在后台自动训练了一个专属于小王的子模型", False),
        ],
        "analysis": "课件明确：模型没有记忆，多轮对话靠工程化手段注入历史。模型不会因交互而自我进化或改变参数。",
        "knowledge": "记忆≠进化", "difficulty": "困难",
    },
    {
        "stem": "业务同事说\u201c我在对话里给AI定了角色和规则，以后它就永远按这个规则干活了吧？\u201d正确的理解是：",
        "options": [
            ("不对，系统指令只在当前对话生效，新对话需要重新设置，模型本身没有被改变", True),
            ("对的，设置一次就永久有效", False),
            ("模型会自动保存这些规则到内部参数中", False),
            ("只要对话没删除就一直有效", False),
        ],
        "analysis": "课件指出模型没有记忆，系统指令属于当次Prompt的一部分，不改变模型本身。新对话需重新设置。",
        "knowledge": "系统指令≠永久改变", "difficulty": "困难",
    },
    {
        "stem": "小李想让模型帮忙分析一份销售数据，以下哪个 Prompt 写法最合理？",
        "options": [
            ("你是资深市场分析师，基于以下数据，输出3条核心洞察，用编号列表呈现", True),
            ("帮我分析一下", False),
            ("你必须给我最好的分析", False),
            ("分析，越详细越好", False),
        ],
        "analysis": "明确角色+输入数据+输出格式+数量约束，符合课件中“说得越清楚结果越可控”的原则。",
        "knowledge": "Prompt结构化案例", "difficulty": "容易",
    },
]

# ===================== 多选题 20 =====================
MULTI = [
    # --- 概念题 ---
    {
        "stem": "以下哪些说法体现了对大模型的常见误解？（多选）",
        "options": [
            ("把资料喂给AI，它就能自我学习并永久掌握", True),
            ("和AI多聊几轮，它就能自我进化变得更聪明", True),
            ("把海量数据扔给大模型，训练一下就能做数据分析", True),
            ("大模型本质是预测下一个词的概率模型", False),
        ],
        "analysis": "课件Slide2明确将前三项列为错误观点。模型不会因投喂/交互而自我学习或进化。最后一项是课件中的正确描述。",
        "knowledge": "常见误解辨析", "difficulty": "困难",
    },
    {
        "stem": "课件中提到的大模型分类包括：（多选）",
        "options": [
            ("大语言模型LLM（文→文）", True),
            ("视觉大模型（文本/图片→图片）", True),
            ("视频生成大模型（文本/图片→视频）", True),
            ("量子计算模型", False),
        ],
        "analysis": "课件分类包括LLM、视觉、视频、语音/音频、多模态大模型。",
        "knowledge": "模型分类", "difficulty": "容易",
    },
    {
        "stem": "课件中闭源模型的特点包括：（多选）",
        "options": [
            ("直接调用即可使用", True),
            ("数据会传给服务提供方", True),
            ("按量付费", True),
            ("可以自由修改模型内部结构", False),
        ],
        "analysis": "课件列出闭源模型特点：直接用、数据给别人、按量付费。不可修改内部。",
        "knowledge": "闭源特点", "difficulty": "容易",
    },
    {
        "stem": "根据课件，Prompt的四个组成部分是：（多选）",
        "options": [
            ("任务（Task）——必需", True),
            ("系统指令（System Instruction）——可选", True),
            ("样本示例（Examples）——可选", True),
            ("背景信息（Context）——可选", True),
        ],
        "analysis": "课件列出四个部分：任务（必需）、系统指令、样本示例、背景信息（后三者可选）。",
        "knowledge": "Prompt四组成", "difficulty": "容易",
    },
    {
        "stem": "课件中LLM输出配置参数包括：（多选）",
        "options": [
            ("Temperature", True),
            ("Top-K", True),
            ("Top-P", True),
            ("Learning Rate（学习率）", False),
        ],
        "analysis": "课件提到的输出配置包括长度控制、Temperature、Top-K、Top-P。Learning Rate是训练参数。",
        "knowledge": "输出配置", "difficulty": "中等",
    },
    {
        "stem": "课件中Google白皮书提到的Prompt最佳实践包括：（多选）",
        "options": [
            ("提供少量案例（Few-shot）", True),
            ("使用大白话", True),
            ("明确输出格式", True),
            ("尽量使用最复杂的专业术语", False),
        ],
        "analysis": "课件引用最佳实践：提供少量案例、使用大白话、明确输出格式。",
        "knowledge": "最佳实践", "difficulty": "容易",
    },
    {
        "stem": "根据课件，大语言模型推理过程包含的步骤有：（多选）",
        "options": [
            ("分词", True),
            ("词嵌入（把词语变成数字向量）", True),
            ("计算注意力关系", True),
            ("连接互联网搜索答案", False),
        ],
        "analysis": "课件展示推理步骤：分词→词嵌入→注意力→Transformer Decoder→选词输出。",
        "knowledge": "推理过程", "difficulty": "中等",
    },
    {
        "stem": "以下哪些操作会改变大模型本身的能力？（多选）",
        "options": [
            ("用海量数据重新训练模型", True),
            ("调整模型参数（微调/Fine-tuning）", True),
            ("在对话中发送一份产品资料让模型\u201c学习\u201d", False),
            ("在Prompt中提供3个示例（Few-shot）", False),
        ],
        "analysis": "课件指出投喂材料不等于训练。只有重新训练或微调才能改变模型参数；Prompt中的资料和示例只是当次引导，不改变模型。",
        "knowledge": "改变模型 vs 使用模型", "difficulty": "困难",
    },
    # --- 案例/场景题 ---
    {
        "stem": "以下哪些 Prompt 写法体现了课件中\u201c说得越清楚结果越好\u201d的原则？（多选）",
        "options": [
            ("明确写出邮件接收人：给老客户王总", True),
            ("限定字数：不超过200字", True),
            ("指定口吻：温暖不拍马屁", True),
            ("只写一个字：写", False),
        ],
        "analysis": "课件清晰Prompt示例包含接收人、字数、口吻等具体约束。",
        "knowledge": "清晰Prompt要素", "difficulty": "容易",
    },
    {
        "stem": "以下哪些属于课件中RTF框架的正确运用？（多选）",
        "options": [
            ("Role：你是资深会议总结专家", True),
            ("Task：整理决议、待办、风险、议题四项内容", True),
            ("Format：Markdown排版，短句条目", True),
            ("不给任何约束，让模型随意发挥", False),
        ],
        "analysis": "课件会议纪要案例完整展示了Role/Task/Format三要素的运用。",
        "knowledge": "RTF案例", "difficulty": "容易",
    },
    {
        "stem": "以下哪些信息会出现在多轮对话中模型\u201c实际收到的内容\u201d中？（多选）",
        "options": [
            ("用户当前的问题", True),
            ("长期记忆（用户偏好、习惯）", True),
            ("上一轮的完整问答历史", True),
            ("模型自动搜索的最新新闻", False),
        ],
        "analysis": "课件图示：模型实际收到 = 当前问题 + 记忆 + 历史Q&A，不含互联网搜索。",
        "knowledge": "多轮对话内容", "difficulty": "中等",
    },
    {
        "stem": "小王想让模型按固定格式分类葡萄酒，以下哪些做法符合课件中的建议？（多选）",
        "options": [
            ("在Prompt中给出2-3个分类示例", True),
            ("示例格式保持一致（如Name:→Type:）", True),
            ("用<examples>标签标明示例区域", True),
            ("不给任何示例直接让模型猜格式", False),
        ],
        "analysis": "课件Few-shot示例展示了给出多个格式一致的示例，用标签标注示例区域。",
        "knowledge": "Few-shot实践", "difficulty": "中等",
    },
    {
        "stem": "以下关于大语言模型生成过程的说法，哪些正确？（多选）",
        "options": [
            ("生成过程是逐词预测的", True),
            ("选词时存在概率随机性", True),
            ("即使低概率的词也可能被选中", True),
            ("每次生成的结果一定完全相同", False),
        ],
        "analysis": "课件指出：逐词预测、按概率选词、低概率词也可能被选中，所以结果有随机性。",
        "knowledge": "生成随机性", "difficulty": "中等",
    },
    {
        "stem": "以下哪些场景中，模型可以\u201c利用\u201d你提供的资料？（多选）",
        "options": [
            ("当次对话中将资料作为背景信息回答问题", True),
            ("当次对话中按资料内容做摘要和分析", True),
            ("模型永久记住资料内容，下次新对话也能回答", False),
            ("模型自动把资料融入内部参数，实现自我进化", False),
        ],
        "analysis": "课件明确：资料只能作为当次对话的Context使用，不会被模型永久记住或融入参数，因为模型没有记忆且不会自我学习。",
        "knowledge": "资料利用边界", "difficulty": "困难",
    },
    {
        "stem": "以下哪些做法可以让模糊的 Prompt 变得更有效？（多选）",
        "options": [
            ("指定角色身份（如：你是资深客户经理）", True),
            ("明确任务对象（如：写给老客户王总）", True),
            ("限定输出约束（如：不超过200字）", True),
            ("反复强调\u201c你必须认真\u201d", False),
        ],
        "analysis": "课件通过对比展示：加入角色、对象、约束可让提示从模糊变清晰可控。",
        "knowledge": "Prompt优化", "difficulty": "容易",
    },
    {
        "stem": "以下哪些场景体现了课件中\u201c系统指令\u201d的功能？（多选）",
        "options": [
            ("限定模型只回答年金相关问题", True),
            ("设定模型是养老险年金专家", True),
            ("在用户输入之前传递行为约束", True),
            ("提供具体数据表格供模型查询", False),
        ],
        "analysis": "课件系统指令示例：角色设定+范围约束，在用户输入之前传递。数据表格属于背景信息。",
        "knowledge": "系统指令功能", "difficulty": "中等",
    },
    {
        "stem": "以下哪些是使用思维链（CoT）时的正确做法？（多选）",
        "options": [
            ("将复杂任务拆解为多个步骤（如：数据提取→趋势计算→峰值预留）", True),
            ("让模型先展示推理过程再给结论", True),
            ("可以采用零样本或少样本两种形式", True),
            ("要求模型跳过思考直接给最终结果", False),
        ],
        "analysis": "课件CoT案例展示了分步拆解任务，引导模型推导过程，有Zero-shot和Few-shot两种形式。",
        "knowledge": "CoT实践", "difficulty": "中等",
    },
    {
        "stem": "根据课件\u201c大的\u201d体现在哪些方面？（多选）",
        "options": [
            ("数据量大（Qwen3学习了36万亿个token）", True),
            ("规模大（Google Gemini使用20万张H100显卡）", True),
            ("算力大（DeepSeek耗费278.8万个GPU小时）", True),
            ("用户量大（全球百亿用户在线）", False),
        ],
        "analysis": "课件从数据量、规模、算力三个维度展示LLM的「大」。用户量非模型特征。",
        "knowledge": "LLM的大", "difficulty": "中等",
    },
    {
        "stem": "以下哪些是 Prompt 中\u201c背景信息\u201d的正确用法？（多选）",
        "options": [
            ("在提示中附上数据表格供模型引用", True),
            ("提供一段材料让模型基于此回答问题", True),
            ("给出业务规则让模型遵守", True),
            ("让模型自行搜索所需信息", False),
        ],
        "analysis": "课件定义背景信息为「在提示中添加的信息，模型会在生成时使用或引用」。模型不能自行搜索。",
        "knowledge": "背景信息用法", "difficulty": "中等",
    },
    {
        "stem": "小张的 Prompt 写的是\u201c帮我写个邮件\u201d，输出不满意。以下哪些改进能提升效果？（多选）",
        "options": [
            ("补充收件人信息（如：给老客户王总）", True),
            ("补充场景和目的（如：端午问候）", True),
            ("指定口吻和字数（如：温暖不夸张、不超过200字）", True),
            ("反复加上\u201c你必须认真写\u201d", False),
        ],
        "analysis": "课件清晰Prompt示例包含接收人、场景、口吻、字数等具体约束，而非强迫式命令。",
        "knowledge": "Prompt优化案例", "difficulty": "容易",
    },
]

# ===================== 判断题 20 =====================
JUDGE = [
    # --- 概念题 ---
    {"stem": "大语言模型本质上是一个搜索引擎，通过检索来回答问题。", "correct": False,
     "analysis": "课件明确指出：大语言模型不是搜索引擎，它在\u201c想\u201d答案，不是在\u201c查\u201d答案。",
     "knowledge": "LLM vs 搜索引擎", "difficulty": "容易"},
    {"stem": "大语言模型每次生成的结果可能不同，因为选词过程存在概率随机性。", "correct": True,
     "analysis": "课件指出：预测第N+1个词时根据概率选词，即使概率小也可能被选中。",
     "knowledge": "生成随机性", "difficulty": "容易"},
    {"stem": "和大模型多聊几轮，它就会通过交互自我进化，回答越来越好。", "correct": False,
     "analysis": "课件明确：模型不会因投喂材料或交互而自我学习/进化。回答变好只可能是用户提示词能力提升。",
     "knowledge": "进化误解", "difficulty": "困难"},
    {"stem": "在对话中给AI发送一份产品手册，等于对模型进行了一次微调（Fine-tuning）。", "correct": False,
     "analysis": "课件指出投喂材料不等于训练。发送手册只是当次对话的背景信息，不改变模型参数，与微调本质不同。",
     "knowledge": "投喂≠微调", "difficulty": "困难"},
    {"stem": "Temperature、Top-P、Top-K三个参数应该同时大幅调整以获得最佳效果。", "correct": False,
     "analysis": "课件建议：通常优先调整一个即可，很少同时大幅调整三个参数。",
     "knowledge": "参数调整", "difficulty": "中等"},
    {"stem": "代码生成是大模型的基础能力，其输出存在显著随机性与不可控性。", "correct": True,
     "analysis": "课件原文。",
     "knowledge": "代码生成", "difficulty": "容易"},
    {"stem": "闭源模型按量付费，使用时数据会传给服务提供方。", "correct": True,
     "analysis": "课件闭源模型特点：直接用、数据给别人、按量付费。",
     "knowledge": "闭源模型", "difficulty": "容易"},
    {"stem": "大语言模型可以直接处理视频输入并生成视频输出。", "correct": False,
     "analysis": "课件分类中LLM是「文→文」，视频生成是另一类模型。",
     "knowledge": "模型分类", "difficulty": "容易"},
    {"stem": "大模型参数规模通常在十亿到万亿级别。", "correct": True,
     "analysis": "课件定义：大模型通常指参数规模庞大（十亿到万亿级别）的深度学习模型。",
     "knowledge": "大模型规模", "difficulty": "容易"},
    # --- 案例/场景题 ---
    {"stem": "\u201c帮我写个邮件\u201d这样的模糊提示，也能获得稳定可控的输出。", "correct": False,
     "analysis": "课件明确：这种模糊提示导致AI不知道写给谁/什么内容/什么口吻，结果随机性大。",
     "knowledge": "模糊Prompt", "difficulty": "容易"},
    {"stem": "\u201c你是养老险年金专家，只能回答年金相关问题\u201d属于Prompt四组成中的\u201c系统指令\u201d。", "correct": True,
     "analysis": "课件示例将角色设定和行为约束归为系统指令。",
     "knowledge": "系统指令", "difficulty": "容易"},
    {"stem": "在Prompt中提供2-3个输入输出示例来引导格式，等同于对模型进行了一次微调。", "correct": False,
     "analysis": "课件定义Few-shot是在提示中添加示例，属于Prompt工程，不等于微调，不改变模型参数。",
     "knowledge": "Few-shot≠微调", "difficulty": "困难"},
    {"stem": "思维链（CoT）的目的是让模型跳过思考过程，直接给出最终答案。", "correct": False,
     "analysis": "课件指出CoT是让模型先打草稿、分步推导，恰恰相反。",
     "knowledge": "CoT", "difficulty": "中等"},
    {"stem": "给AI投喂材料就能让它自我学习并帮忙干活，这种说法是正确的。", "correct": False,
     "analysis": "课件Slide2将此列为常见错误观点。投喂材料只能作为当次对话的背景信息，不能让模型自我学习。",
     "knowledge": "投喂学习误解", "difficulty": "容易"},
    {"stem": "多轮对话中模型\u201c越来越懂你\u201d，是因为模型通过与你的交互完成了自我进化。", "correct": False,
     "analysis": "课件指出模型没有记忆，多轮对话是工程化注入历史，模型不会因交互而自我进化或改变参数。",
     "knowledge": "进化误解", "difficulty": "困难"},
    {"stem": "\u201c严格使用Markdown排版，分成4个小标题，全部用短句条目\u201d属于RTF框架中的Format。", "correct": True,
     "analysis": "课件RTF示例中此内容对应Format（格式）要素。",
     "knowledge": "RTF-Format", "difficulty": "容易"},
    {"stem": "使用RTF框架写Prompt时，Role（角色）、Task（任务）、Format（格式）缺一不可。", "correct": False,
     "analysis": "课件Prompt组成中只有Task是必需的；RTF是推荐框架但Role和Format属可选优化。",
     "knowledge": "RTF灵活性", "difficulty": "中等"},
    {"stem": "大模型生成代码完全没有随机性，每次输出都是确定的。", "correct": False,
     "analysis": "课件明确指出代码生成存在显著随机性与不可控性。",
     "knowledge": "代码随机性", "difficulty": "容易"},
    {"stem": "将复杂需求拆解为\u201c理解意图→拆解模块→补全细节→生成提示词\u201d是课件中展示的有效方法。", "correct": True,
     "analysis": "课件应用案例展示了四步拆解法。",
     "knowledge": "任务拆解", "difficulty": "容易"},
    {"stem": "在对话中给模型设定的\u201c角色\u201d和\u201c规则\u201d是永久有效的，下次新对话也能保留。", "correct": False,
     "analysis": "课件指出模型没有记忆，系统指令只在当次对话生效，新对话需重新设置。",
     "knowledge": "系统指令时效", "difficulty": "困难"},
]


def main():
    for q in SINGLE: q.setdefault("category", CAT); q.setdefault("score", 2)
    for q in MULTI:  q.setdefault("category", CAT); q.setdefault("score", 2)
    for q in JUDGE:  q.setdefault("category", CAT); q.setdefault("score", 2)

    assert len(SINGLE) == 30, f"单选题数量={len(SINGLE)} 应该30"
    assert len(MULTI)  == 20, f"多选题数量={len(MULTI)} 应该20"
    assert len(JUDGE)  == 20, f"判断题数量={len(JUDGE)} 应该20"

    out = os.path.abspath(os.path.join(os.path.dirname(__file__), "..",
                                         "第01课_大模型基础与Prompt工程_题库_v2.xlsx"))
    build_workbook("第01课 · 大模型基础与 Prompt 工程",
                    SINGLE, MULTI, JUDGE, out)


if __name__ == "__main__":
    main()
