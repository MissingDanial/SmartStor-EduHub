"""向量数据库管理路由：/api/vectorstore/*

提供：
- GET  /api/vectorstore/stats                       总体统计
- GET  /api/vectorstore/collections                 详情列表
- GET  /api/vectorstore/collections/{name}/sample   单 collection 抽样
- POST /api/vectorstore/reindex                     触发 reindex

所有接口都通过 /api/v1/* 别名暴露给前端。
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query

from cdes.core.errors import AppError, ErrorCode
from cdes.core.logging import get_logger
from cdes.knowledge import COLLECTIONS, DIM_TO_COLLECTION
from cdes.schemas.vectorstore import (
    ReindexRequest,
    ReindexResponse,
    VectorStoreStats,
)
from cdes.services.vectorstore_service import (
    get_stats,
    run_reindex,
    sample_search,
)

log = get_logger("vectorstore.router")

router = APIRouter(prefix="/api/vectorstore", tags=["vectorstore"])


def _resolve_collection(name: str) -> str:
    """业务维度名（教学目标）→ collection 名（dim_teaching_objective）。"""
    if name in COLLECTIONS:
        return name
    if name in DIM_TO_COLLECTION:
        return DIM_TO_COLLECTION[name]
    raise AppError(
        code=ErrorCode.NOT_FOUND,
        message=f"collection 不存在：{name}",
        status_code=404,
        details={
            "name": name,
            "valid_collection_names": list(COLLECTIONS),
            "valid_dim_names": list(DIM_TO_COLLECTION),
        },
    )


# ── 1) 总体统计 ──────────────────────────────────────
@router.get(
    "/stats",
    response_model=VectorStoreStats,
    summary="向量库总体统计",
    description=(
        "返回 6 维评估库 + 1 跨学科矩阵的容量、embedder 信息、custom_data 条数。\n\n"
        "前端可用于：\n"
        "- 仪表盘容量条\n"
        "- 健康度监测\n"
        "- 判断是否需要 reindex"
    ),
)
def stats() -> VectorStoreStats:
    return get_stats()


# ── 2) 详情列表（stats 的子集 + 容量）────────────────
@router.get(
    "/collections",
    summary="向量库所有 collection 详情",
    description="返回每个 collection 的 doc_count / builtin_count / custom_count。",
)
def collections() -> dict[str, Any]:
    s = get_stats()
    return {
        "totals": s.totals,
        "collections": [c.model_dump() for c in s.collections],
    }


# ── 3) 抽样检索 ──────────────────────────────────────
@router.get(
    "/collections/{name}/sample",
    summary="单 collection 抽样检索",
    description="在某个 collection 上做一次向量检索，验证可检索性 + 返回 top_k 命中。",
)
def collection_sample(
    name: str,
    q: str = Query("教学目标要可测", description="检索 query"),
    top_k: int = Query(3, ge=1, le=20),
) -> dict[str, Any]:
    coll = _resolve_collection(name)
    try:
        results = sample_search(coll, q, top_k=top_k)
    except Exception as exc:
        log.warning("vs.sample.failed", collection=coll, error=str(exc))
        raise HTTPException(status_code=500, detail=f"检索失败：{exc}") from exc
    return {
        "collection": coll,
        "query": q,
        "top_k": top_k,
        "results": results,
    }


# ── 4) 触发 reindex ──────────────────────────────────────
@router.post(
    "/reindex",
    response_model=ReindexResponse,
    summary="触发增量 reindex",
    description=(
        "与 `python scripts/reindex_incremental.py` 同等效果，但走 HTTP 接口。\n\n"
        "前端场景：用户上传了新的 custom_data 文件后，可以一键 reindex。\n\n"
        "⚠️ 这是同步接口，~3-30s（取决于 collection 数量）。"
    ),
)
def reindex(req: ReindexRequest) -> ReindexResponse:
    return run_reindex(req)


__all__ = ["router"]
