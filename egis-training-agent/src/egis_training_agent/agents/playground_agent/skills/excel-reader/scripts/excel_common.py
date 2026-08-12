#!/usr/bin/env python3
"""Excel 技能公共模块：文件加载、行列解析、输出格式化。

被 read_excel.py / search_excel.py / stats_excel.py 共用。
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Optional, Tuple

DEFAULT_MAX_ROWS = 20


def col_letter_to_index(letters: str) -> int:
    """A->1, Z->26, AA->27"""
    letters = letters.strip().upper()
    if not re.fullmatch(r"[A-Z]{1,3}", letters):
        raise SystemExit(f"错误：非法列名 '{letters}'")
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch) - 64)
    return n


def parse_cols(spec: Optional[str]) -> Optional[list]:
    """解析 --cols 'A,C-D' -> [1,3,4]（1-based），None 表示全部列。"""
    if not spec:
        return None
    idx = []
    for part in spec.split(","):
        part = part.strip().upper()
        if "-" in part:
            a, b = part.split("-", 1)
            idx.extend(range(col_letter_to_index(a), col_letter_to_index(b) + 1))
        else:
            idx.append(col_letter_to_index(part))
    return sorted(set(idx))


def parse_rows(spec: Optional[str]) -> Tuple[Optional[int], Optional[int]]:
    """'5' -> (5,5)，'1-20' -> (1,20)，None -> 不限制。"""
    if spec is None:
        return None, None
    if "-" in spec:
        a, b = spec.split("-", 1)
        return int(a), int(b)
    n = int(spec)
    return n, n


def load_workbook(path: Path):
    suffix = path.suffix.lower()
    if suffix == ".xlsx":
        import openpyxl
        return openpyxl.load_workbook(path, read_only=True, data_only=True)
    if suffix == ".xls":
        raise SystemExit("错误：.xls 为旧格式，请按 references/legacy-formats.md 的说明处理。")
    raise SystemExit(f"错误：不支持的文件格式 '{suffix}'，仅支持 .xlsx / .xls")


def open_file(file_arg: str):
    """校验路径并加载工作簿。"""
    path = Path(file_arg)
    if not path.exists():
        raise SystemExit(f"错误：文件不存在 {path}")
    return load_workbook(path)


def pick_sheet(wb, name: Optional[str]):
    if name:
        if name not in wb.sheetnames:
            raise SystemExit(f"错误：工作表 '{name}' 不存在。可用：{wb.sheetnames}")
        return wb[name]
    return wb[wb.sheetnames[0]]


def fmt_cell(v):
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    return v


def print_rows(rows, fmt: str, truncated: bool = False, note: str = "") -> None:
    """rows: [(行号, [单元格])] 或 [[单元格]]。"""
    normalized = []
    for r in rows:
        if isinstance(r, tuple):
            r = r[1]
        normalized.append([fmt_cell(c) for c in r])
    rows = normalized

    if fmt == "json":
        print(json.dumps(rows, ensure_ascii=False, default=str, indent=2))
    elif fmt == "csv":
        buf = io.StringIO()
        csv.writer(buf).writerows(rows)
        print(buf.getvalue(), end="")
    else:  # table
        if not rows:
            print("（无数据）")
            return
        widths = [max(len(str(r[i]) if i < len(r) and r[i] is not None else "")
                      for r in rows) for i in range(max(len(r) for r in rows))]
        for r in rows:
            cells = [str(r[i]) if i < len(r) and r[i] is not None else "" for i in range(len(widths))]
            print(" | ".join(c.ljust(w) for c, w in zip(cells, widths)))
    if truncated:
        print(f"\n[已截断] 仅显示前 {len(rows)} 行，请用 --rows 分批读取。", file=sys.stderr)
    if note:
        print(note, file=sys.stderr)


def add_format_arg(parser) -> None:
    parser.add_argument("--format", choices=["table", "csv", "json"], default="table",
                        help="输出格式（默认 table）")
