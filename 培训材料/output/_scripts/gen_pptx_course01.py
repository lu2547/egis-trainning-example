# -*- coding: utf-8 -*-
"""
第01课 · 大模型基础与Prompt工程   (业务版 · 厨师类比贯穿)
依赖： python-pptx
运行： /path/to/.venv/bin/python gen_pptx_course01.py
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

NAVY  = RGBColor(0x0E, 0x2A, 0x47)   # 主色 深蓝
NAVY2 = RGBColor(0x16, 0x3A, 0x66)   # 次主色
ORANGE = RGBColor(0xFF, 0x6A, 0x3D)  # 强调色 橙
ORANGE_LT = RGBColor(0xFF, 0x8D, 0x5C)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
TEXT  = RGBColor(0x1F, 0x2A, 0x44)
SUB   = RGBColor(0x5A, 0x6B, 0x90)
LIGHT = RGBColor(0xF4, 0xF6, 0xFB)
GREY  = RGBColor(0xE5, 0xEA, 0xF3)
SKY   = RGBColor(0x4C, 0x7C, 0xFF)

COURSE_TITLE = "第01课 · 大模型基础与 Prompt 工程"
COURSE_HINT  = "AI驱动未来 · 全员提升计划 · 初级"

FONT = "PingFang SC"   # macOS / 也可fallback到等线

# ===== 工具函数 =====
def add_rect(slide, left, top, w, h, fill, line=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, w, h)
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(0.75)
    shp.shadow.inherit = False
    return shp

def add_round_rect(slide, left, top, w, h, fill, line=None, corner=0.08):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, w, h)
    shp.adjustments[0] = corner
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(0.75)
    shp.shadow.inherit = False
    return shp

def add_text(slide, left, top, w, h, text, *, size=18, bold=False,
             color=TEXT, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font=FONT):
    tb = slide.shapes.add_textbox(left, top, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    if isinstance(text, str):
        lines = text.split("\n")
    else:
        lines = list(text)
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        run = p.add_run()
        run.text = ln
        f = run.font
        f.name = font
        f.size = Pt(size)
        f.bold = bold
        f.color.rgb = color
    return tb

def add_rich(slide, left, top, w, h, segments, *, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP, font=FONT, line_space=1.15):
    """segments = [(text, size, bold, color), ... 用 \\n 分行]"""
    tb = slide.shapes.add_textbox(left, top, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_space
    first = True
    for seg in segments:
        text, size, bold, color = seg
        if "\n" in text:
            parts = text.split("\n")
            for k, part in enumerate(parts):
                if k > 0:
                    p = tf.add_paragraph()
                    p.alignment = align
                    p.line_spacing = line_space
                if part:
                    r = p.add_run(); r.text = part
                    r.font.name = font; r.font.size = Pt(size)
                    r.font.bold = bold; r.font.color.rgb = color
        else:
            r = p.add_run(); r.text = text
            r.font.name = font; r.font.size = Pt(size)
            r.font.bold = bold; r.font.color.rgb = color
        first = False
    return tb

# ===== 页眉/页脚 =====
def draw_chrome(slide, page_no, total):
    # 顶部细色条
    add_rect(slide, 0, 0, SLIDE_W, Inches(0.08), ORANGE)
    # 顶部标题
    add_text(slide, Inches(0.5), Inches(0.18), Inches(8), Inches(0.3),
             COURSE_TITLE, size=12, color=SUB)
    add_text(slide, Inches(0.5), Inches(0.42), Inches(8), Inches(0.25),
             COURSE_HINT, size=9, color=GREY if False else SUB)
    # 页码
    add_text(slide, Inches(11.5), Inches(0.18), Inches(1.5), Inches(0.3),
             f"{page_no:02d} / {total:02d}", size=12, color=NAVY,
             align=PP_ALIGN.RIGHT, bold=True)
    # 底部品牌条
    add_rect(slide, 0, Inches(7.32), SLIDE_W, Inches(0.18), NAVY)
    add_text(slide, Inches(0.5), Inches(7.32), Inches(8), Inches(0.18),
             "EGIS · 全员AI能力提升计划", size=9, color=WHITE,
             anchor=MSO_ANCHOR.MIDDLE)
    add_text(slide, Inches(8.5), Inches(7.32), Inches(4.3), Inches(0.18),
             "让 AI 成为每个人的工作伙伴", size=9, color=ORANGE_LT,
             align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)

def draw_section_header(slide, kicker, title):
    """页面主标题区域"""
    add_text(slide, Inches(0.5), Inches(0.85), Inches(6), Inches(0.32),
             kicker, size=11, color=ORANGE, bold=True)
    add_text(slide, Inches(0.5), Inches(1.10), Inches(12), Inches(0.65),
             title, size=28, color=NAVY, bold=True)
    # 装饰下划线
    add_rect(slide, Inches(0.5), Inches(1.78), Inches(0.5), Inches(0.05), ORANGE)

# ===== 各幻灯片构造 =====
def slide_cover(prs, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    # 整页背景 深蓝
    add_rect(slide, 0, 0, SLIDE_W, SLIDE_H, NAVY)
    # 装饰色块
    add_rect(slide, 0, 0, Inches(0.3), SLIDE_H, ORANGE)
    # 大圆装饰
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
             "L1 初级 · 第 01 课", size=18, color=WHITE)
    add_text(slide, Inches(0.9), Inches(2.5), Inches(11), Inches(2.0),
             "大模型基础\n与 Prompt 工程", size=60, color=WHITE, bold=True)
    add_text(slide, Inches(0.9), Inches(5.0), Inches(10), Inches(0.5),
             "用业务听得懂的话，看清大模型在干什么、怎么用好它", size=18, color=GREY)

    add_text(slide, Inches(0.9), Inches(6.6), Inches(10), Inches(0.4),
             "讲师 / 待定          时长 / 60 分钟          课后 / 50 题考试 + 1 个练习作业",
             size=12, color=ORANGE_LT)

def slide_objectives(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "01 · LEARNING OBJECTIVES", "学完本课你能做到")

    items = [
        ("1", "看懂大模型在干什么", "用一个生活类比解释清楚大模型，不再被术语吓到"),
        ("2", "理解大模型的能力与边界", "知道哪些事它擅长、哪些事它不擅长"),
        ("3", "掌握 Prompt 四要素", "角色 / 任务 / 上下文 / 输出格式"),
        ("4", "能写出可用的业务 Prompt", "把\u201C帮我写个邮件\u201D改造成结构化指令"),
    ]

    top = Inches(2.2)
    box_h = Inches(1.05)
    gap = Inches(0.18)
    for i, (no, title, desc) in enumerate(items):
        y = top + (box_h + gap) * i
        add_round_rect(slide, Inches(0.5), y, Inches(12.3), box_h, LIGHT)
        # 序号圆
        add_round_rect(slide, Inches(0.75), y + Inches(0.18), Inches(0.7), Inches(0.7),
                        ORANGE, corner=0.5)
        add_text(slide, Inches(0.75), y + Inches(0.18), Inches(0.7), Inches(0.7),
                 no, size=22, color=WHITE, bold=True,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, Inches(1.7), y + Inches(0.15), Inches(10), Inches(0.45),
                 title, size=18, color=NAVY, bold=True)
        add_text(slide, Inches(1.7), y + Inches(0.55),
                 Inches(10.5), Inches(0.5),
                 desc, size=12, color=SUB)

def slide_what_is_ai(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "02 · 走进 AI", "什么是 AI？")

    # 一句话定义
    add_round_rect(slide, Inches(0.5), Inches(2.1), Inches(12.3), Inches(1.4),
                    NAVY)
    add_text(slide, Inches(0.9), Inches(2.25), Inches(11.5), Inches(1.2),
             "AI（人工智能）是一种模拟人类智能的技术，",
             size=20, color=WHITE)
    add_text(slide, Inches(0.9), Inches(2.7), Inches(11.5), Inches(0.7),
             "让机器能像人一样   学习 · 思考 · 决策 · 行动。",
             size=24, color=ORANGE_LT, bold=True)

    # 三个能力卡片
    items = [
        ("看", "理解图片、文字、声音", "图像识别 / 语音转写"),
        ("想", "做判断、做推理、做总结", "ChatGPT / 大模型回答"),
        ("做", "调用工具、执行任务", "智能体 / 自动化助手"),
    ]
    card_w = Inches(3.95)
    gap = Inches(0.12)
    top = Inches(3.9)
    for i, (k, t1, t2) in enumerate(items):
        x = Inches(0.5) + (card_w + gap) * i
        add_round_rect(slide, x, top, card_w, Inches(2.6), LIGHT)
        add_round_rect(slide, x + Inches(0.3), top + Inches(0.3),
                        Inches(0.9), Inches(0.9), ORANGE, corner=0.5)
        add_text(slide, x + Inches(0.3), top + Inches(0.3),
                 Inches(0.9), Inches(0.9),
                 k, size=28, color=WHITE, bold=True,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, x + Inches(0.3), top + Inches(1.35),
                 card_w - Inches(0.6), Inches(0.5),
                 t1, size=16, color=NAVY, bold=True)
        add_text(slide, x + Inches(0.3), top + Inches(1.85),
                 card_w - Inches(0.6), Inches(0.5),
                 t2, size=12, color=SUB)

    add_text(slide, Inches(0.5), Inches(6.7), Inches(12.3), Inches(0.4),
             "本课重点关注 \u201C想\u201D 的部分 —— 它的核心，就是大模型。",
             size=14, color=SUB, align=PP_ALIGN.CENTER)

def slide_pain_points(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "03 · 你心里这些问题", "讨论需求时，常见的疑问")

    qs = [
        "我能不能给 AI 投喂材料，让它自我学习就帮我干活？",
        "知识库（RAG）到底是什么？",
        "把材料给到知识库，是不是就能问任何相关问题了？",
        "AI 编码这么强，未来还需要 IT 吗？",
        "把海量数据扔给大模型，训一下是不是就能做数据分析？",
        "Agent / 智能体 似乎没那么好用，要怎么 \u201C训练\u201D 它？",
    ]
    cols = 2
    card_w = Inches(6.0)
    card_h = Inches(0.9)
    gap_x = Inches(0.3)
    gap_y = Inches(0.18)
    top = Inches(2.2)
    for i, q in enumerate(qs):
        r, c = divmod(i, cols)
        x = Inches(0.5) + (card_w + gap_x) * c
        y = top + (card_h + gap_y) * r
        add_round_rect(slide, x, y, card_w, card_h, LIGHT)
        # 问号
        add_round_rect(slide, x + Inches(0.18), y + Inches(0.18),
                        Inches(0.55), Inches(0.55), ORANGE, corner=0.5)
        add_text(slide, x + Inches(0.18), y + Inches(0.18),
                 Inches(0.55), Inches(0.55),
                 "?", size=20, color=WHITE, bold=True,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, x + Inches(0.85), y + Inches(0.15),
                 card_w - Inches(1.0), card_h - Inches(0.2),
                 q, size=13, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)

    add_text(slide, Inches(0.5), Inches(6.45), Inches(12.3), Inches(0.5),
             "弄清 AI 的边界，是用好 AI 的基础。",
             size=14, color=ORANGE, bold=True, align=PP_ALIGN.CENTER)

def slide_chef_analogy(prs, total, page):
    """核心类比页：把大模型想象成一位博学的厨师"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "04 · 关键类比", "把大模型，想象成一位博学的厨师")

    # 左侧大类比卡
    left_box = add_round_rect(slide, Inches(0.5), Inches(2.1),
                                Inches(5.2), Inches(4.9), NAVY)
    add_text(slide, Inches(0.7), Inches(2.3), Inches(4.8), Inches(0.5),
             "🍳 大模型 = 博学的厨师", size=20, color=ORANGE_LT, bold=True)
    add_text(slide, Inches(0.7), Inches(2.85), Inches(4.8), Inches(3.5),
             "他从小到大，吃过、做过、看过、读过\n"
             "几乎全世界所有的菜谱与美食视频。\n\n"
             "这些经验，沉淀成了他脑子里的\n"
             "\u201C做菜直觉\u201D。\n\n"
             "你点菜，他就凭这份直觉现做一道。",
             size=15, color=WHITE)
    add_text(slide, Inches(0.7), Inches(6.2), Inches(4.8), Inches(0.5),
             "—— 这就是大模型在做的事。", size=13, color=ORANGE_LT, bold=True)

    # 右侧映射表
    add_text(slide, Inches(6.0), Inches(2.15), Inches(7), Inches(0.4),
             "厨师 vs 大模型 · 一一对照", size=14, color=NAVY, bold=True)
    rows = [
        ("吃过/做过的所有菜谱", "训练数据（互联网海量文本）"),
        ("脑子里的做菜直觉", "模型参数（信息被压缩进了模型）"),
        ("你点菜（要求）", "Prompt（提示词）"),
        ("现做一道菜", "推理生成 / 给出回答"),
        ("没尝过的新菜系", "训练截止之后的新知识 = 不知道"),
        ("不知道你家冰箱里有啥", "企业内部资料 = 不知道（要靠RAG喂）"),
        ("记不清就 \u201C编一个\u201D 菜谱", "幻觉：看着像真的但其实没这道菜"),
    ]
    row_h = Inches(0.55)
    top = Inches(2.55)
    add_round_rect(slide, Inches(6.0), top, Inches(7.0), row_h * len(rows) + Inches(0.1), LIGHT)
    for i, (a, b) in enumerate(rows):
        y = top + Inches(0.05) + row_h * i
        if i % 2 == 0:
            add_rect(slide, Inches(6.0), y, Inches(7.0), row_h, GREY)
        add_text(slide, Inches(6.15), y, Inches(3.0), row_h,
                 a, size=11, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, Inches(9.2), y, Inches(0.3), row_h,
                 "→", size=12, color=ORANGE, anchor=MSO_ANCHOR.MIDDLE,
                 align=PP_ALIGN.CENTER, bold=True)
        add_text(slide, Inches(9.5), y, Inches(3.45), row_h,
                 b, size=11, color=TEXT, anchor=MSO_ANCHOR.MIDDLE)

