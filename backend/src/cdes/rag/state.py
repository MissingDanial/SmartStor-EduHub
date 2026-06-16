"""LangGraph 工作流状态。"""

from __future__ import annotations

from typing import Any, TypedDict


class LessonState(TypedDict, total=False):
    """教案生成工作流的共享状态。

    所有字段都是可选的（节点逐步填充）。
    """

    # ── 入参 ──────────────────────────────────
    course_name: str
    hours: str
    desc: str
    syllabus_text: str

    # ── 中间态 ────────────────────────────────
    context_refs: list[dict[str, Any]]
    refs_by_dim: dict[str, list[dict[str, Any]]]  # 6 维 + cross_subject refs（每节点更新）
    draft_html: str
    draft_modules: list[dict[str, Any]]
    audit_history: list[dict[str, Any]]
    cycle_index: int
    failed_dims: list[str]
    suggestion: str

    # ── 终态 ──────────────────────────────────
    final_html: str
    design_rationale: str
    case_refs: list[dict[str, Any]]
    rag_options: dict[str, Any]
