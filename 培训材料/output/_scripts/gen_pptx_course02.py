# -*- coding: utf-8 -*-
"""
第02课 · 智能体与工具协同  (业务版 · 军师+装备类比贯穿)
依赖： python-pptx
"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

# ===== 设计常量 =====
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

NAVY  = RGBColor(0x0E, 0x2A, 0x47)
NAVY2 = RGBColor(0x16, 0x3A, 0x66)
ORANGE = RGBColor(0xFF, 0x6A, 0x3D)
ORANGE_LT = RGBColor(0xFF, 0x8D, 0x5C)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
TEXT  = RGBColor(0x1F, 0x2A, 0x44)
SUB   = RGBColor(0x5A, 0x6B, 0x90)
LIGHT = RGBColor(0xF4, 0xF6, 0xFB)
GREY  = RGBColor(0xE5, 0xEA, 0xF3)
SKY   = RGBColor(0x4C, 0x7C, 0xFF)
GREEN_LT = RGBColor(0xE9, 0xF6, 0xEC)
GREEN_DK = RGBColor(0x27, 0x76, 0x4D)
RED_DK = RGBColor(0xC0, 0x39, 0x2B)

COURSE_TITLE = "第02课 · 智能体与工具协同"
COURSE_HINT  = "AI驱动未来 · 全员提升计划 · 初级"
FONT = "PingFang SC"

# ===== 工具函数 =====
def add_rect(slide, left, top, w, h, fill, line=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, w, h)
    shp.fill.solid(); shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line; shp.line.width = Pt(0.75)
    shp.shadow.inherit = False
    return shp

def add_round_rect(slide, left, top, w, h, fill, line=None, corner=0.08):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, w, h)
    shp.adjustments[0] = corner
    shp.fill.solid(); shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line; shp.line.width = Pt(0.75)
    shp.shadow.inherit = False
    return shp

def add_text(slide, left, top, w, h, text, *, size=18, bold=False,
             color=TEXT, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font=FONT):
    tb = slide.shapes.add_textbox(left, top, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05); tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.02); tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        run = p.add_run(); run.text = ln
        f = run.font
        f.name = font; f.size = Pt(size); f.bold = bold
        f.color.rgb = color
    return tb

# ===== 页眉/页脚 =====
def draw_chrome(slide, page_no, total):
    add_rect(slide, 0, 0, SLIDE_W, Inches(0.08), ORANGE)
    add_text(slide, Inches(0.5), Inches(0.18), Inches(8), Inches(0.3),
             COURSE_TITLE, size=12, color=SUB)
    add_text(slide, Inches(0.5), Inches(0.42), Inches(8), Inches(0.25),
             COURSE_HINT, size=9, color=SUB)
    add_text(slide, Inches(11.5), Inches(0.18), Inches(1.5), Inches(0.3),
             f"{page_no:02d} / {total:02d}", size=12, color=NAVY,
             align=PP_ALIGN.RIGHT, bold=True)
    add_rect(slide, 0, Inches(7.32), SLIDE_W, Inches(0.18), NAVY)
    add_text(slide, Inches(0.5), Inches(7.32), Inches(8), Inches(0.18),
             "EGIS · 全员AI能力提升计划", size=9, color=WHITE,
             anchor=MSO_ANCHOR.MIDDLE)
    add_text(slide, Inches(8.5), Inches(7.32), Inches(4.3), Inches(0.18),
             "让 AI 成为每个人的工作伙伴", size=9, color=ORANGE_LT,
             align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)

def draw_section_header(slide, kicker, title):
    add_text(slide, Inches(0.5), Inches(0.85), Inches(6), Inches(0.32),
             kicker, size=11, color=ORANGE, bold=True)
    add_text(slide, Inches(0.5), Inches(1.10), Inches(12), Inches(0.65),
             title, size=28, color=NAVY, bold=True)
    add_rect(slide, Inches(0.5), Inches(1.78), Inches(0.5), Inches(0.05), ORANGE)

# ===== 幻灯片 =====
def slide_cover(prs, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_rect(slide, 0, 0, SLIDE_W, SLIDE_H, NAVY)
    add_rect(slide, 0, 0, Inches(0.3), SLIDE_H, ORANGE)

    circle = slide.shapes.add_shape(MSO_SHAPE.OVAL,
                                     Inches(9.5), Inches(-1.5),
                                     Inches(6), Inches(6))
    circle.fill.solid(); circle.fill.fore_color.rgb = NAVY2
    circle.line.fill.background()
    circle2 = slide.shapes.add_shape(MSO_SHAPE.OVAL,
                                     Inches(10.5), Inches(4.5),
                                     Inches(3.5), Inches(3.5))
    circle2.fill.solid(); circle2.fill.fore_color.rgb = ORANGE
    circle2.line.fill.background()

    add_text(slide, Inches(0.9), Inches(1.2), Inches(8), Inches(0.5),
             "AI 驱动未来 · 全员提升计划", size=14, color=ORANGE_LT, bold=True)
    add_text(slide, Inches(0.9), Inches(1.7), Inches(10), Inches(0.6),
             "L1 初级 · 第 02 课", size=18, color=WHITE)
    add_text(slide, Inches(0.9), Inches(2.5), Inches(11), Inches(2.0),
             "智能体与工具协同", size=60, color=WHITE, bold=True)
    add_text(slide, Inches(0.9), Inches(4.4), Inches(10), Inches(0.6),
             "从 \u201C会说\u201D 到 \u201C会做\u201D：让 AI 真的帮你干活",
             size=20, color=ORANGE_LT)
    add_text(slide, Inches(0.9), Inches(5.2), Inches(10), Inches(0.5),
             "上一课我们认识了厨师 —— 这一课，我们给他装上一双手。",
             size=15, color=GREY)
    add_text(slide, Inches(0.9), Inches(6.6), Inches(10), Inches(0.4),
             "讲师 / 待定          时长 / 60 分钟          课后 / 50 题考试 + 1 个练习作业",
             size=12, color=ORANGE_LT)

def slide_objectives(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "01 · LEARNING OBJECTIVES", "学完本课你能做到")

    items = [
        ("1", "看懂智能体（Agent）是什么", "用 \u201C军师+装备\u201D 类比，一句话讲清楚"),
        ("2", "理解 \u201C工具\u201D 这件事", "工具其实是代码工程的产物，是 Agent 的 \u201C装备\u201D"),
        ("3", "明白多工具如何协同", "串行 / 并行 / 条件分支，三种典型编排"),
        ("4", "能判断业务场景该不该用 Agent", "Agent vs 工作流 vs 单次问答，选对工具"),
    ]
    top = Inches(2.2); box_h = Inches(1.05); gap = Inches(0.18)
    for i, (no, title, desc) in enumerate(items):
        y = top + (box_h + gap) * i
        add_round_rect(slide, Inches(0.5), y, Inches(12.3), box_h, LIGHT)
        add_round_rect(slide, Inches(0.75), y + Inches(0.18),
                        Inches(0.7), Inches(0.7), ORANGE, corner=0.5)
        add_text(slide, Inches(0.75), y + Inches(0.18),
                 Inches(0.7), Inches(0.7),
                 no, size=22, color=WHITE, bold=True,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, Inches(1.7), y + Inches(0.15), Inches(10), Inches(0.45),
                 title, size=18, color=NAVY, bold=True)
        add_text(slide, Inches(1.7), y + Inches(0.55),
                 Inches(10.5), Inches(0.5),
                 desc, size=12, color=SUB)

def slide_why_agent(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "02 · 为什么需要 Agent", "光会说，还不够 —— 业务要 \u201C真的干活\u201D")

    # 左：大模型只能说
    add_round_rect(slide, Inches(0.5), Inches(2.1), Inches(6.0), Inches(4.9), LIGHT)
    add_text(slide, Inches(0.7), Inches(2.3), Inches(5.6), Inches(0.5),
             "🗣️ 单纯的大模型", size=14, color=ORANGE, bold=True)
    add_text(slide, Inches(0.7), Inches(2.85), Inches(5.6), Inches(0.5),
             "只会 \u201C说\u201D，不会 \u201C做\u201D", size=20, color=NAVY, bold=True)
    add_text(slide, Inches(0.7), Inches(3.6), Inches(5.6), Inches(3.0),
             "用户：\u201C帮我订一间明天下午3点的会议室。\u201D\n\n"
             "大模型：\n"
             "  \u201C建议您打开会议系统，\n"
             "   选择会议室并提交申请……\u201D\n\n"
             "→ 它只能给建议，不能动手。\n"
             "→ 用户：那我自己干就完了。",
             size=12, color=TEXT)

    # 右：Agent能做
    add_round_rect(slide, Inches(6.8), Inches(2.1), Inches(6.0), Inches(4.9), NAVY)
    add_text(slide, Inches(7.0), Inches(2.3), Inches(5.6), Inches(0.5),
             "🤖 智能体 (Agent)", size=14, color=ORANGE_LT, bold=True)
    add_text(slide, Inches(7.0), Inches(2.85), Inches(5.6), Inches(0.5),
             "会说，还会 \u201C真的去做\u201D", size=20, color=WHITE, bold=True)
    add_text(slide, Inches(7.0), Inches(3.6), Inches(5.6), Inches(3.2),
             "用户：\u201C帮我订一间明天下午3点的会议室。\u201D\n\n"
             "Agent：\n"
             "  1. 查询会议室空闲（调OA工具）\n"
             "  2. 选定一间，提交申请\n"
             "  3. 发邀请邮件给参会人\n"
             "  4. 把会议加到大家日历上\n\n"
             "→ 它不只是说，它真的做完了。",
             size=12, color=GREY)

def slide_what_is_agent(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "03 · 什么是智能体", "Agent = 能自主决策 + 采取行动的程序")

    # 顶部定义
    add_round_rect(slide, Inches(0.5), Inches(2.1), Inches(12.3), Inches(1.3),
                    NAVY)
    add_text(slide, Inches(0.9), Inches(2.2), Inches(11.5), Inches(0.4),
             "定义", size=12, color=ORANGE_LT, bold=True)
    add_text(slide, Inches(0.9), Inches(2.5), Inches(11.5), Inches(0.8),
             "智能体（Agent）是能基于自身知识 自主决策，并 采取行动 以实现目标的 程序。",
             size=18, color=WHITE)

    # 类比：军师+装备
    add_round_rect(slide, Inches(0.5), Inches(3.6), Inches(12.3), Inches(3.4),
                    LIGHT)
    add_text(slide, Inches(0.75), Inches(3.75), Inches(11.8), Inches(0.5),
             "🎯 关键类比：把 Agent 想成 \u201C军师 + 一双手 + 一套装备\u201D",
             size=16, color=NAVY, bold=True)

    # 三块
    items = [
        ("🧠", "军师 = 大模型",
         "负责思考、判断、决策\n（上一课讲的那位 \u201C博学厨师\u201D）"),
        ("🤲", "一双手 = 行动框架",
         "负责执行决策、调用工具\n等真正动手做事的代码"),
        ("🧰", "一套装备 = 工具(Tool)",
         "望远镜、手机、计算器、登录账号…\n让 Agent 能感知世界、操作系统"),
    ]
    top = Inches(4.4); card_w = Inches(3.95); gap = Inches(0.12)
    for i, (icon, t, d) in enumerate(items):
        x = Inches(0.5) + (card_w + gap) * i
        add_round_rect(slide, x, top, card_w, Inches(2.45), WHITE)
        add_round_rect(slide, x + Inches(0.25), top + Inches(0.25),
                        Inches(0.85), Inches(0.85), ORANGE, corner=0.5)
        add_text(slide, x + Inches(0.25), top + Inches(0.25),
                 Inches(0.85), Inches(0.85),
                 icon, size=22, color=WHITE,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, x + Inches(1.2), top + Inches(0.3),
                 card_w - Inches(1.4), Inches(0.5),
                 t, size=16, color=NAVY, bold=True)
        add_text(slide, x + Inches(0.3), top + Inches(1.25),
                 card_w - Inches(0.6), Inches(1.1),
                 d, size=12, color=SUB)

def slide_agent_loop(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "04 · Agent 的四件事", "感知 → 思考 → 决策 → 行动")

    steps = [
        ("感知", "👀", "Perceive",
         "听懂你说啥、看到当前状态",
         "听到 \u201C订会议室\u201D"),
        ("思考", "🧠", "Think",
         "用大模型分析：\n需要哪几步？哪些工具？",
         "需要查可用 → 预订 → 通知"),
        ("决策", "🎯", "Decide",
         "选一个工具，给它准备好参数",
         "调用 \u201C会议室查询\u201D 工具"),
        ("行动", "🤲", "Act",
         "真的执行，把结果再喂回大模型",
         "拿到结果，决定下一步"),
    ]
    top = Inches(2.2); card_w = Inches(3.05); gap = Inches(0.1)
    for i, (k, icon, en, d, eg) in enumerate(steps):
        x = Inches(0.5) + (card_w + gap) * i
        add_round_rect(slide, x, top, card_w, Inches(4.3), LIGHT)
        add_round_rect(slide, x + Inches(0.3), top + Inches(0.3),
                        Inches(0.85), Inches(0.85), ORANGE, corner=0.5)
        add_text(slide, x + Inches(0.3), top + Inches(0.3),
                 Inches(0.85), Inches(0.85),
                 icon, size=22, color=WHITE,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, x + Inches(1.25), top + Inches(0.3),
                 card_w - Inches(1.4), Inches(0.5),
                 k, size=18, color=NAVY, bold=True)
        add_text(slide, x + Inches(1.25), top + Inches(0.75),
                 card_w - Inches(1.4), Inches(0.4),
                 en, size=10, color=SUB)
        add_text(slide, x + Inches(0.3), top + Inches(1.45),
                 card_w - Inches(0.6), Inches(1.6),
                 d, size=12, color=TEXT)
        # 例子
        add_round_rect(slide, x + Inches(0.3), top + Inches(3.0),
                        card_w - Inches(0.6), Inches(1.1), NAVY)
        add_text(slide, x + Inches(0.4), top + Inches(3.05),
                 card_w - Inches(0.8), Inches(0.3),
                 "举例", size=10, color=ORANGE_LT)
        add_text(slide, x + Inches(0.4), top + Inches(3.3),
                 card_w - Inches(0.8), Inches(0.8),
                 eg, size=11, color=WHITE)
        # 连接箭头
        if i < len(steps) - 1:
            arrow_x = x + card_w + Inches(-0.05)
            arrow = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW,
                                            arrow_x, top + Inches(2.0),
                                            Inches(0.2), Inches(0.3))
            arrow.fill.solid(); arrow.fill.fore_color.rgb = ORANGE
            arrow.line.fill.background()

    add_text(slide, Inches(0.5), Inches(6.7), Inches(12.3), Inches(0.4),
             "这是一个 \u201C循环\u201D：每行动一次，结果会再回到思考，决定下一步。直到任务完成。",
             size=13, color=SUB, align=PP_ALIGN.CENTER)

def slide_what_is_tool_analogy(prs, total, page):
    """工具的类比页（先类比）"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "05 · 什么是 \u201C工具\u201D（先类比）",
                          "工具 = Agent 这位 \u201C军师\u201D 的装备")

    # 左：军师 + 装备 大图
    add_round_rect(slide, Inches(0.5), Inches(2.1), Inches(6.0), Inches(4.9), NAVY)
    add_text(slide, Inches(0.75), Inches(2.3), Inches(5.5), Inches(0.5),
             "🎯 一个军师的装备库", size=14, color=ORANGE_LT, bold=True)

    items = [
        ("🔭", "望远镜", "看清远方的战场情况", "→ 让 Agent 能查询实时信息"),
        ("📞", "传令兵 / 电话", "把命令传出去、让别人去办", "→ 让 Agent 能发邮件、订会议"),
        ("🧮", "算盘 / 计算器", "精确地算钱、算粮草", "→ 让 Agent 能精确算数"),
        ("🗝️", "印信 / 通行牌", "进出仓库、查看机密", "→ 让 Agent 能登录系统、查数据"),
    ]
    row_h = Inches(0.95)
    top = Inches(2.85)
    for i, (icon, name, role, mapping) in enumerate(items):
        y = top + row_h * i
        add_round_rect(slide, Inches(0.7), y, Inches(0.7), Inches(0.7),
                        ORANGE, corner=0.5)
        add_text(slide, Inches(0.7), y, Inches(0.7), Inches(0.7),
                 icon, size=18, color=WHITE,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, Inches(1.5), y, Inches(4.7), Inches(0.4),
                 name + " · " + role, size=13, color=WHITE, bold=True,
                 anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, Inches(1.5), y + Inches(0.4), Inches(4.7), Inches(0.5),
                 mapping, size=11, color=ORANGE_LT)

    # 右：一句话总结 + 桥接到下一页
    add_round_rect(slide, Inches(6.8), Inches(2.1), Inches(6.0), Inches(4.9), LIGHT)
    add_text(slide, Inches(7.0), Inches(2.3), Inches(5.6), Inches(0.5),
             "💡 一句话理解", size=14, color=ORANGE, bold=True)
    add_text(slide, Inches(7.0), Inches(2.75), Inches(5.6), Inches(1.6),
             "工具 = Agent 的 \u201C装备\u201D，\n让它能 看见、能动手、能算、能调系统。",
             size=18, color=NAVY, bold=True)

    add_round_rect(slide, Inches(7.0), Inches(4.5), Inches(5.6), Inches(2.4),
                    WHITE, line=GREY)
    add_text(slide, Inches(7.2), Inches(4.65), Inches(5.2), Inches(0.4),
             "为什么需要工具？", size=12, color=ORANGE, bold=True)
    add_text(slide, Inches(7.2), Inches(5.0), Inches(5.2), Inches(1.9),
             "因为 \u201C军师\u201D（大模型）本身：\n"
             "  • 看不到实时世界（没望远镜）\n"
             "  • 算不准复杂账（没计算器）\n"
             "  • 没有权限进你公司系统（没印信）\n\n"
             "→ 装上工具，他才真的能干活。",
             size=12, color=TEXT)

