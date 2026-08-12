"""接入层：建库 / 目录树 CRUD。只做参数校验与转发，不含业务逻辑。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..core.chunk.factory import method_specs

router = APIRouter(tags=["library"])


class LibraryIn(BaseModel):
    name: str
    owner_type: str = Field(pattern="^(personal|owner)$")
    sub_type: str = Field(pattern="^(doc|knowledge|experience)$")
    owner: str = ""
    description: str = ""
    chunking_config: dict[str, Any] = Field(default_factory=dict)


class LibraryPatch(BaseModel):
    name: str | None = None
    description: str | None = None
    chunking_config: dict[str, Any] | None = None


class TagIn(BaseModel):
    name: str
    parent_id: str = ""
    owner: str = ""


class TagPatch(BaseModel):
    name: str


def _svc(request: Request):
    return request.app.state.library_service


@router.get("/chunk-methods")
async def chunk_methods() -> dict[str, Any]:
    return {"methods": method_specs(), "default": "recursive"}


@router.get("/libraries")
async def list_libraries(
    request: Request, owner_type: str | None = None, owner: str | None = None
) -> list[dict[str, Any]]:
    return await _svc(request).list_libraries(owner_type, owner)


@router.post("/libraries")
async def create_library(request: Request, body: LibraryIn) -> dict[str, Any]:
    return await _svc(request).create_library(**body.model_dump())


@router.get("/libraries/{lib_id}")
async def get_library(request: Request, lib_id: str) -> dict[str, Any]:
    return await _svc(request).get_library(lib_id)


@router.patch("/libraries/{lib_id}")
async def update_library(
    request: Request, lib_id: str, body: LibraryPatch
) -> dict[str, Any]:
    return await _svc(request).update_library(
        lib_id, **body.model_dump(exclude_none=True)
    )


@router.delete("/libraries/{lib_id}", status_code=204)
async def delete_library(request: Request, lib_id: str) -> None:
    await _svc(request).delete_library(lib_id)


@router.get("/libraries/{lib_id}/tags")
async def list_tags(request: Request, lib_id: str) -> list[dict[str, Any]]:
    return await _svc(request).list_tags(lib_id)


@router.post("/libraries/{lib_id}/tags")
async def create_tag(request: Request, lib_id: str, body: TagIn) -> dict[str, Any]:
    return await _svc(request).create_tag(lib_id, body.name, body.parent_id, body.owner)


@router.patch("/tags/{tag_id}")
async def rename_tag(request: Request, tag_id: str, body: TagPatch) -> dict[str, Any]:
    return await _svc(request).rename_tag(tag_id, body.name)


@router.delete("/tags/{tag_id}", status_code=204)
async def delete_tag(request: Request, tag_id: str) -> None:
    await _svc(request).delete_tag(tag_id)
