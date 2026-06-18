"""FastAPI lifespan：启动时建表 + 注入 RAG；关闭时清理。"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI

from cdes.core.config import get_settings
from cdes.core.logging import get_logger
from cdes.db.base import Base
from cdes.db.session import engine, session_scope
from cdes.rag.knowledge_base import seed_default_knowledge_base

log = get_logger("lifespan")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """启动与关闭钩子。

    - 启动：建表（create_all）+ 灌种子知识库（幂等）
    - 关闭：engine.dispose()
    """
    settings = get_settings()
    settings.ensure_upload_dir()

    log.info("lifespan.startup", db_url=settings.db_url, llm_provider=settings.llm_provider)

    # 1) 建表（首次启动用 create_all，二期上 Alembic 迁移）
    # 重要：导入所有模型以注册到 Base.metadata
    from cdes.models import (  # noqa: F401
        agent_job,
        chat_message,
        diagnosis,
        lesson,
        review_ticket,
    )

    Base.metadata.create_all(bind=engine)

    # 2) 灌种子知识库（幂等：已存在则跳过）
    try:
        with session_scope() as db:
            inserted = seed_default_knowledge_base(db)
        if inserted:
            log.info("lifespan.kb_seeded", items=inserted)
    except Exception as exc:
        log.warning("lifespan.kb_seed_failed", error=str(exc))

    # 3) SQLite WAL（提升并发读性能）
    if settings.db_url.startswith("sqlite"):
        try:
            with session_scope() as db:
                db.execute(__import__("sqlalchemy").text("PRAGMA journal_mode=WAL"))
        except Exception:  # pragma: no cover
            pass

    log.info("lifespan.ready")
    try:
        yield
    finally:
        log.info("lifespan.shutdown")
        engine.dispose()
