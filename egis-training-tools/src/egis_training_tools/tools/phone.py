"""电话查询工具：根据姓名查电话号码。

姓名与电话的映射维护在项目根目录的 data/contacts.json。
"""

from __future__ import annotations

import json
from pathlib import Path

from mcp.server.fastmcp import FastMCP

# data/contacts.json 位于项目根目录
# 本文件路径：src/egis_training_tools/tools/phone.py -> parents[3] 为项目根
DATA_FILE = Path(__file__).resolve().parents[3] / "data" / "contacts.json"


def _load_contacts() -> dict[str, str]:
    """加载姓名到电话的映射。每次调用都重新读取，便于运行时更新 JSON。"""
    if not DATA_FILE.exists():
        return {}
    with DATA_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


def lookup_phone(name: str) -> str:
    """根据姓名查询电话号码。

    Args:
        name: 联系人姓名（精确匹配，忽略首尾空格）。

    Returns:
        对应的电话号码；若未找到则返回提示信息。
    """
    contacts = _load_contacts()
    key = name.strip()
    phone = contacts.get(key)
    if phone is None:
        return f"未找到联系人「{key}」的电话号码。"
    return phone


def list_contacts() -> list[str]:
    """列出当前所有可查询的联系人姓名。"""
    return list(_load_contacts().keys())


def register(mcp: FastMCP) -> None:
    """把电话查询相关工具注册到 FastMCP 实例。"""
    mcp.tool()(lookup_phone)
    mcp.tool()(list_contacts)
