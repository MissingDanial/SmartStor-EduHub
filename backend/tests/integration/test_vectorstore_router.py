"""/api/vectorstore/* 集成测试。

注意：测试需要真实的 ChromaStore + embedder（conftest 默认用 in-memory DB，
但 vectorstore 走 ./chroma_data，不在 in-memory 范围）。
我们用 monkeypatch 替换 get_vector_store / get_embedder 为 mock。
"""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from cdes.vectorstore.base import SearchResult


# ── 注入 mock VS + embedder ──────────────────────────
class _MockVS:
    def __init__(self) -> None:
        self._data: dict[str, list[SearchResult]] = {
            "dim_teaching_objective": [
                SearchResult("obj-1", "A 级 布鲁姆", 0.85, {"level": "A", "dim": "教学目标"}),
                SearchResult("obj-2", "B 级 不可测", 0.70, {"level": "B", "dim": "教学目标"}),
            ],
            "dim_teaching_content": [
                SearchResult("con-1", "A 级 前沿思政", 0.90, {"level": "A", "dim": "教学内容"}),
            ],
            "dim_teaching_model": [
                SearchResult("mod-1", "A 级 BOPPPS", 0.80, {"level": "A", "dim": "教学模型"}),
            ],
            "dim_teaching_method": [
                SearchResult("met-1", "A 级 案例", 0.75, {"level": "A", "dim": "教学方法"}),
            ],
            "dim_teaching_organization": [
                SearchResult("org-1", "A 级 衔接", 0.65, {"level": "A", "dim": "教学组织"}),
            ],
            "dim_teaching_assessment": [
                SearchResult("asm-1", "A 级 rubric", 0.88, {"level": "A", "dim": "教学评价"}),
            ],
            "matrix_cross_subject": [
                SearchResult("mat-1", "物理→工程 0.85", 0.60, {"pair": "物理→工程", "weight": 0.85}),
            ],
        }

    def count(self, coll: str) -> int:
        return len(self._data.get(coll, []))

    def list_collections(self) -> list[str]:
        return list(self._data.keys())

    def list_ids(self, coll: str) -> list[str]:
        return [r.id for r in self._data.get(coll, [])]

    def get_many(self, coll: str, ids: list[str]) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for r in self._data.get(coll, []):
            if r.id in ids:
                out[r.id] = {"content": r.content, "metadata": dict(r.metadata)}
        return out

    def search(self, coll: str, query, top_k: int = 5, where=None):
        return self._data.get(coll, [])[:top_k]

    def upsert(self, *args, **kwargs) -> int:
        return 0

    def delete(self, *args, **kwargs) -> int:
        return 0


class _MockEmbedder:
    @property
    def name(self) -> str:
        return "mock-embedder"

    @property
    def dim(self) -> int:
        return 512

    def embed_texts(self, texts):
        return [[0.0] * 512 for _ in texts]

    def embed_query(self, text):
        return [0.0] * 512


@pytest.fixture
def client_with_mock_vs(client: TestClient, monkeypatch):
    """在 client fixture 基础上注入 mock vectorstore。"""
    from cdes.vectorstore import get_vector_store, get_embedder, reset_vectorstore_caches
    from cdes.services import vectorstore_service

    # 替换底层实现
    monkeypatch.setattr(
        "cdes.vectorstore.chroma_store.ChromaStore.__init__",
        lambda self, persist_dir=None, embedder=None: None,  # noqa: E731
    )
    # 替换 service 层的懒加载
    monkeypatch.setattr(vectorstore_service, "_list_custom_files", lambda: [])
    monkeypatch.setattr(
        vectorstore_service,
        "get_stats",
        lambda: vectorstore_service.get_stats.__wrapped__() if False else None,  # 走真实逻辑
    )
    yield client


@pytest.fixture
def mock_vs_inject(monkeypatch):
    """注入 mock vectorstore 和 embedder（在 import 后替换）。"""
    from cdes.vectorstore import get_vector_store, get_embedder

    mock_vs = _MockVS()
    mock_emb = _MockEmbedder()

    # 直接替换单例缓存
    get_vector_store.cache_clear()
    get_embedder.cache_clear()
    monkeypatch.setattr("cdes.vectorstore.get_vector_store", lambda: mock_vs)
    monkeypatch.setattr("cdes.vectorstore.get_embedder", lambda: mock_emb)
    # service 层的 from-import 也要替换
    from cdes.services import vectorstore_service
    monkeypatch.setattr(vectorstore_service, "_list_custom_files", lambda: [])
    yield mock_vs


