"""LangGraph 工作流集成测试。"""

from __future__ import annotations

import pytest

from cdes.rag.graph import build_graph
from cdes.rag.llm.factory import get_llm_provider
from cdes.rag.retriever import KeywordRetriever
from cdes.rag.state import LessonState


def _kb():
    return {
        "案例库": [
            {"name": "西交大《创新思维训练》", "award": "教创赛国二(2022)", "points": ["BOPPPS"]}
        ],
        "模型库": [{"name": "BOPPPS", "环节": ["Bridge-in"]}],
        "方法库": [],
        "迁移权重": {"物理→工程": 0.85},
    }


def test_graph_runs_three_cycles_and_converges():
    llm = get_llm_provider()
    rag = KeywordRetriever(_kb())
    graph = build_graph(llm, rag, max_cycles=3)

    initial: LessonState = {
        "course_name": "创新思维训练",
        "hours": "32",
        "desc": "PBL 课程",
        "syllabus_text": "包含 TRIZ 等方法",
    }
    final = graph.invoke(initial)

    # 3 轮自审
    assert len(final["audit_history"]) == 3
    # 最后一轮全部通过
    assert final["audit_history"][-1]["overall_pass"] is True
    # finalize 已填值
    assert final["final_html"]
    assert final["case_refs"]
    assert final["rag_options"]["enhanced"] is True
    assert "crossSubjectWeights" in final["rag_options"]


def test_graph_stops_early_when_max_cycles_1():
    llm = get_llm_provider()
    rag = KeywordRetriever(_kb())
    graph = build_graph(llm, rag, max_cycles=1)
    final = graph.invoke(
        LessonState(
            course_name="X", hours="32", desc="", syllabus_text=""
        )
    )
    # max_cycles=1 时只跑 1 轮 audit 后 finalize
    assert len(final["audit_history"]) == 1
