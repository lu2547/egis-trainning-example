"""Session 级研究项目存储（gpt project_store 的内存版）。

SSOT：完整 ResearchState 存这里（按 session_id 键控），工具经
``asyncio.Lock`` 做原子认领 / 写证据——并行 collect 各自 pop 不同
active_batch item，互不覆盖；session.state 只存小指针（phase/turn），
state_delta 合并安全。
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from .models import ResearchState, utc_now


class ResearchProjectStore:
    """内存项目仓库：load/save + 每 session 一把锁。"""

    def __init__(self) -> None:
        self._projects: dict[str, ResearchState] = {}
        self._locks: dict[str, asyncio.Lock] = {}

    def _lock(self, session_id: str) -> asyncio.Lock:
        if session_id not in self._locks:
            self._locks[session_id] = asyncio.Lock()
        return self._locks[session_id]

    @asynccontextmanager
    async def locked(self, session_id: str) -> AsyncIterator[None]:
        async with self._lock(session_id):
            yield

    def load(self, session_id: str) -> ResearchState | None:
        return self._projects.get(session_id)

    def save(self, state: ResearchState) -> None:
        state.updated_at = utc_now()
        self._projects[state.project_id] = state

    def drop(self, session_id: str) -> None:
        self._projects.pop(session_id, None)

    # ── 原子操作（调用方须持有 locked()）──

    def claim_active_work(
        self, session_id: str, tool_name: str, claim_id: str
    ) -> tuple[ResearchState | None, dict[str, Any] | None]:
        """从 active_batch 原子认领一个未认领 work item；无则 (state, None)。"""
        state = self._projects.get(session_id)
        if state is None:
            return None, None
        for index, item in enumerate(state.active_batch):
            if item.get("tool") != tool_name or item.get("claimed_by"):
                continue
            item["claimed_by"] = claim_id
            work = state.active_batch.pop(index)
            self._set_unit_status(state, work, "running")
            # 批次有实际推进 → 清零 resume 连击（供 planning 熔断判断）
            state.resume_streak = 0
            return state, work
        return state, None

    def record_evidence(
        self,
        session_id: str,
        subgoal_id: str,
        unit_id: str,
        outcome: str,
        evidence: dict[str, Any],
    ) -> ResearchState | None:
        """关闭 Evidence Unit：写证据、置 evidence/failed、清 active_batch 残留。"""
        state = self._projects.get(session_id)
        if state is None:
            return None
        for subgoal in state.goal.subgoals:
            if subgoal.id != subgoal_id:
                continue
            for unit in subgoal.units:
                if unit.id != unit_id:
                    continue
                unit.attempts += 1
                if outcome == "evidence":
                    unit.status = "evidence"
                    unit.evidence.append(evidence)
                else:
                    unit.status = "failed"
                    unit.error = str(evidence.get("error") or outcome)
        # 该 unit 的 work item 若还在 batch（claim 后未 pop 的防御），清掉
        state.active_batch = [
            b for b in state.active_batch
            if not (b.get("subgoal_id") == subgoal_id and b.get("unit_id") == unit_id)
        ]
        self.save(state)
        return state

    @staticmethod
    def _set_unit_status(
        state: ResearchState, work: dict[str, Any], status: str
    ) -> None:
        for subgoal in state.goal.subgoals:
            if subgoal.id != work.get("subgoal_id"):
                continue
            for unit in subgoal.units:
                if unit.id == work.get("unit_id"):
                    unit.status = status
                    subgoal.status = "collecting"

    def evidence_for_subgoal(
        self, state: ResearchState, subgoal_id: str
    ) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        for subgoal in state.goal.subgoals:
            if subgoal.id != subgoal_id:
                continue
            for unit in subgoal.units:
                records.extend(unit.evidence)
        return records
