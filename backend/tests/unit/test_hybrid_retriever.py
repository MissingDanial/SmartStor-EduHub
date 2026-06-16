"""HybridRetriever 单测：用 mock vector store + mock LLM，不依赖真实模型/数据。"""

from __future__ import annotations

import pytest

from cdes.rag.hybrid_retriever import CROSS_SUBJECT_COLL, HybridRetriever
from cdes.rag.query_expander import QueryExpander
from cdes.vectorstore.base import SearchResult


# ── Fixtures ─────────────────────────────────────────────
class _FakeVS:
    """Mock VectorStore：每个 collection 各 3 条预置数据，query 文本决定返回。"""

    def __init__(self) -> None:
        self._data: dict[str, list[SearchResult]] = {
            "dim_teaching_objective": [
                SearchResult("obj-A", "A 级 布鲁姆可测动词 三维目标", 0.0, {"level": "A", "dim": "教学目标"}),
                SearchResult("obj-B", "B 级 部分动词不可测", 0.0, {"level": "B", "dim": "教学目标"}),
                SearchResult("obj-C", "C 级 笼统掌握熟悉", 0.0, {"level": "C", "dim": "教学目标"}),
            ],
            "dim_teaching_assessment": [
                SearchResult("asm-A", "A 级 形成性评价 终结性评价 rubric 3档", 0.0, {"level": "A", "dim": "教学评价"}),
                SearchResult("asm-B", "B 级 评价覆盖大部分 形成性 1-2次", 0.0, {"level": "B", "dim": "教学评价"}),
                SearchResult("asm-C", "C 级 单一期末考试", 0.0, {"level": "C", "dim": "教学评价"}),
            ],
            "dim_teaching_content": [
                SearchResult("con-A", "A 级 前沿 思政元素", 0.0, {"level": "A", "dim": "教学内容"}),
            ],
            "dim_teaching_model": [
                SearchResult("mod-A", "A 级 BOPPPS PBL 对分 5E", 0.0, {"level": "A", "dim": "教学模型"}),
            ],
            "dim_teaching_method": [
                SearchResult("met-A", "A 级 布鲁姆 案例 项目 互动30%", 0.0, {"level": "A", "dim": "教学方法"}),
            ],
            "dim_teaching_organization": [
                SearchResult("org-A", "A 级 环节衔接 时间规划", 0.0, {"level": "A", "dim": "教学组织"}),
            ],
            "matrix_cross_subject": [
                SearchResult("mat-phys-eng", "物理→工程 迁移权重 0.85", 0.0, {"pair": "物理→工程", "weight": 0.85}),
                SearchResult("mat-hist-poli", "历史→政治学 迁移权重 0.9", 0.0, {"pair": "历史→政治学", "weight": 0.9}),
            ],
        }

    def search(self, collection: str, query, top_k: int = 5, where=None):
        import random
        random.seed(hash((collection, query)) & 0xFFFF)
        results = list(self._data.get(collection, []))
        random.shuffle(results)
        # 模拟 distance → score 归一化
        for i, r in enumerate(results):
            r.score = 1.0 - (i * 0.1)
        return results[:top_k]

    def count(self, collection: str) -> int:
        return len(self._data.get(collection, []))

    def upsert(self, *args, **kwargs) -> int:
        return 0

    def delete(self, *args, **kwargs) -> int:
        return 0


class _FakeEmbedder:
    @property
    def name(self) -> str:
        return "fake-embedder"

    @property
    def dim(self) -> int:
        return 512

    def embed_texts(self, texts):
        return [[0.0] * 512 for _ in texts]

    def embed_query(self, text):
        return [0.0] * 512


class _FakeLLM:
    name = "fake-llm"

    def invoke(self, *, system: str, user: str, max_tokens: int = 1024, temperature=None) -> str:
        # 模拟 LLM 扩写 query
        return '{"queries": ["布鲁姆可测动词 教学目标", "形成性评价 rubric 评价"]}'

    def invoke_json(self, **kwargs):
        from cdes.schemas.lesson import DraftLLMResult
        return DraftLLMResult(html="<div>mock</div>", design_rationale="mock")


@pytest.fixture
def fake_hybrid() -> HybridRetriever:
    vs = _FakeVS()
    emb = _FakeEmbedder()
    expander = QueryExpander(_FakeLLM())  # type: ignore[arg-type]
    return HybridRetriever(vs, emb, expander)


# ── Tests ────────────────────────────────────────────────
def test_search_for_audit_routes_6_dims(fake_hybrid: HybridRetriever) -> None:
    """6 维 + 跨学科 = 7 个 key 都要返回。"""
    out = fake_hybrid.search_for_audit(
        draft_html="<div>教案</div>",
        failed_dims=["教学目标", "教学评价"],
    )
    assert set(out.keys()) == {
        "教学目标", "教学内容", "教学模型", "教学方法", "教学组织", "教学评价",
        "matrix_cross_subject",
    }


