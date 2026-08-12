"""评估三表业务 SQL：ek_eval_case / ek_eval_run / ek_eval_result。"""

from __future__ import annotations

import uuid
from typing import Any

from .clients.pg_pool import PgPool


class EvalRepo:
    def __init__(self, pool: PgPool) -> None:
        self._pool = pool

    # ── 案例集 ──

    async def create_case(
        self,
        library_id: str,
        question: str,
        ground_truth: str = "",
        category: str = "",
        source: str = "manual",
        id_document: str = "",
    ) -> dict[str, Any]:
        case_id = f"case{uuid.uuid4().hex[:16]}"
        await self._pool.execute(
            """
            INSERT INTO ek_eval_case
                (id_case, id_library, question, ground_truth, category,
                 source, id_document)
            VALUES ($1,$2,$3,$4,$5,$6,$7)
            """,
            case_id, library_id, question, ground_truth, category,
            source, id_document,
        )
        return await self.get_case(case_id)  # type: ignore[return-value]

    async def get_case(self, case_id: str) -> dict[str, Any] | None:
        row = await self._pool.fetchrow(
            "SELECT * FROM ek_eval_case WHERE id_case=$1 AND deleted_at IS NULL",
            case_id,
        )
        return dict(row) if row else None

    async def list_cases(self, library_id: str) -> list[dict[str, Any]]:
        rows = await self._pool.fetch(
            "SELECT * FROM ek_eval_case WHERE id_library=$1 AND deleted_at IS NULL"
            " ORDER BY created_at",
            library_id,
        )
        return [dict(r) for r in rows]

    async def soft_delete_case(self, case_id: str) -> None:
        await self._pool.execute(
            "UPDATE ek_eval_case SET deleted_at=now() WHERE id_case=$1", case_id
        )

    # ── 运行 ──

    async def create_run(
        self, library_id: str, mode: str, top_k: int
    ) -> dict[str, Any]:
        run_id = f"run{uuid.uuid4().hex[:16]}"
        await self._pool.execute(
            "INSERT INTO ek_eval_run (id_run, id_library, mode, top_k)"
            " VALUES ($1,$2,$3,$4)",
            run_id, library_id, mode, top_k,
        )
        return await self.get_run(run_id)  # type: ignore[return-value]

    async def get_run(self, run_id: str) -> dict[str, Any] | None:
        row = await self._pool.fetchrow(
            "SELECT * FROM ek_eval_run WHERE id_run=$1 AND deleted_at IS NULL",
            run_id,
        )
        return dict(row) if row else None

    async def list_runs(self, library_id: str) -> list[dict[str, Any]]:
        rows = await self._pool.fetch(
            "SELECT * FROM ek_eval_run WHERE id_library=$1 AND deleted_at IS NULL"
            " ORDER BY created_at DESC",
            library_id,
        )
        return [dict(r) for r in rows]

    async def finish_run(
        self, run_id: str, status: str, summary: dict[str, Any], error: str = ""
    ) -> None:
        await self._pool.execute(
            "UPDATE ek_eval_run SET status=$1, summary=$2, error_message=$3,"
            " finished_at=now() WHERE id_run=$4",
            status, summary, error, run_id,
        )

    # ── 明细 ──

    async def insert_result(
        self,
        run_id: str,
        case: dict[str, Any],
        answer: str,
        scores: dict[str, Any],
        total_score: float,
        retrieved: list[dict[str, Any]],
        error: str = "",
    ) -> None:
        await self._pool.execute(
            """
            INSERT INTO ek_eval_result
                (id_result, id_run, id_case, question, ground_truth, answer,
                 scores, total_score, retrieved, error_message)
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)
            """,
            f"result{uuid.uuid4().hex[:16]}", run_id, case["id_case"],
            case["question"], case.get("ground_truth", ""), answer,
            scores, total_score, retrieved, error,
        )

    async def list_results(self, run_id: str) -> list[dict[str, Any]]:
        rows = await self._pool.fetch(
            "SELECT * FROM ek_eval_result WHERE id_run=$1 ORDER BY created_at",
            run_id,
        )
        return [dict(r) for r in rows]
