"""数据访问层：连接生命周期见 clients/，业务 SQL 见各 repo。"""

from __future__ import annotations

from pathlib import Path

from .clients.pg_pool import PgPool


async def apply_schema(pool: PgPool) -> None:
    """启动时确保 ek_* 表存在（幂等）。"""
    sql = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
    await pool.execute(sql)
