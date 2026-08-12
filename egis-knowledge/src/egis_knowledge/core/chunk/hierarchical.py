"""原生父子块：llama-index HierarchicalNodeParser 产 1024 父块。

- ``build_parents(text)``   单层 HierarchicalNodeParser（chunk_sizes=[1024]）
  切出父块节点（node_id 为文本哈希，落库时另行映射 uuid 主键）；
- ``map_parent_id(...)``    子块按在原文中的位置落入父块 span，返回其 node_id。
  子块内容可能被摘要前缀改写，先整段定位、失败再退化为尾部片段定位。
"""

from __future__ import annotations

from llama_index.core import Document
from llama_index.core.node_parser import HierarchicalNodeParser
from llama_index.core.schema import TextNode

#: 父块大小（与查询侧小块阈值 350 配合：小块命中展示 1024 上下文）
_PARENT_SIZE = 1024


def build_parents(text: str) -> list[TextNode]:
    """单层层级切块：只产 1024 父块这一层。"""
    if not text.strip():
        return []
    parser = HierarchicalNodeParser.from_defaults(
        chunk_sizes=[_PARENT_SIZE],
        chunk_overlap=_PARENT_SIZE // 10,
    )
    return parser.get_nodes_from_documents([Document(text=text)])


def map_parent_id(block_content: str, parents: list[TextNode], full_text: str) -> str:
    """把子块映射到覆盖其原文位置的父块 node_id；定位失败返回空串。"""
    if not parents or not block_content:
        return ""
    pos = full_text.find(block_content)
    if pos < 0:
        # 摘要前缀等改写场景：用尾部片段定位（前缀只加在头部）
        tail = block_content[-200:]
        pos = full_text.find(tail)
        if pos < 0:
            return ""
    for p in parents:
        start = full_text.find(p.text)
        if start >= 0 and start <= pos < start + len(p.text):
            return p.node_id
    return ""
