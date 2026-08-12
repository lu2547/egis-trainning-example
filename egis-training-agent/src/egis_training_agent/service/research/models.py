"""Research Loop 可序列化契约（复刻 gpt 项目 research_agent/models.py）。

Goal → Subgoal → EvidenceUnit 三层任务树 + ResearchState 循环状态：
- EvidenceUnit 一个可独立检索、独立判定的事实主张（queued|running|evidence|failed）；
- Subgoal 独立评估分支（queued|collecting|continue|complete|partial）；
- ResearchState 主循环状态：phase / active_batch / research_turn /
  evaluation_round / last_planning，planning 派发与断点续接的 SSOT。
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@dataclass
class EvidenceUnit:
    """一个可独立取证的事实主张；collect/read 原子认领后写证据。

    tool：research_collect（混合检索）或 research_read（全文通读）；
    inputs：read 通道的持久身份（knowledge_id/cursor），由规划或
    resolve_full_document_state 解析，LLM 运行时零参数。
    """

    id: str
    objective: str
    query: str
    status: str = "queued"  # queued | running | evidence | failed
    tool: str = "research_collect"
    inputs: dict[str, Any] = field(default_factory=dict)
    attempts: int = 0
    evidence: list[dict[str, Any]] = field(default_factory=list)
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EvidenceUnit":
        return cls(
            id=str(data.get("id") or ""),
            objective=str(data.get("objective") or ""),
            query=str(data.get("query") or ""),
            status=str(data.get("status") or "queued"),
            tool=str(data.get("tool") or "research_collect"),
            inputs=dict(data.get("inputs") or {}),
            attempts=int(data.get("attempts") or 0),
            evidence=[e for e in data.get("evidence") or [] if isinstance(e, dict)],
            error=str(data.get("error") or ""),
        )


@dataclass
class Subgoal:
    """独立评估分支；evaluate 逐个评分，gap 回流成新 EvidenceUnit。"""

    id: str
    objective: str
    success_criteria: list[str] = field(default_factory=list)
    units: list[EvidenceUnit] = field(default_factory=list)
    status: str = "queued"  # queued | collecting | continue | complete | partial
    review_round: int = 0
    last_review: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "objective": self.objective,
            "success_criteria": self.success_criteria,
            "units": [u.to_dict() for u in self.units],
            "status": self.status,
            "review_round": self.review_round,
            "last_review": self.last_review,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Subgoal":
        return cls(
            id=str(data.get("id") or ""),
            objective=str(data.get("objective") or ""),
            success_criteria=[str(c) for c in data.get("success_criteria") or []],
            units=[
                EvidenceUnit.from_dict(u)
                for u in data.get("units") or []
                if isinstance(u, dict)
            ],
            status=str(data.get("status") or "queued"),
            review_round=int(data.get("review_round") or 0),
            last_review=dict(data.get("last_review") or {}),
        )


@dataclass
class ResearchGoal:
    question: str
    success_criteria: list[str] = field(default_factory=list)
    subgoals: list[Subgoal] = field(default_factory=list)
    created_at: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return {
            "question": self.question,
            "success_criteria": self.success_criteria,
            "subgoals": [s.to_dict() for s in self.subgoals],
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ResearchGoal":
        return cls(
            question=str(data.get("question") or ""),
            success_criteria=[str(c) for c in data.get("success_criteria") or []],
            subgoals=[
                Subgoal.from_dict(s) for s in data.get("subgoals") or []
                if isinstance(s, dict)
            ],
            created_at=str(data.get("created_at") or utc_now()),
        )


@dataclass
class ResearchState:
    """主循环状态（session 级项目，playground 内存持久化）。"""

    project_id: str
    goal: ResearchGoal
    phase: str = "planning"  # planning | collecting | evaluating | finalizing | completed
    retrieval_scope: dict[str, Any] = field(default_factory=dict)
    evaluation_round: int = 0
    research_turn: int = 0
    max_research_turns: int = 8
    max_evaluation_rounds: int = 8
    active_batch: list[dict[str, Any]] = field(default_factory=list)
    last_planning: dict[str, Any] = field(default_factory=dict)
    # 连续 resume 计数：批次无进展却反复 planning 时由调度器强令改调数据工具。
    resume_streak: int = 0
    final_report: str = ""
    created_at: str = field(default_factory=utc_now)
    updated_at: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_id": self.project_id,
            "goal": self.goal.to_dict(),
            "phase": self.phase,
            "retrieval_scope": self.retrieval_scope,
            "evaluation_round": self.evaluation_round,
            "research_turn": self.research_turn,
            "max_research_turns": self.max_research_turns,
            "max_evaluation_rounds": self.max_evaluation_rounds,
            "active_batch": self.active_batch,
            "last_planning": self.last_planning,
            "resume_streak": self.resume_streak,
            "final_report": self.final_report,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ResearchState":
        return cls(
            project_id=str(data.get("project_id") or ""),
            goal=ResearchGoal.from_dict(dict(data.get("goal") or {})),
            phase=str(data.get("phase") or "planning"),
            retrieval_scope=dict(data.get("retrieval_scope") or {}),
            evaluation_round=int(data.get("evaluation_round") or 0),
            research_turn=int(data.get("research_turn") or 0),
            max_research_turns=max(1, int(data.get("max_research_turns") or 8)),
            max_evaluation_rounds=max(1, int(data.get("max_evaluation_rounds") or 8)),
            active_batch=[
                b for b in data.get("active_batch") or [] if isinstance(b, dict)
            ],
            last_planning=dict(data.get("last_planning") or {}),
            resume_streak=int(data.get("resume_streak") or 0),
            final_report=str(data.get("final_report") or ""),
            created_at=str(data.get("created_at") or utc_now()),
            updated_at=str(data.get("updated_at") or utc_now()),
        )

    def terminal(self) -> bool:
        return self.phase == "completed"