def slide_tool_is_code(prs, total, page):
    """工具是代码工程的产物 - 解释 + 桥接到举例"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "06 · 工具到底是什么",
                          "工具 = 程序员把 \u201C一段代码能做的事\u201D 包装成的 \u201C技能卡片\u201D")

    # 左：示意图 - 代码 -> 工具卡片 -> 大模型使用
    add_round_rect(slide, Inches(0.5), Inches(2.1), Inches(7.5), Inches(4.9), LIGHT)
    add_text(slide, Inches(0.7), Inches(2.25), Inches(7.1), Inches(0.4),
             "从代码到 \u201C工具\u201D 的三步", size=13, color=NAVY, bold=True)

    # step 1
    add_round_rect(slide, Inches(0.7), Inches(2.75), Inches(7.1), Inches(1.2),
                    WHITE, line=GREY)
    add_round_rect(slide, Inches(0.85), Inches(2.95), Inches(0.7), Inches(0.7),
                    ORANGE, corner=0.18)
    add_text(slide, Inches(0.85), Inches(2.95), Inches(0.7), Inches(0.7),
             "1", size=20, color=WHITE, bold=True,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    add_text(slide, Inches(1.7), Inches(2.85), Inches(6.0), Inches(0.4),
             "程序员写一段代码，能做某件事",
             size=14, color=NAVY, bold=True)
    add_text(slide, Inches(1.7), Inches(3.2), Inches(6.0), Inches(0.7),
             "比如：连数据库，按身份证号查保单信息；调天气API，返回今日天气。",
             size=11, color=SUB)

    # step 2
    add_round_rect(slide, Inches(0.7), Inches(4.05), Inches(7.1), Inches(1.2),
                    WHITE, line=GREY)
    add_round_rect(slide, Inches(0.85), Inches(4.25), Inches(0.7), Inches(0.7),
                    ORANGE, corner=0.18)
    add_text(slide, Inches(0.85), Inches(4.25), Inches(0.7), Inches(0.7),
             "2", size=20, color=WHITE, bold=True,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    add_text(slide, Inches(1.7), Inches(4.15), Inches(6.0), Inches(0.4),
             "把这段代码 \u201C包装\u201D 成大模型听得懂的描述",
             size=14, color=NAVY, bold=True)
    add_text(slide, Inches(1.7), Inches(4.5), Inches(6.0), Inches(0.7),
             "写清楚：这个工具叫啥、能干啥、需要几个参数、返回什么。",
             size=11, color=SUB)

    # step 3
    add_round_rect(slide, Inches(0.7), Inches(5.35), Inches(7.1), Inches(1.4),
                    NAVY)
    add_round_rect(slide, Inches(0.85), Inches(5.55), Inches(0.7), Inches(0.7),
                    ORANGE, corner=0.18)
    add_text(slide, Inches(0.85), Inches(5.55), Inches(0.7), Inches(0.7),
             "3", size=20, color=WHITE, bold=True,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    add_text(slide, Inches(1.7), Inches(5.45), Inches(6.0), Inches(0.4),
             "大模型在需要的时候，\u201C按一下\u201D 这张技能卡",
             size=14, color=ORANGE_LT, bold=True)
    add_text(slide, Inches(1.7), Inches(5.8), Inches(6.0), Inches(0.9),
             "它说一句 \u201C我要查张三的保单\u201D，框架自动跑那段代码，\n"
             "把结果再喂回模型，让它继续推进任务。",
             size=11, color=GREY)

    # 右：技能卡片示意
    add_round_rect(slide, Inches(8.3), Inches(2.1), Inches(4.5), Inches(4.9),
                    NAVY)
    add_text(slide, Inches(8.5), Inches(2.25), Inches(4.1), Inches(0.4),
             "🃏 一张 \u201C技能卡\u201D 长啥样", size=13, color=ORANGE_LT, bold=True)
    add_round_rect(slide, Inches(8.5), Inches(2.7), Inches(4.1), Inches(4.1),
                    WHITE)
    add_text(slide, Inches(8.7), Inches(2.85), Inches(3.8), Inches(0.4),
             "工具名", size=10, color=SUB)
    add_text(slide, Inches(8.7), Inches(3.15), Inches(3.8), Inches(0.4),
             "query_policy_by_idcard", size=14, color=NAVY, bold=True)
    add_text(slide, Inches(8.7), Inches(3.65), Inches(3.8), Inches(0.4),
             "做什么", size=10, color=SUB)
    add_text(slide, Inches(8.7), Inches(3.95), Inches(3.8), Inches(0.6),
             "按身份证号查询客户的保单信息",
             size=12, color=TEXT)
    add_text(slide, Inches(8.7), Inches(4.7), Inches(3.8), Inches(0.4),
             "需要的参数", size=10, color=SUB)
    add_text(slide, Inches(8.7), Inches(5.0), Inches(3.8), Inches(0.6),
             "id_card：客户身份证号码",
             size=12, color=TEXT)
    add_text(slide, Inches(8.7), Inches(5.75), Inches(3.8), Inches(0.4),
             "会返回什么", size=10, color=SUB)
    add_text(slide, Inches(8.7), Inches(6.05), Inches(3.8), Inches(0.8),
             "保单号、险种、保额、生效日期…",
             size=12, color=TEXT)

def slide_tool_examples(prs, total, page):
    """工具的三大类典型例子（再举例）"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "07 · 工具的三大类（举例）",
                          "上下文获取 / 业务功能 / 办公功能")

    groups = [
        ("📡", "上下文获取类",
         "让 AI \u201C看到\u201D 它本来看不到的世界",
         [
             "查保单信息（连保单系统）",
             "查实时天气（调天气 API）",
             "查股价 / 汇率（调金融数据）",
             "搜索公司知识库 / RAG",
         ]),
        ("💼", "业务功能类",
         "让 AI 在你公司业务系统里 \u201C真的下单\u201D",
         [
             "提交核保申请",
             "发起 / 审批理赔",
             "客户工单创建与流转",
             "产品配置查询与变更",
         ]),
        ("🗂️", "办公功能类",
         "让 AI 帮你处理日常通用事务",
         [
             "订会议室、发会议邀请",
             "收发邮件、查日历空闲",
             "在 IM 里发消息提醒",
             "上传 / 下载附件",
         ]),
    ]
    top = Inches(2.1); card_w = Inches(3.95); gap = Inches(0.12)
    for i, (icon, name, desc, lst) in enumerate(groups):
        x = Inches(0.5) + (card_w + gap) * i
        add_round_rect(slide, x, top, card_w, Inches(4.8), LIGHT)
        add_round_rect(slide, x + Inches(0.25), top + Inches(0.25),
                        Inches(0.9), Inches(0.9), ORANGE, corner=0.18)
        add_text(slide, x + Inches(0.25), top + Inches(0.25),
                 Inches(0.9), Inches(0.9),
                 icon, size=24, color=WHITE,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, x + Inches(1.25), top + Inches(0.3),
                 card_w - Inches(1.4), Inches(0.5),
                 name, size=16, color=NAVY, bold=True)
        add_text(slide, x + Inches(1.25), top + Inches(0.8),
                 card_w - Inches(1.4), Inches(0.4),
                 desc, size=10, color=SUB)
        # 例子
        for j, it in enumerate(lst):
            y2 = top + Inches(1.5) + Inches(0.65) * j
            add_round_rect(slide, x + Inches(0.3), y2,
                            card_w - Inches(0.6), Inches(0.55), WHITE,
                            line=GREY)
            add_round_rect(slide, x + Inches(0.42), y2 + Inches(0.18),
                            Inches(0.18), Inches(0.18), ORANGE, corner=0.5)
            add_text(slide, x + Inches(0.7), y2, card_w - Inches(1.0),
                     Inches(0.55),
                     it, size=11, color=TEXT, anchor=MSO_ANCHOR.MIDDLE)

    add_text(slide, Inches(0.5), Inches(7.0), Inches(12.3), Inches(0.3),
             "记住：所有工具都是程序员写出来的 —— 业务想用某个工具，先想 \u201C它存不存在\u201D。",
             size=12, color=ORANGE, bold=True, align=PP_ALIGN.CENTER)

