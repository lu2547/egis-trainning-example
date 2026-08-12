"""接入层：文档上传 / 分块查看 / 经验录入（在线 + Excel）。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

_MEDIA_TYPES = {
    ".pdf": "application/pdf",
    ".md": "text/markdown; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}

router = APIRouter(tags=["ingest"])


class ExperienceIn(BaseModel):
    question: str
    category: str = ""
    reasoning_path: str = ""
    reference_doc_path: str = ""
    output_format: str = ""


class ExperiencePatch(BaseModel):
    question: str | None = None
    category: str | None = None
    reasoning_path: str | None = None
    reference_doc_path: str | None = None
    output_format: str | None = None
    is_enabled: bool | None = None


def _ingest(request: Request):
    return request.app.state.ingest_service


def _exp(request: Request):
    return request.app.state.experience_service


@router.post("/libraries/{lib_id}/upload")
async def upload(
    request: Request,
    lib_id: str,
    file: UploadFile = File(...),
    id_tag: str = Form(""),
    chunking_config: str = Form("{}"),
) -> dict[str, Any]:
    try:
        cfg = json.loads(chunking_config or "{}")
    except json.JSONDecodeError as exc:
        raise HTTPException(400, f"chunking_config 非法 JSON: {exc}") from exc
    data = await file.read()
    if not data:
        raise HTTPException(400, "空文件")
    try:
        return await _ingest(request).upload(
            lib_id, file.filename or "unnamed", data, id_tag, cfg
        )
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.get("/libraries/{lib_id}/documents")
async def list_documents(
    request: Request, lib_id: str, id_tag: str | None = None
) -> list[dict[str, Any]]:
    try:
        return await _ingest(request).list_documents(lib_id, id_tag)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc


class DocumentPatch(BaseModel):
    id_tag: str = ""


@router.patch("/documents/{doc_id}")
async def patch_document(
    request: Request, doc_id: str, body: DocumentPatch
) -> dict[str, Any]:
    """移动文档目录。"""
    try:
        return await _ingest(request).move_document(doc_id, body.id_tag)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


class RetryIn(BaseModel):
    chunking_config: dict[str, Any] = {}


@router.post("/documents/{doc_id}/retry")
async def retry_document(
    request: Request, doc_id: str, body: RetryIn | None = None
) -> dict[str, Any]:
    try:
        return await _ingest(request).retry(
            doc_id, (body.chunking_config if body else None) or None
        )
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.get("/documents/{doc_id}")
async def get_document(request: Request, doc_id: str) -> dict[str, Any]:
    """单文档查询（抽屉轮询重切状态用）。"""
    doc = await _ingest(request).get_document(doc_id)
    if not doc:
        raise HTTPException(404, f"文档不存在: {doc_id}")
    return doc


@router.get("/documents/{doc_id}/markdown")
async def get_markdown(request: Request, doc_id: str) -> dict[str, str]:
    """解析产物 markdown（抽屉右栏渲染用）。"""
    doc = await _ingest(request).get_document(doc_id)
    if not doc:
        raise HTTPException(404, f"文档不存在: {doc_id}")
    parsed_dir = (doc.get("metadata") or {}).get("parsed_dir")
    md_file = Path(parsed_dir) / "parsed.md" if parsed_dir else None
    if not md_file or not md_file.exists():
        raise HTTPException(404, "无解析缓存，请重试解析后再查看")
    return {"markdown": md_file.read_text(encoding="utf-8")}


@router.get("/documents/{doc_id}/assets/{rel_path:path}")
async def get_asset(request: Request, doc_id: str, rel_path: str) -> FileResponse:
    """解析产物内嵌图片（md 里的 images/xxx.png）。"""
    doc = await _ingest(request).get_document(doc_id)
    if not doc:
        raise HTTPException(404, f"文档不存在: {doc_id}")
    parsed_dir = (doc.get("metadata") or {}).get("parsed_dir")
    if not parsed_dir:
        raise HTTPException(404, "无解析缓存")
    target = (Path(parsed_dir) / rel_path).resolve()
    if not str(target).startswith(str(Path(parsed_dir).resolve())):
        raise HTTPException(400, "非法路径")
    if not target.exists():
        raise HTTPException(404, f"资源不存在: {rel_path}")
    return FileResponse(target, media_type=_MEDIA_TYPES.get(target.suffix.lower()))


@router.get("/documents/{doc_id}/file")
async def get_file(request: Request, doc_id: str) -> FileResponse:
    """原始文件（PDF 可 iframe 内嵌预览）。"""
    doc = await _ingest(request).get_document(doc_id)
    if not doc:
        raise HTTPException(404, f"文档不存在: {doc_id}")
    path = Path(doc["file_path"])
    if not path.exists():
        raise HTTPException(404, "原始文件不存在")
    return FileResponse(
        path,
        media_type=_MEDIA_TYPES.get(path.suffix.lower(), "application/octet-stream"),
        filename=path.name,
    )


@router.get("/documents/{doc_id}/chunks")
async def list_chunks(request: Request, doc_id: str) -> list[dict[str, Any]]:
    return await _ingest(request).list_chunks(doc_id)


@router.delete("/documents/{doc_id}", status_code=204)
async def delete_document(request: Request, doc_id: str) -> None:
    try:
        await _ingest(request).delete_document(doc_id)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.post("/libraries/{lib_id}/experiences")
async def create_experience(
    request: Request, lib_id: str, body: ExperienceIn
) -> dict[str, Any]:
    try:
        return await _exp(request).create(lib_id, **body.model_dump())
    except (KeyError, ValueError) as exc:
        raise HTTPException(400, str(exc)) from exc


@router.get("/libraries/{lib_id}/experiences")
async def list_experiences(
    request: Request, lib_id: str, category: str | None = None
) -> list[dict[str, Any]]:
    try:
        return await _exp(request).list(lib_id, category)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.post("/libraries/{lib_id}/experiences/import")
async def import_experiences(
    request: Request, lib_id: str, file: UploadFile = File(...)
) -> dict[str, Any]:
    data = await file.read()
    try:
        return await _exp(request).import_excel(lib_id, data)
    except (KeyError, ValueError) as exc:
        raise HTTPException(400, str(exc)) from exc


@router.patch("/experiences/{exp_id}")
async def update_experience(
    request: Request, exp_id: str, body: ExperiencePatch
) -> dict[str, Any]:
    try:
        return await _exp(request).update(exp_id, **body.model_dump(exclude_none=True))
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.delete("/experiences/{exp_id}", status_code=204)
async def delete_experience(request: Request, exp_id: str) -> None:
    try:
        await _exp(request).delete(exp_id)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
