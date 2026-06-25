# -*- coding: utf-8 -*-
"""
题库 Excel 公共构造工具。
按 平安题库导入模板（参考  egis-trainning-example/题库/要求/ 的 4 张样例图）。

Sheet 结构：
  - 导入规则（说明）
  - 单选 / 多选 / 判断 / 主观 / 填空 / 图片 / 附件 / 案例分析

单选/多选/判断 列：
  A 题目分类 | B 题干 | C 选项 | D 是否正确答案 | E 选项是否随机 | F 分值
  G 题目解析 | H 考核知识点 | I 题目难度 | J 答案提示 | K 备注

多选/单选题：题干放该题首行 B 列，C 列每行一个选项，D 列对正确选项填 "Y"。
判断题：C 列固定 "正确"/"错误" 两行，D 列对正确者填 "Y"。
"""

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

HEADER = [
    "题目分类", "题干", "选项", "是否正确答案", "选项是否随机", "分值",
    "题目解析", "考核知识点", "题目难度", "答案提示", "备注",
]
RED_COLS = {1, 2, 3}  # B/C/D （0-based 列索引：1,2,3 → B/C/D 必填红色）
RED_FONT = Font(name="等线", size=11, bold=True, color="C0392B")
HEAD_FONT = Font(name="等线", size=11, bold=True, color="FFFFFF")
NORMAL_FONT = Font(name="等线", size=11)
NAVY_FILL = PatternFill("solid", fgColor="0E2A47")
GREY_FILL = PatternFill("solid", fgColor="EAEEF6")
WRAP_LEFT = Alignment(wrap_text=True, vertical="center", horizontal="left")
CENTER = Alignment(wrap_text=True, vertical="center", horizontal="center")
THIN = Side(style="thin", color="C0C7D6")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

COL_WIDTHS = {
    "A": 18, "B": 48, "C": 38, "D": 12, "E": 12, "F": 8,
    "G": 36, "H": 18, "I": 10, "J": 14, "K": 14,
}


def _write_header(ws):
    for i, name in enumerate(HEADER):
        cell = ws.cell(row=1, column=i + 1, value=name)
        cell.fill = NAVY_FILL
        cell.font = HEAD_FONT
        cell.alignment = CENTER
        cell.border = BORDER
    for col, w in COL_WIDTHS.items():
        ws.column_dimensions[col].width = w
    ws.row_dimensions[1].height = 26
    ws.freeze_panes = "A2"


def _write_row(ws, row, values):
    for j, v in enumerate(values):
        cell = ws.cell(row=row, column=j + 1, value=v)
        cell.font = NORMAL_FONT
        cell.alignment = WRAP_LEFT
        cell.border = BORDER
    ws.row_dimensions[row].height = 26


def _stripe(ws, start_row, end_row):
    """偶数题块加淡灰底（按题分块，不是按行）"""
    pass  # 保持简洁，不分条纹避免干扰阅读


def add_choice_sheet(wb, sheet_name, items):
    """items: list of dict {category, stem, options:[(text, is_correct), ...], analysis, knowledge, difficulty, hint, note}"""
    ws = wb.create_sheet(sheet_name)
    _write_header(ws)
    row = 2
    for q in items:
        opts = q["options"]
        first_row = row
        for k, (text, correct) in enumerate(opts):
            values = [None] * 11
            if k == 0:
                values[0] = q.get("category", "")
                values[1] = q["stem"]
            values[2] = text
            values[3] = "Y" if correct else None
            if k == 0:
                values[4] = "Y"     # 选项是否随机
                values[5] = q.get("score", 2)
                values[6] = q.get("analysis", "")
                values[7] = q.get("knowledge", "")
                values[8] = q.get("difficulty", "容易")
                values[9] = q.get("hint", "")
                values[10] = q.get("note", "")
            _write_row(ws, row, values)
            row += 1
    return ws


