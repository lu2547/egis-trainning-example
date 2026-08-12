"""表格感知分块冒烟：任何策略的切片不得出现孤立 <tr>（无 <table> 包裹）。

用法：uv run python scripts/smoke_table_chunk.py [md路径]
"""
import asyncio
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from egis_knowledge.core.chunk.base import split_oversized
from egis_knowledge.core.chunk.factory import get_chunker

MD = sys.argv[1] if len(sys.argv) > 1 else (
    "data/files/lib4acd714932724a8b/doc0d88585fede1431c_parsed/parsed.md"
)


async def main() -> None:
    text = Path(MD).read_text(encoding="utf-8")
    print("tables in doc:", len(re.findall(r"<table", text)))
    for method in ["fixed", "recursive", "structure", "semantic", "llm"]:
        for split_tables in [False, True]:
            cfg = {"method": method, "split_tables": split_tables}
            chunks = split_oversized(await get_chunker(method).chunk(text, cfg))
            bad = [
                i for i, c in enumerate(chunks)
                if ("</tr>" in c.content and "<table" not in c.content)
            ]
            n_table = sum(1 for c in chunks if "<table" in c.content)
            maxc = max(len(c.content) for c in chunks)
            over = sum(1 for c in chunks if len(c.content) > 4000)
            print(
                f"{method:9s} split={int(split_tables)} n={len(chunks):3d} "
                f"table_chunks={n_table:2d} max={maxc:5d} over4k={over:2d} "
                f"orphan_tr={bad[:3] or 'OK'}"
            )


asyncio.run(main())