def slide_what_is_llm(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "05 · 什么是大模型", "他读过几乎全互联网的 \u201C菜谱\u201D")

    # 顶部一句话
    add_round_rect(slide, Inches(0.5), Inches(2.1), Inches(12.3), Inches(1.0),
                    NAVY)
    add_text(slide, Inches(0.9), Inches(2.2), Inches(11.5), Inches(0.4),
             "大模型 (LLM, Large Language Model) ", size=12, color=ORANGE_LT, bold=True)
    add_text(slide, Inches(0.9), Inches(2.5), Inches(11.5), Inches(0.6),
             "= 一类专门处理和生成 \u201C人类语言\u201D 的人工智能模型。",
             size=18, color=WHITE, bold=True)

    # 三个直觉点
    items = [
        ("它读过什么？", "几乎能找到的全部公开文本：\n书籍、网页、论坛、新闻、代码、问答…",
         "≈ 厨师吃过/做过/看过的全部菜谱"),
        ("他记住的是什么？", "不是把每篇文章原样背下来，\n而是 \u201C做菜的直觉\u201D —— 信息被压缩进了模型。",
         "≈ 厨师脑子里的烹饪直觉"),
        ("他能输出什么？", "你给一段开头，他能 \u201C接着说\u201D；\n你提个问题，他能给个回答。",
         "≈ 厨师按你点的菜现做"),
    ]
    top = Inches(3.4)
    card_w = Inches(3.95)
    gap = Inches(0.12)
    for i, (q, a, b) in enumerate(items):
        x = Inches(0.5) + (card_w + gap) * i
        add_round_rect(slide, x, top, card_w, Inches(3.4), LIGHT)
        add_text(slide, x + Inches(0.25), top + Inches(0.2),
                 card_w - Inches(0.5), Inches(0.5),
                 q, size=15, color=NAVY, bold=True)
        # 分隔线
        add_rect(slide, x + Inches(0.25), top + Inches(0.7),
                  Inches(0.4), Inches(0.04), ORANGE)
        add_text(slide, x + Inches(0.25), top + Inches(0.85),
                 card_w - Inches(0.5), Inches(1.6),
                 a, size=12, color=TEXT)
        add_round_rect(slide, x + Inches(0.25), top + Inches(2.6),
                        card_w - Inches(0.5), Inches(0.65), NAVY2)
        add_text(slide, x + Inches(0.35), top + Inches(2.62),
                 card_w - Inches(0.7), Inches(0.6),
                 b, size=11, color=ORANGE_LT, anchor=MSO_ANCHOR.MIDDLE)