def slide_function_calling(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "08 · 工具调用机制", "大模型怎么 \u201C按下\u201D 那张技能卡？")

    # 整页一个流程图
    add_text(slide, Inches(0.5), Inches(2.05), Inches(12.3), Inches(0.3),
             "用业务话讲：大模型并不直接动手，而是 \u201C填表 → 交给框架 → 拿到结果 → 继续思考\u201D",
             size=12, color=SUB)

    steps = [
        ("用户提问", "我要查张三（330106...）的保单",
         WHITE, NAVY),
        ("大模型决策", "我需要调用工具 query_policy_by_idcard\n参数：id_card = 330106...",
         LIGHT, NAVY),
        ("框架执行代码", "真的去连保单系统，拿到结果\n（这一步是确定性的代码执行）",
         ORANGE, WHITE),
        ("结果回流大模型", "工具返回：保单号P001、险种养老、保额50万…",
         LIGHT, NAVY),
        ("用人话答复用户", "\u201C张三的养老险保单 P001，保额 50 万…\u201D",
         NAVY, WHITE),
    ]
    top = Inches(2.5)
    card_h = Inches(0.85)
    for i, (t, d, bg, fg) in enumerate(steps):
        y = top + (card_h + Inches(0.12)) * i
        add_round_rect(slide, Inches(0.5), y, Inches(12.3), card_h, bg,
                        line=GREY)
        # 序号
        add_round_rect(slide, Inches(0.65), y + Inches(0.18),
                        Inches(0.5), Inches(0.5),
                        ORANGE if bg != ORANGE else NAVY, corner=0.5)
        num_color = WHITE
        add_text(slide, Inches(0.65), y + Inches(0.18),
                 Inches(0.5), Inches(0.5),
                 str(i + 1), size=14, color=num_color, bold=True,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, Inches(1.35), y + Inches(0.1),
                 Inches(3.5), Inches(0.4),
                 t, size=15, color=fg, bold=True)
        add_text(slide, Inches(5.0), y + Inches(0.1),
                 Inches(7.2), Inches(0.7),
                 d, size=12, color=fg if fg == WHITE else TEXT)

