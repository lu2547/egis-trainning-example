"""环境变量集中读取。

- 服务自身配置以 EK_ 前缀外置；项目根 .env 兜底（不覆盖真实 env）。
- 模型调用复用 ark 能力，配置遵循 ark/plugins env 约定（不在此读取）：
  chat 走 ark llm factory（LLM_PROVIDER/MODEL_NAME/API_KEY/LLM_BASE_URL），
  embedding 走 plugins EmbeddingService（RAG_EMBEDDING_*）。
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

_PKG_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _PKG_DIR.parents[1]


def _load_dotenv() -> None:
    """加载项目根目录 .env（已存在的真实 env 优先）。"""
    env_file = _PROJECT_ROOT / ".env"
    if not env_file.is_file():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        if key and key not in os.environ:
            os.environ[key] = value.strip().strip('"').strip("'")


_load_dotenv()


@dataclass(frozen=True)
class Settings:
    """服务自身配置（frozen，启动时读一次）。"""

    api_port: int
    pg_dsn: str
    milvus_uri: str
    files_dir: Path
    # 个人库共享 collection；属主库每库独立 collection（owner 前缀 + 库 id）
    personal_collection: str
    experience_collection: str
    summary_collection: str


def get_settings() -> Settings:
    return Settings(
        api_port=int(os.environ.get("EK_API_PORT", "48082")),
        pg_dsn=os.environ.get(
            "EK_PG_DSN",
            "postgresql://weknora:weknora123@localhost:5432/weknora",
        ),
        milvus_uri=os.environ.get("EK_MILVUS_URI", "http://localhost:19530"),
        files_dir=Path(
            os.environ.get("EK_FILES_DIR", str(_PROJECT_ROOT / "data" / "files"))
        ),
        personal_collection=os.environ.get(
            "EK_PERSONAL_COLLECTION", "ek_personal_shared"
        ),
        experience_collection=os.environ.get(
            "EK_EXPERIENCE_COLLECTION", "ek_experience"
        ),
        summary_collection=os.environ.get("EK_SUMMARY_COLLECTION", "ek_summary"),
    )
