"""经验库业务层：在线录入 + Excel 批量导入；向量建在 question 上。"""

from __future__ import annotations

import asyncio
import io
import logging
from typing import Any

from ..core.embedding import embed_texts
from ..repository.clients.milvus_client import Milvus
from ..repository.experience_repo import ExperienceRepo
from .library_service import LibraryService

logger = logging.getLogger(__name__)

# Excel 表头映射（兼容常见写法）
_HEADER_MAP = {
    "问题分类": "category",
    "分类": "category",
    "问题": "question",
    "思维链": "reasoning_path",
    "skills路径": "reasoning_path",
    "skills 路径": "reasoning_path",
    "参考文档路径": "reference_doc_path",
    "参考文档": "reference_doc_path",
    "输出格式": "output_format",
}


class ExperienceService:
    def __init__(
        self,
        experiences: ExperienceRepo,
        milvus: Milvus,
        libraries: LibraryService,
    ) -> None:
        self._experiences = experiences
        self._milvus = milvus
        self._libraries = libraries

    async def _index_vector(
        self, exp: dict[str, Any], collection: str
    ) -> None:
        vector = (await embed_texts([exp["question"]]))[0]
        await asyncio.to_thread(
            self._milvus.client.upsert,
            collection_name=collection,
            data=[
                {
                    "id": exp["id_experience"],
                    "embedding": vector,
                    "content": exp["question"],
                    "chunk_id": exp["id_experience"],
                    "knowledge_id": exp["id_experience"],
                    "knowledge_base_id": exp["id_library"],
                    "tag_id": [exp["category"]] if exp.get("category") else [],
                    "is_enabled": True,
                    "file_name": exp.get("category", ""),
                }
            ],
        )

    async def create(
        self,
        lib_id: str,
        question: str,
        category: str = "",
        reasoning_path: str = "",
        reference_doc_path: str = "",
        output_format: str = "",
    ) -> dict[str, Any]:
        lib = await self._libraries.get_library(lib_id)
        if lib["sub_type"] != "experience":
            raise ValueError("只有经验库支持经验录入")
        exp = await self._experiences.create(
            lib_id, question, category, reasoning_path,
            reference_doc_path, output_format,
        )
        await self._index_vector(exp, lib["collection_name"])
        return exp

    async def import_excel(self, lib_id: str, data: bytes) -> dict[str, Any]:
        """Excel 导入：首行表头，列见 _HEADER_MAP。返回导入统计。"""
        import openpyxl

        lib = await self._libraries.get_library(lib_id)
        if lib["sub_type"] != "experience":
            raise ValueError("只有经验库支持 Excel 导入")
        wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True)
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        if len(rows) < 2:
            raise ValueError("Excel 为空或缺少数据行")
        header = [str(c).strip() if c else "" for c in rows[0]]
        col_map = {
            i: _HEADER_MAP[h.lower() if h else ""]
            for i, h in enumerate(header)
            if _HEADER_MAP.get(h.lower() if h else "")
        }
        if "question" not in col_map.values():
            raise ValueError("Excel 缺少「问题」列")

        created, skipped = 0, 0
        for row in rows[1:]:
            item = {
                field: (str(row[i]).strip() if i < len(row) and row[i] else "")
                for i, field in col_map.items()
            }
            if not item.get("question"):
                skipped += 1
                continue
            await self.create(lib_id=lib_id, **item)
            created += 1
        logger.info("experience import: lib=%s created=%d skipped=%d",
                    lib_id, created, skipped)
        return {"created": created, "skipped": skipped}

    async def list(
        self, lib_id: str, category: str | None = None
    ) -> list[dict[str, Any]]:
        await self._libraries.get_library(lib_id)
        return await self._experiences.list_by_library(lib_id, category)

    async def update(self, exp_id: str, **fields: Any) -> dict[str, Any]:
        exp = await self._experiences.update(exp_id, **fields)
        if not exp:
            raise KeyError(f"经验不存在: {exp_id}")
        if "question" in fields:
            lib = await self._libraries.get_library(exp["id_library"])
            await self._index_vector(exp, lib["collection_name"])
        return exp

    async def delete(self, exp_id: str) -> None:
        exp = await self._experiences.get(exp_id)
        if not exp:
            raise KeyError(f"经验不存在: {exp_id}")
        lib = await self._libraries.get_library(exp["id_library"])
        await self._experiences.soft_delete(exp_id)
        await asyncio.to_thread(
            self._milvus.client.delete,
            collection_name=lib["collection_name"],
            ids=[exp_id],
        )
