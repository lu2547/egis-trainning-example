"""ek_library 业务 SQL（连接池注入，不管连接生命周期）。"""

from __future__ import annotations

import uuid
from typing import Any

from .clients.pg_pool import PgPool

_OWNER_TYPES = ("personal", "owner")
_SUB_TYPES = ("doc", "knowledge", "experience")


def _new_id(prefix: str) -> str:
    return f"{prefix}{uuid.uuid4().hex[:16]}"


class LibraryRepo:
    def __init__(self, pool: PgPool) -> None:
        self._pool = pool

    async def create(
        self,
        name: str,
        owner_type: str,
        sub_type: str,
        collection_name: str,
        owner: str = "",
        description: str = "",
        chunking_config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if owner_type not in _OWNER_TYPES:
            raise ValueError(f"owner_type 必须是 {_OWNER_TYPES}")
        if sub_type not in _SUB_TYPES:
            raise ValueError(f"sub_type 必须是 {_SUB_TYPES}")
        lib_id = _new_id("lib")
        await self._pool.execute(
            """
            INSERT INTO ek_library
                (id_library, name, owner_type, sub_type, owner, description,
                 chunking_config, collection_name)
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8)
            """,
            lib_id, name, owner_type, sub_type, owner, description,
            chunking_config or {}, collection_name,
        )
        return await self.get(lib_id)

    async def get(self, lib_id: str) -> dict[str, Any] | None:
        row = await self._pool.fetchrow(
            "SELECT * FROM ek_library WHERE id_library=$1 AND deleted_at IS NULL",
            lib_id,
        )
        return dict(row) if row else None

    async def list(
        self, owner_type: str | None = None, owner: str | None = None
    ) -> list[dict[str, Any]]:
        sql = "SELECT * FROM ek_library WHERE deleted_at IS NULL"
        args: list[Any] = []
        if owner_type:
            args.append(owner_type)
            sql += f" AND owner_type=${len(args)}"
        if owner is not None:
            args.append(owner)
            sql += f" AND owner=${len(args)}"
        sql += " ORDER BY created_at"
        rows = await self._pool.fetch(sql, *args)
        return [dict(r) for r in rows]

    async def update(self, lib_id: str, **fields: Any) -> dict[str, Any] | None:
        allowed = {"name", "description", "chunking_config", "collection_name"}
        sets, args = [], []
        for key, value in fields.items():
            if key not in allowed or value is None:
                continue
            args.append(value)
            sets.append(f"{key}=${len(args)}")
        if sets:
            args.append(lib_id)
            await self._pool.execute(
                f"UPDATE ek_library SET {', '.join(sets)}, updated_at=now()"
                f" WHERE id_library=${len(args)}",
                *args,
            )
        return await self.get(lib_id)

    async def soft_delete(self, lib_id: str) -> None:
        await self._pool.execute(
            "UPDATE ek_library SET deleted_at=now() WHERE id_library=$1", lib_id
        )
