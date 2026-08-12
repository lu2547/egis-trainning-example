#!/usr/bin/env python3
"""Excel 统计脚本：透视图式分组汇总 + 各列类型识别。

用法示例：
    python stats_excel.py data.xlsx pivot --group-by C --value D   # 按 C 列分组，对 D 列求 count/sum/avg/min/max
    python stats_excel.py data.xlsx stats --sheet 汇总             # 各列类型分布与数值汇总
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from excel_common import col_letter_to_index, fmt_cell, open_file, pick_sheet


def cmd_pivot(wb, args) -> None:
    """透视图：按 --group-by 列分组，对 --value 列聚合（count/sum/avg/min/max）。"""
    ws = pick_sheet(wb, args.sheet)
    g_idx = col_letter_to_index(args.group_by)
    v_idx = col_letter_to_index(args.value) if args.value else None
    header = next(ws.iter_rows(values_only=True, max_row=1), None) or ()

    def col_name(idx: int) -> str:
        return str(header[idx - 1]) if idx - 1 < len(header) and header[idx - 1] is not None else f"第{idx}列"

    groups: dict = {}  # key -> [记录数, 数值列表]
    for row in ws.iter_rows(min_row=2, values_only=True):
        key = row[g_idx - 1] if g_idx - 1 < len(row) else None
        if key is None:
            key = "(空值)"
        entry = groups.setdefault(str(key), [0, []])
        entry[0] += 1
        if v_idx:
            v = row[v_idx - 1] if v_idx - 1 < len(row) else None
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                entry[1].append(v)

    title = [col_name(g_idx), "记录数"]
    if v_idx:
        title += [f"{col_name(v_idx)}-合计", f"{col_name(v_idx)}-平均", f"{col_name(v_idx)}-最小", f"{col_name(v_idx)}-最大"]
    rows = [title]
    for key, (count, vals) in sorted(groups.items(), key=lambda kv: (-kv[1][0], kv[0])):
        line = [key, count]
        if v_idx:
            line += [round(sum(vals), 2), round(sum(vals) / len(vals), 2) if vals else None,
                     min(vals) if vals else None, max(vals) if vals else None]
        rows.append(line)
    rows.append(["总计", sum(e[0] for e in groups.values())] +
                ([round(sum(x for e in groups.values() for x in e[1]), 2)] + [None] * 3 if v_idx else []))

    widths = [max(len(str(fmt_cell(r[i])) if r[i] is not None else "") for r in rows) for i in range(len(rows[0]))]
    for r in rows:
        print(" | ".join(str(fmt_cell(c) if c is not None else "-").ljust(w) for c, w in zip(r, widths)))


def cmd_stats(wb, args) -> None:
    ws = pick_sheet(wb, args.sheet)
    ncols = ws.max_column or 0
    header = next(ws.iter_rows(values_only=True, max_row=1), None) or ()
    counters = [Counter() for _ in range(ncols)]
    numerics = [[] for _ in range(ncols)]
    n_rows = 0

    for row in ws.iter_rows(min_row=2, values_only=True):
        n_rows += 1
        for j in range(ncols):
            v = row[j] if j < len(row) else None
            if v is None:
                counters[j]["空值"] += 1
            elif isinstance(v, bool):
                counters[j]["文本"] += 1
            elif isinstance(v, (int, float)):
                counters[j]["数字"] += 1
                if len(numerics[j]) < 100000:  # 防止极端大表吃内存
                    numerics[j].append(v)
            elif isinstance(v, (datetime, date)):
                counters[j]["日期"] += 1
            else:
                counters[j]["文本"] += 1

    print(f"工作表: {ws.title}（数据行 {n_rows}，不含表头）\n")
    for j in range(ncols):
        name = header[j] if j < len(header) and header[j] is not None else f"第{j+1}列"
        types = ", ".join(f"{k}:{v}" for k, v in counters[j].most_common())
        line = f"- {name}: {types}"
        nums = numerics[j]
        if nums:
            line += f" | min={min(nums)}, max={max(nums)}, avg={sum(nums)/len(nums):.2f}"
        print(line)


def main() -> None:
    p = argparse.ArgumentParser(description="Excel 统计工具（透视分组 / 列类型汇总）")
    p.add_argument("file", help="Excel 文件路径")
    sub = p.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("pivot", help="透视图：按列分组聚合")
    sp.add_argument("--sheet")
    sp.add_argument("--group-by", required=True, help="分组列，如 C")
    sp.add_argument("--value", help="聚合的数值列，如 D；不填则只数记录数")

    sp = sub.add_parser("stats", help="各列类型识别与数值统计")
    sp.add_argument("--sheet")

    args = p.parse_args()
    wb = open_file(args.file)
    {"pivot": cmd_pivot, "stats": cmd_stats}[args.command](wb, args)


if __name__ == "__main__":
    main()