def slide_compression(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "06 · 怎么 \u201C学会\u201D 的", "把一个图书馆的书，\u201C读薄\u201D 进脑子里")

    # 左：流程示意
    add_text(slide, Inches(0.5), Inches(2.1), Inches(6.5), Inches(0.4),
             "一个直觉版的过程", size=14, color=NAVY, bold=True)
    steps = [
        ("📚", "海量文本", "网页 / 书籍 / 代码 / 对话…"),
        ("⚙️", "海量算力 + 时间", "用很多张GPU、很多天 \u201C读\u201D 完它们"),
        ("🧠", "压缩成模型", "得到一个会接话、会回答的 \u201C大脑\u201D"),
    ]
    top = Inches(2.6)
    for i, (icon, t, d) in enumerate(steps):
        y = top + Inches(1.35) * i
        add_round_rect(slide, Inches(0.5), y, Inches(6.5), Inches(1.15), LIGHT)
        add_round_rect(slide, Inches(0.7), y + Inches(0.2),
                        Inches(0.75), Inches(0.75), ORANGE, corner=0.5)
        add_text(slide, Inches(0.7), y + Inches(0.2),
                 Inches(0.75), Inches(0.75),
                 icon, size=20, color=WHITE,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, Inches(1.7), y + Inches(0.15),
                 Inches(5), Inches(0.4),
                 t, size=16, color=NAVY, bold=True)
        add_text(slide, Inches(1.7), y + Inches(0.55),
                 Inches(5), Inches(0.5),
                 d, size=12, color=SUB)
        # 箭头
        if i < len(steps) - 1:
            arrow = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW,
                                            Inches(3.5), y + Inches(1.18),
                                            Inches(0.4), Inches(0.18))
            arrow.fill.solid(); arrow.fill.fore_color.rgb = ORANGE
            arrow.line.fill.background()

    # 右：关键洞见
    add_round_rect(slide, Inches(7.3), Inches(2.1), Inches(5.5), Inches(4.9), NAVY)
    add_text(slide, Inches(7.5), Inches(2.3), Inches(5.1), Inches(0.5),
             "💡 一句话记住", size=14, color=ORANGE_LT, bold=True)
    add_text(slide, Inches(7.5), Inches(2.75), Inches(5.1), Inches(1.2),
             "大模型 = 把全世界文本\n\u201C压缩\u201D 进一个大脑。",
             size=22, color=WHITE, bold=True)
    add_text(slide, Inches(7.5), Inches(4.1), Inches(5.1), Inches(2.7),
             "所以它表现得 \u201C博学\u201D：\n"
             "  • 因为它真的读过很多东西\n"
             "  • 但它没有 \u201C数据库\u201D 一字不差地查\n"
             "  • 它靠的是 \u201C记得大概\u201D + \u201C接话直觉\u201D\n\n"
             "这也解释了它两个特点：\n"
             "  ✔ 答得快、覆盖广\n"
             "  ✘ 偶尔会 \u201C张冠李戴\u201D（幻觉）",
             size=13, color=GREY)

