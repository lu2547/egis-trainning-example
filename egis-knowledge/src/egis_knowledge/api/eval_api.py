"""接入层：知识评估（ragas）——案例集 CRUD / 自动生成 / 运行评估 / 结果明细。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter(tags=["eval"])


class CaseIn(BaseModel):
    question: str
    ground_truth: str = ""
    category: str = ""


class GenerateIn(BaseModel):
    count: int = Field(default=5, ge=1, le=20)


class RunIn(BaseModel):
    mode: str = "hybrid"  # hybrid | dense | sparse
    top_k: int = Field(default=5, ge=1, le=20)


def _eval(request: Request):
    return request.app.state.eval_service


@router.get("/libraries/{lib_id}/eval/cases")
async def list_cases(request: Request, lib_id: str) -> list[dict[str, Any]]:
    try:
        return await _eval(request).list_cases(lib_id)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.post("/libraries/{lib_id}/eval/cases")
async def create_case(request: Request, lib_id: str, body: CaseIn) -> dict[str, Any]:
    try:
        return await _eval(request).create_case(
            lib_id, body.question, body.ground_truth, body.category
        )
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.delete("/eval/cases/{case_id}", status_code=204)
async def delete_case(request: Request, case_id: str) -> None:
    try:
        await _eval(request).delete_case(case_id)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.post("/libraries/{lib_id}/eval/cases/generate")
async def generate_cases(
    request: Request, lib_id: str, body: GenerateIn | None = None
) -> dict[str, Any]:
    """从库内分块采样，LLM 自动生成 QA 案例。"""
    try:
        return await _eval(request).generate_cases(lib_id, body.count if body else 5)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.get("/libraries/{lib_id}/eval/runs")
async def list_runs(request: Request, lib_id: str) -> list[dict[str, Any]]:
    try:
        return await _eval(request).list_runs(lib_id)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.post("/libraries/{lib_id}/eval/runs")
async def start_run(request: Request, lib_id: str, body: RunIn | None = None) -> dict[str, Any]:
    try:
        payload = body.model_dump() if body else {}
        return await _eval(request).start_run(
            lib_id, payload.get("mode", "hybrid"), payload.get("top_k", 5)
        )
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.get("/eval/runs/{run_id}")
async def get_run(request: Request, run_id: str) -> dict[str, Any]:
    """运行详情 + 逐案例明细（含分段打分与召回快照）。"""
    try:
        return await _eval(request).get_run(run_id)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
