"""系统级路由：/health /version。"""

from __future__ import annotations

from fastapi import APIRouter

from cdes import __version__
from cdes.core.config import get_settings
from cdes.db.session import engine

router = APIRouter(prefix="", tags=["system"])


@router.get("/health", summary="健康检查")
def health() -> dict:
    settings = get_settings()
    db_status = "ok"
    try:
        with engine.connect() as conn:
            conn.exec_driver_sql("SELECT 1")
    except Exception as exc:  # pragma: no cover
        db_status = f"error: {exc}"
    return {
        "status": "ok" if db_status == "ok" else "degraded",
        "version": __version__,
        "db": db_status,
        "llm_provider": settings.llm_provider,
    }


@router.get("/version", summary="版本号")
def version() -> dict:
    return {"version": __version__}
