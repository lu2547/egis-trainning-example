"""Research Loop 四工具（复刻 gpt research_agent Goal-based Research Loop）。

循环由 ``research_planning`` 作确定性调度器：
- Init/Resume → ``_flow_action`` 只推进通用状态机（terminal/预算/active_batch/
  queued 派发/评估目标/汇总），不做研究决策；无可推进时才让 LLM 首规；
- ``research_collect`` 零参数、从 active_batch 原子认领（同轮并行 ≤3），
  检索在锁外执行；
- ``research_evaluate`` 逐子目标独立评分，gaps 仅是建议，经
  ``schedule_evaluation_gaps`` 确定性去重/预算后回流成 queued Unit；
- ``research_finalize`` 汇总全局 [N] 引用目录并出报告。

SSOT：完整 ResearchState 存 ``ResearchProjectStore``（按 session_id 键控，
内存 + 每 session 一把锁）；session.state 只存小指针（``STATE_KEY``），
state_delta 合并安全。turn 只统计新派发的 collect 批次（每批 ≤3 Unit）。
"""

from __future__ import annotations

import logging
from typing import Any, Callable

import httpx
from ark_agentic.core.tools.base import AgentTool, ToolParameter
from ark_agentic.core.types import (
    AgentToolResult,
    CustomToolEvent,
    ToolCall,
    ToolResultType,
)
from pydantic import ValidationError

from ..playground.config_store import KnowledgeScope
from .gap_scheduler import resolve_full_document_state, schedule_evaluation_gaps
from .models import EvidenceUnit, ResearchGoal, ResearchState, Subgoal
from .project_store import ResearchProjectStore
from .reasoner import ResearchReasoner, ReviewSpec, planning_system_hint
from .retriever import EK_API_BASE, EkRetriever

logger = logging.getLogger(__name__)

STATE_KEY = "user:pg_research"
_EVIDENCE_MAX_CHARS = 1200


# ── 通用辅助 ──────────────────────────────────────────────────

def _session_id(context: dict[str, Any] | None) -> str:
    return str((context or {}).get("session_id") or "")


def _pointer(state: ResearchState) -> dict[str, Any]:
    """session.state 只存小指针，完整状态在 store。"""
    return {
        "project_id": state.project_id,
        "phase": state.phase,
        "evaluation_round": state.evaluation_round,
        "research_turn": state.research_turn,
    }


def _trace_payload(
    tool_name: str, phase: str, turn: int, title: str, content: str,
) -> dict[str, Any]:
    """frontend_digest 载荷：前端按 display_type=research_trace 渲染过程卡片。

    turn/phase 供前端按研究轮次分组展示（第 N 轮：规划→取证→评估）。
    """
    return {
        "tool_name": tool_name,
        "display_type": "research_trace",
        "phase": phase,
        "turn": turn,
        "title": title,
        "content": content,
    }


def _result(
    call_id: str,
    payload: dict[str, Any],
    state: ResearchState | None,
    digest: str = "",
    trace: dict[str, Any] | None = None,
) -> AgentToolResult:
    """payload 携带指针 state_delta；state 为 None 时不落 delta。

    trace 非空时挂 CustomToolEvent(frontend_digest)：OVERRIDE 路径
    executor 不分发 result.events，由 agent 闸门提取后经
    CallbackResult.event 送达；普通执行路径 executor 直接分发。
    """
    delta = {STATE_KEY: _pointer(state)} if state is not None else {}
    events = (
        [CustomToolEvent(custom_type="frontend_digest", payload=trace)]
        if trace
        else None
    )
    return AgentToolResult(
        tool_call_id=call_id,
        result_type=ToolResultType.JSON,
        content=payload,
        state_delta=delta,
        events=events,
        llm_digest=digest or None,
    )


def _scope_dict(scope: KnowledgeScope) -> dict[str, Any]:
    return {
        "library_ids": list(scope.library_ids),
        "tag_ids": list(scope.tag_ids),
        "document_ids": list(scope.document_ids),
    }


