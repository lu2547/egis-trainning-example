"""Playground REST API。

挂载方式（app.py）：``app.include_router(playground_router, prefix="/api")``，
配合 router 自身 ``prefix="/playground"`` 得到 ``/api/playground/*``。

- ``GET  /api/playground/config``  当前配置（含各 MCP server 运行状态）
- ``PUT  /api/playground/config``  整体更新配置并立即热更新到 agent
- ``GET  /api/playground/assets``  工具池 / 技能 / MCP server 清单（供配置面板）
- ``GET  /api/playground/skills/{skill_id}/detail``  技能目录树
- ``GET  /api/playground/skills/{skill_id}/file?path=...``  读取技能内文件内容
- ``GET  /api/playground/files``  data/files/ 已上传文件清单
- ``POST /api/playground/files``  上传文件到 data/files/
- ``DELETE /api/playground/files/{name}``  删除已上传文件
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile

from .playground.config_store import PlaygroundConfig
from .playground.service import PlaygroundService

router = APIRouter(prefix="/playground", tags=["playground"])

_PLAYGROUND_AGENT_ID = "playground_agent"


def get_playground_service(request: Request) -> PlaygroundService:
    """从 AppContext 解析运行中的 playground_agent，构造服务实例。"""
    ctx = getattr(request.app.state, "ctx", None)
    if ctx is None or getattr(ctx, "agent_registry", None) is None:
        raise HTTPException(
            status_code=503, detail="Agent registry not ready — did lifespan run?",
        )
    try:
        agent = ctx.agent_registry.get(_PLAYGROUND_AGENT_ID)
    except KeyError:
        raise HTTPException(
            status_code=404, detail=f"Agent not registered: {_PLAYGROUND_AGENT_ID}",
        )
    return PlaygroundService(agent)


@router.get("/config")
async def get_config(
    service: PlaygroundService = Depends(get_playground_service),
) -> dict:
    return service.get_config()


@router.put("/config")
async def update_config(
    config: PlaygroundConfig,
    service: PlaygroundService = Depends(get_playground_service),
) -> dict:
    return await service.update_config(config)


@router.get("/assets")
async def get_assets(
    service: PlaygroundService = Depends(get_playground_service),
) -> dict:
    return service.get_assets()


# ---- 技能明细 ----


@router.get("/skills/{skill_id}/detail")
async def get_skill_detail(
    skill_id: str,
    service: PlaygroundService = Depends(get_playground_service),
) -> dict:
    try:
        return service.get_skill_detail(skill_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/skills/{skill_id}/file")
async def get_skill_file(
    skill_id: str,
    path: str,
    service: PlaygroundService = Depends(get_playground_service),
) -> dict:
    try:
        return service.get_skill_file(skill_id, path)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ---- 上传文件（data/files/） ----


@router.get("/files")
async def list_files(
    service: PlaygroundService = Depends(get_playground_service),
) -> dict:
    return {"files": service.list_files()}


@router.post("/files")
async def upload_file(
    file: UploadFile,
    service: PlaygroundService = Depends(get_playground_service),
) -> dict:
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty file")
    try:
        return service.save_upload(file.filename or "upload", data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/files/{name}")
async def delete_file(
    name: str,
    service: PlaygroundService = Depends(get_playground_service),
) -> dict:
    try:
        service.delete_file(name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"deleted": name}
