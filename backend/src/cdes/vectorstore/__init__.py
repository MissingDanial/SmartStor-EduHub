"""向量数据库包。

包含：
- base: VectorStore / Embedder 抽象
- embedder: bge-small-zh 中文 embedder
- chroma_store: Chroma PersistentClient 实现
- factory: 工厂（lru_cache 单例）
"""

from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

from cdes.core.config import get_settings
from cdes.core.logging import get_logger

from .base import Document, Embedder, SearchResult, VectorStore
from .chroma_store import ChromaStore
from .embedder import get_default_embedder
from .sqlite_store import SQLiteVectorStore

if TYPE_CHECKING:
    pass

log = get_logger("vectorstore.factory")


@lru_cache(maxsize=1)
def get_vector_store() -> VectorStore:
    """默认向量数据库单例。"""
    settings = get_settings()
    persist_dir = getattr(settings, "vectorstore_persist_dir", "./chroma_data")
    # Keep ChromaStore available as an optional implementation, but default to
    # SQLite to avoid native Chroma crashes on this Windows/Python runtime.
    return SQLiteVectorStore(persist_dir=persist_dir, embedder=get_embedder())


@lru_cache(maxsize=1)
def get_embedder() -> Embedder:
    """默认 embedder 单例。"""
    return get_default_embedder()


def reset_vectorstore_caches() -> None:
    """测试用。"""
    get_vector_store.cache_clear()
    get_embedder.cache_clear()


__all__ = [
    "Document",
    "SearchResult",
    "VectorStore",
    "Embedder",
    "ChromaStore",
    "SQLiteVectorStore",
    "get_vector_store",
    "get_embedder",
    "reset_vectorstore_caches",
]