def slide_react(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "09 · ReAct 范式", "想 → 做 → 看结果 → 再想（循环往复）")

    # 左：循环示意
    add_round_rect(slide, Inches(0.5), Inches(2.1), Inches(6.0), Inches(4.9), LIGHT)
    add_text(slide, Inches(0.7), Inches(2.25), Inches(5.6), Inches(0.4),
             "Re = Reasoning（推理思考）  +  Act = Acting（行动）",
             size=12, color=SUB)
    steps = [
        ("💭", "Thought · 想", "我现在该做什么？需要哪个工具？"),
        ("🛠️", "Action · 做", "调用某个工具，传入参数"),
        ("👀", "Observation · 看", "观察工具返回的结果"),
        ("🔁", "Loop · 再想", "结果够了吗？不够就再来一轮"),
    ]
    top = Inches(2.85)
    for i, (icon, t, d) in enumerate(steps):
        y = top + Inches(1.0) * i
        add_round_rect(slide, Inches(0.7), y, Inches(0.7), Inches(0.7),
                        ORANGE, corner=0.5)
        add_text(slide, Inches(0.7), y, Inches(0.7), Inches(0.7),
                 icon, size=18, color=WHITE,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, Inches(1.5), y, Inches(4.7), Inches(0.4),
                 t, size=15, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, Inches(1.5), y + Inches(0.35), Inches(4.7),
                 Inches(0.5),
                 d, size=11, color=SUB)

    # 右：一段真实日志样例
    add_round_rect(slide, Inches(6.8), Inches(2.1), Inches(6.0), Inches(4.9), NAVY)
    add_text(slide, Inches(7.0), Inches(2.25), Inches(5.6), Inches(0.4),
             "🧾 一个真实 Agent 的内心独白", size=13, color=ORANGE_LT, bold=True)
    add_text(slide, Inches(7.0), Inches(2.7), Inches(5.6), Inches(4.2),
             "Thought：客户要查保单，我得用查询工具。\n"
             "Action：query_policy_by_idcard(330106...)\n"
             "Observation：拿到保单 P001，养老险，50万\n\n"
             "Thought：客户还问了去年理赔，再查理赔。\n"
             "Action：query_claims(330106...)\n"
             "Observation：去年无理赔记录\n\n"
             "Thought：信息够了，可以给答复。\n"
             "Action：用自然语言整合答复用户。",
             size=11, color=GREY, font="Menlo")

