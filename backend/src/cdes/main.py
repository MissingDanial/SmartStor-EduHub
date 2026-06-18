"""FastAPI 入口。

按 cdes.main:app 启动：uvicorn cdes.main:app --reload --port 5000
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from cdes.core.config import get_settings
from cdes.core.cors import configure_cors
from cdes.core.errors import install_error_handlers
from cdes.core.lifespan import lifespan
from cdes.core.logging import configure_logging, get_logger
from cdes.core.middleware import install_middlewares
from cdes.modules import agent_router
from cdes.observability.metrics import metrics_response
from cdes.routers import chat as chat_router
from cdes.routers import compat as compat_router
from cdes.routers import diagnosis as diagnosis_router
from cdes.routers import export as export_router
from cdes.routers import lesson as lesson_router
from cdes.routers import review as review_router
from cdes.routers import system as system_router
from cdes.routers import upload as upload_router
from cdes.routers import vectorstore as vectorstore_router

log = get_logger("main")


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """FastAPI lifespan 包装：先建表/注入 RAG，再让应用运行。"""
    async with lifespan(app):
        yield


def create_app() -> FastAPI:
    """应用工厂。

    顺序很重要：logging → config → middleware → error handlers → routers → static。
    """
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title="CDES-Agent Backend",
        version="1.0.0",
        description="课程设计专家系统智能体后端 — 教案生成 / 六维诊断 / 苏格拉底对话 / 人工复核 / 文件解析 / 导出",
        lifespan=_lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    # 1) 中间件（最外层是 RequestID，最里层是 CORS）
    install_middlewares(app, settings)
    configure_cors(app, settings)

    # 2) 全局错误处理
    install_error_handlers(app)

    # 3) 业务路由
    app.include_router(lesson_router.router)
    app.include_router(diagnosis_router.router)
    app.include_router(chat_router.router)
    app.include_router(review_router.router)
    app.include_router(upload_router.router)
    app.include_router(export_router.router)
    app.include_router(vectorstore_router.router)
    app.include_router(system_router.router)
    app.include_router(agent_router.router)

    # 4) /api/v1/* 别名（保留旧路径同时给前端留版本化空间）
    compat_router.register_v1_aliases(app)

    # 5) /metrics 端点（不走 router，直接注册）
    @app.get("/metrics", include_in_schema=False)
    def metrics() -> object:
        return metrics_response()

    # 6) API 文档入口要先于根路径静态挂载注册，避免被 StaticFiles('/') 拦截
    @app.get("/api", include_in_schema=False)
    def api_root() -> RedirectResponse:
        return RedirectResponse(url="/docs")

    # 7) 静态资源（index.html 在项目根 ../ 目录）
    #    backend/src/cdes/main.py → parents[3] = 项目根
    static_dir = Path(__file__).resolve().parents[3]
    if static_dir.exists():
        app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")

    log.info(
        "app.created",
        version="1.0.0",
        debug=settings.debug,
        llm_provider=settings.llm_provider,
    )
    return app


app = create_app()


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "cdes.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