async def _scope_catalog(scope: KnowledgeScope) -> list[dict[str, Any]]:
    """授权文档目录（真实 id + 名称）：首次规划接地与 read 目标解析用。

    边界与 collect 的检索 filter 一致：指定了目录（tag）则只收目录内文档，
    否则收整库；再按 document_ids 收窄。
    """
    documents: list[dict[str, Any]] = []
    seen: set[str] = set()
    async with httpx.AsyncClient(timeout=15) as client:
        for lib_id in scope.library_ids:
            suffixes = (
                [f"?id_tag={t}" for t in scope.tag_ids] if scope.tag_ids else [""]
            )
            for suffix in suffixes:
                try:
                    resp = await client.get(
                        f"{EK_API_BASE}/libraries/{lib_id}/documents{suffix}"
                    )
                    resp.raise_for_status()
                    for doc in resp.json() or []:
                        doc_id = str(doc.get("id_document") or "")
                        if doc_id and doc_id not in seen:
                            seen.add(doc_id)
                            documents.append({
                                "id": doc_id,
                                "name": str(doc.get("file_name") or ""),
                            })
                except Exception as exc:  # noqa: BLE001 — 单目录拉取失败不阻断规划
                    logger.warning("[research] catalog fetch failed (%s%s): %s", lib_id, suffix, exc)
    if scope.document_ids:
        allowed = set(scope.document_ids)
        documents = [d for d in documents if d["id"] in allowed]
    return documents


def _no_unclaimed_result(call_id: str, state: ResearchState, tool_name: str) -> AgentToolResult:
    """数据工具认领先 noop：给出批次剩余任务的确切工具名，纠正模型调错工具。"""
    tools_needed = sorted({
        str(i.get("tool") or "research_collect") for i in state.active_batch
    })
    if tools_needed:
        instruction = (
            f"{tool_name} 当前没有可认领任务；批次剩余任务需调用："
            f"{', '.join(tools_needed)}（零参数）。请立即改调对应工具。"
        )
        next_action = tools_needed[0]
    else:
        instruction = "批次已空，请调用 research_planning 继续循环。"
        next_action = "research_planning"
    return _result(call_id, {
        "decision": "noop", "reason": "no_unclaimed_work",
        "phase": state.phase, "next": next_action, "instruction": instruction,
    }, state)


# ── Planning：循环调度器 ──────────────────────────────────────

