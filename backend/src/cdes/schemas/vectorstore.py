"""向量数据库相关 schema。"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class CollectionInfo(BaseModel):
    """单个 collection 的详情。"""

    name: str = Field(..., description="collection 名（dim_teaching_objective / matrix_cross_subject 等）")
    dim_name: str | None = Field(None, description="对应的评估维度名（教学目标等），matrix 没有")
    doc_type: str = Field("dim", description="dim | matrix")
    doc_count: int = Field(..., description="当前写盘的向量数")
    builtin_count: int = Field(0, description="内置 seed_corpus.py 的条数")
    custom_count: int = Field(0, description="custom_data/ 用户添加的条数")


class EmbedderInfo(BaseModel):
    name: str
    dim: int
    cache_dir: str | None = None


class VectorStoreStats(BaseModel):
    """整体统计。"""

    status: str = Field("ok", description="ok | degraded | uninitialized")
    embedder: EmbedderInfo
    persist_dir: str
    persist_size_mb: float = Field(0.0, description="chroma_data 目录大小（MB）")
    custom_data_dir: str
    custom_files: int = Field(0, description="custom_data/*.json 文件数")
    collections: list[CollectionInfo]
    totals: dict[str, int] = Field(
        default_factory=dict,
        description="聚合：{doc_count, custom_count, builtin_count}",
    )


class ReindexRequest(BaseModel):
    collection: str | None = Field(None, description="限定某个 collection（教学目标 / dim_teaching_objective 等），None = all")
    dry_run: bool = Field(False, description="只计算 diff 不写盘")
    reset: bool = Field(False, description="先清空 collection 再重建")
    skip_seed: bool = Field(False, description="跳过内置基线，只用 custom_data")


class ReindexResponse(BaseModel):
    dry_run: bool
    elapsed_ms: int
    per_collection: list[dict[str, Any]] = Field(
        default_factory=list,
        description="[{collection: str, to_add, to_remove, to_update, unchanged}, ...]",
    )
    totals: dict[str, int] = Field(
        default_factory=dict,
        description="{added, removed, updated, unchanged}",
    )


__all__ = [
    "CollectionInfo",
    "EmbedderInfo",
    "VectorStoreStats",
    "ReindexRequest",
    "ReindexResponse",
]
