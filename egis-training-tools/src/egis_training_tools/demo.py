"""单个工具演示：给定入参，打印出参。

用法：
    # 演示默认样例（取 contacts.json 里的联系人逐个演示）
    uv run python -m egis_training_tools.demo

    # 指定姓名演示
    uv run python -m egis_training_tools.demo 张三
    uv run python -m egis_training_tools.demo 张三 王五 查无此人
"""

from __future__ import annotations

import sys

from .tools.phone import _load_contacts, lookup_phone


def main() -> None:
    name="路洋"
    rst=lookup_phone(name)
    print(rst)


if __name__ == "__main__":
    main()