def slide_inference(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "07 · 怎么 \u201C干活\u201D", "你点菜（Prompt） → 他凭直觉现做（生成）")

    # 左：用户Prompt
    add_round_rect(slide, Inches(0.5), Inches(2.1), Inches(4), Inches(4.9), LIGHT)
    add_text(slide, Inches(0.7), Inches(2.3), Inches(3.6), Inches(0.4),
             "你（用户）", size=12, color=ORANGE, bold=True)
    add_text(slide, Inches(0.7), Inches(2.7), Inches(3.6), Inches(0.5),
             "Prompt：你点的菜", size=18, color=NAVY, bold=True)
    add_round_rect(slide, Inches(0.7), Inches(3.4), Inches(3.6), Inches(2.0), WHITE)
    add_text(slide, Inches(0.85), Inches(3.55), Inches(3.4), Inches(1.8),
             "\u201C夏天到了，\n推荐点吃的？\u201D",
             size=15, color=TEXT)

    # 中：箭头
    arrow = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW,
                                    Inches(4.65), Inches(4.0),
                                    Inches(0.7), Inches(0.5))
    arrow.fill.solid(); arrow.fill.fore_color.rgb = ORANGE
    arrow.line.fill.background()

    # 中：大模型大脑
    add_round_rect(slide, Inches(5.5), Inches(2.1), Inches(2.8), Inches(4.9), NAVY)
    add_text(slide, Inches(5.7), Inches(2.3), Inches(2.4), Inches(0.4),
             "大模型 = 厨师", size=12, color=ORANGE_LT, bold=True)
    add_text(slide, Inches(5.7), Inches(2.7), Inches(2.4), Inches(0.5),
             "🧠", size=80, color=WHITE, align=PP_ALIGN.CENTER)
    add_text(slide, Inches(5.7), Inches(5.6), Inches(2.4), Inches(1.3),
             "凭脑子里压缩的\n\u201C做菜直觉\u201D 现做",
             size=12, color=GREY, align=PP_ALIGN.CENTER)

    # 右箭头
    arrow2 = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW,
                                    Inches(8.45), Inches(4.0),
                                    Inches(0.7), Inches(0.5))
    arrow2.fill.solid(); arrow2.fill.fore_color.rgb = ORANGE
    arrow2.line.fill.background()

    # 右：输出
    add_round_rect(slide, Inches(9.3), Inches(2.1), Inches(3.5), Inches(4.9), LIGHT)
    add_text(slide, Inches(9.5), Inches(2.3), Inches(3.1), Inches(0.4),
             "他给你的回答", size=12, color=ORANGE, bold=True)
    add_text(slide, Inches(9.5), Inches(2.7), Inches(3.1), Inches(0.5),
             "推理生成 / 答复", size=18, color=NAVY, bold=True)
    add_round_rect(slide, Inches(9.5), Inches(3.4), Inches(3.1), Inches(3.4), WHITE)
    add_text(slide, Inches(9.65), Inches(3.55), Inches(2.85), Inches(3.2),
             "夏日清爽美食推荐：\n"
             "1. 拍黄瓜 / 腌黄瓜\n"
             "2. 泰式柠檬酸辣虾\n"
             "3. 凉拌三丝 / 藕片\n"
             "4. 凉拌苦瓜 / 糖拌西红柿\n"
             "...",
             size=11, color=TEXT)