class ResearchPlanningTool(AgentTool):
    name = "research_planning"
    description = (
        "研究循环调度器：首次调用规划模型生成任务树，之后根据项目状态派发"
        "collect / evaluate / finalize / clarify；不做研究决策，不要自行编造计划。"
    )
    output_state_keys = (STATE_KEY,)
    thinking_hint = "正在规划下一批研究工作…"
    parameters = [
        ToolParameter(
            name="question",
            type="string",
            description="用户的研究问题原文（首次调用时提供；缺省由框架注入）。",
            required=False,
        ),
    ]

    def __init__(
        self,
        *,
        store: ResearchProjectStore,
        reasoner: ResearchReasoner,
        get_scope: Callable[[], KnowledgeScope],
    ) -> None:
        self.store, self.reasoner, self.get_scope = store, reasoner, get_scope

    async def execute(self, tool_call: ToolCall, context: dict[str, Any] | None = None) -> AgentToolResult:
        sid = _session_id(context)
        if not sid:
            return AgentToolResult.error_result(tool_call.id, "缺少 session_id，无法定位研究项目")
        try:
            async with self.store.locked(sid):
                state = self.store.load(sid)
                if state is None:
                    scope = self.get_scope()
                    if not scope.enabled or not scope.library_ids:
                        return AgentToolResult.json_result(tool_call.id, {
                            "decision": "clarify",
                            "clarification": "请先在配置面板启用知识库并选择资料库范围，再开始研究。",
                        })
                    question = str(tool_call.arguments.get("question") or "").strip()
                    if not question:
                        return AgentToolResult.error_result(
                            tool_call.id, "首次规划必须提供研究问题 question"
                        )
                    state = ResearchState(
                        project_id=sid,
                        goal=ResearchGoal(question=question),
                        retrieval_scope={
                            **_scope_dict(scope),
                            # 持久化授权目录：规划接地 + read 目标延迟解析都用它
                            "documents": await _scope_catalog(scope),
                        },
                    )
                    self.store.save(state)

                payload = self._flow_action(state)
                if payload is None:
                    spec = await self.reasoner.planning(
                        question=state.goal.question,
                        project_state={
                            "instruction": planning_system_hint(),
                            **self._planning_context(state),
                        },
                        catalog=state.retrieval_scope.get("documents") or [],
                    )
                    self._apply_plan(state, spec.plan)
                    payload = self._flow_action(state)
                    if payload is None:
                        raise ValueError("规划结果没有可执行的任务树")

                # turn 只统计新派发的 collect 批次；Evaluation / Finalize
                # 以及中断恢复都不占 turn。每批最多 3 Unit，8 turn 的硬
                # 预算最多执行 24 个 Unit。
                if payload.get("decision") == "collect" and payload.get("reason") != "resume_active_batch":
                    state.research_turn += 1
                payload["turn"] = state.research_turn
                state.last_planning = payload
                self.store.save(state)
            return _result(
                tool_call.id,
                {"project_id": state.project_id, **payload},
                state,
                self._digest(state, payload),
                _trace_payload(
                    self.name,
                    "plan",
                    state.research_turn,
                    f"研究规划 · {payload.get('decision')}",
                    self._digest(state, payload).split('] ', 1)[-1],
                ),
            )
        except (ValidationError, ValueError) as exc:
            return AgentToolResult.error_result(tool_call.id, str(exc), tool_name=self.name)

    def _flow_action(self, state: ResearchState) -> dict[str, Any] | None:
        """只推进通用状态机；不做任何研究决策。"""
        if state.terminal():
            return {"decision": "finalize", "reason": "project_completed"}
        if state.evaluation_round >= state.max_evaluation_rounds:
            state.phase = "finalizing"
            return {"decision": "finalize", "reason": "evaluation_round_limit"}
        if state.active_batch:
            state.phase = "collecting"
            # 熔断：批次无进展（无认领）却连续 resume → 强令改调数据工具，
            # 避免模型在 planning 上空转死循环。连击在 claim 成功时清零。
            state.resume_streak += 1
            tools_needed = sorted({
                str(i.get("tool") or "research_collect") for i in state.active_batch
            })
            payload = {
                "decision": "collect",
                "reason": "resume_active_batch",
                "work_items": self._public_work_items(state.active_batch),
            }
            if state.resume_streak >= 2:
                payload["instruction"] = (
                    "禁止再次调用 research_planning：批次任务尚未执行。立即同轮"
                    f"并行调用 {', '.join(tools_needed)}（各零参数），每个 work "
                    "item 按其 tool 字段选择对应工具，全部完成后再回到 planning。"
                )
            return payload
        if not state.goal.subgoals:
            return None

        # 无 active_batch 却处于 running 的 unit 只可能是中断残留，恢复为
        # queued，避免项目永久卡死。
        for subgoal in state.goal.subgoals:
            for unit in subgoal.units:
                if unit.status == "running":
                    unit.status = "queued"

        queued = [
            (subgoal.id, unit.id)
            for subgoal in state.goal.subgoals
            for unit in subgoal.units
            if unit.status == "queued"
        ]
        if queued:
            if state.research_turn >= state.max_research_turns:
                # 不再派发新 Unit，但让已收集证据进入最后一次 Evaluation。
                for subgoal in state.goal.subgoals:
                    for unit in subgoal.units:
                        if unit.status == "queued":
                            unit.status = "failed"
                            unit.error = "research_turn_limit"
            else:
                work = [
                    self._hydrate_work(state, subgoal_id, unit_id)
                    for subgoal_id, unit_id in queued[:3]
                ]
                state.active_batch = work
                state.resume_streak = 0
                state.phase = "collecting"
                return {
                    "decision": "collect",
                    "reason": "dispatch_queued_units",
                    "work_items": self._public_work_items(work),
                }

        targets = [
            subgoal.id
            for subgoal in state.goal.subgoals
            if subgoal.status not in {"complete", "partial", "continue"}
            and subgoal.units
            and all(unit.status in {"evidence", "failed"} for unit in subgoal.units)
        ]
        if targets:
            state.phase = "evaluating"
            return {
                "decision": "evaluate",
                "reason": "all_current_units_finished",
                "evaluation_targets": targets[:3],
            }
        if state.research_turn >= state.max_research_turns:
            state.phase = "finalizing"
            return {"decision": "finalize", "reason": "research_turn_limit"}
        if all(subgoal.status in {"complete", "partial"} for subgoal in state.goal.subgoals):
            state.phase = "finalizing"
            return {"decision": "finalize", "reason": "all_subgoals_finished"}
        return None

    @staticmethod
    def _public_work_items(work: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {
                "tool": str(item.get("tool") or "research_collect"),
                "query": str((item.get("arguments") or {}).get("query") or ""),
            }
            for item in work
        ]

    @staticmethod
    def _planning_context(state: ResearchState) -> dict[str, Any]:
        return {
            "phase": state.phase,
            "evaluation_round": state.evaluation_round,
            "max_evaluation_rounds": state.max_evaluation_rounds,
            "max_research_turns": state.max_research_turns,
            "goal": state.goal.to_dict(),
            "last_planning": state.last_planning,
        }

    @staticmethod
    def _apply_plan(state: ResearchState, plan: Any) -> None:
        if plan is None:
            if not state.goal.subgoals:
                raise ValueError("首次规划必须返回 plan")
            return
        state.goal.success_criteria = list(plan.success_criteria)
        existing_subgoals = {item.id: item for item in state.goal.subgoals}
        for spec in plan.subgoals:
            if not spec.id or not spec.units:
                raise ValueError("每个 subgoal 必须有 ID 和至少一个 Evidence Unit")
            subgoal = existing_subgoals.get(spec.id)
            if subgoal is None:
                subgoal = Subgoal(spec.id, spec.objective, list(spec.success_criteria))
                state.goal.subgoals.append(subgoal)
                existing_subgoals[spec.id] = subgoal
            existing_units = {unit.id for unit in subgoal.units}
            for unit in spec.units:
                if not unit.id or unit.id in existing_units:
                    continue
                inputs: dict[str, Any] = {}
                if unit.tool == "research_read" and str(unit.knowledge_id or ""):
                    # 规划已从 authorized_catalog 对应到真实文档 → 直接锁定
                    inputs = {"knowledge_id": str(unit.knowledge_id), "cursor": 0}
                subgoal.units.append(
                    EvidenceUnit(
                        id=unit.id, objective=unit.objective, query=unit.query,
                        tool=unit.tool, inputs=inputs,
                    )
                )
                existing_units.add(unit.id)

    def _hydrate_work(self, state: ResearchState, subgoal_id: str, unit_id: str) -> dict[str, Any]:
        for subgoal in state.goal.subgoals:
            if subgoal.id != subgoal_id:
                continue
            for unit in subgoal.units:
                if unit.id != unit_id:
                    continue
                if unit.status not in {"queued", "failed"}:
                    raise ValueError(f"Evidence Unit 不可重复调度: {subgoal_id}/{unit_id}")
                unit.status = "running"
                subgoal.status = "collecting"
                tool_name = (
                    unit.tool if unit.tool in {"research_collect", "research_read"}
                    else "research_collect"
                )
                if tool_name == "research_read":
                    arguments = dict(unit.inputs)
                    if not str(arguments.get("knowledge_id") or ""):
                        # 延迟解析：只从持久项目状态取文档/cursor
                        arguments = resolve_full_document_state(
                            subgoal,
                            self.store.evidence_for_subgoal(state, subgoal_id),
                            state=state,
                            query=unit.query,
                        )
                        if not str(arguments.get("knowledge_id") or ""):
                            # 无法解析全文目标 → 降级为混合检索
                            unit.tool = "research_collect"
                            tool_name = "research_collect"
                            arguments = {"query": unit.query}
                        else:
                            unit.inputs = dict(arguments)
                    if tool_name == "research_read":
                        arguments.setdefault("cursor", 0)
                        arguments["query"] = unit.query
                else:
                    arguments = {"query": unit.query}
                return {
                    "subgoal_id": subgoal_id,
                    "unit_id": unit_id,
                    "tool": tool_name,
                    "arguments": arguments,
                    "claim_status": "queued",
                }
        raise ValueError(f"未知 work item: {subgoal_id}/{unit_id}")

    @staticmethod
    def _digest(state: ResearchState, payload: dict[str, Any]) -> str:
        decision = str(payload.get("decision") or "planning")
        detail = {
            "collect": f"派发 {len(payload.get('work_items') or [])} 个证据任务"
            + ("（续接当前批次）" if payload.get("reason") == "resume_active_batch" else ""),
            "evaluate": f"评估 {len(payload.get('evaluation_targets') or [])} 个子目标",
            "finalize": "证据收集结束，准备生成回答",
            "clarify": "需要补充资料范围",
        }.get(decision, decision)
        next_action = {
            "collect": "同轮按 work_items 的 tool 并行调用 research_collect/research_read（零参数），完成批次后回到 research_planning",
            "evaluate": "research_evaluate",
            "finalize": "research_finalize",
            "clarify": "向用户询问",
        }.get(decision, "research_planning")
        return (
            f"[tool:research_planning status=ok] decision={decision}，{detail}；"
            f"turn={state.research_turn}/{state.max_research_turns}，下一步：{next_action}"
        )


