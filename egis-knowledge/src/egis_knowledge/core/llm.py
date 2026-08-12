"""chat 模型调用：复用 ark llm factory（LLM_PROVIDER/MODEL_NAME/API_KEY/LLM_BASE_URL env）。

仅承载轻量场景（如文档摘要生成），非 agent 编排。
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


async def complete(prompt: str) -> str:
    """单轮补全：ark create_chat_model_from_env → LangChain ainvoke。"""
    from ark_agentic.core.llm.factory import create_chat_model_from_env

    llm = create_chat_model_from_env(role=None, streaming=False)
    resp = await llm.ainvoke(prompt)
    content = resp.content
    if isinstance(content, list):
        content = "".join(
            part.get("text", "") if isinstance(part, dict) else str(part)
            for part in content
        )
    return str(content).strip()


async def summarize(text: str, max_chars: int = 6000) -> str:
    """生成文档摘要（长文截断后一次性摘要）。"""
    prompt = (
        "请为以下文档生成一段 200 字以内的中文摘要，概括主题与要点，"
        "只输出摘要本身：\n\n" + text[:max_chars]
    )
    try:
        return await complete(prompt)
    except Exception:
        logger.exception("summarize failed, fallback to head truncation")
        return text[:200]
