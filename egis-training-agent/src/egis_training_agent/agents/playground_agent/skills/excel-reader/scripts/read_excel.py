#!/usr/bin/env python3
"""Excel 读取脚本：查看文件结构与按范围读取数据。

用法示例：
    python read_excel.py data.xlsx info                      # 文件概览
    python read_excel.py data.xlsx read --rows 5-20 --cols A,C-D --format json

明细说明见 references/read.md。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from excel_common import (DEFAULT_MAX_ROWS, add_format_arg, open_file,
                          parse_cols, parse_rows, pick_sheet, print_rows)


def cmd_info(wb, _args) -> None:
    print("工作表概览：")
    for name in wb.sheetnames:
        ws = wb[name]
        print(f"  - {name}: {ws.max_row} 行 x {ws.max_column} 列")
        header = next(ws.iter_rows(values_only=True, max_row=1), None)
        if header:
            cols = ", ".join(str(c) for c in header if c is not None)[:120]
            print(f"      表头: {cols}")


def cmd_read(wb, args) -> None:
    ws = pick_sheet(wb, args.sheet)
    start, end = parse_rows(args.rows)
    cols = parse_cols(args.cols)

    rows = []
    for i, row in enumerate(ws.iter_rows(values_only=True), start=1):
        if start is not None and i < start:
            continue
        if end is not None and i > end:
            break
        cells = list(row)
        if cols:
            cells = [cells[j - 1] if j - 1 < len(cells) else None for j in cols]
        rows.append(cells)
        if len(rows) >= args.max_rows:
            break

    span = (end - start + 1) if start and end else float("inf")
    print_rows(rows, args.format, truncated=len(rows) >= args.max_rows and span > args.max_rows)


def main() -> None:
    p = argparse.ArgumentParser(description="Excel 读取工具（概览 / 抽样 / 按范围读取）")
    p.add_argument("file", help="Excel 文件路径")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("info", help="文件概览（工作表 + 表头）")

    sp = sub.add_parser("read", help="按行/列范围读取")
    sp.add_argument("--sheet")
    sp.add_argument("--rows", help="行范围，如 1-20 或 5")
    sp.add_argument("--cols", help="列过滤，如 A,C-D")
    sp.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS)
    add_format_arg(sp)

    args = p.parse_args()
    wb = open_file(args.file)
    {"info": cmd_info, "read": cmd_read}[args.command](wb, args)


if __name__ == "__main__":
    main()