# ── Collect：零参数原子认领取证 ────────────────────────────────

class ResearchCollectTool(AgentTool):
    name = "research_collect"
    description = (
        "研究取证（零参数）：从当前 active_batch 原子认领一个任务并执行"
        "llama-index 混合检索写入证据；同一轮可并行调用，最多 3 个。"
    )
    output_state_keys = (STATE_KEY,)
    data_source = True
    thinking_hint = "正在检索原子证据…"
    parameters = []

    def __init__(self, *, store: ResearchProjectStore, retriever: EkRetriever) -> None:
        self.store, self.retriever = store, retriever

    async def execute(self, tool_call: ToolCall, context: dict[str, Any] | None = None) -> AgentToolResult:
        sid = _session_id(context)
        if not sid:
            return AgentToolResult.json_result(tool_call.id, {
                "decision": "noop", "reason": "research_project_not_initialized",
                "next": "research_planning",
            })
        # 认领短锁：pop 一个未认领 work item 并置 running，立即落盘。
        async with self.store.locked(sid):
            state, work = self.store.claim_active_work(sid, self.name, tool_call.id)
            if state is not None:
                self.store.save(state)
        if state is None:
            return AgentToolResult.json_result(tool_call.id, {
                "decision": "noop", "reason": "research_project_not_initialized",
                "next": "research_planning",
            })
        if work is None:
            return _no_unclaimed_result(tool_call.id, state, self.name)

        subgoal_id = str(work.get("subgoal_id") or "")
        unit_id = str(work.get("unit_id") or "")
        query = str((work.get("arguments") or {}).get("query") or "").strip()
        scope = state.retrieval_scope or {}
        # 检索在锁外执行，保持同批并行。
        error = ""
        hits: list[dict[str, Any]] = []
        try:
            hits = await self.retriever.search(
                library_ids=list(scope.get("library_ids") or []),
                tag_ids=list(scope.get("tag_ids") or []),
                document_ids=list(scope.get("document_ids") or []),
                query=query,
            )
        except Exception as exc:  # noqa: BLE001 — 失败也必须关闭 Unit
            error = f"{type(exc).__name__}: {exc}"
            logger.warning("[research] collect failed for %s/%s: %s", subgoal_id, unit_id, exc)
        outcome = "error" if error else ("evidence" if hits else "not_found")
        evidence = {
            "tool": self.name,
            "query": query,
            "hits": [
                {
                    "file_name": h["file_name"],
                    "score": round(h["score"], 3),
                    "content": h["content"][:_EVIDENCE_MAX_CHARS],
                }
                for h in hits
            ],
            "error": error,
        }
        # 记录短锁：写证据、置终态、清 batch 残留。
        async with self.store.locked(sid):
            state = self.store.record_evidence(sid, subgoal_id, unit_id, outcome, evidence)
        if state is None:
            return AgentToolResult.error_result(tool_call.id, "研究项目状态丢失", tool_name=self.name)
        next_action = "finish_active_batch" if state.active_batch else "research_planning"
        blocks = "\n\n".join(
            f"- {h['file_name']} (score={h['score']}): {h['content'][:300]}"
            for h in evidence["hits"]
        ) or "（无命中）"
        return _result(
            tool_call.id,
            {
                "decision": "collected",
                "subgoal_id": subgoal_id,
                "unit_id": unit_id,
                "query": query,
                "outcome": outcome,
                "evidence_count": len(evidence["hits"]),
                "next": next_action,
            },
            state,
            f"[tool:research_collect status={'error' if error else 'ok'}] "
            f"{subgoal_id}/{unit_id}（{outcome}）取证 {len(evidence['hits'])} 条，下一步：{next_action}：\n{blocks}",
            _trace_payload(
                self.name,
                "collect",
                state.research_turn,
                f"取证 · {'失败' if error else ('命中' if hits else '未命中')}",
                f"{subgoal_id}/{unit_id}　query：{query}\n命中 {len(evidence['hits'])} 条\n{blocks}",
            ),
        )


