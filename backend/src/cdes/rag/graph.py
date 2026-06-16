"""LangGraph 工作流装配。"""

from __future__ import annotations

import json
from typing import Any

from langgraph.graph import END, StateGraph

from cdes.core.config import get_settings
from cdes.core.logging import get_logger
from cdes.rag.hybrid_retriever import HybridRetriever
from cdes.rag.llm.provider import LLMProvider
from cdes.rag.nodes import (
    make_audit,
    make_draft,
    make_finalize,
    make_retrieve,
    make_revise,
    route_after_audit,
)
from cdes.rag.retriever import Retriever
from cdes.rag.state import LessonState

log = get_logger("rag.graph")


def build_graph(
    llm: LLMProvider,
    retriever: Retriever | HybridRetriever,
    max_cycles: int | None = None,
) -> "CompiledGraph":  # type: ignore[name-defined]
    """构建并编译 LangGraph。

    节点：retrieve_context → draft_lesson → self_audit → (revise ↺ | finalize)

    Args:
        llm: LLM provider
        retriever: 可以是 HybridRetriever（推荐）或旧版 KeywordRetriever
    """
    settings = get_settings()
    mc = max_cycles or settings.max_audit_cycles

    # 优先用 HybridRetriever，否则退回到 retriever.search
    hybrid: HybridRetriever | None = retriever if isinstance(retriever, HybridRetriever) else None

    g = StateGraph(LessonState)
    if hybrid is not None:
        g.add_node("retrieve_context", make_retrieve(hybrid))
        g.add_node("draft_lesson", make_draft(llm))
        g.add_node("self_audit", make_audit(llm, hybrid))
        g.add_node("revise", make_revise(llm, hybrid))
    else:
        # 旧版 keyword retriever 兼容路径
        g.add_node("retrieve_context", _legacy_retrieve(retriever))
        g.add_node("draft_lesson", make_draft(llm))
        g.add_node("self_audit", _legacy_audit(llm, retriever))
        g.add_node("revise", _legacy_revise(llm, retriever))
    g.add_node("finalize", make_finalize())

    g.set_entry_point("retrieve_context")
    g.add_edge("retrieve_context", "draft_lesson")
    g.add_edge("draft_lesson", "self_audit")

    def _route(state: LessonState) -> str:
        return route_after_audit(state, mc)

    g.add_conditional_edges(
        "self_audit",
        _route,
        {"revise": "revise", "finalize": "finalize"},
    )
    g.add_edge("revise", "self_audit")
    g.add_edge("finalize", END)

    compiled = g.compile()
    log.info(
        "rag.graph.built",
        max_cycles=mc,
        provider=llm.name,
        retriever=type(retriever).__name__,
    )
    return compiled


# ── 旧版 keyword retriever 兼容（仅在没有 HybridRetriever 时用） ──
def _legacy_retrieve(retriever: Retriever):
    from cdes.rag.nodes import _format_context  # type: ignore

    def _node(state: LessonState) -> dict[str, Any]:
        q = (state.get("course_name", "") or "") + " " + (state.get("desc", "") or "")
        refs = retriever.search(q, top_k=5) if retriever else []
        return {"context_refs": refs}

    return _node


def _legacy_audit(llm: LLMProvider, retriever: Retriever):
    from cdes.rag.nodes import _format_context  # type: ignore
    from cdes.schemas.lesson import AuditCycle, AuditLLMResult
    from cdes.observability.metrics import workflow_cycles_total
    from cdes.rag.prompts import AUDIT_SYSTEM, AUDIT_USER

    def _node(state: LessonState) -> dict[str, Any]:
        cycle_idx = (state.get("cycle_index", 0) or 0) + 1
        # legacy retriever 路径：把 context_refs 重新检索一遍，让 finalize 能拼 case_refs
        q = (state.get("course_name", "") or "") + " " + (state.get("desc", "") or "")
        refs = retriever.search(q, top_k=5) if retriever else []
        refs_by_dim = {"legacy": refs} if refs else {}
        six_dim_text = _format_context(refs) if refs else "（legacy retriever，无 6 维路由）"
        user = AUDIT_USER.format(
            cycle_index=cycle_idx,
            draft_html=state.get("draft_html", "")[:4000],
            audit_history=json.dumps(state.get("audit_history", [])[-3:], ensure_ascii=False)[:1500],
            six_dim_refs=six_dim_text,
        )
        result: AuditLLMResult = llm.invoke_json(  # type: ignore[assignment]
            system=AUDIT_SYSTEM, user=user, schema=AuditLLMResult, max_tokens=1024
        )
        cycle = AuditCycle(
            cycle=cycle_idx,
            passed=result.passed,
            failed=result.failed,
            suggestion=result.suggestion,
            overall_pass=result.overall_pass or not result.failed,
        )
        history = list(state.get("audit_history", []))
        history.append(cycle.model_dump())
        outcome = "pass" if cycle.overall_pass else "fail"
        workflow_cycles_total.labels(node="self_audit", outcome=outcome).inc()
        return {
            "audit_history": history,
            "cycle_index": cycle_idx,
            "failed_dims": result.failed,
            "suggestion": result.suggestion,
            "refs_by_dim": refs_by_dim,
        }

    return _node


def _legacy_revise(llm: LLMProvider, retriever: Retriever):
    from cdes.rag.nodes import _format_context  # type: ignore
    from cdes.schemas.lesson import DraftLLMResult
    from cdes.observability.metrics import workflow_cycles_total
    from cdes.rag.prompts import REVISE_SYSTEM, REVISE_USER

    def _node(state: LessonState) -> dict[str, Any]:
        user = REVISE_USER.format(
            draft_html=state.get("draft_html", "")[:4000],
            failed_dims="、".join(state.get("failed_dims", [])),
            suggestion=state.get("suggestion", ""),
            six_dim_refs="（legacy retriever）",
            cross_subject_refs="（无）",
        )
        result: DraftLLMResult = llm.invoke_json(  # type: ignore[assignment]
            system=REVISE_SYSTEM, user=user, schema=DraftLLMResult, max_tokens=8000
        )
        workflow_cycles_total.labels(node="revise", outcome="ok").inc()
        return {"draft_html": result.html, "design_rationale": result.design_rationale}

    return _node


# 旧版 _legacy_audit 里用到 json
import json  # noqa: E402
