"""FastAPI 入口：组装三层。

lifespan 统一管理连接生命周期：
- startup: PgPool.create → apply_schema → Milvus.connect → 注入 service
- shutdown: milvus.close / pg.close
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api import eval_api, ingest_api, library_api, query_api
from .config import get_settings
from .repository import apply_schema
from .repository.chunk_repo import ChunkRepo
from .repository.clients.milvus_client import Milvus
from .repository.clients.pg_pool import PgPool
from .repository.document_repo import DocumentRepo
from .repository.eval_repo import EvalRepo
from .repository.experience_repo import ExperienceRepo
from .repository.file_store import FileStore
from .repository.library_repo import LibraryRepo
from .repository.tag_repo import TagRepo
from .service.eval_service import EvalService
from .service.experience_service import ExperienceService
from .service.ingest_service import IngestService
from .service.library_service import LibraryService
from .service.query_service import QueryService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    from egis_agent_plugins.core.internal.rag_config import get_rag_config

    embedding_dim = get_rag_config().embedding_dimension

    pg = await PgPool.create(settings.pg_dsn)
    await apply_schema(pg)
    milvus = Milvus.connect(settings.milvus_uri, dim=embedding_dim)
    # 共享 collection 启动即确保存在（属主库独立 collection 随建库创建）
    milvus.ensure_collection(settings.personal_collection)
    milvus.ensure_collection(settings.experience_collection)
    milvus.ensure_collection(settings.summary_collection)

    libraries = LibraryRepo(pg)
    tags = TagRepo(pg)
    documents = DocumentRepo(pg)
    chunks = ChunkRepo(pg)
    experiences = ExperienceRepo(pg)
    evals = EvalRepo(pg)
    files = FileStore(settings.files_dir)

    library_service = LibraryService(
        libraries, tags, milvus,
        personal_collection=settings.personal_collection,
        experience_collection=settings.experience_collection,
        documents=documents,
    )
    app.state.library_service = library_service
    app.state.ingest_service = IngestService(
        documents, chunks, files, milvus, library_service,
        summary_collection=settings.summary_collection,
        embedding_model=get_rag_config().embedding_model,
    )
    app.state.experience_service = ExperienceService(
        experiences, milvus, library_service
    )
    app.state.query_service = QueryService(milvus, library_service, chunks)
    app.state.chunks = chunks
    app.state.eval_service = EvalService(evals, chunks, milvus, library_service)

    await app.state.ingest_service.recover_interrupted()
    logger.info("egis-knowledge started (port=%d)", settings.api_port)
    try:
        yield
    finally:
        milvus.close()
        await pg.close()


def create_app() -> FastAPI:
    app = FastAPI(title="egis-knowledge", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(library_api.router, prefix="/api/knowledge")
    app.include_router(ingest_api.router, prefix="/api/knowledge")
    app.include_router(query_api.router, prefix="/api/knowledge")
    app.include_router(eval_api.router, prefix="/api/knowledge")

    @app.exception_handler(KeyError)
    async def not_found_handler(request: Request, exc: KeyError):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(ValueError)
    async def bad_request_handler(request: Request, exc: ValueError):
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    @app.get("/api/knowledge/healthz")
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    return app


def serve() -> None:
    settings = get_settings()
    uvicorn.run(create_app(), host="0.0.0.0", port=settings.api_port)


def main() -> None:
    serve()


if __name__ == "__main__":
    main()