def slide_case_meeting(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "10 · 案例：订会议 Agent", "一个会订会议室的小帮手是怎么干活的")

    # 顶部需求
    add_round_rect(slide, Inches(0.5), Inches(2.1), Inches(12.3), Inches(0.9),
                    NAVY)
    add_text(slide, Inches(0.7), Inches(2.2), Inches(11.9), Inches(0.3),
             "用户说：", size=11, color=ORANGE_LT)
    add_text(slide, Inches(0.7), Inches(2.5), Inches(11.9), Inches(0.4),
             "\u201C帮我订一间明天下午3点的会议室，参会人：张三、李四、王五，60分钟。\u201D",
             size=16, color=WHITE, bold=True)

    # 步骤
    steps = [
        ("①", "查会议室可用", "调用 list_meeting_rooms(start, end)",
         "返回：3 个空闲会议室"),
        ("②", "查参会人空闲", "调用 check_calendar([张三, 李四, 王五])",
         "返回：所有人都空闲"),
        ("③", "提交会议申请", "调用 book_room(room_id, start, end)",
         "返回：预订成功，会议号 M2026..."),
        ("④", "发送邀请邮件", "调用 send_invite(meeting_id, attendees)",
         "返回：3 封邀请已发出"),
    ]
    top = Inches(3.2)
    card_h = Inches(0.85)
    for i, (no, t, action, ret) in enumerate(steps):
        y = top + (card_h + Inches(0.1)) * i
        add_round_rect(slide, Inches(0.5), y, Inches(12.3), card_h, LIGHT)
        add_round_rect(slide, Inches(0.65), y + Inches(0.17),
                        Inches(0.55), Inches(0.55), ORANGE, corner=0.5)
        add_text(slide, Inches(0.65), y + Inches(0.17),
                 Inches(0.55), Inches(0.55),
                 no, size=18, color=WHITE, bold=True,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, Inches(1.4), y + Inches(0.1),
                 Inches(3.0), Inches(0.7),
                 t, size=14, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, Inches(4.5), y + Inches(0.05), Inches(4.5),
                 Inches(0.4),
                 action, size=11, color=ORANGE, font="Menlo", bold=True)
        add_text(slide, Inches(4.5), y + Inches(0.45), Inches(4.5),
                 Inches(0.35),
                 "→ " + ret, size=11, color=SUB)
        add_text(slide, Inches(9.2), y + Inches(0.1),
                 Inches(3.0), Inches(0.7),
                 "" if i < 3 else "✅ 完成", size=14,
                 color=GREEN_DK if i == 3 else NAVY,
                 bold=True, anchor=MSO_ANCHOR.MIDDLE,
                 align=PP_ALIGN.RIGHT)

    add_text(slide, Inches(0.5), Inches(6.95), Inches(12.3), Inches(0.35),
             "看 —— 这四步全部是 Agent 自己完成的，用户只说了一句话。",
             size=12, color=ORANGE, bold=True, align=PP_ALIGN.CENTER)

