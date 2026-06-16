"""HybridRetriever：6 维路由 + Query 补全 + RRF 融合。

设计要点：
1. **6 维路由**：每个 audit 维度有独立 collection，按维度名直接检索，避免串扰
2. **Query 补全**：先用 LLM 把"失败维度+教案摘要"扩成 3-5 个检索短语，弥补单 query 召回不足
3. **RRF 融合**：多路结果用 Reciprocal Rank Fusion 融合去重，无训练成本
4. **动态 top_k**：passed 维度 1 条，failed 维度 3 条，跨学科矩阵 2 条

调用方：audit / revise 节点
返回：dict[dim_name, list[SearchResult]]，可直接拼进 prompt
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Protocol, runtime_checkable

from cdes.core.logging import get_logger
from cdes.knowledge import DIM_TO_COLLECTION
from cdes.rag.query_expander import QueryExpander
from cdes.vectorstore.base import Embedder, SearchResult, VectorStore

log = get_logger("rag.hybrid_retriever")

CROSS_SUBJECT_COLL = "matrix_cross_subject"
ALL_DIMS = list(DIM_TO_COLLECTION.keys())  # 6 个维度名
ALL_COLLS = list(DIM_TO_COLLECTION.values()) + [CROSS_SUBJECT_COLL]

# RRF 平滑常数（业界惯例 60）
RRF_K = 60


@runtime_checkable
class Retriever(Protocol):
    """对外暴露的检索器接口（向后兼容 rag.retriever.Retriever）。"""

    def search(self, query: str, top_k: int = 3) -> list[dict[str, Any]]: ...
    def cross_subject_weights(self) -> dict[str, float]: ...


class HybridRetriever:
    """6 维路由 + query 补全 + RRF 融合的混合检索器。"""

    def __init__(
        self,
        vs: VectorStore,
        embedder: Embedder,
        expander: QueryExpander,
        *,
        rrf_k: int = RRF_K,
    ) -> None:
        self._vs = vs
        self._embedder = embedder
        self._expander = expander
        self._rrf_k = rrf_k

    # ── 公开 API：6 维审计检索 ──────────────────────────
    def search_for_audit(
        self,
        draft_html: str = "",
        failed_dims: list[str] | None = None,
        audit_history: list[dict[str, Any]] | None = None,
        *,
        top_per_passed: int = 1,
        top_per_failed: int = 3,
        matrix_top: int = 2,
    ) -> dict[str, list[SearchResult]]:
        """按 6 维 + 跨学科矩阵分别检索。

        Args:
            draft_html: 当前 draft
            failed_dims: 上次 audit 失败的维度
            audit_history: 历史 audit 记录
            top_per_passed: passed 维度每维取几条
            top_per_failed: failed 维度每维取几条
            matrix_top: 跨学科矩阵取几条

        Returns:
            {维度名: [SearchResult, ...], "cross_subject": [...]}
        """
        failed_set = set(failed_dims or [])

        # 1) query 补全
        queries = self._expander.expand(
            draft_html=draft_html,
            failed_dims=list(failed_set),
            audit_history=audit_history,
        )
        log.info("hybrid.queries_expanded", n=len(queries), queries=queries)

        # 2) 6 维路由检索
        results: dict[str, list[SearchResult]] = {}
        for dim_name, coll_name in DIM_TO_COLLECTION.items():
            k = top_per_failed if dim_name in failed_set else top_per_passed
            results[dim_name] = self._rrf_search(coll_name, queries, top_k=k)

        # 3) 跨学科矩阵（用第一个 query 即可）
        results[CROSS_SUBJECT_COLL] = self._rrf_search(
            CROSS_SUBJECT_COLL, queries[:1], top_k=matrix_top
        )

        log.info(
            "hybrid.audit_search",
            failed=list(failed_set),
            counts={k: len(v) for k, v in results.items()},
        )
        return results

    def search_for_draft(
        self,
        course_name: str,
        desc: str,
        *,
        top_per_dim: int = 1,
        matrix_top: int = 1,
    ) -> dict[str, list[SearchResult]]:
        """draft 阶段用：从课程名+描述扩写后，6 维各 1 条 + 矩阵 1 条。"""
        queries = self._expander.expand_for_draft(course_name, desc)
        log.info("hybrid.draft_queries", n=len(queries), queries=queries)

        results: dict[str, list[SearchResult]] = {}
        for dim_name, coll_name in DIM_TO_COLLECTION.items():
            results[dim_name] = self._rrf_search(coll_name, queries, top_k=top_per_dim)
        results[CROSS_SUBJECT_COLL] = self._rrf_search(
            CROSS_SUBJECT_COLL, queries[:1], top_k=matrix_top
        )
        return results

    # ── RRF 融合 ─────────────────────────────────────────
    def _rrf_search(
        self,
        collection: str,
        queries: list[str],
        top_k: int,
    ) -> list[SearchResult]:
        """多 query 检索同一个 collection，RRF 融合去重后取 top_k。"""
        if not queries:
            return []
        # 每路检索 top_k*2，留足融合空间
        per_query_k = max(top_k * 2, 4)
        per_query_lists: list[list[SearchResult]] = []
        for q in queries:
            try:
                lst = self._vs.search(collection, q, top_k=per_query_k)
            except Exception as exc:  # pragma: no cover
                log.warning("hybrid.search_failed", collection=collection, error=str(exc))
                lst = []
            per_query_lists.append(lst)

        # RRF 累加
        rrf_score: dict[str, float] = defaultdict(float)
        id_to_result: dict[str, SearchResult] = {}
        for lst in per_query_lists:
            for rank, r in enumerate(lst):
                rrf_score[r.id] += 1.0 / (self._rrf_k + rank + 1)
                id_to_result[r.id] = r

        # 排序截断
        top_ids = sorted(rrf_score.items(), key=lambda x: -x[1])[:top_k]
        return [
            SearchResult(
                id=rid,
                content=id_to_result[rid].content,
                score=rrf_score[rid],
                metadata=id_to_result[rid].metadata,
            )
            for rid, _ in top_ids
        ]

    # ── 向后兼容：旧版 KeywordRetriever 接口 ─────────────
    def search(self, query: str, top_k: int = 3) -> list[dict[str, Any]]:
        """兼容旧协议。返回 [{"category":..., "id":..., "content":..., "score":...}, ...]"""
        results: list[dict[str, Any]] = []
        for coll in ALL_COLLS:
            for r in self._vs.search(coll, query, top_k=top_k):
                results.append({
                    "category": coll,
                    "id": r.id,
                    "content": r.content,
                    "score": r.score,
                    "metadata": dict(r.metadata),
                })
        results.sort(key=lambda x: -x["score"])
        return results[:top_k]

    def cross_subject_weights(self) -> dict[str, float]:
        """兼容旧协议。从矩阵 collection 抽权重。"""
        # 命中"→"和"权重"的条目
        results = self._vs.search(CROSS_SUBJECT_COLL, "迁移权重", top_k=10)
        weights: dict[str, float] = {}
        for r in results:
            md = dict(r.metadata)
            if "pair" in md and "weight" in md:
                try:
                    weights[str(md["pair"])] = float(md["weight"])
                except (TypeError, ValueError):
                    pass
        return weights


# ── 工厂 ──────────────────────────────────────────────────
_default_cache: dict[str, Any] = {}


def get_hybrid_retriever() -> HybridRetriever:
    """获取 HybridRetriever 单例（懒加载）。"""
    if "retriever" in _default_cache:
        return _default_cache["retriever"]
    from cdes.rag.llm.factory import get_llm_provider
    from cdes.vectorstore import get_embedder, get_vector_store

    vs = get_vector_store()
    embedder = get_embedder()
    llm = get_llm_provider()
    expander = QueryExpander(llm)
    _default_cache["retriever"] = HybridRetriever(vs, embedder, expander)
    return _default_cache["retriever"]


def reset_hybrid_cache() -> None:
    """测试用。"""
    _default_cache.clear()


__all__ = [
    "HybridRetriever",
    "QueryExpander",
    "get_hybrid_retriever",
    "reset_hybrid_cache",
    "Retriever",
    "CROSS_SUBJECT_COLL",
    "ALL_DIMS",
]
