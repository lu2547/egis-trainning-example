"""评估 gap 的确定性调度（对齐 gpt gap_scheduler，双证据通道）。

gap 只是评估器的【建议】：校验 tool 类型、指纹去重、检查剩余 turn 预算
（每 turn 最多 3 个 Unit）后才转成 queued EvidenceUnit 挂回 Subgoal——
LLM 不直接改任务树，避免重复/超预算取证。

research_read 类 gap 的文档/cursor 只从持久项目状态解析
（``resolve_full_document_state``）：最近分页续读 → subgoal 锁定 unit →
证据引用唯一文档 → 授权文档目录唯一/被 query 点名。解析失败的读建议
不可执行，直接丢弃（绝不污染队列，运行时还会再降级为检索）。
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from .models import EvidenceUnit, ResearchState, Subgoal

_DATA_TOOLS = {"research_collect", "research_read"}


def schedule_evaluation_gaps(
    state: ResearchState,
    evidence_by_subgoal: dict[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    """把各 Subgoal last_review 的 gaps 校验/去重/预算后入队，返回调度清单。"""
    remaining_capacity = max(0, state.max_research_turns - state.research_turn) * 3
    if remaining_capacity == 0:
        return []

    known_ids = {u.id for s in state.goal.subgoals for u in s.units}
    known_fingerprints = {
        _fingerprint(u) for s in state.goal.subgoals for u in s.units
    }
    scheduled: list[dict[str, Any]] = []
    for subgoal in state.goal.subgoals:
        review = subgoal.last_review or {}
        if review.get("decision") not in {"continue", "partial"} or not review.get("gaps"):
            continue
        for raw in (review.get("gaps") or [])[:3]:
            if len(scheduled) >= remaining_capacity or not isinstance(raw, dict):
                break
            query = str(raw.get("query") or "").strip()
            tool = str(raw.get("tool") or "research_collect")
            if not query or tool not in _DATA_TOOLS:
                continue
            inputs: dict[str, Any] = {}
            if tool == "research_read":
                inputs = resolve_full_document_state(
                    subgoal,
                    evidence_by_subgoal.get(subgoal.id, []),
                    state=state,
                    query=query,
                )
                if not inputs.get("knowledge_id"):
                    # 无法解析的全文读建议不可执行，绝不污染队列。
                    continue
            candidate = EvidenceUnit(
                id=str(raw.get("id") or ""),
                objective=str(raw.get("objective") or query),
                query=query,
                tool=tool,
                inputs=inputs,
            )
            fingerprint = _fingerprint(candidate)
            if fingerprint in known_fingerprints:
                continue
            # 保留 LLM 给的合法 id，仅在为空/冲突时用指纹 hash 兜底。
            if not candidate.id or candidate.id in known_ids:
                fallback = f"gap_{hashlib.sha1(fingerprint.encode()).hexdigest()[:12]}"
                candidate.id = fallback if fallback not in known_ids else f"{fallback}_{len(known_ids)}"
            subgoal.units.append(candidate)
            subgoal.status = "collecting"
            known_ids.add(candidate.id)
            known_fingerprints.add(fingerprint)
            scheduled.append({"subgoal_id": subgoal.id, "unit_id": candidate.id})
    return scheduled


def resolve_full_document_state(
    subgoal: Subgoal,
    evidence: list[dict[str, Any]],
    *,
    state: ResearchState | None = None,
    query: str = "",
) -> dict[str, Any]:
    """只从持久项目状态解析全文目标（knowledge_id/cursor），不信任模型输入。"""
    # 1) 续读最近一次分页通读（next_cursor 是上一轮的持久结论）。
    for record in reversed(evidence):
        if str(record.get("tool") or "") != "research_read":
            continue
        content = record.get("content") or {}
        knowledge_id = str(content.get("knowledge_id") or "") if isinstance(content, dict) else ""
        next_cursor = record.get("next_cursor")
        if knowledge_id:
            return {"knowledge_id": knowledge_id, "cursor": max(0, int(next_cursor or 0))}

    # 2) 复用本 Subgoal 内已锁定的全文读目标。
    for unit in reversed(subgoal.units):
        if unit.tool == "research_read" and str(unit.inputs.get("knowledge_id") or ""):
            return {
                "knowledge_id": str(unit.inputs["knowledge_id"]),
                "cursor": max(0, int(unit.inputs.get("cursor") or 0)),
            }

    # 3) 证据引用中唯一的文档可以安全解析。
    referenced: dict[str, dict[str, Any]] = {}
    for record in evidence:
        refs = record.get("references") or []
        for ref in refs if isinstance(refs, list) else []:
            if isinstance(ref, dict) and str(ref.get("knowledge_id") or ""):
                referenced[str(ref["knowledge_id"])] = ref
    if len(referenced) == 1:
        return {"knowledge_id": next(iter(referenced)), "cursor": 0}

    # 4) 授权文档目录也是持久状态：唯一文档，或被 query 点名的唯一文档。
    files: dict[str, str] = {}
    scope = state.retrieval_scope if state is not None else {}
    for item in scope.get("documents") if isinstance(scope, dict) else []:
        if isinstance(item, dict) and str(item.get("id") or ""):
            files[str(item["id"])] = str(item.get("name") or "")
    if len(files) == 1:
        return {"knowledge_id": next(iter(files)), "cursor": 0}
    named = [kid for kid, name in files.items() if name and name in query]
    if len(named) == 1:
        return {"knowledge_id": named[0], "cursor": 0}
    return {}


def _fingerprint(unit: EvidenceUnit) -> str:
    normalized_query = " ".join(str(unit.query or "").lower().split())
    normalized_inputs = json.dumps(unit.inputs or {}, ensure_ascii=False, sort_keys=True)
    return f"{unit.tool}|{normalized_query}|{normalized_inputs}"
