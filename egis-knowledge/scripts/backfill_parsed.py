"""一次性 backfill：为存量 done 文档补 parsed_dir（md + images + content_list.json）。

已有 parsed.md 但缺 content_list.json 的文档会重解析以补 bbox 联动数据。

用法：.venv/bin/python scripts/backfill_parsed.py
"""

from __future__ import annotations

import asyncio
import shutil
from pathlib import Path

from egis_knowledge.config import get_settings
from egis_knowledge.core.parser.mineru import MinerUParser
from egis_knowledge.repository.clients.pg_pool import PgPool
from egis_knowledge.repository.file_store import FileStore


async def main() -> None:
    settings = get_settings()
    pg = await PgPool.create(settings.pg_dsn)
    files = FileStore(settings.files_dir)
    rows = await pg.fetch(
        "SELECT * FROM ek_document WHERE parse_status='done' AND deleted_at IS NULL"
    )
    for row in rows:
        meta = row["metadata"] or {}
        parsed_dir = meta.get("parsed_dir")
        has_md = bool(parsed_dir) and Path(parsed_dir, "parsed.md").exists()
        has_cl = bool(parsed_dir) and Path(parsed_dir, "content_list.json").exists()
        if has_md and has_cl:
            print("skip (has cache):", row["file_name"])
            continue
        print("parsing:", row["file_name"])
        result = await MinerUParser().parse(Path(row["file_path"]))
        parsed_dir = files.save_parsed(
            row["id_library"], row["id_document"], Path(result.meta["md_path"])
        )
        await pg.execute(
            "UPDATE ek_document SET metadata = metadata || $2::jsonb WHERE id_document=$1",
            row["id_document"],
            {"parsed_dir": str(parsed_dir)},
        )
        shutil.rmtree(result.meta["out_dir"], ignore_errors=True)
        print("backfilled:", row["file_name"], "->", parsed_dir)
    await pg.close()


if __name__ == "__main__":
    asyncio.run(main())
