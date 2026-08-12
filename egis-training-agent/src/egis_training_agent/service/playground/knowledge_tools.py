"""knowledge_search 工具：按页面配置的资料范围调 egis-knowledge /query。

范围（库/标签/文档）由前端知识库 tab 配置，经 ``PlaygroundConfig.knowledge``
热更新到 agent；工具执行时实时读取，改配置下一轮即生效。
"""

from __future__ import annotations

import os
from typing import Any, Callable

import httpx
from ark_agentic.core.tools.base import AgentTool, ToolParameter
from ark_agentic.core.types import AgentToolResult, ToolCall

from .config_store import KnowledgeScope

EK_API_BASE = os.getenv("EK_API_BASE", "http://localhost:48082/api/knowledge")

#: 单条命中注入 LLM 的正文上限（父块扩展后的 markdown）。
_HIT_MAX_CHARS = 1500


class KnowledgeSearchTool(AgentTool):
    """在用户配置的知识库范围内做混合检索（语义+关键字）。"""

    name = "knowledge_search"
    description = (
        "在已配置的知识库范围内检索资料（语义+关键字混合召回）。"
        "回答涉及制度、产品、培训等业务知识时先调用本工具，再据检索结果作答。"
    )
    visibility = "always"
    data_source = True
    parameters = [
        ToolParameter(
            name="query",
            type="string",
            description="检索语句，提炼用户问题中的关键事实/实体。",
            required=True,
        ),
        ToolParameter(
            name="top_k",
            type="integer",
            description="召回条数，默认 6，最大 20。",
            required=False,
        ),
    ]

    def __init__(self, get_scope: Callable[[], KnowledgeScope]) -> None:
        self._get_scope = get_scope

    async def execute(
        self, tool_call: ToolCall, context: dict[str, Any] | None = None
    ) -> AgentToolResult:
        scope = self._get_scope()
        if not scope.enabled or not scope.library_ids:
            return AgentToolResult.error_result(
                tool_call.id,
                "知识库未启用或未选择资料范围，请在配置面板-知识库中勾选库。",
                tool_name=self.name,
            )
        top_k = min(int(tool_call.arguments.get("top_k") or 6), 20)
        payload = {
            "library_ids": scope.library_ids,
            "query": tool_call.arguments.get("query") or "",
            "tag_ids": scope.tag_ids,
            "document_ids": scope.document_ids,
            "top_k": top_k,
        }
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(f"{EK_API_BASE}/query", json=payload)
                resp.raise_for_status()
                data = resp.json()
        except Exception as exc:  # noqa: BLE001 — 检索失败不阻断对话
            return AgentToolResult.error_result(
                tool_call.id, f"知识库检索失败: {exc}", tool_name=self.name
            )

        hits = data.get("hits") or []
        if not hits:
            return AgentToolResult.json_result(
                tool_call.id,
                {"hits": [], "note": "范围内未检索到相关内容"},
                llm_digest="[tool:knowledge_search status=ok] 范围内未检索到相关内容",
            )
        blocks: list[str] = []
        for i, h in enumerate(hits, 1):
            body = (h.get("block") or h.get("snippet") or "")[:_HIT_MAX_CHARS]
            blocks.append(
                f"[{i}] {h.get('file_name', '')} #{int(h.get('chunk_index', -1)) + 1}"
                f" score={h.get('score', 0):.3f}\n{body}"
            )
        text = "\n\n".join(blocks)
        return AgentToolResult.json_result(
            tool_call.id,
            {"total": len(hits), "evidence": text},
            llm_digest=f"[tool:knowledge_search status=ok] 命中 {len(hits)} 条：\n{text}",
        )


def create_knowledge_tools(
    get_scope: Callable[[], KnowledgeScope],
) -> list[AgentTool]:
    return [KnowledgeSearchTool(get_scope)]
