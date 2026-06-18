"""向量数据库服务层：统计 / 抽样 / 触发 reindex。

注意：embedder 和 vectorstore 是单例（lru_cache），第一次调用会下载模型。
为保持 /api/vectorstore/stats 的轻量，把"懒加载 + 错误容忍"放在这里。
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from cdes.core.config import get_settings
from cdes.core.logging import get_logger
from cdes.knowledge import COLLECTIONS, DIM_TO_COLLECTION
from cdes.schemas.vectorstore import (
    CollectionInfo,
    EmbedderInfo,
    ReindexRequest,
    ReindexResponse,
    VectorStoreStats,
)

log = get_logger("vectorstore.service")

CUSTOM_DATA_DIR = Path(__file__).resolve().parents[3] / "custom_data"


# ── 路径/容量统计 ──────────────────────────────────────
def _dir_size_mb(p: Path) -> float:
    """递归计算目录大小（MB）。"""
    if not p.exists():
        return 0.0
    total = 0
    try:
        for f in p.rglob("*"):
            if f.is_file():
                total += f.stat().st_size
    except Exception:  # pragma: no cover
        pass
    return round(total / (1024 * 1024), 2)


def _list_custom_files() -> list[Path]:
    """列出 custom_data/ 下所有 .json 文件（不含 README.md）。"""
    if not CUSTOM_DATA_DIR.exists():
        return []
    return sorted([p for p in CUSTOM_DATA_DIR.glob("*.json")])


def _build_builtin_count() -> dict[str, int]:
    """内置 seed_corpus.py 每个 collection 的条数。"""
    return {coll: len(items) for coll, items in COLLECTIONS.items()}


def _build_custom_count(files: list[Path]) -> dict[str, int]:
    """按文件名前缀路由，统计每个 collection 的 custom 条数。"""
    from scripts.reindex_incremental import PREFIX_TO_COLLECTION

    counts: dict[str, int] = {coll: 0 for coll in COLLECTIONS}
    for fp in files:
        for prefix, target in PREFIX_TO_COLLECTION.items():
            if fp.name.startswith(prefix):
                counts[target] += 1
                break
    return counts


# ── 主统计接口 ──────────────────────────────────────
def get_stats() -> VectorStoreStats:
    """汇总向量库当前状态。"""
    settings = get_settings()
    persist_dir = Path(settings.vectorstore_persist_dir).resolve()

    # 1) embedder info（懒加载 + 错误兜底）
    try:
        from cdes.vectorstore import get_embedder
        embedder = get_embedder()
        embedder_info = EmbedderInfo(
            name=embedder.name,
            dim=embedder.dim,
            cache_dir=str(Path(settings.vectorstore_cache_dir).resolve()),
        )
    except Exception as exc:
        log.warning("vs.stats.embedder_failed", error=str(exc))
        embedder_info = EmbedderInfo(name="(unavailable)", dim=0, cache_dir=None)

    # 2) 实际 doc count
    try:
        from cdes.vectorstore import get_vector_store
        vs = get_vector_store()
        doc_counts = {c: vs.count(c) for c in vs.list_collections()}
        status = "ok"
    except Exception as exc:
        log.warning("vs.stats.connect_failed", error=str(exc))
        vs = None
        doc_counts = {c: 0 for c in COLLECTIONS}
        status = f"degraded:{type(vs).__name__ if vs is not None else 'no_vs'}:{type(exc).__name__}:{exc}"

    # 3) custom 文件
    custom_files = _list_custom_files()
    custom_counts = _build_custom_count(custom_files)
    builtin_counts = _build_builtin_count()

    # 4) 拼 collection info
    coll_infos: list[CollectionInfo] = []
    for coll_name in COLLECTIONS:
        # 找对应的业务维度名
        dim_name = next((d for d, c in DIM_TO_COLLECTION.items() if c == coll_name), None)
        is_matrix = coll_name == "matrix_cross_subject"
        coll_infos.append(CollectionInfo(
            name=coll_name,
            dim_name=dim_name,
            doc_type="matrix" if is_matrix else "dim",
            doc_count=doc_counts.get(coll_name, 0),
            builtin_count=builtin_counts.get(coll_name, 0),
            custom_count=custom_counts.get(coll_name, 0),
        ))

    total_docs = sum(c.doc_count for c in coll_infos)
    total_builtin = sum(c.builtin_count for c in coll_infos)
    total_custom = sum(c.custom_count for c in coll_infos)

    return VectorStoreStats(
        status=status,
        embedder=embedder_info,
        persist_dir=str(persist_dir),
        persist_size_mb=_dir_size_mb(persist_dir),
        custom_data_dir=str(CUSTOM_DATA_DIR),
        custom_files=len(custom_files),
        collections=coll_infos,
        totals={
            "doc_count": total_docs,
            "custom_count": total_custom,
            "builtin_count": total_builtin,
        },
    )


# ── 抽样检索 ──────────────────────────────────────
def sample_search(collection: str, query: str, top_k: int = 3) -> list[dict[str, Any]]:
    """在某个 collection 上做一次向量检索，返回简化结果。"""
    from cdes.vectorstore import get_vector_store
    vs = get_vector_store()
    results = vs.search(collection, query, top_k=top_k)
    return [
        {
            "id": r.id,
            "score": round(r.score, 4),
            "metadata": dict(r.metadata),
            "content": r.content[:200],
        }
        for r in results
    ]


# ── 触发 reindex ──────────────────────────────────────
def run_reindex(req: ReindexRequest) -> ReindexResponse:
    """同步触发 reindex。"""
    from scripts.reindex_incremental import (
        _content_hash,
        compute_diff,
        load_builtin_corpus,
        load_custom_data,
    )
    from cdes.vectorstore import get_embedder, get_vector_store
    from cdes.vectorstore import Document

    t0 = time.time()
    vs = get_vector_store()
    embedder = get_embedder()

    # 1) 加载 expected
    builtin = {} if req.skip_seed else load_builtin_corpus()
    custom = load_custom_data()
    expected: dict[str, list[dict[str, Any]]] = {}
    for coll in COLLECTIONS:
        merged = {it["id"]: it for it in builtin.get(coll, [])}
        for it in custom.get(coll, []):
            merged[it["id"]] = it
        expected[coll] = list(merged.values())

    # 2) 选目标 collection
    if req.collection is None or req.collection == "all":
        target_colls = list(COLLECTIONS.keys())
    else:
        # 兼容 dim_name 和 coll_name 两种入参
        coll = (
            DIM_TO_COLLECTION[req.collection]
            if req.collection in DIM_TO_COLLECTION
            else req.collection
        )
        target_colls = [coll]

    per_coll: list[dict[str, Any]] = []
    totals = {"added": 0, "removed": 0, "updated": 0, "unchanged": 0}

    for coll in target_colls:
        items = expected.get(coll, [])
        if not items:
            continue
        if req.reset and not req.dry_run:
            vs.delete(coll, ids=None)

        existing_ids = vs.list_ids(coll)
        fetched = vs.get_many(coll, existing_ids)
        existing_items = [
            {
                "id": _id,
                "content": fetched.get(_id, {}).get("content", ""),
                "metadata": fetched.get(_id, {}).get("metadata", {}),
            }
            for _id in existing_ids
        ]
        to_add, to_remove, to_update = compute_diff(items, existing_items)
        unchanged = len(items) - len(to_add) - len(to_update)

        if not req.dry_run and (to_remove or to_add or to_update):
            if to_remove:
                vs.delete(coll, ids=to_remove)
            to_write = to_add + to_update
            if to_write:
                vectors = embedder.embed_texts([it["content"] for it in to_write])
                docs = [
                    Document(
                        id=it["id"],
                        content=it["content"],
                        embedding=vec,
                        metadata=it.get("metadata", {}),
                    )
                    for it, vec in zip(to_write, vectors)
                ]
                vs.upsert(coll, docs)

        per_coll.append({
            "collection": coll,
            "to_add": len(to_add),
            "to_remove": len(to_remove),
            "to_update": len(to_update),
            "unchanged": unchanged,
            "now": vs.count(coll) if not req.dry_run else "N/A",
        })
        totals["added"] += len(to_add)
        totals["removed"] += len(to_remove)
        totals["updated"] += len(to_update)
        totals["unchanged"] += unchanged

    return ReindexResponse(
        dry_run=req.dry_run,
        elapsed_ms=int((time.time() - t0) * 1000),
        per_collection=per_coll,
        totals=totals,
    )


__all__ = [
    "get_stats",
    "sample_search",
    "run_reindex",
    "VectorStoreStats",
    "ReindexRequest",
    "ReindexResponse",
]
