"""上传文件落盘（data/files/<library_id>/<doc_id>_<原文件名>）。"""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path


class FileStore:
    def __init__(self, base_dir: Path) -> None:
        self._base = base_dir
        self._base.mkdir(parents=True, exist_ok=True)

    def save(
        self, library_id: str, doc_id_hint: str, file_name: str, data: bytes
    ) -> tuple[Path, str]:
        """写入文件，返回 (路径, sha256)。文件名做基本净化防路径穿越。"""
        safe_name = Path(file_name).name or "unnamed"
        lib_dir = self._base / library_id
        lib_dir.mkdir(parents=True, exist_ok=True)
        path = lib_dir / f"{doc_id_hint}_{safe_name}"
        path.write_bytes(data)
        return path, hashlib.sha256(data).hexdigest()

    def save_parsed(self, library_id: str, doc_id: str, md_path: Path) -> Path:
        """持久化解析产物（parsed.md + 同级 images/ + content_list.json）。

        content_list.json 含每块 bbox(0-1000 归一化) 与 page_idx，
        供抽屉「原文 ↔ 切片」联动高亮。
        """
        target = self._base / library_id / f"{doc_id}_parsed"
        if target.exists():
            shutil.rmtree(target)
        target.mkdir(parents=True)
        shutil.copy2(md_path, target / "parsed.md")
        images = md_path.parent / "images"
        if images.is_dir():
            shutil.copytree(images, target / "images")
        content_list = md_path.parent / f"{md_path.stem}_content_list.json"
        if content_list.is_file():
            shutil.copy2(content_list, target / "content_list.json")
        return target