def slide_boundary(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "08 · 大模型的能力边界", "厨师再厉害，也有他不知道的事")

    items = [
        ("⏰", "有 \u201C退休时间\u201D",
         "训练截止之后的事，他不知道。",
         "厨师2024年退休了，2025年新出的菜系他没尝过。"),
        ("🔒", "看不到企业内部",
         "你公司的合同、保单、内部数据，他没读过。",
         "厨师不知道你家冰箱里有什么、你妈忌口什么。"),
        ("🔢", "算数 / 实时数据 不是强项",
         "复杂数学、实时股价、当前天气，容易出错。",
         "厨师能讲菜，但他没装秤、也没装实时温度计。"),
        ("🎲", "偶尔会 \u201C一本正经地编\u201D",
         "记不清的事会编一个看起来很合理的版本（幻觉）。",
         "他记不清菜谱时，会凭感觉编一个，听着像真的。"),
    ]
    cols = 2
    card_w = Inches(6.05)
    card_h = Inches(2.15)
    gap_x = Inches(0.2)
    gap_y = Inches(0.2)
    top = Inches(2.1)
    for i, (icon, t, d, ana) in enumerate(items):
        r, c = divmod(i, cols)
        x = Inches(0.5) + (card_w + gap_x) * c
        y = top + (card_h + gap_y) * r
        add_round_rect(slide, x, y, card_w, card_h, LIGHT)
        add_round_rect(slide, x + Inches(0.2), y + Inches(0.2),
                        Inches(0.7), Inches(0.7), ORANGE, corner=0.5)
        add_text(slide, x + Inches(0.2), y + Inches(0.2),
                 Inches(0.7), Inches(0.7),
                 icon, size=18, color=WHITE,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, x + Inches(1.05), y + Inches(0.18),
                 card_w - Inches(1.2), Inches(0.4),
                 t, size=15, color=NAVY, bold=True)
        add_text(slide, x + Inches(1.05), y + Inches(0.6),
                 card_w - Inches(1.2), Inches(0.6),
                 d, size=11, color=TEXT)
        # 类比小字
        add_text(slide, x + Inches(0.25), y + Inches(1.45),
                 card_w - Inches(0.5), Inches(0.6),
                 "🍳 类比：" + ana, size=10, color=SUB)

    add_text(slide, Inches(0.5), Inches(6.85), Inches(12.3), Inches(0.4),
             "解决方法：在 Prompt 里 \u201C递食材清单\u201D —— 把上下文喂给它。",
             size=13, color=ORANGE, bold=True, align=PP_ALIGN.CENTER)

