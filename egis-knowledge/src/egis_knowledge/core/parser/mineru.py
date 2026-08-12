"""MinerU3 本地 pipeline 解析器（CLI 调用，避免进程内 torch 依赖纠缠）。

首次运行会自动下载模型到本地缓存（CPU 可跑，首跑较慢属预期）。
"""

from __future__ import annotations

import asyncio
import logging
import shutil
import sys
import tempfile
from pathlib import Path

from .base import ParseResult

logger = logging.getLogger(__name__)

_SUPPORTED = {".pdf", ".docx", ".pptx", ".xlsx", ".png", ".jpg", ".jpeg"}


class MinerUParser:
    """调用 `mineru -p <file> -o <outdir>`，取产出的 markdown。"""

    def __init__(self, backend: str = "pipeline") -> None:
        self._backend = backend

    @staticmethod
    def supports(path: Path) -> bool:
        return path.suffix.lower() in _SUPPORTED

    async def parse(self, path: Path) -> ParseResult:
        mineru_bin = Path(sys.executable).parent / "mineru"
        if not mineru_bin.exists():
            mineru_bin = shutil.which("mineru") or "mineru"
        out_dir = Path(tempfile.mkdtemp(prefix="ek_mineru_"))
        cmd = [
            str(mineru_bin), "-p", str(path), "-o", str(out_dir),
            "-b", self._backend,
        ]
        logger.info("MinerU parse start: %s", path.name)
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        output, _ = await proc.communicate()
        if proc.returncode != 0:
            full = output.decode(errors="ignore")
            logger.error("MinerU parse failed: %s\n%s", path.name, full[-3000:])
            raise RuntimeError(f"MinerU 解析失败({proc.returncode}): {full[-500:]}")
        md_files = sorted(out_dir.rglob("*.md"), key=lambda p: len(str(p)))
        if not md_files:
            raise RuntimeError(f"MinerU 未产出 markdown: {path.name}")
        text = md_files[0].read_text(encoding="utf-8")
        logger.info(
            "MinerU parse done: %s (%d chars, md=%s)",
            path.name, len(text), md_files[0].name,
        )
        return ParseResult(
            text=text,
            meta={
                "parser": "mineru",
                "backend": self._backend,
                # 产物路径供调用方持久化（md + 同级 images/），temp 目录由调用方清理
                "md_path": str(md_files[0]),
                "out_dir": str(out_dir),
            },
        )
