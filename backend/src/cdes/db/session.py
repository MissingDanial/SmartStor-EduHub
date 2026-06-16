"""SQLAlchemy 同步 Session 管理。

- engine: 全局单例（lifespan 关闭时 dispose）
- SessionLocal: sessionmaker
- get_db(): FastAPI 依赖
- session_scope(): 上下文管理器（脚本/测试用）
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import Depends
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from cdes.core.config import Settings, get_settings

_settings: Settings = get_settings()

# SQLite 必须 check_same_thread=False 才能在 FastAPI 同步路由里用
_connect_args: dict = {}
if _settings.db_url.startswith("sqlite"):
    _connect_args = {"check_same_thread": False}

engine: Engine = create_engine(
    _settings.db_url,
    echo=_settings.db_echo,
    future=True,
    connect_args=_connect_args,
)


# SQLite 外键默认关闭 → 打开
@event.listens_for(engine, "connect")
def _enable_sqlite_fk(dbapi_conn, _conn_record):  # pragma: no cover
    if _settings.db_url.startswith("sqlite"):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    class_=Session,
)


def get_db() -> Iterator[Session]:
    """FastAPI 依赖：每个请求一个 Session，结束自动 close。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def session_scope() -> Iterator[Session]:
    """上下文管理器：脚本/seed/lifespan 用，提交或回滚。"""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


# 重导出供其他地方用类型注解
__all__ = ["engine", "SessionLocal", "get_db", "session_scope", "Depends"]
