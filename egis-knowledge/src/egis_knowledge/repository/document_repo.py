"""ek_document 业务 SQL（对齐 WeKnora knowledge 表语义）。"""

from __future__ import annotations

import uuid
from typing import Any

from .clients.pg_pool import PgPool


class DocumentRepo:
    def __init__(self, pool: PgPool) -> None:
        self._pool = pool

    async def create(
        self,
        library_id: str,
        file_name: str,
        file_type: str,
        file_size: int,
        file_path: str,
        file_hash: str = "",
        id_tag: str = "",
        collection_name: str = "",
        embedding_model: str = "",
        chunking_config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        doc_id = f"doc{uuid.uuid4().hex[:16]}"
        await self._pool.execute(
            """
            INSERT INTO ek_document
                (id_document, id_library, title, file_name, file_type, file_size,
                 file_path, file_hash, id_tag, collection_name, embedding_model,
                 metadata)
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)
            """,
            doc_id, library_id, file_name, file_name, file_type, file_size,
            file_path, file_hash, id_tag, collection_name, embedding_model,
            {"chunking_config": chunking_config or {}},
        )
        return await self.get(doc_id)

    async def get(self, doc_id: str) -> dict[str, Any] | None:
        row = await self._pool.fetchrow(
            "SELECT * FROM ek_document WHERE id_document=$1 AND deleted_at IS NULL",
            doc_id,
        )
        return dict(row) if row else None

    async def list_by_library(
        self, library_id: str, id_tag: str | None = None
    ) -> list[dict[str, Any]]:
        sql = "SELECT * FROM ek_document WHERE id_library=$1 AND deleted_at IS NULL"
        args: list[Any] = [library_id]
        if id_tag is not None:
            args.append(id_tag)
            sql += " AND id_tag=$2"
        sql += " ORDER BY created_at DESC"
        rows = await self._pool.fetch(sql, *args)
        return [dict(r) for r in rows]

    async def set_parse_status(
        self, doc_id: str, status: str, error: str = ""
    ) -> None:
        await self._pool.execute(
            """
            UPDATE ek_document SET parse_status=$1, error_message=$2,
                updated_at=now(),
                processed_at = CASE WHEN $1::varchar IN ('done','error') THEN now()
                                    ELSE processed_at END
            WHERE id_document=$3
            """,
            status, error, doc_id,
        )

    async def set_summary(self, doc_id: str, summary: str, status: str) -> None:
        await self._pool.execute(
            "UPDATE ek_document SET description=$1, summary_status=$2,"
            " updated_at=now() WHERE id_document=$3",
            summary, status, doc_id,
        )

    async def list_interrupted(self) -> list[dict[str, Any]]:
        """上次运行中断的文档（服务重启后用于恢复解析）。"""
        rows = await self._pool.fetch(
            "SELECT * FROM ek_document"
            " WHERE parse_status IN ('pending','parsing','chunking')"
            " AND deleted_at IS NULL"
        )
        return [dict(r) for r in rows]

    async def set_tag(self, doc_id: str, tag_id: str) -> None:
        await self._pool.execute(
            "UPDATE ek_document SET id_tag=$1, updated_at=now() WHERE id_document=$2",
            tag_id, doc_id,
        )

    async def count_by_tag(self, library_id: str) -> dict[str, int]:
        """各目录下文档数（仅自身，不含子树）。"""
        rows = await self._pool.fetch(
            "SELECT id_tag, count(*)::int AS n FROM ek_document"
            " WHERE id_library=$1 AND deleted_at IS NULL GROUP BY id_tag",
            library_id,
        )
        return {r["id_tag"]: r["n"] for r in rows}

    async def set_meta(self, doc_id: str, patch: dict[str, Any]) -> None:
        await self._pool.execute(
            "UPDATE ek_document SET metadata = metadata || $2::jsonb,"
            " updated_at=now() WHERE id_document=$1",
            doc_id, patch,
        )

    async def set_chunking_config(self, doc_id: str, cfg: dict[str, Any]) -> None:
        await self.set_meta(doc_id, {"chunking_config": cfg})

    async def soft_delete(self, doc_id: str) -> None:
        await self._pool.execute(
            "UPDATE ek_document SET deleted_at=now() WHERE id_document=$1", doc_id
        )