def slide_orchestration(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "11 · 多工具编排", "串行 / 并行 / 条件分支")

    items = [
        ("➡️", "串行（最常见）",
         "一个工具的结果\n是下一个工具的输入",
         "查保单 → 拿到产品ID → 查产品费率",
         "适合：步骤明确、有先后依赖"),
        ("⇉", "并行",
         "多个工具同时调用\n结果合并",
         "同时查 客户基本信息 / 历史保单 / 历史理赔",
         "适合：互不依赖、要节省时间"),
        ("🔀", "条件分支",
         "根据结果选择不同分支",
         "若有逾期 → 走风控；否则 → 走快速核保",
         "适合：业务规则复杂、需要分情况"),
    ]
    top = Inches(2.1); card_w = Inches(3.95); gap = Inches(0.12)
    for i, (icon, name, d, eg, fit) in enumerate(items):
        x = Inches(0.5) + (card_w + gap) * i
        add_round_rect(slide, x, top, card_w, Inches(4.8), LIGHT)
        add_round_rect(slide, x + Inches(0.3), top + Inches(0.3),
                        Inches(0.9), Inches(0.9), ORANGE, corner=0.18)
        add_text(slide, x + Inches(0.3), top + Inches(0.3),
                 Inches(0.9), Inches(0.9),
                 icon, size=24, color=WHITE,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, x + Inches(1.3), top + Inches(0.35),
                 card_w - Inches(1.5), Inches(0.5),
                 name, size=15, color=NAVY, bold=True)
        add_text(slide, x + Inches(0.3), top + Inches(1.4),
                 card_w - Inches(0.6), Inches(1.0),
                 d, size=12, color=TEXT)
        add_round_rect(slide, x + Inches(0.3), top + Inches(2.4),
                        card_w - Inches(0.6), Inches(1.2), WHITE, line=GREY)
        add_text(slide, x + Inches(0.4), top + Inches(2.45),
                 card_w - Inches(0.8), Inches(0.3),
                 "举例", size=10, color=ORANGE, bold=True)
        add_text(slide, x + Inches(0.4), top + Inches(2.75),
                 card_w - Inches(0.8), Inches(0.85),
                 eg, size=11, color=TEXT)
        add_text(slide, x + Inches(0.3), top + Inches(3.85),
                 card_w - Inches(0.6), Inches(0.85),
                 "适合：" + fit, size=11, color=SUB)