def slide_prompt_intro(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "09 · Prompt 是什么", "Prompt = 你 \u201C点菜\u201D 的方式")

    # 左：定义卡
    add_round_rect(slide, Inches(0.5), Inches(2.1), Inches(6.0), Inches(4.9), NAVY)
    add_text(slide, Inches(0.75), Inches(2.3), Inches(5.5), Inches(0.5),
             "定义", size=14, color=ORANGE_LT, bold=True)
    add_text(slide, Inches(0.75), Inches(2.75), Inches(5.5), Inches(1.3),
             "Prompt（提示词）= 你给大模型的\n指令、问题或对话内容。",
             size=18, color=WHITE)
    add_text(slide, Inches(0.75), Inches(4.2), Inches(5.5), Inches(2.6),
             "🍳 类比理解：\n\n"
             "  在饭店里，你不会只说 \u201C我饿了\u201D，\n"
             "  你会告诉服务员：\n\n"
             "    • 想吃什么菜系\n"
             "    • 几个人吃 / 忌口什么\n"
             "    • 要快餐还是慢慢吃\n\n"
             "  说得越清楚，菜越合你口味。",
             size=12, color=GREY)

    # 右：好坏Prompt对比
    add_text(slide, Inches(6.8), Inches(2.1), Inches(6), Inches(0.4),
             "同一件事 · 两种问法", size=14, color=NAVY, bold=True)

    # bad
    add_round_rect(slide, Inches(6.8), Inches(2.6), Inches(6.0), Inches(2.0),
                    LIGHT)
    add_text(slide, Inches(7.0), Inches(2.7), Inches(5.6), Inches(0.4),
             "❌ 模糊版", size=12, color=RGBColor(0xC0, 0x39, 0x2B), bold=True)
    add_text(slide, Inches(7.0), Inches(3.05), Inches(5.6), Inches(1.5),
             "\u201C帮我写个邮件。\u201D\n\n"
             "→ AI不知道写给谁、写啥、什么口吻，\n"
             "  只能猜，结果不可用。",
             size=12, color=TEXT)

    # good
    add_round_rect(slide, Inches(6.8), Inches(4.8), Inches(6.0), Inches(2.2),
                    RGBColor(0xE9, 0xF6, 0xEC))
    add_text(slide, Inches(7.0), Inches(4.9), Inches(5.6), Inches(0.4),
             "✅ 结构化版", size=12, color=RGBColor(0x27, 0x76, 0x4D), bold=True)
    add_text(slide, Inches(7.0), Inches(5.25), Inches(5.6), Inches(1.7),
             "你是资深客户经理，请帮我写一封\n"
             "给老客户王总的中秋问候邮件，\n"
             "中文、不超过200字、温暖不拍马屁，\n"
             "末尾留我联系方式签名。",
             size=12, color=TEXT)

def slide_prompt_4(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "10 · Prompt 四要素", "记住这 4 个，效果立刻不一样")

    items = [
        ("R", "Role · 角色",
         "告诉它\u201C你是谁\u201D",
         "你是资深客户经理 / 你是法务专员"),
        ("T", "Task · 任务",
         "明确\u201C要它做什么\u201D",
         "写一封邮件 / 总结这份合同的关键条款"),
        ("C", "Context · 上下文",
         "提供\u201C背景信息\u201D",
         "客户姓名、合同正文、近期沟通要点"),
        ("F", "Format · 输出格式",
         "约定\u201C怎么输出\u201D",
         "中文/不超过200字/分3点/Markdown表格"),
    ]
    cols = 2
    card_w = Inches(6.05)
    card_h = Inches(2.3)
    gap_x = Inches(0.2)
    gap_y = Inches(0.18)
    top = Inches(2.1)
    for i, (k, t, d, e) in enumerate(items):
        r, c = divmod(i, cols)
        x = Inches(0.5) + (card_w + gap_x) * c
        y = top + (card_h + gap_y) * r
        add_round_rect(slide, x, y, card_w, card_h, LIGHT)
        add_round_rect(slide, x + Inches(0.2), y + Inches(0.2),
                        Inches(0.85), Inches(0.85), ORANGE, corner=0.18)
        add_text(slide, x + Inches(0.2), y + Inches(0.2),
                 Inches(0.85), Inches(0.85),
                 k, size=30, color=WHITE, bold=True,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, x + Inches(1.2), y + Inches(0.2),
                 card_w - Inches(1.4), Inches(0.5),
                 t, size=17, color=NAVY, bold=True)
        add_text(slide, x + Inches(1.2), y + Inches(0.7),
                 card_w - Inches(1.4), Inches(0.5),
                 d, size=12, color=TEXT)
        add_text(slide, x + Inches(0.25), y + Inches(1.45),
                 card_w - Inches(0.5), Inches(0.8),
                 "举例：" + e, size=11, color=SUB)

    add_text(slide, Inches(0.5), Inches(6.95), Inches(12.3), Inches(0.35),
             "口诀：先定 \u201C谁\u201D，再说 \u201C事\u201D，给上 \u201C背景\u201D，框定 \u201C输出\u201D。",
             size=13, color=ORANGE, bold=True, align=PP_ALIGN.CENTER)