# ── Read：零参数分页全文通读 ────────────────────────────────

class ResearchReadTool(AgentTool):
    name = "research_read"
    description = (
        "研究通读（零参数）：从当前 active_batch 原子认领一个全文任务，"
        "读取目标文档的连续 25 块并写入正文、引用与 next_cursor；"
        "同一轮可并行调用，最多 3 个。"
    )
    output_state_keys = (STATE_KEY,)
    data_source = True
    thinking_hint = "正在通读目标文档…"
    parameters = []
    _PAGE = 25

    def __init__(self, *, store: ResearchProjectStore) -> None:
        self.store = store

    async def execute(self, tool_call: ToolCall, context: dict[str, Any] | None = None) -> AgentToolResult:
        sid = _session_id(context)
        if not sid:
            return AgentToolResult.json_result(tool_call.id, {
                "decision": "noop", "reason": "research_project_not_initialized",
                "next": "research_planning",
            })
        # 认领短锁：pop 一个未认领 work item 并置 running，立即落盘。
        async with self.store.locked(sid):
            state, work = self.store.claim_active_work(sid, self.name, tool_call.id)
            if state is not None:
                self.store.save(state)
        if state is None:
            return AgentToolResult.json_result(tool_call.id, {
                "decision": "noop", "reason": "research_project_not_initialized",
                "next": "research_planning",
            })
        if work is None:
            return _no_unclaimed_result(tool_call.id, state, self.name)

        subgoal_id = str(work.get("subgoal_id") or "")
        unit_id = str(work.get("unit_id") or "")
        arguments = dict(work.get("arguments") or {})
        knowledge_id = str(arguments.get("knowledge_id") or "").strip()
        cursor = max(0, int(arguments.get("cursor") or 0))
        query = str(arguments.get("query") or "")
        # 拉取在锁外执行，保持同批并行。
        error, title = "", ""
        hits: list[dict[str, Any]] = []
        total, next_cursor = 0, None
        try:
            if not knowledge_id:
                raise ValueError("knowledge_id 缺失")
            authorized = {
                str(d.get("id") or "")
                for d in (state.retrieval_scope.get("documents") or [])
                if isinstance(d, dict)
            }
            if authorized and knowledge_id not in authorized:
                raise ValueError("目标文档不在已授权的资料范围内")
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(f"{EK_API_BASE}/documents/{knowledge_id}")
                if resp.status_code != 200:
                    raise ValueError("目标文档不存在")
                title = str((resp.json() or {}).get("file_name") or "")
                resp = await client.get(f"{EK_API_BASE}/documents/{knowledge_id}/chunks")
                resp.raise_for_status()
                chunks = resp.json() or []
            total = len(chunks)
            page = chunks[cursor:cursor + self._PAGE]
            next_offset = cursor + len(page)
            next_cursor = next_offset if next_offset < total else None
            hits = [
                {
                    "file_name": title,
                    "chunk_index": c.get("chunk_index"),
                    "content": str(c.get("content") or ""),
                }
                for c in page
            ]
        except Exception as exc:  # noqa: BLE001 — 失败也必须关闭 Unit
            error = f"{type(exc).__name__}: {exc}"
            logger.warning("[research] read failed for %s/%s: %s", subgoal_id, unit_id, exc)
        outcome = "error" if error else ("evidence" if hits else "not_found")
        evidence = {
            "tool": self.name,
            "query": query,
            "content": {
                "knowledge_id": knowledge_id,
                "doc_title": title,
                "cursor": cursor,
                "total_chunks": total,
                "next_cursor": next_cursor,
            },
            "references": (
                [{"knowledge_id": knowledge_id, "doc_title": title, "score": 1.0}]
                if hits else []
            ),
            "next_cursor": next_cursor,
            "hits": hits,
            "error": error,
        }
        # 记录短锁：写证据、置终态、清 batch 残留。
        async with self.store.locked(sid):
            state = self.store.record_evidence(sid, subgoal_id, unit_id, outcome, evidence)
        if state is None:
            return AgentToolResult.error_result(tool_call.id, "研究项目状态丢失", tool_name=self.name)
        next_action = "finish_active_batch" if state.active_batch else "research_planning"
        snippet = "\n".join(
            f"- 块{h['chunk_index']}：{h['content'][:200]}" for h in hits[:5]
        ) or "（无内容）"
        more = f"，next_cursor={next_cursor}（可补读后续页）" if next_cursor is not None else "，已读完"
        return _result(
            tool_call.id,
            {
                "decision": "read",
                "subgoal_id": subgoal_id,
                "unit_id": unit_id,
                "knowledge_id": knowledge_id,
                "doc_title": title,
                "cursor": cursor,
                "total_chunks": total,
                "next_cursor": next_cursor,
                "outcome": outcome,
                "next": next_action,
            },
            state,
            f"[tool:research_read status={'error' if error else 'ok'}] "
            f"{subgoal_id}/{unit_id}（{outcome}）《{title}》读 {len(hits)}/{total} 块{more}，"
            f"下一步：{next_action}：\n{snippet}",
            _trace_payload(
                self.name,
                "read",
                state.research_turn,
                f"通读 · {title or knowledge_id or '失败'}",
                f"{subgoal_id}/{unit_id}　《{title}》块 {cursor}-{cursor + len(hits)}/{total}{more}\n{snippet}",
            ),
        )