def test_search_for_audit_failed_dims_get_more_refs(fake_hybrid: HybridRetriever) -> None:
    """failed 维度应比 passed 维度拿更多条（动态 top_k）。"""
    out = fake_hybrid.search_for_audit(
        draft_html="<div>教案</div>",
        failed_dims=["教学目标"],
        top_per_passed=1,
        top_per_failed=3,
    )
    assert len(out["教学目标"]) == 3  # failed
    assert len(out["教学内容"]) == 1  # passed
    assert len(out["教学评价"]) == 1  # passed


def test_search_for_audit_empty_failed_uses_passed_top_k(fake_hybrid: HybridRetriever) -> None:
    out = fake_hybrid.search_for_audit(
        draft_html="<div>教案</div>",
        failed_dims=None,
        top_per_passed=1,
        top_per_failed=5,
    )
    # 没传 failed 时所有维度都用 top_per_passed
    for dim in ("教学目标", "教学内容", "教学模型", "教学方法", "教学组织", "教学评价"):
        assert len(out[dim]) == 1


def test_search_for_draft_returns_6_dims_plus_matrix(fake_hybrid: HybridRetriever) -> None:
    out = fake_hybrid.search_for_draft(
        course_name="机器学习",
        desc="介绍监督学习",
        top_per_dim=1,
        matrix_top=1,
    )
    assert len(out) == 7
    assert len(out["教学目标"]) == 1
    assert len(out[CROSS_SUBJECT_COLL]) == 1


def test_rrf_fusion_ranks_overlapping_high() -> None:
    """多路 RRF 融合：同 id 出现在多路 → 累加得分排前。"""
    class _DeterministicVS(_FakeVS):
        def search(self, collection, query, top_k=5, where=None):
            results = list(self._data.get(collection, []))
            if "目标" in str(query):
                # obj-A / obj-B / obj-C 中 A 排前
                results = sorted(results, key=lambda r: (0 if r.id == "obj-A" else 1, r.id))
            for i, r in enumerate(results):
                r.score = 1.0 - (i * 0.1)
            return results[:top_k]

    class _NoopExpander:
        def expand(self, **kw): return ["目标", "目标", "评价"]
        def expand_for_draft(self, cn, d): return [cn]

    vs = _DeterministicVS()
    embedder = _FakeEmbedder()
    h = HybridRetriever(vs, embedder, _NoopExpander())  # type: ignore[arg-type]
    results = h._rrf_search(
        "dim_teaching_objective",
        ["目标", "目标", "评价"],
        top_k=3,
    )
    assert len(results) <= 3
    # obj-A 在两次"目标"query 中都排第一，RRF 分数应最高
    assert results[0].id == "obj-A"
    assert results[0].score > results[-1].score


def test_back_compat_search_returns_sorted_list(fake_hybrid: HybridRetriever) -> None:
    """兼容旧版 KeywordRetriever.search 接口。"""
    out = fake_hybrid.search("布鲁姆", top_k=3)
    assert isinstance(out, list)
    assert all("category" in r and "id" in r and "content" in r for r in out)
    # 分数应降序
    scores = [r["score"] for r in out]
    assert scores == sorted(scores, reverse=True)


def test_cross_subject_weights(fake_hybrid: HybridRetriever) -> None:
    w = fake_hybrid.cross_subject_weights()
    # 0.85 / 0.9 应能取出
    assert 0.85 in w.values() or 0.9 in w.values()


def test_query_expander_fallback() -> None:
    """LLM 失败时降级到失败维度名。"""
    class _BrokenLLM:
        name = "broken"
        def invoke(self, **kwargs) -> str:
            raise RuntimeError("LLM down")
        def invoke_json(self, **kwargs): ...

    exp = QueryExpander(_BrokenLLM())  # type: ignore[arg-type]
    out = exp.expand(draft_html="x", failed_dims=["教学目标", "教学评价"])
    # 至少包含失败维度名
    assert "教学目标" in out
    assert "教学评价" in out


def test_query_expander_parses_json() -> None:
    """LLM 返回 JSON 时正确解析。"""
    class _JsonLLM:
        name = "json"
        def invoke(self, **kwargs) -> str:
            return '{"queries": ["query one", "query two", "query three"]}'
        def invoke_json(self, **kwargs): ...

    exp = QueryExpander(_JsonLLM())  # type: ignore[arg-type]
    out = exp.expand(draft_html="", failed_dims=["X"])
    assert "query one" in out
    assert "query two" in out
    # 失败维度也保留
    assert "X" in out