def slide_prompt_demo(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "11 · 实战示例", "把 \u201C写个客户邮件\u201D 改造一遍")

    # 左：原始
    add_round_rect(slide, Inches(0.5), Inches(2.1), Inches(6.0), Inches(4.9),
                    LIGHT)
    add_text(slide, Inches(0.7), Inches(2.25), Inches(5.6), Inches(0.4),
             "❌ 改造前", size=13, color=RGBColor(0xC0, 0x39, 0x2B), bold=True)
    add_text(slide, Inches(0.7), Inches(2.65), Inches(5.6), Inches(2.5),
             "帮我写个邮件给客户王总，\n关于中秋。",
             size=15, color=TEXT)
    add_text(slide, Inches(0.7), Inches(5.0), Inches(5.6), Inches(2.0),
             "问题：\n"
             "  • 角色不清（谁的口吻？）\n"
             "  • 没有背景（什么客户？什么关系？）\n"
             "  • 没有约束（多长？正式还是亲切？）\n"
             "  • 没有格式（要不要附件、签名？）",
             size=11, color=SUB)

    # 右：结构化
    add_round_rect(slide, Inches(6.8), Inches(2.1), Inches(6.0), Inches(4.9),
                    RGBColor(0xE9, 0xF6, 0xEC))
    add_text(slide, Inches(7.0), Inches(2.25), Inches(5.6), Inches(0.4),
             "✅ 改造后（R + T + C + F）", size=13,
             color=RGBColor(0x27, 0x76, 0x4D), bold=True)
    add_text(slide, Inches(7.0), Inches(2.65), Inches(5.6), Inches(4.2),
             "【角色】你是 EGIS 资深客户经理。\n"
             "【任务】写一封中秋问候邮件。\n"
             "【上下文】\n"
             "  · 客户：王总，国企财务负责人\n"
             "  · 合作年限：5 年，今年续保已确认\n"
             "  · 关系：稳定但不熟，注重礼数\n"
             "【输出格式】\n"
             "  · 中文、不超过 200 字\n"
             "  · 温暖不拍马屁\n"
             "  · 末尾自动加我的签名格式",
             size=12, color=TEXT)

def slide_prompt_antipatterns(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "12 · 常见 Prompt 反模式", "这些坑，少踩")

    items = [
        ("一句话拼盘",
         "\u201C帮我写邮件，再帮我做PPT，再帮我汇总周报\u201D",
         "💡 拆开分别问，每个任务都给清晰的R/T/C/F"),
        ("不给背景",
         "\u201C总结一下这个合同重点\u201D，但合同正文没贴",
         "💡 把合同/资料粘到Prompt里，或用知识库（RAG）"),
        ("没说输出格式",
         "\u201C帮我分析一下\u201D —— 结果给了一大段散文",
         "💡 明确要 \u201C分3点 / 表格 / 不超过200字\u201D"),
        ("当百度用",
         "\u201C今天上证指数多少？\u201D —— 实时数据它不知道",
         "💡 实时/精确数据交给搜索 + 工具，不要让它瞎猜"),
        ("不给反馈",
         "结果不满意就重开新对话，从头再来",
         "💡 直接说 \u201C太长了，压到100字\u201D / \u201C换更口语的口吻\u201D"),
        ("迷信 \u201C你必须\u201D",
         "通篇 \u201C你必须 / 务必 / 严禁\u201D 反而效果更差",
         "💡 用清晰陈述代替强迫命令"),
    ]
    cols = 2
    card_w = Inches(6.05)
    card_h = Inches(1.45)
    gap_x = Inches(0.2)
    gap_y = Inches(0.12)
    top = Inches(2.1)
    for i, (t, bad, tip) in enumerate(items):
        r, c = divmod(i, cols)
        x = Inches(0.5) + (card_w + gap_x) * c
        y = top + (card_h + gap_y) * r
        add_round_rect(slide, x, y, card_w, card_h, LIGHT)
        add_text(slide, x + Inches(0.2), y + Inches(0.1),
                 card_w - Inches(0.4), Inches(0.4),
                 "❌ " + t, size=13, color=RGBColor(0xC0, 0x39, 0x2B), bold=True)
        add_text(slide, x + Inches(0.2), y + Inches(0.5),
                 card_w - Inches(0.4), Inches(0.45),
                 bad, size=11, color=TEXT)
        add_text(slide, x + Inches(0.2), y + Inches(0.95),
                 card_w - Inches(0.4), Inches(0.45),
                 tip, size=11, color=RGBColor(0x27, 0x76, 0x4D))