# ── Evaluate：逐子目标独立评分 ────────────────────────────────

class ResearchEvaluateTool(AgentTool):
    name = "research_evaluate"
    description = (
        "评估最近一次 planning 选定的 1-3 个子目标：逐个判断证据覆盖度，"
        "缺口仅是建议，由确定性调度器去重/预算后回流补查。"
    )
    output_state_keys = (STATE_KEY,)
    thinking_hint = "正在逐项评估研究证据…"
    parameters = []

    def __init__(self, *, store: ResearchProjectStore, reasoner: ResearchReasoner) -> None:
        self.store, self.reasoner = store, reasoner

    async def execute(self, tool_call: ToolCall, context: dict[str, Any] | None = None) -> AgentToolResult:
        sid = _session_id(context)
        if not sid:
            return AgentToolResult.json_result(tool_call.id, {
                "decision": "noop", "reason": "research_project_not_initialized",
                "next": "research_planning",
            })
        try:
            async with self.store.locked(sid):
                state = self.store.load(sid)
                if state is None or state.phase != "evaluating":
                    return self._noop(tool_call.id, state)
                target_ids = [
                    str(item) for item in state.last_planning.get("evaluation_targets", [])
                ]
                if not 1 <= len(target_ids) <= 3:
                    return self._noop(tool_call.id, state)
                reviews: list[dict[str, Any]] = []
                # 逐子目标独立评估：缩短单次结构化输出，单项失败不拖垮整批。
                for subgoal_id in target_ids:
                    subgoal = self._subgoal(state, subgoal_id)
                    evidence = self.store.evidence_for_subgoal(state, subgoal_id)
                    try:
                        review = await self.reasoner.evaluate(
                            question=state.goal.question,
                            subgoal=subgoal.to_dict(),
                            evidence=evidence,
                        )
                        self._apply_review(subgoal, review)
                        evaluation = review.model_dump()
                    except Exception as exc:  # noqa: BLE001 — 降级为 partial，不虚构评分
                        evaluation = {
                            "decision": "partial",
                            "report": "评估输出格式异常，已保留现有证据并降级为部分完成",
                            "gaps": [],
                            "evaluation_status": "unavailable",
                            "error": str(exc)[:240],
                        }
                        subgoal.last_review = evaluation
                        subgoal.review_round += 1
                        subgoal.status = "partial"
                    reviews.append({"subgoal_id": subgoal_id, "evaluation": evaluation})
                    self.store.save(state)
                scheduled = schedule_evaluation_gaps(
                    state,
                    {
                        sg.id: self.store.evidence_for_subgoal(state, sg.id)
                        for sg in state.goal.subgoals
                    },
                )
                state.evaluation_round += 1
                state.phase = "planning"
                state.active_batch = []
                self.store.save(state)
            passed = sum(1 for r in reviews if r["evaluation"].get("decision") == "complete")
            payload = {
                "evaluation_round": state.evaluation_round,
                "max_evaluation_rounds": state.max_evaluation_rounds,
                "reviews": reviews,
                "scheduled_gaps": scheduled,
                "next": "research_planning",
            }
            trace_lines = "\n".join(
                f"- {r['subgoal_id']}：{r['evaluation'].get('decision')}"
                for r in reviews
            )
            return _result(
                tool_call.id,
                payload,
                state,
                f"[tool:research_evaluate status=ok] 评估 {len(reviews)} 项：通过 {passed}，"
                f"回流缺口 {len(scheduled)} 个；下一步：research_planning",
                _trace_payload(
                    self.name,
                    "evaluate",
                    state.research_turn,
                    "子目标评估",
                    f"{trace_lines}\n通过 {passed}/{len(reviews)}，回流缺口 {len(scheduled)} 个",
                ),
            )
        except (ValidationError, ValueError) as exc:
            return AgentToolResult.error_result(tool_call.id, str(exc), tool_name=self.name)

    @staticmethod
    def _apply_review(subgoal: Subgoal, review: ReviewSpec) -> None:
        subgoal.last_review = review.model_dump()
        subgoal.review_round += 1
        subgoal.status = review.decision
        # Evaluation 只记录判断，不直接创建 Unit；缺口由 planning 统一调度。
        if review.decision == "continue" and not review.gaps:
            subgoal.status = "partial"

    @staticmethod
    def _subgoal(state: ResearchState, subgoal_id: str) -> Subgoal:
        subgoal = next((item for item in state.goal.subgoals if item.id == subgoal_id), None)
        if subgoal is None:
            raise ValueError(f"未知 subgoal_id: {subgoal_id}")
        return subgoal

    @staticmethod
    def _noop(call_id: str, state: ResearchState | None) -> AgentToolResult:
        if state is None:
            return AgentToolResult.json_result(call_id, {
                "decision": "noop", "reason": "research_project_not_initialized",
                "next": "research_planning",
            })
        next_action = {"planning": "research_planning", "collecting": "finish_active_batch",
                       "finalizing": "research_finalize", "completed": "final_answer"}.get(
            state.phase, "research_planning")
        return _result(call_id, {
            "decision": "noop", "reason": "evaluation_not_ready",
            "phase": state.phase, "next": next_action,
        }, state)


