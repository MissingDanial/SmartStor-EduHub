"""Chroma 向量数据库实现（PersistentClient 写盘，重启不重 embed）。

数据落盘位置：{persist_dir}/   （SQLite + parquet）
重启行为：仅打开 client + get_or_create_collection，不重新计算 embedding
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from cdes.core.errors import AppError, ErrorCode
from cdes.core.logging import get_logger
from cdes.vectorstore.base import Document, Embedder, SearchResult, VectorStore

log = get_logger("vectorstore.chroma")

DEFAULT_PERSIST_DIR = "./chroma_data"
DEFAULT_COLLECTION_META = {"hnsw:space": "cosine"}  # 用余弦相似度


class ChromaStore:
    """Chroma PersistentClient 实现。

    - path 决定数据落盘位置
    - 每个 collection 是命名空间
    - upsert 幂等（id 已存在则覆盖）

    **重要**：必须传入 embedder。
    Chroma 默认会用自己的 embedding function（all-MiniLM-L6-v2 = 384 维），
    如果我们 seed 用的是 bge-small-zh（512 维），query 阶段维度对不上会报错。
    所以当 query 是字符串时，ChromaStore 必须用自己的 embedder 嵌入后再 query。
    """

    def __init__(
        self,
        persist_dir: str = DEFAULT_PERSIST_DIR,
        embedder: Embedder | None = None,
    ) -> None:
        self._persist_dir = persist_dir
        self._embedder = embedder
        try:
            import chromadb
            from chromadb.config import Settings
        except ImportError as exc:
            raise AppError(
                ErrorCode.INTERNAL,
                f"chromadb 未安装: {exc}",
                status_code=500,
            ) from exc

        # 持久化客户端
        Path(persist_dir).mkdir(parents=True, exist_ok=True)
        # 关键：传入 embedding_function=None，禁用 Chroma 自带 EF
        # 这样 query_texts 不会被偷偷换成 384 维向量
        self._client = chromadb.PersistentClient(
            path=persist_dir,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=False,
            ),
        )
        log.info(
            "chroma.ready",
            persist_dir=os.path.abspath(persist_dir),
            embedder=embedder.name if embedder else "NONE",
        )

    # ── 内部辅助 ───────────────────────────────────────────
    def _coll(self, name: str):
        meta = dict(DEFAULT_COLLECTION_META)
        # 关键：禁用 Chroma 默认 embedding function
        # 否则 collection 会偷偷绑定到 384 维模型
        return self._client.get_or_create_collection(
            name=name, metadata=meta, embedding_function=None
        )

    @staticmethod
    def _sanitize_metadata(md: dict[str, Any]) -> dict[str, Any]:
        """Chroma 只接受 str/int/float/bool 类型的 metadata 值。"""
        out: dict[str, Any] = {}
        for k, v in md.items():
            if isinstance(v, (str, int, float, bool)):
                out[k] = v
            elif isinstance(v, (list, tuple)):
                # 列表 join 成字符串（避免 Chroma 报错）
                out[k] = ",".join(str(x) for x in v)
            else:
                out[k] = str(v)
        return out

    # ── VectorStore 实现 ──────────────────────────────────
    def upsert(
        self,
        collection: str,
        documents: list[Document],
    ) -> int:
        if not documents:
            return 0
        coll = self._coll(collection)

        # 计算哪些 id 是真正新增的（用于返回 inserted 数）
        existing = set(coll.get(ids=[d.id for d in documents]).get("ids", []))

        coll.upsert(
            ids=[d.id for d in documents],
            embeddings=[d.embedding for d in documents],
            documents=[d.content for d in documents],
            metadatas=[self._sanitize_metadata(d.metadata) for d in documents],
        )

        new_ids = [d.id for d in documents if d.id not in existing]
        if new_ids:
            log.info("chroma.upsert", collection=collection, total=len(documents), new=len(new_ids))
        return len(new_ids)

    def search(
        self,
        collection: str,
        query: str | list[float],
        top_k: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[SearchResult]:
        coll = self._coll(collection)
        kwargs: dict[str, Any] = {"n_results": top_k}
        if isinstance(query, str):
            # 关键：必须用我们自己的 embedder 嵌入 query，
            # 不能传 query_texts 让 Chroma 偷偷用 384 维默认模型
            if self._embedder is None:
                raise AppError(
                    ErrorCode.INTERNAL,
                    "ChromaStore 未注入 embedder，无法处理字符串 query。"
                    "请用 ChromaStore(embedder=...) 构造，或直接传 list[float]。",
                    status_code=500,
                )
            kwargs["query_embeddings"] = [self._embedder.embed_query(query)]
        else:
            kwargs["query_embeddings"] = [query]
        if where:
            kwargs["where"] = self._sanitize_metadata(where)

        res = coll.query(**kwargs)

        ids = (res.get("ids") or [[]])[0]
        docs = (res.get("documents") or [[]])[0]
        dists = (res.get("distances") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]

        results: list[SearchResult] = []
        for i, _id in enumerate(ids):
            dist = float(dists[i]) if i < len(dists) else 0.0
            # 余弦距离 ∈ [0, 2]，转相似度 ∈ [0, 1]
            score = max(0.0, 1.0 - dist / 2.0)
            results.append(
                SearchResult(
                    id=_id,
                    content=docs[i] if i < len(docs) else "",
                    score=score,
                    metadata=metas[i] if i < len(metas) else {},
                )
            )
        return results

    def count(self, collection: str) -> int:
        try:
            return int(self._coll(collection).count())
        except Exception:  # pragma: no cover
            return 0

    def list_ids(self, collection: str) -> list[str]:
        """列出 collection 内所有 id（用于 diff）。"""
        try:
            coll = self._coll(collection)
            res = coll.get(include=[])  # 只要 ids
            return list(res.get("ids", []))
        except Exception:  # pragma: no cover
            return []

    def get_many(self, collection: str, ids: list[str]) -> dict[str, dict[str, Any]]:
        """按 id 批量取出 content + metadata。返回 {id: {"content":..., "metadata":...}}"""
        if not ids:
            return {}
        try:
            coll = self._coll(collection)
            res = coll.get(ids=ids, include=["documents", "metadatas"])
            out: dict[str, dict[str, Any]] = {}
            ids_list = res.get("ids", [])
            docs = res.get("documents", []) or [""] * len(ids_list)
            metas = res.get("metadatas", []) or [{}] * len(ids_list)
            for i, _id in enumerate(ids_list):
                out[_id] = {
                    "content": docs[i] if i < len(docs) else "",
                    "metadata": dict(metas[i]) if i < len(metas) else {},
                }
            return out
        except Exception:  # pragma: no cover
            return {}

    def delete(self, collection: str, ids: list[str] | None = None) -> int:
        coll = self._coll(collection)
        before = coll.count()
        if ids:
            coll.delete(ids=ids)
        else:
            coll.delete(where={})  # 清空 collection
        return before - coll.count()

    # ── 便捷方法（不属于 Protocol）───────────────────────
    def list_collections(self) -> list[str]:
        return [c.name for c in self._client.list_collections()]


__all__ = ["ChromaStore", "DEFAULT_PERSIST_DIR"]
