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

if TYPE_CHECKING:
    pass

log = get_logger("vectorstore.factory")


@lru_cache(maxsize=1)
def get_vector_store() -> VectorStore:
    """默认向量数据库单例（Chroma）。"""
    settings = get_settings()
    persist_dir = getattr(settings, "vectorstore_persist_dir", "./chroma_data")
    # 关键：注入 embedder，保证 query 阶段用同一个模型嵌入
    return ChromaStore(persist_dir=persist_dir, embedder=get_embedder())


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
    "get_vector_store",
    "get_embedder",
    "reset_vectorstore_caches",
]