def add_judge_sheet(wb, sheet_name, items):
    """判断题 items: {category, stem, correct: True/False, analysis, knowledge, difficulty, hint, note}"""
    ws = wb.create_sheet(sheet_name)
    _write_header(ws)
    row = 2
    for q in items:
        # 正确
        v1 = [None] * 11
        v1[0] = q.get("category", "")
        v1[1] = q["stem"]
        v1[2] = "正确"
        v1[3] = "Y" if q["correct"] else None
        v1[4] = "Y"
        v1[5] = q.get("score", 2)
        v1[6] = q.get("analysis", "")
        v1[7] = q.get("knowledge", "")
        v1[8] = q.get("difficulty", "容易")
        v1[9] = q.get("hint", "")
        v1[10] = q.get("note", "")
        _write_row(ws, row, v1); row += 1
        # 错误
        v2 = [None] * 11
        v2[2] = "错误"
        v2[3] = "Y" if not q["correct"] else None
        _write_row(ws, row, v2); row += 1
    return ws


def add_rules_sheet(wb, course_title):
    """导入规则说明 sheet"""
    ws = wb.create_sheet("导入规则", 0)
    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["C"].width = 12
    ws.column_dimensions["D"].width = 64
    ws.column_dimensions["E"].width = 24

    title = ws.cell(row=1, column=1, value=f"{course_title} · 题库导入说明")
    title.font = Font(name="等线", size=14, bold=True, color="FFFFFF")
    title.fill = NAVY_FILL
    title.alignment = CENTER
    ws.merge_cells("A1:E1")
    ws.row_dimensions[1].height = 32

    headers = ["字段", "填写范围", "是否必填", "描述", "示例"]
    for i, h in enumerate(headers):
        c = ws.cell(row=2, column=i + 1, value=h)
        c.font = HEAD_FONT; c.fill = NAVY_FILL; c.alignment = CENTER; c.border = BORDER
    ws.row_dimensions[2].height = 22

    rows = [
        ("题目分类", "支持多级分类，/ 分隔", "选填",
         "如：AI培训/初级/第01课。不填则归入默认分类。", "AI培训/初级/第01课"),
        ("题干", "文本", "必填", "题目题干，单选/多选/判断必填。", "下列关于大模型的说法正确的是？"),
        ("选项", "文本（每行一个）", "必填",
         "选择题：每行写一个选项；判断题：固定 \"正确\" / \"错误\"", "A. ...\nB. ..."),
        ("是否正确答案", "Y", "必填",
         "正确答案行填 Y。单选仅1个 Y；多选至少 2 个 Y；判断只能 1 个 Y。", "Y"),
        ("选项是否随机", "Y / N", "选填",
         "Y 表示选项顺序可随机打乱，仅选择题有效。", "Y"),
        ("分值", "数字（支持2位小数）", "选填", "默认 2 分。", "2"),
        ("题目解析", "文本", "选填", "答案解析，给学员看的解释。", "大模型本质是…"),
        ("考核知识点", "文本", "选填", "便于后续按知识点统计。", "大模型定义"),
        ("题目难度", "容易 / 中等 / 困难", "选填", "默认 容易。", "容易"),
        ("答案提示", "文本", "选填", "考试中可作为提示给学员。", "想想厨师类比"),
        ("备注", "文本", "选填", "题目内部备注，不展示给学员。", ""),
    ]
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            cell = ws.cell(row=i + 3, column=j + 1, value=v)
            cell.font = NORMAL_FONT
            cell.alignment = WRAP_LEFT
            cell.border = BORDER
            if j == 0 and v in ("题干", "选项", "是否正确答案"):
                cell.font = Font(name="等线", size=11, bold=True, color="C0392B")
        ws.row_dimensions[i + 3].height = 30


def add_empty_sheet(wb, name):
    ws = wb.create_sheet(name)
    _write_header(ws)


def build_workbook(course_title, single_items, multi_items, judge_items, out_path):
    wb = Workbook()
    # 删除默认 sheet
    default = wb.active
    wb.remove(default)
    add_rules_sheet(wb, course_title)
    add_choice_sheet(wb, "单选", single_items)
    add_choice_sheet(wb, "多选", multi_items)
    add_judge_sheet(wb, "判断", judge_items)
    for n in ("主观", "填空", "图片", "附件", "案例分析"):
        add_empty_sheet(wb, n)
    wb.save(out_path)
    print(f"saved: {out_path}")
