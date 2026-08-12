"""asyncpg 连接池生命周期管理：create / close / health。

业务 repo 只接受注入的 PgPool，不在此文件之外建连。
"""

from __future__ import annotations

import json
import logging

import asyncpg

logger = logging.getLogger(__name__)


async def _init_connection(conn: asyncpg.Connection) -> None:
    """每连接注册 jsonb/json 编解码：读出 dict、写入自动序列化。"""
    for type_name in ("jsonb", "json"):
        await conn.set_type_codec(
            type_name,
            encoder=json.dumps,
            decoder=json.loads,
            schema="pg_catalog",
            format="text",
        )


class PgPool:
    """asyncpg 连接池薄封装，统一池的创建与关闭入口。"""

    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    @classmethod
    async def create(cls, dsn: str, min_size: int = 2, max_size: int = 10) -> "PgPool":
        pool = await asyncpg.create_pool(
            dsn, min_size=min_size, max_size=max_size, init=_init_connection
        )
        logger.info("PG pool created (min=%d max=%d)", min_size, max_size)
        return cls(pool)

    def acquire(self) -> asyncpg.pool.PoolAcquireContext:
        return self._pool.acquire()

    async def execute(self, sql: str, *args):
        return await self._pool.execute(sql, *args)

    async def fetch(self, sql: str, *args) -> list[asyncpg.Record]:
        return await self._pool.fetch(sql, *args)

    async def fetchrow(self, sql: str, *args) -> asyncpg.Record | None:
        return await self._pool.fetchrow(sql, *args)

    async def health(self) -> bool:
        try:
            await self._pool.fetchval("SELECT 1")
            return True
        except Exception:
            logger.exception("PG health check failed")
            return False

    async def close(self) -> None:
        await self._pool.close()
        logger.info("PG pool closed")
