#!/usr/bin/env python3
"""Excel 查找脚本：全表关键词搜索与按列精确过滤。

用法示例：
    python search_excel.py data.xlsx search "北京" --limit 10
    python search_excel.py data.xlsx filter --where "C=北京" --format csv

读取请用 read_excel.py，统计请用 stats_excel.py。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from excel_common import add_format_arg, col_letter_to_index, open_file, pick_sheet, print_rows


def cmd_search(wb, args) -> None:
    ws = pick_sheet(wb, args.sheet)
    hits, scanned = [], 0
    for i, row in enumerate(ws.iter_rows(values_only=True), start=1):
        scanned += 1
        for cell in row:
            if cell is not None and args.query in str(cell):
                hits.append(list(row))
                break
        if len(hits) >= args.limit:
            break
    print_rows(hits, args.format, note=f"搜索 '{args.query}'：扫描 {scanned} 行，命中 {len(hits)} 行")


def cmd_filter(wb, args) -> None:
    """--where '列字母=值'，如 --where 'C=北京'（精确匹配字符串）。"""
    m = re.fullmatch(r"([A-Za-z]{1,3})=(.+)", args.where)
    if not m:
        raise SystemExit("错误：--where 格式应为 '列字母=值'，如 'C=北京'")
    col_idx = col_letter_to_index(m.group(1))
    want = m.group(2)

    ws = pick_sheet(wb, args.sheet)
    hits = []
    for row in ws.iter_rows(values_only=True):
        v = row[col_idx - 1] if col_idx - 1 < len(row) else None
        if v is not None and str(v) == want:
            hits.append(list(row))
            if len(hits) >= args.limit:
                break
    print_rows(hits, args.format, note=f"过滤 {m.group(1).upper()}='{want}'：命中 {len(hits)} 行")


def main() -> None:
    p = argparse.ArgumentParser(description="Excel 查找工具（关键词搜索 / 按列过滤）")
    p.add_argument("file", help="Excel 文件路径")
    sub = p.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("search", help="全表关键词搜索（子串匹配）")
    sp.add_argument("query")
    sp.add_argument("--sheet")
    sp.add_argument("--limit", type=int, default=20)
    add_format_arg(sp)

    sp = sub.add_parser("filter", help="按列精确过滤")
    sp.add_argument("--sheet")
    sp.add_argument("--where", required=True, help="如 C=北京")
    sp.add_argument("--limit", type=int, default=50)
    add_format_arg(sp)

    args = p.parse_args()
    wb = open_file(args.file)
    {"search": cmd_search, "filter": cmd_filter}[args.command](wb, args)


if __name__ == "__main__":
    main()