# ── /stats ─────────────────────────────────────────
def test_stats_returns_collections(mock_vs_inject, client: TestClient):
    r = client.get("/api/vectorstore/stats")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["embedder"]["name"] == "mock-embedder"
    assert data["embedder"]["dim"] == 512
    assert len(data["collections"]) == 7
    # 检查每个 collection 的字段
    obj = next(c for c in data["collections"] if c["name"] == "dim_teaching_objective")
    assert obj["dim_name"] == "教学目标"
    assert obj["doc_count"] == 2
    assert obj["doc_type"] == "dim"
    # matrix collection
    mat = next(c for c in data["collections"] if c["name"] == "matrix_cross_subject")
    assert mat["dim_name"] is None
    assert mat["doc_type"] == "matrix"
    # totals
    assert data["totals"]["doc_count"] == 8  # 2+1+1+1+1+1+1


def test_stats_includes_persist_dir_and_size(mock_vs_inject, client: TestClient):
    r = client.get("/api/vectorstore/stats")
    data = r.json()
    assert "persist_dir" in data
    assert "persist_size_mb" in data
    assert "custom_data_dir" in data
    assert data["custom_files"] == 0


# ── /collections ────────────────────────────────────
def test_collections_returns_list(mock_vs_inject, client: TestClient):
    r = client.get("/api/vectorstore/collections")
    assert r.status_code == 200
    data = r.json()
    assert "totals" in data
    assert "collections" in data
    assert len(data["collections"]) == 7


# ── /collections/{name}/sample ──────────────────────
def test_sample_with_collection_name(mock_vs_inject, client: TestClient):
    r = client.get(
        "/api/vectorstore/collections/dim_teaching_objective/sample",
        params={"q": "教学目标", "top_k": 2},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["collection"] == "dim_teaching_objective"
    assert data["query"] == "教学目标"
    assert data["top_k"] == 2
    assert len(data["results"]) == 2
    # 每条都有 id / score / metadata / content
    for r_ in data["results"]:
        assert "id" in r_ and "score" in r_ and "metadata" in r_
    # 分数降序
    scores = [r_["score"] for r_ in data["results"]]
    assert scores == sorted(scores, reverse=True)


def test_sample_with_dim_name_alias(mock_vs_inject, client: TestClient):
    """业务维度名（教学目标）应能解析为 collection 名。"""
    r = client.get(
        "/api/vectorstore/collections/教学目标/sample",
        params={"q": "布鲁姆", "top_k": 1},
    )
    assert r.status_code == 200
    assert r.json()["collection"] == "dim_teaching_objective"


def test_sample_unknown_collection_returns_404(mock_vs_inject, client: TestClient):
    r = client.get("/api/vectorstore/collections/nonexistent_coll/sample")
    assert r.status_code == 404
    body = r.json()
    # 走的是统一错误格式 {success, error: {code, message, details}}
    assert body.get("success") is False
    assert body["error"]["code"] == "NOT_FOUND"
    assert "nonexistent_coll" in body["error"]["message"]
    assert "valid_collection_names" in body["error"]["details"]


# ── /reindex ──────────────────────────────────────────
def test_reindex_dry_run(mock_vs_inject, client: TestClient):
    """dry-run 应返回 diff 不写盘。"""
    r = client.post(
        "/api/vectorstore/reindex",
        json={"dry_run": True, "skip_seed": True},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["dry_run"] is True
    assert "per_collection" in data
    assert "totals" in data
    # 只校验结构；数字依赖 mock_vs 和 custom_data 实际状态
    for k in ("added", "removed", "updated", "unchanged"):
        assert isinstance(data["totals"][k], int)
        assert data["totals"][k] >= 0
    assert data["elapsed_ms"] >= 0
    # per_collection 里每项结构
    for pc in data["per_collection"]:
        assert {"collection", "to_add", "to_remove", "to_update", "unchanged"} <= pc.keys()


def test_reindex_with_collection_filter(mock_vs_inject, client: TestClient):
    """限定 collection 维度名（教学目标）。"""
    r = client.post(
        "/api/vectorstore/reindex",
        json={"collection": "教学目标", "dry_run": True},
    )
    assert r.status_code == 200
    data = r.json()
    # 只 1 个 collection
    assert len(data["per_collection"]) == 1
    assert data["per_collection"][0]["collection"] == "dim_teaching_objective"


# ── v1 别名 ──────────────────────────────────────────
def test_v1_aliases_work(mock_vs_inject, client: TestClient):
    r = client.get("/api/v1/vectorstore/stats")
    assert r.status_code == 200
    assert "collections" in r.json()


# ── /docs 里能看到 ──────────────────────────────────
def test_router_registered_in_openapi(mock_vs_inject, client: TestClient):
    r = client.get("/openapi.json")
    spec = r.json()
    paths = spec["paths"]
    assert "/api/vectorstore/stats" in paths
    assert "/api/vectorstore/collections" in paths
    assert "/api/vectorstore/collections/{name}/sample" in paths
    assert "/api/vectorstore/reindex" in paths
    # v1 alias
    assert "/api/v1/vectorstore/stats" in paths
