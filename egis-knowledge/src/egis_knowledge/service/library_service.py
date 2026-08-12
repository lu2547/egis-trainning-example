"""建库业务层：库 CRUD + collection 命名/创建 + 目录树。"""

from __future__ import annotations

import logging
from typing import Any

from ..repository.clients.milvus_client import Milvus
from ..repository.document_repo import DocumentRepo
from ..repository.library_repo import LibraryRepo
from ..repository.tag_repo import TagRepo

logger = logging.getLogger(__name__)

# 各 owner_type 允许的子库类型（系统库个性化，本期不做）
ALLOWED_SUB_TYPES = {
    "owner": ("doc", "knowledge", "experience"),
    "personal": ("doc", "experience"),
}


class LibraryService:
    def __init__(
        self,
        libraries: LibraryRepo,
        tags: TagRepo,
        milvus: Milvus,
        personal_collection: str,
        experience_collection: str,
        documents: DocumentRepo | None = None,
    ) -> None:
        self._libraries = libraries
        self._tags = tags
        self._documents = documents
        self._milvus = milvus
        self._personal_collection = personal_collection
        self._experience_collection = experience_collection

    def collection_for(self, owner_type: str, sub_type: str, lib_id: str) -> str:
        """collection 命名：属主文档/知识库独立 collection；个人库与经验库共享。"""
        if sub_type == "experience":
            return self._experience_collection
        if owner_type == "personal":
            return self._personal_collection
        return f"ek_owner_{lib_id}"

    async def create_library(
        self,
        name: str,
        owner_type: str,
        sub_type: str,
        owner: str = "",
        description: str = "",
        chunking_config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if sub_type not in ALLOWED_SUB_TYPES.get(owner_type, ()):  # noqa: SIM118
            raise ValueError(
                f"{owner_type} 库不允许子库类型 {sub_type}，"
                f"可选: {ALLOWED_SUB_TYPES.get(owner_type)}"
            )
        # 先拿 id 再定 collection 名（owner 独立 collection 依赖 id）
        lib = await self._libraries.create(
            name=name,
            owner_type=owner_type,
            sub_type=sub_type,
            collection_name="pending",
            owner=owner,
            description=description,
            chunking_config=chunking_config,
        )
        collection = self.collection_for(owner_type, sub_type, lib["id_library"])
        await self._libraries.update(lib["id_library"], collection_name=collection)
        self._milvus.ensure_collection(collection)
        lib["collection_name"] = collection
        logger.info("library created: %s -> %s", lib["id_library"], collection)
        return lib

    async def list_libraries(
        self, owner_type: str | None = None, owner: str | None = None
    ) -> list[dict[str, Any]]:
        return await self._libraries.list(owner_type, owner)

    async def get_library(self, lib_id: str) -> dict[str, Any]:
        lib = await self._libraries.get(lib_id)
        if not lib:
            raise KeyError(f"库不存在: {lib_id}")
        return lib

    async def update_library(self, lib_id: str, **fields: Any) -> dict[str, Any]:
        lib = await self._libraries.update(lib_id, **fields)
        if not lib:
            raise KeyError(f"库不存在: {lib_id}")
        return lib

    async def delete_library(self, lib_id: str) -> None:
        lib = await self.get_library(lib_id)
        await self._libraries.soft_delete(lib_id)
        # 属主库独立 collection 随库删除；共享 collection 不动
        if lib["collection_name"].startswith("ek_owner_"):
            self._milvus.drop_collection(lib["collection_name"])

    # ── 目录树 ──

    async def list_tags(self, lib_id: str) -> list[dict[str, Any]]:
        """目录列表 + 文档计数：doc_count=自身，doc_count_all=含子孙目录。"""
        await self.get_library(lib_id)
        tags = await self._tags.list_by_library(lib_id)
        counts = (
            await self._documents.count_by_tag(lib_id) if self._documents else {}
        )
        children: dict[str, list[str]] = {}
        for t in tags:
            children.setdefault(t["parent_id_tag"] or "", []).append(t["id_tag"])

        def subtree_count(tag_id: str) -> int:
            total = counts.get(tag_id, 0)
            for child in children.get(tag_id, []):
                total += subtree_count(child)
            return total

        for t in tags:
            t["doc_count"] = counts.get(t["id_tag"], 0)
            t["doc_count_all"] = subtree_count(t["id_tag"])
        return tags

    async def create_tag(
        self, lib_id: str, name: str, parent_id: str = "", owner: str = ""
    ) -> dict[str, Any]:
        await self.get_library(lib_id)
        return await self._tags.create(lib_id, name, parent_id, owner)

    async def get_tag(self, tag_id: str) -> dict[str, Any] | None:
        return await self._tags.get(tag_id)

    async def rename_tag(self, tag_id: str, name: str) -> dict[str, Any]:
        tag = await self._tags.rename(tag_id, name)
        if not tag:
            raise KeyError(f"目录不存在: {tag_id}")
        return tag

    async def delete_tag(self, tag_id: str) -> None:
        await self._tags.soft_delete(tag_id)