def slide_agent_vs_workflow(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "12 · Agent vs 工作流", "什么时候用 Agent，什么时候不用")

    # 表格
    add_text(slide, Inches(0.5), Inches(2.1), Inches(12.3), Inches(0.4),
             "三种方式各有适用场景，关键看 \u201C路径有多确定\u201D：",
             size=13, color=SUB)
    rows = [
        ["对比项", "单次问答（LLM）", "工作流（Workflow）", "智能体（Agent）"],
        ["路径是否固定", "无（一次性）", "完全固定", "动态决定"],
        ["典型适用", "知识问答、写一段文案",
         "审批流程、固定SOP", "复杂任务、需要判断+多步行动"],
        ["稳定性", "一般", "高（路径固定）", "中（受LLM能力影响）"],
        ["开发成本", "低", "中", "中到高"],
        ["举例", "\u201C帮我写个邮件\u201D",
         "理赔自动核保流", "客户经理AI助理"],
    ]
    col_x = [Inches(0.5), Inches(2.7), Inches(5.4), Inches(8.7)]
    col_w = [Inches(2.2), Inches(2.7), Inches(3.3), Inches(4.13)]
    top = Inches(2.6)
    row_h = Inches(0.65)
    # header
    add_rect(slide, Inches(0.5), top, Inches(12.3), row_h, NAVY)
    for j, val in enumerate(rows[0]):
        add_text(slide, col_x[j], top, col_w[j], row_h,
                 val, size=12, color=WHITE, bold=True,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    # body
    for i, row in enumerate(rows[1:]):
        y = top + row_h * (i + 1)
        if i % 2 == 0:
            add_rect(slide, Inches(0.5), y, Inches(12.3), row_h, LIGHT)
        for j, val in enumerate(row):
            add_text(slide, col_x[j], y, col_w[j], row_h,
                     val, size=11, color=NAVY if j == 0 else TEXT,
                     bold=(j == 0),
                     align=PP_ALIGN.CENTER if j == 0 else PP_ALIGN.LEFT,
                     anchor=MSO_ANCHOR.MIDDLE)

    add_text(slide, Inches(0.5), Inches(6.95), Inches(12.3), Inches(0.35),
             "💡 经验：路径越确定，越倾向工作流；路径越灵活，才用 Agent。",
             size=13, color=ORANGE, bold=True, align=PP_ALIGN.CENTER)

def slide_pitfalls(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "13 · Agent 落地避坑", "这些坑，业务方要心里有数")

    items = [
        ("幻觉调用",
         "Agent 调了一个根本不存在的工具，或编了一个参数",
         "💡 工具描述要清晰；上线前做 Prompt 评测"),
        ("参数错填",
         "工具叫对了，但参数格式错（如日期不对）",
         "💡 工具内做参数校验；返回明确报错"),
        ("权限边界",
         "AI 替别人订会议、查别人数据 = 风险",
         "💡 工具校验调用人身份；敏感操作要二次确认"),
        ("死循环",
         "工具一直返回 \u201C还没好\u201D，Agent 一直反复调",
         "💡 设最大步数 / 超时；记得退出条件"),
        ("过度依赖",
         "所有事情都做成 Agent，导致简单事变复杂",
         "💡 该用工作流就用工作流，不要为了AI而AI"),
        ("成本失控",
         "每次任务调几十次大模型，账单爆炸",
         "💡 监控调用次数 / Token 消耗；做缓存"),
    ]
    cols = 2; card_w = Inches(6.05); card_h = Inches(1.45)
    gap_x = Inches(0.2); gap_y = Inches(0.12); top = Inches(2.1)
    for i, (t, bad, tip) in enumerate(items):
        r, c = divmod(i, cols)
        x = Inches(0.5) + (card_w + gap_x) * c
        y = top + (card_h + gap_y) * r
        add_round_rect(slide, x, y, card_w, card_h, LIGHT)
        add_text(slide, x + Inches(0.2), y + Inches(0.1),
                 card_w - Inches(0.4), Inches(0.4),
                 "⚠️ " + t, size=13, color=RED_DK, bold=True)
        add_text(slide, x + Inches(0.2), y + Inches(0.5),
                 card_w - Inches(0.4), Inches(0.45),
                 bad, size=11, color=TEXT)
        add_text(slide, x + Inches(0.2), y + Inches(0.95),
                 card_w - Inches(0.4), Inches(0.45),
                 tip, size=11, color=GREEN_DK)

def slide_exercise(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "14 · 课堂练习", "给 \u201C销售周报自动生成\u201D 设计一组工具")

    # 顶部场景
    add_round_rect(slide, Inches(0.5), Inches(2.1), Inches(12.3), Inches(1.4),
                    LIGHT)
    add_text(slide, Inches(0.7), Inches(2.25), Inches(11.9), Inches(0.4),
             "场景", size=12, color=ORANGE, bold=True)
    add_text(slide, Inches(0.7), Inches(2.6), Inches(11.9), Inches(0.9),
             "你是销售经理，每周五要写一份团队周报：本周客户拜访、商机进展、风险提示、下周计划。\n"
             "希望让一个 Agent 自动帮你生成初稿。",
             size=13, color=TEXT)

    # 4个问题框
    qs = [
        ("Q1 · 它需要看哪些信息？",
         "想想：拜访记录在哪？商机在哪？风险来自哪？"),
        ("Q2 · 需要几类工具？",
         "提示：先按 \u201C上下文获取 / 业务功能 / 办公功能\u201D 三类列一下"),
        ("Q3 · 这些工具调用顺序应该是？",
         "试着用 串行 / 并行 / 条件分支 画一下"),
        ("Q4 · 哪些坑你会提前防？",
         "提示：周报里能不能写敏感客户名？错误数据如何兜底？"),
    ]
    cols = 2; card_w = Inches(6.05); card_h = Inches(1.45)
    gap_x = Inches(0.2); gap_y = Inches(0.12); top = Inches(3.7)
    for i, (q, hint) in enumerate(qs):
        r, c = divmod(i, cols)
        x = Inches(0.5) + (card_w + gap_x) * c
        y = top + (card_h + gap_y) * r
        add_round_rect(slide, x, y, card_w, card_h, WHITE, line=GREY)
        add_text(slide, x + Inches(0.2), y + Inches(0.15),
                 card_w - Inches(0.4), Inches(0.45),
                 q, size=14, color=NAVY, bold=True)
        add_text(slide, x + Inches(0.2), y + Inches(0.65),
                 card_w - Inches(0.4), Inches(0.75),
                 hint, size=11, color=SUB)

    add_text(slide, Inches(0.5), Inches(6.9), Inches(12.3), Inches(0.35),
             "提交方式：在课后作业表里画一张 Agent 工具图（A4 纸 + 拍照即可）",
             size=12, color=ORANGE, bold=True, align=PP_ALIGN.CENTER)

def slide_summary(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "15 · 课堂小结", "三句话带走")

    msgs = [
        ("01",
         "Agent = 大模型这位 \u201C军师\u201D + 一双手 + 一套装备",
         "光会说还不够，要能 \u201C动手做事\u201D 才有业务价值"),
        ("02",
         "工具，是程序员把代码包装成的 \u201C技能卡\u201D",
         "上下文获取 / 业务功能 / 办公功能 — 三类典型"),
        ("03",
         "Agent 不是万能：路径越确定，越用工作流",
         "把工具想清、把边界守住、把成本盯住"),
    ]
    top = Inches(2.2); card_h = Inches(1.4)
    for i, (no, t, d) in enumerate(msgs):
        y = top + (card_h + Inches(0.18)) * i
        add_round_rect(slide, Inches(0.5), y, Inches(12.3), card_h,
                        NAVY if i == 1 else LIGHT)
        col_text = WHITE if i == 1 else NAVY
        col_sub = GREY if i == 1 else SUB
        add_text(slide, Inches(0.8), y + Inches(0.25),
                 Inches(1.4), Inches(0.9),
                 no, size=44, color=ORANGE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, Inches(2.4), y + Inches(0.25),
                 Inches(10), Inches(0.55),
                 t, size=18, color=col_text, bold=True)
        add_text(slide, Inches(2.4), y + Inches(0.85),
                 Inches(10), Inches(0.5),
                 d, size=12, color=col_sub)

    add_round_rect(slide, Inches(0.5), Inches(6.6), Inches(12.3), Inches(0.65),
                    ORANGE)
    add_text(slide, Inches(0.7), Inches(6.6), Inches(11.9), Inches(0.65),
             "📚 课后作业：完成第02课题库 50 题考试 + 给一个业务场景画 Agent 工具图",
             size=14, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)

# ===== 入口 =====
def build():
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    slides = [
        slide_cover,
        slide_objectives,
        slide_why_agent,
        slide_what_is_agent,
        slide_agent_loop,
        slide_what_is_tool_analogy,
        slide_tool_is_code,
        slide_tool_examples,
        slide_function_calling,
        slide_react,
        slide_case_meeting,
        slide_orchestration,
        slide_agent_vs_workflow,
        slide_pitfalls,
        slide_exercise,
        slide_summary,
    ]
    total = len(slides)
    for i, fn in enumerate(slides):
        page = i + 1
        if fn is slide_cover:
            fn(prs, total)
        else:
            fn(prs, total, page)

    out = os.path.join(os.path.dirname(__file__), "..",
                        "第02课_智能体与工具协同.pptx")
    out = os.path.abspath(out)
    prs.save(out)
    print(f"saved: {out}")

if __name__ == "__main__":
    build()
