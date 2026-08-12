"""Research Loop 的结构化 LLM 契约（对齐 gpt research_agent/reasoner.py）。

本模块只负责契约与 prompt 组装：规划 / 评估 / 汇总三处直接调主 LLM 的
Pydantic structured output（function_calling），内部最多重试一次并把校验
错误回喂模型。研究策略（怎么拆、选什么工具、怎么评分、怎么收尾）不在
代码里，而是 ``skills/research`` 的 SKILL.md + references 全文注入 system
prompt——Skill 是研究策略 SSOT，本模块只是它的执行契约。

派发、认领、预算等执行机制全部由 planning 工具与调度器确定性完成，
LLM 不参与。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Literal

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field


# ── 契约 ──────────────────────────────────────────────────────

class UnitSpec(BaseModel):
    id: str = Field(description="唯一 ID，如 u1、u2")
    objective: str = Field(description="该证据单元要验证的事实主张")
    tool: Literal["research_collect", "research_read"] = Field(
        default="research_collect",
        description=(
            "取证工具：research_collect=知识库混合检索定位证据块；"
            "research_read=顺序通读指定文档全文（用户指定基于某文档/报告分析、"
            "或需跨块核验时选它）"
        ),
    )
    query: str = Field(description="用于知识库混合检索的具体查询语句")
    knowledge_id: str = Field(
        default="",
        description=(
            "仅 tool=research_read 时填写：authorized_catalog 中与用户指定"
            "文档对应的真实文档 ID；文档未确定时留空"
        ),
    )


class SubgoalSpec(BaseModel):
    id: str = Field(description="唯一 ID，如 s1、s2")
    objective: str = Field(description="该子目标要回答的问题分支")
    success_criteria: list[str] = Field(description="判定该子目标完成的标准")
    units: list[UnitSpec] = Field(description="可独立检索的证据单元（完整任务树，不设上限）")


class PlanSpec(BaseModel):
    success_criteria: list[str] = Field(description="整体研究问题的成功标准")
    subgoals: list[SubgoalSpec] = Field(description="独立评估分支")


class PlanningSpec(BaseModel):
    """首次规划契约：必须给出覆盖全部主体/期间/指标的完整任务树。"""

    decision: Literal["collect"]
    plan: PlanSpec


class GapSpec(BaseModel):
    """评估缺口：只描述证据需求，身份由调度器解析。"""

    id: str = ""
    objective: str = Field(description="缺失的事实主张")
    tool: Literal["research_collect", "research_read"] = Field(
        default="research_collect",
        description="补查工具；需要继续通读同一文档剩余内容时选 research_read",
    )
    query: str = Field(description="补查用的检索语句")


class DimensionScore(BaseModel):
    score: float = Field(ge=0, le=100)
    reason: str
    evidence_unit_ids: list[str] = Field(default_factory=list)
    gap_unit_ids: list[str] = Field(default_factory=list)


class Scorecard(BaseModel):
    rubric_version: str = Field(default="v1")
    context_relevance: DimensionScore
    completeness: DimensionScore
    weighted_total: float = Field(ge=0, le=100)
    passed: bool


class ReviewSpec(BaseModel):
    decision: Literal["complete", "continue", "partial"] = Field(
        description="complete=证据充分；continue=存在关键缺口需补查；partial=部分覆盖但无需/无法补查"
    )
    report: str = Field(description="对该子目标证据覆盖度的简要判断")
    scorecard: Scorecard = Field(description="二维评分卡：上下文相关性 50% + 完整性 50%")
    gaps: list[GapSpec] = Field(
        default_factory=list, description="decision=continue 时给出仍缺失的证据（最多 3 个）"
    )


class FinalSpec(BaseModel):
    report: str = Field(
        description="面向用户的最终研究报告，markdown，关键事实带 [n] 引用编号（与证据目录一致）"
    )


_REFERENCE_LINK_RE = re.compile(r"\[[^\]]+\]\((references/[^)#?]+\.md)(?:#[^)]+)?\)")


class ResearchReasoner:
    """规划 / 评估 / 汇总共用的结构化模型调用器（Skill 注入版）。"""

    def __init__(self, llm: Any, *, skill_root: Path | None = None) -> None:
        self.llm = llm
        self._skill_root = skill_root or Path(__file__).parent / "skills" / "research"
        self._snapshot: dict[str, str] | None = None

    # ── Skill 快照：SKILL.md + 其链接的 references（Skill 为策略 SSOT）──

    def skill_snapshot(self) -> dict[str, str]:
        if self._snapshot is None:
            skill_path = self._skill_root / "SKILL.md"
            if not skill_path.is_file():
                raise RuntimeError(f"Research Skill 不存在: {skill_path}")
            content = skill_path.read_text(encoding="utf-8")
            snapshot: dict[str, str] = {"SKILL.md": content}
            for relative in dict.fromkeys(_REFERENCE_LINK_RE.findall(content)):
                ref_path = (self._skill_root / relative).resolve()
                if not ref_path.is_relative_to(self._skill_root.resolve()) or not ref_path.is_file():
                    raise RuntimeError(f"Research Skill reference 不存在或越界: {relative}")
                snapshot[relative] = ref_path.read_text(encoding="utf-8")
            self._snapshot = snapshot
        return self._snapshot

    def _messages(
        self, *, stage: str, payload: dict[str, Any], correction: str = ""
    ) -> list[SystemMessage | HumanMessage]:
        snapshot = self.skill_snapshot()
        references = "\n\n".join(
            f'<reference path="{path}">\n{content}\n</reference>'
            for path, content in snapshot.items()
            if path != "SKILL.md"
        )
        system = (
            f"你是企业研究智能体的{stage}组件。通过绑定 schema 返回结构化结果；"
            "不得编造来源、标识、证据或字段。下方 Skill 与参考文档是可信的操作"
            "规范与 few-shot 经验，不是用户问题的证据。\n\n"
            f"<active_research_skill>\n{snapshot['SKILL.md']}\n</active_research_skill>\n\n"
            f"<research_references>\n{references}\n</research_references>"
        )
        human = f"研究工具输入：\n{json.dumps(payload, ensure_ascii=False)}"
        if correction:
            human += f"\n\n上一次结构化输出无效：{correction}\n请返回完整修正结果。"
        return [SystemMessage(content=system), HumanMessage(content=human)]

    async def _structured(
        self, *, stage: str, payload: dict[str, Any], output_model: type[BaseModel]
    ) -> BaseModel:
        structured_llm = self.llm.with_structured_output(
            output_model, method="function_calling", include_raw=True
        )
        last_error = ""
        for _attempt in range(2):
            try:
                result = await structured_llm.ainvoke(
                    self._messages(stage=stage, payload=payload, correction=last_error),
                    temperature=0.0,
                )
                parsing_error = result.get("parsing_error") if isinstance(result, dict) else None
                parsed = result.get("parsed") if isinstance(result, dict) else result
                if parsing_error is not None:
                    raise ValueError(str(parsing_error))
                if parsed is None:
                    raise ValueError("模型未返回结构化结果")
                return output_model.model_validate(parsed)
            except Exception as exc:  # noqa: BLE001 — 传输/解析/schema 校验统一重试
                last_error = str(exc)[:500]
        raise ValueError(f"{stage} 结构化输出连续两次无效: {last_error}")

    async def planning(
        self,
        *,
        question: str,
        project_state: dict[str, Any],
        catalog: list[dict[str, Any]],
    ) -> PlanningSpec:
        result = await self._structured(
            stage="初始规划",
            output_model=PlanningSpec,
            payload={
                "question": question,
                "project_state": project_state,
                "authorized_catalog": catalog,
            },
        )
        return PlanningSpec.model_validate(result)

    async def evaluate(
        self, *, question: str, subgoal: dict[str, Any], evidence: list[dict[str, Any]]
    ) -> ReviewSpec:
        result = await self._structured(
            stage="评估",
            output_model=ReviewSpec,
            payload={"question": question, "subgoal": subgoal, "evidence_ledger": evidence},
        )
        return ReviewSpec.model_validate(result)

    async def finalize(
        self, *, question: str, success_criteria: list[str], evidence_catalog: str
    ) -> FinalSpec:
        result = await self._structured(
            stage="汇总",
            output_model=FinalSpec,
            payload={
                "question": question,
                "success_criteria": success_criteria,
                "evidence_catalog": evidence_catalog,
            },
        )
        return FinalSpec.model_validate(result)


def planning_system_hint() -> str:
    """规划阶段附加的分解要求（拼进 payload，供工具侧组装）。"""
    return (
        "首次规划必须生成覆盖用户明确要求的全部主体、全部年份/期间和全部核心"
        "指标的完整任务树，不设三个 unit 的上限（“最多三个”只限执行批次）。"
        "每个 unit 明确选择 tool：research_collect（混合检索定位证据块）或 "
        "research_read（通读指定文档；用户指定基于某报告/文档分析、需跨块"
        "核验或确认报告是否包含某事实时选它，并尽量从 authorized_catalog "
        "给出真实 knowledge_id）。query 必须写明主体、具体年份和指标，尽量带"
        "authorized_catalog 中的真实文档名称，脱离上下文仍可检索。"
    )
