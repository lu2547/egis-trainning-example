"""ek_tag 目录树业务 SQL（对齐 knowledge_tag：parent 自引用多级目录）。"""

from __future__ import annotations

import uuid
from typing import Any

from .clients.pg_pool import PgPool


class TagRepo:
    def __init__(self, pool: PgPool) -> None:
        self._pool = pool

    async def create(
        self,
        library_id: str,
        name: str,
        parent_id: str = "",
        owner: str = "",
        sort: int = 0,
    ) -> dict[str, Any]:
        tag_id = f"tag{uuid.uuid4().hex[:16]}"
        await self._pool.execute(
            """
            INSERT INTO ek_tag (id_tag, name, id_library, owner, parent_id_tag, sort)
            VALUES ($1,$2,$3,$4,$5,$6)
            """,
            tag_id, name, library_id, owner, parent_id, sort,
        )
        return await self.get(tag_id)

    async def get(self, tag_id: str) -> dict[str, Any] | None:
        row = await self._pool.fetchrow(
            "SELECT * FROM ek_tag WHERE id_tag=$1 AND deleted_at IS NULL", tag_id
        )
        return dict(row) if row else None

    async def list_by_library(self, library_id: str) -> list[dict[str, Any]]:
        rows = await self._pool.fetch(
            """
            SELECT * FROM ek_tag
            WHERE id_library=$1 AND deleted_at IS NULL
            ORDER BY parent_id_tag, sort, created_at
            """,
            library_id,
        )
        return [dict(r) for r in rows]

    async def rename(self, tag_id: str, name: str) -> dict[str, Any] | None:
        await self._pool.execute(
            "UPDATE ek_tag SET name=$1, updated_at=now() WHERE id_tag=$2",
            name, tag_id,
        )
        return await self.get(tag_id)

    async def soft_delete(self, tag_id: str) -> None:
        """删除目录及其所有子孙目录（先收集子树再统一软删）。"""
        rows = await self._pool.fetch(
            """
            WITH RECURSIVE subtree AS (
                SELECT id_tag FROM ek_tag WHERE id_tag=$1
                UNION ALL
                SELECT t.id_tag FROM ek_tag t
                JOIN subtree s ON t.parent_id_tag = s.id_tag
            )
            SELECT id_tag FROM subtree
            """,
            tag_id,
        )
        ids = [r["id_tag"] for r in rows]
        await self._pool.execute(
            "UPDATE ek_tag SET deleted_at=now() WHERE id_tag = ANY($1::varchar[])",
            ids,
        )
