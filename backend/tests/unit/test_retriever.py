"""Retriever 单测。"""

from __future__ import annotations

from cdes.rag.retriever import KeywordRetriever


def _kb() -> dict:
    return {
        "案例库": [
            {"name": "西交大《创新思维训练》", "award": "教创赛国二(2022)", "points": ["悖论导入"]},
            {"name": "华南理工《电路原理》", "award": "教创赛国一(2021)", "points": ["三维目标"]},
        ],
        "模型库": [
            {"name": "BOPPPS", "适用课型": "理论/混合", "环节": ["Bridge-in"]},
        ],
        "方法库": [
            {"name": "案例教学", "布鲁姆层级": "应用/分析", "互动类型": "中互动"},
        ],
        "迁移权重": {"物理→工程": 0.85, "化学→生物": 0.7},
    }


def test_keyword_retriever_basic():
    r = KeywordRetriever(_kb())
    out = r.search("创新思维")
    assert any("创新思维" in item.get("name", "") for item in out)


def test_keyword_retriever_top_k():
    r = KeywordRetriever(_kb())
    out = r.search("教创赛", top_k=1)
    assert len(out) == 1


def test_keyword_retriever_no_match():
    r = KeywordRetriever(_kb())
    out = r.search("完全不相关的关键词xyz")
    assert out == []


def test_cross_subject_weights():
    r = KeywordRetriever(_kb())
    w = r.cross_subject_weights()
    assert w.get("物理→工程") == 0.85
    assert w.get("化学→生物") == 0.7