# ── Finalize：全局引用目录 + 报告 ─────────────────────────────

class ResearchFinalizeTool(AgentTool):
    name = "research_finalize"
    description = (
        "汇总全部证据生成带全局 [N] 引用的最终研究报告；"
        "完成后用 final_answer 输出报告。"
    )
    output_state_keys = (STATE_KEY,)
    thinking_hint = "正在汇总研究报告…"
    parameters = []

    def __init__(self, *, store: ResearchProjectStore, reasoner: ResearchReasoner) -> None:
        self.store, self.reasoner = store, reasoner

    async def execute(self, tool_call: ToolCall, context: dict[str, Any] | None = None) -> AgentToolResult:
        sid = _session_id(context)
        if not sid:
            return AgentToolResult.error_result(tool_call.id, "缺少 session_id，无法定位研究项目")
        try:
            async with self.store.locked(sid):
                state = self.store.load(sid)
                if state is None:
                    return AgentToolResult.json_result(tool_call.id, {
                        "decision": "noop", "reason": "research_project_not_initialized",
                        "next": "research_planning",
                    })
                if state.final_report and state.terminal():
                    return _result(
                        tool_call.id,
                        {"report": state.final_report, "next": "final_answer"},
                        state,
                        "[tool:research_finalize status=ok] 报告已生成，用 final_answer 输出",
                        _trace_payload(self.name, "finalize", state.research_turn, "研究报告", state.final_report[:1200]),
                    )
                references, catalog = self._citation_catalog(state)
                spec = await self.reasoner.finalize(
                    question=state.goal.question,
                    success_criteria=state.goal.success_criteria,
                    evidence_catalog=catalog,
                )
                state.final_report = spec.report
                state.phase = "completed"
                self.store.save(state)
            return _result(
                tool_call.id,
                {"report": spec.report, "references": references, "next": "final_answer"},
                state,
                f"[tool:research_finalize status=ok] 报告已生成（{len(references)} 条引用），"
                f"用 final_answer 原样输出：\n{spec.report}",
                _trace_payload(self.name, "finalize", state.research_turn, "研究报告", spec.report[:1200]),
            )
        except (ValidationError, ValueError) as exc:
            return AgentToolResult.error_result(tool_call.id, str(exc), tool_name=self.name)

    @staticmethod
    def _citation_catalog(state: ResearchState) -> tuple[list[str], str]:
        """全局 [N] 引用目录：子目标 → Unit → 证据 hits，编号跨分支唯一。"""
        references: list[str] = []
        lines: list[str] = []
        for subgoal in state.goal.subgoals:
            lines.append(f"## 子目标 {subgoal.id}：{subgoal.objective}")
            for unit in subgoal.units:
                lines.append(f"### {unit.id}：{unit.objective}（query: {unit.query}）")
                if unit.status == "failed":
                    lines.append(f"（取证失败：{unit.error or '未知原因'}）")
                for record in unit.evidence:
                    for hit in record.get("hits") or []:
                        references.append(str(hit.get("file_name") or "未知来源"))
                        lines.append(
                            f"[{len(references)}] {references[-1]}：\n"
                            f"{str(hit.get('content') or '')[:600]}"
                        )
        return references, "\n\n".join(lines)


def create_research_tools(
    llm: Any, get_scope: Callable[[], KnowledgeScope]
) -> list[AgentTool]:
    """构建共享同一 store 的四工具（agent 实例级单例）。"""
    store = ResearchProjectStore()
    reasoner = ResearchReasoner(llm)
    return [
        ResearchPlanningTool(store=store, reasoner=reasoner, get_scope=get_scope),
        ResearchCollectTool(store=store, retriever=EkRetriever()),
        ResearchReadTool(store=store),
        ResearchEvaluateTool(store=store, reasoner=reasoner),
        ResearchFinalizeTool(store=store, reasoner=reasoner),
    ]
