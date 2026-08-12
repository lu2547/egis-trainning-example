"""ek_experience 业务 SQL（经验库：问题分类/问题/思维链/参考文档/输出格式）。"""

from __future__ import annotations

import uuid
from typing import Any

from .clients.pg_pool import PgPool


class ExperienceRepo:
    def __init__(self, pool: PgPool) -> None:
        self._pool = pool

    async def create(
        self,
        library_id: str,
        question: str,
        category: str = "",
        reasoning_path: str = "",
        reference_doc_path: str = "",
        output_format: str = "",
    ) -> dict[str, Any]:
        exp_id = f"exp{uuid.uuid4().hex[:16]}"
        await self._pool.execute(
            """
            INSERT INTO ek_experience
                (id_experience, id_library, category, question,
                 reasoning_path, reference_doc_path, output_format)
            VALUES ($1,$2,$3,$4,$5,$6,$7)
            """,
            exp_id, library_id, category, question,
            reasoning_path, reference_doc_path, output_format,
        )
        return await self.get(exp_id)

    async def get(self, exp_id: str) -> dict[str, Any] | None:
        row = await self._pool.fetchrow(
            "SELECT * FROM ek_experience WHERE id_experience=$1 AND deleted_at IS NULL",
            exp_id,
        )
        return dict(row) if row else None

    async def list_by_library(
        self, library_id: str, category: str | None = None
    ) -> list[dict[str, Any]]:
        sql = "SELECT * FROM ek_experience WHERE id_library=$1 AND deleted_at IS NULL"
        args: list[Any] = [library_id]
        if category:
            args.append(category)
            sql += " AND category=$2"
        sql += " ORDER BY created_at DESC"
        rows = await self._pool.fetch(sql, *args)
        return [dict(r) for r in rows]

    async def update(self, exp_id: str, **fields: Any) -> dict[str, Any] | None:
        allowed = {
            "category", "question", "reasoning_path",
            "reference_doc_path", "output_format", "is_enabled",
        }
        sets, args = [], []
        for key, value in fields.items():
            if key not in allowed or value is None:
                continue
            args.append(value)
            sets.append(f"{key}=${len(args)}")
        if sets:
            args.append(exp_id)
            await self._pool.execute(
                f"UPDATE ek_experience SET {', '.join(sets)}, updated_at=now()"
                f" WHERE id_experience=${len(args)}",
                *args,
            )
        return await self.get(exp_id)

    async def soft_delete(self, exp_id: str) -> None:
        await self._pool.execute(
            "UPDATE ek_experience SET deleted_at=now() WHERE id_experience=$1",
            exp_id,
        )