def slide_exercise(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "13 · 课堂练习", "把下面这条 Prompt，改成结构化版本")

    add_round_rect(slide, Inches(0.5), Inches(2.1), Inches(12.3), Inches(1.6),
                    LIGHT)
    add_text(slide, Inches(0.7), Inches(2.25), Inches(11.9), Inches(0.4),
             "原始 Prompt", size=12, color=ORANGE, bold=True)
    add_text(slide, Inches(0.7), Inches(2.65), Inches(11.9), Inches(1.0),
             "\u201C帮我整理一下昨天那个客户访谈的内容，\n"
             "要重点。\u201D",
             size=20, color=NAVY, bold=True)

    add_text(slide, Inches(0.5), Inches(3.95), Inches(12.3), Inches(0.4),
             "请按 R · T · C · F 四要素改写：", size=14, color=NAVY, bold=True)

    items = [
        ("R · 角色", "你希望 AI 用谁的口吻？（如：客户经理、市场分析师）"),
        ("T · 任务", "你具体让它做什么？（整理 / 提炼要点 / 分类）"),
        ("C · 上下文", "访谈记录粘进来；客户行业；这次访谈目的；时长"),
        ("F · 输出格式", "比如：3 类要点 + 风险清单 + 行动项；中文；表格优先"),
    ]
    top = Inches(4.45)
    card_h = Inches(0.55)
    for i, (k, q) in enumerate(items):
        y = top + (card_h + Inches(0.08)) * i
        add_round_rect(slide, Inches(0.5), y, Inches(12.3), card_h, WHITE,
                        line=GREY)
        add_text(slide, Inches(0.7), y, Inches(2.5), card_h,
                 k, size=14, color=ORANGE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, Inches(3.2), y, Inches(9.0), card_h,
                 q, size=12, color=TEXT, anchor=MSO_ANCHOR.MIDDLE)

    add_text(slide, Inches(0.5), Inches(7.0), Inches(12.3), Inches(0.3),
             "提示：写完后到任意大模型里跑一遍，对比 \u201C原始\u201D 与 \u201C改造后\u201D 的回答差异。",
             size=12, color=SUB, align=PP_ALIGN.CENTER)

def slide_summary(prs, total, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_chrome(slide, page, total)
    draw_section_header(slide, "14 · 课堂小结", "三句话带走")

    msgs = [
        ("01",
         "大模型 = 把全世界文本 \u201C压缩\u201D 进了大脑的博学厨师",
         "他博学但不全知，且会 \u201C张冠李戴\u201D"),
        ("02",
         "用大模型 = 学会 \u201C点菜\u201D = 写好 Prompt",
         "记住 R · T · C · F 四要素"),
        ("03",
         "知道边界，比迷信能力更重要",
         "实时数据 / 企业数据 → 配工具 + 知识库 才能用得稳"),
    ]
    top = Inches(2.2)
    card_h = Inches(1.4)
    for i, (no, t, d) in enumerate(msgs):
        y = top + (card_h + Inches(0.18)) * i
        add_round_rect(slide, Inches(0.5), y, Inches(12.3), card_h,
                        NAVY if i == 1 else LIGHT)
        # 序号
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
             "📚 课后作业：完成第01课题库 50 题考试 + 提交一条业务场景的结构化 Prompt",
             size=14, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)

# ===== 入口 =====
def build():
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    slides = [
        slide_cover,           # 1 封面
        slide_objectives,      # 2 学习目标
        slide_what_is_ai,      # 3 什么是AI
        slide_pain_points,     # 4 业务困惑
        slide_chef_analogy,    # 5 厨师类比
        slide_what_is_llm,     # 6 什么是大模型
        slide_compression,     # 7 信息压缩
        slide_inference,       # 8 怎么干活
        slide_boundary,        # 9 能力边界
        slide_prompt_intro,    # 10 Prompt是什么
        slide_prompt_4,        # 11 Prompt四要素
        slide_prompt_demo,     # 12 实战示例
        slide_prompt_antipatterns,  # 13 反模式
        slide_exercise,        # 14 练习
        slide_summary,         # 15 小结
    ]
    total = len(slides)
    for i, fn in enumerate(slides):
        page = i + 1
        if fn is slide_cover:
            fn(prs, total)
        else:
            fn(prs, total, page)

    out = os.path.join(os.path.dirname(__file__), "..",
                        "第01课_大模型基础与Prompt工程.pptx")
    out = os.path.abspath(out)
    prs.save(out)
    print(f"saved: {out}")

if __name__ == "__main__":
    build()
