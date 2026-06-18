"""全局 conftest：app / client / db / mock_llm fixtures。"""

from __future__ import annotations

import os
from collections.abc import Iterator
from typing import Any

# 测试开始前强制 mock 模式
os.environ.setdefault("CDES_LLM_PROVIDER", "mock")
os.environ.setdefault("CDES_DB_URL", "sqlite:///:memory:")
os.environ.setdefault("CDES_DEBUG", "false")
os.environ.setdefault("CDES_LOG_LEVEL", "WARNING")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from cdes.core.config import Settings, get_settings, reset_settings_cache
from cdes.db.base import Base
from cdes.db.session import get_db
from cdes.main import create_app
from cdes.rag.llm.factory import clear_llm_provider_cache


@pytest.fixture(autouse=True)
def _isolate_settings(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """每个测试都用全新 in-memory settings。"""
    monkeypatch.setenv("CDES_LLM_PROVIDER", "mock")
    monkeypatch.setenv("CDES_DB_URL", "sqlite:///:memory:")
    reset_settings_cache()
    clear_llm_provider_cache()
    yield
    reset_settings_cache()
    clear_llm_provider_cache()


@pytest.fixture
def settings() -> Settings:
    return get_settings()


@pytest.fixture
def engine():
    eng = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    # 导入所有 model 以注册 metadata
    from cdes.models import (  # noqa: F401
        agent_job,
        chat_message,
        diagnosis,
        lesson,
        review_ticket,
    )
    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture
def db(engine) -> Iterator[Session]:
    SessionTesting = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    s = SessionTesting()
    try:
        yield s
    finally:
        s.close()


@pytest.fixture
def app(engine) -> Iterator[Any]:
    """构造一个用 in-memory DB + mock LLM 的 app。"""
    SessionTesting = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def _override_get_db() -> Iterator[Session]:
        s = SessionTesting()
        try:
            yield s
        finally:
            s.close()

    application = create_app()
    application.dependency_overrides[get_db] = _override_get_db
    yield application
    application.dependency_overrides.clear()


@pytest.fixture
def client(app) -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


@pytest.fixture
def sample_lesson_payload() -> dict[str, Any]:
    return {
        "courseName": "创新思维训练",
        "hours": "32",
        "desc": "面向大三本科，激发学生设计思维",
        "syllabusText": "本课程介绍创新方法论，包含 TRIZ、设计思维、精益创业。",
    }
