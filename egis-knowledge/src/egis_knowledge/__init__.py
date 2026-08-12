"""egis-knowledge 知识库平台后端。"""

from .app import main, serve  # noqa: F401 — [project.scripts] egis-knowledge 入口

__all__ = ["main", "serve"]
