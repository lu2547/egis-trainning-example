"""ek_chunk 业务 SQL（对齐 WeKnora chunk：pre/next 链支持深读扩展）。"""

from __future__ import annotations

from typing import Any

from .clients.pg_pool import PgPool


class ChunkRepo:
    def __init__(self, pool: PgPool) -> None:
        self._pool = pool

    async def bulk_insert(self, chunks: list[dict[str, Any]]) -> None:
        """chunks 项需含 id_chunk/id_library/id_document/content/chunk_index/
        pre_chunk_id/next_chunk_id/id_tag。"""
        if not chunks:
            return
        async with self._pool.acquire() as conn:
            await conn.executemany(
                """
                INSERT INTO ek_chunk
                    (id_chunk, id_library, id_document, content, chunk_index,
                     pre_chunk_id, next_chunk_id, id_tag)
                VALUES ($1,$2,$3,$4,$5,$6,$7,$8)
                """,
                [
                    (
                        c["id_chunk"], c["id_library"], c["id_document"],
                        c["content"], c["chunk_index"], c.get("pre_chunk_id", ""),
                        c.get("next_chunk_id", ""), c.get("id_tag", ""),
                    )
                    for c in chunks
                ],
            )

    async def list_by_document(self, doc_id: str) -> list[dict[str, Any]]:
        # 父块行 chunk_index<0，仅供 /chunks/{id} 展示扩展，
        # 不进抽屉切片列表（否则负索引会倒序插在子块前面）。
        rows = await self._pool.fetch(
            """
            SELECT * FROM ek_chunk
            WHERE id_document=$1 AND chunk_index >= 0 AND deleted_at IS NULL
            ORDER BY chunk_index
            """,
            doc_id,
        )
        return [dict(r) for r in rows]

    async def get(self, chunk_id: str) -> dict[str, Any] | None:
        row = await self._pool.fetchrow(
            "SELECT * FROM ek_chunk WHERE id_chunk=$1 AND deleted_at IS NULL",
            chunk_id,
        )
        return dict(row) if row else None

    async def list_by_library(
        self, library_id: str, limit: int = 0
    ) -> list[dict[str, Any]]:
        """库内全部启用块（供评估案例自动生成采样）。

        排除父块行（chunk_index<0）：父块不入 Milvus，不应被采样。"""
        sql = (
            "SELECT * FROM ek_chunk"
            " WHERE id_library=$1 AND chunk_index >= 0 AND is_enabled AND deleted_at IS NULL"
            " ORDER BY created_at"
        )
        if limit > 0:
            sql += f" LIMIT {limit}"
        rows = await self._pool.fetch(sql, library_id)
        return [dict(r) for r in rows]

    async def delete_by_document(self, doc_id: str) -> None:
        await self._pool.execute(
            "UPDATE ek_chunk SET deleted_at=now() WHERE id_document=$1", doc_id
        )
