"""向量数据库抽象层。

设计上不与 Chroma/FAISS/sqlite-vec 任何一个具体实现耦合，
方便后续切换 backend 而不改业务代码。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable


@dataclass
class Document:
    """一个向量化条目。

    Attributes:
        id: 在 collection 内唯一。推荐用 "{collection}-{seq:04d}"。
        content: 被嵌入的文本（中文/英文/混排）。
        embedding: 嵌入向量；未嵌入时为 None。
        metadata: 过滤用的元数据。Chroma 要求所有值是 str/int/float/bool。
    """

    id: str
    content: str
    embedding: list[float] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class SearchResult:
    """检索结果。"""

    id: str
    content: str
    score: float  # 越大越相关（已归一化到 [0, 1]）
    metadata: dict[str, Any] = field(default_factory=dict)


@runtime_checkable
class VectorStore(Protocol):
    """向量数据库接口。

    所有 collection 都是命名空间，互不干扰。
    实现必须保证：
    - 持久化（重启不丢数据）
    - upsert 幂等（id 已存在则覆盖）
    - 返回的距离/相似度归一化到 [0, 1]（越大越相关）
    """

    def upsert(
        self,
        collection: str,
        documents: list[Document],
    ) -> int:
        """写入/更新文档。返回新增的条数（不含更新）。"""
        ...

    def search(
        self,
        collection: str,
        query: str | list[float],
        top_k: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[SearchResult]:
        """检索最相似的 top_k 条。query 可以是文本或预计算好的向量。"""
        ...

    def count(self, collection: str) -> int:
        """collection 内的文档数。0 表示空。"""
        ...

    def delete(self, collection: str, ids: list[str] | None = None) -> int:
        """删除指定 id（None = 全部清空）。返回删除条数。"""
        ...


@runtime_checkable
class Embedder(Protocol):
    """文本嵌入器接口。"""

    @property
    def dim(self) -> int:
        """输出向量维度。"""
        ...

    @property
    def name(self) -> str:
        """模型标识。"""
        ...

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """批量嵌入。"""
        ...

    def embed_query(self, text: str) -> list[float]:
        """单条嵌入。"""
        ...


__all__ = ["Document", "SearchResult", "VectorStore", "Embedder"]
