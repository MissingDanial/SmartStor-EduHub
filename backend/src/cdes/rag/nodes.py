"""LangGraph 节点工厂。

集成 HybridRetriever：6 维路由 + query 补全 + RRF 融合。
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from typing import Any

from cdes.core.config import get_settings
from cdes.core.errors import AppError, ErrorCode
from cdes.core.logging import get_logger
from cdes.observability.metrics import workflow_cycles_total
from cdes.rag.hybrid_retriever import CROSS_SUBJECT_COLL, HybridRetriever
from cdes.rag.llm.provider import LLMProvider
from cdes.rag.prompts import (
    AUDIT_SYSTEM,
    AUDIT_USER,
    DRAFT_SYSTEM,
    DRAFT_USER,
    REVISE_SYSTEM,
    REVISE_USER,
)
from cdes.rag.retriever import Retriever
from cdes.rag.state import LessonState
from cdes.schemas.lesson import AuditCycle, AuditLLMResult, DraftLLMResult
from cdes.vectorstore.base import SearchResult

log = get_logger("rag.nodes")


# ── 兼容旧版 refs 格式化（fallback） ───────────────────────
def _format_context(refs: list[dict[str, Any]]) -> str:
    if not refs:
        return "（无）"
    lines = []
    for r in refs[:5]:
        name = r.get("name", "?")
        award = r.get("award", "")
        points = r.get("points", [])
        lines.append(f"- {name}（{award}）: {'; '.join(points[:2])}")
    return "\n".join(lines)


# ── 6 维 refs 格式化（新） ──────────────────────────────
def _format_six_dim_refs(
    refs_by_dim: dict[str, list[SearchResult]],
    failed_dims: list[str] | None = None,
) -> str:
    """把 6 维路由检索结果按维度拼成 markdown 块。"""
    failed_set = set(failed_dims or [])
    blocks: list[str] = []
    for dim_name, refs in refs_by_dim.items():
        if dim_name == CROSS_SUBJECT_COLL:
            continue
        if not refs:
            continue
        marker = "**[FAILED]**" if dim_name in failed_set else "**PASS**"
        blocks.append(f"\n### {marker} {dim_name}（{len(refs)} 条）")
        for r in refs:
            tag = f"[{r.score:.2f}]" if r.score > 0 else ""
            md = r.metadata or {}
            level = md.get("level", "")
            doc_type = md.get("doc_type", "")
            meta_tag = f" ({level}/{doc_type})" if level or doc_type else ""
            blocks.append(f"- {tag} {r.id}{meta_tag}: {r.content[:200]}")
    if not blocks:
        return "（无）"
    return "\n".join(blocks)


def _format_cross_subject_refs(refs: list[SearchResult]) -> str:
    if not refs:
        return "（无）"
    lines = []
    for r in refs:
        md = r.metadata or {}
        pair = md.get("pair", r.id)
        lines.append(f"- [{r.score:.2f}] {pair}: {r.content[:200]}")
    return "\n".join(lines)


# ── 节点工厂 ──────────────────────────────────────────
def make_retrieve(hybrid: HybridRetriever) -> Callable[[LessonState], dict[str, Any]]:
    """retrieve_context 节点：从课程名+描述检索 6 维。"""

    def _node(state: LessonState) -> dict[str, Any]:
        refs_by_dim = hybrid.search_for_draft(
            course_name=state.get("course_name", ""),
            desc=state.get("desc", ""),
        )
        # 拍平成 list[dict] 存到 context_refs（保持向后兼容）
        flat: list[dict[str, Any]] = []
        for dim, refs in refs_by_dim.items():
            for r in refs:
                flat.append({
                    "category": dim,
                    "id": r.id,
                    "name": r.id,
                    "content": r.content,
                    "score": r.score,
                    "metadata": dict(r.metadata),
                })
        workflow_cycles_total.labels(node="retrieve_context", outcome="ok").inc()
        return {
            "context_refs": flat,
            "refs_by_dim": {k: [_r2dict(r) for r in v] for k, v in refs_by_dim.items()},
        }

    return _node


# ── 内联引用上标注入（post-process）─────────────────────
# 匹配形如 org-011 / con-018 / obj-custom-001 的知识库 ID。
# 仅做最小约束：2-3 字母前缀（可选 -word），3+ 位数字。
_ID_PATTERN = re.compile(r"\b([a-z]{2,3}(?:-[a-z]+)?-\d{3,})\b")
# 掩码正则：以下 4 类区域不参与 ID 替换（用等长空格占位）
_PRE_RE = re.compile(r"(<pre\b[^>]*>.*?</pre>)", re.IGNORECASE | re.DOTALL)
_CODE_RE = re.compile(r"(<code\b[^>]*>.*?</code>)", re.IGNORECASE | re.DOTALL)
_KB_APX_RE = re.compile(
    r'(<section\s+class="kb-appendix"[^>]*>.*?</section>)',
    re.IGNORECASE | re.DOTALL,
)
_ATTR_RE = re.compile(r'="[^"\n]*"')


def inject_inline_citations(
    html: str, case_refs: list[dict[str, Any]]
) -> tuple[str, dict[str, int]]:
    """把 LLM 正文中自然出现的知识库 ID 包裹成可点击上标（追加式，不替换原文）。

    算法：先收集所有"不可变区段"的起止位置（<pre> / <code> / kb-appendix section /
    属性值 ="..."），再在原始 HTML 上扫描 ID 正则；命中 allowlist 且不在不可变区段
    内时，在 ID 之后插入 <sup><a class="cite-mark" data-cite-id data-cite-idx>N</a></sup>。
    同一 ID 全文编号稳定（citation_index 缓存）。

    Returns:
        (modified_html, citation_index{id: n})。
    """
    # 1) allowlist
    allow = {
        r["id"]
        for r in case_refs
        if r.get("id")
        and r.get("category") != "cross_subject"
        and not r["id"].startswith("mat-")
    }
    if not allow:
        return html, {}

    # 2) 收集所有"不可变区段"的 (start, end) 位置
    skip_spans: list[tuple[int, int]] = []

    def _collect_spans(pattern: re.Pattern, src: str) -> None:
        for m in pattern.finditer(src):
            skip_spans.append((m.start(), m.end()))

    _collect_spans(_PRE_RE, html)
    _collect_spans(_CODE_RE, html)
    _collect_spans(_KB_APX_RE, html)
    _collect_spans(_ATTR_RE, html)
    # 排序 + 合并（防止重叠时误判）
    skip_spans.sort()
    merged: list[tuple[int, int]] = []
    for s, e in skip_spans:
        if merged and s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))
    skip_spans = merged

    def _in_skip(pos: int) -> bool:
        # 二分查找：pos 落在任一 skip span 内则跳过
        lo, hi = 0, len(skip_spans) - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            s, e = skip_spans[mid]
            if pos < s:
                hi = mid - 1
            elif pos > e:
                lo = mid + 1
            else:
                return True
        return False

    # 3) 在原始 HTML 上扫 ID 正则；命中 allowlist 且不在 skip span 内则插入 cite-mark
    citation_index: dict[str, int] = {}
    out: list[str] = []
    last = 0
    counter = 0
    for m in _ID_PATTERN.finditer(html):
        if _in_skip(m.start()):
            continue
        cid = m.group(1)
        if cid not in allow:
            continue
        if cid not in citation_index:
            counter += 1
            citation_index[cid] = counter
        n = citation_index[cid]
        # 保留原文（包括原 ID），仅在 ID 之后追加 cite-mark 上标
        out.append(html[last : m.end()])
        out.append(
            f'<sup><a href="#" class="cite-mark" '
            f'data-cite-id="{cid}" data-cite-idx="{n}">{n}</a></sup>'
        )
        last = m.end()
    out.append(html[last:])
    return "".join(out), citation_index


# ── 附录：知识库引用清单 HTML 生成 ───────────────────────
_DIM_ORDER = [
    "教学目标", "教学内容", "教学模型", "教学方法", "教学组织", "教学评价",
    "cross_subject",
]
_DIM_LABEL = {
    "教学目标": "教学目标",
    "教学内容": "教学内容",
    "教学模型": "教学模型",
    "教学方法": "教学方法",
    "教学组织": "教学组织",
    "教学评价": "教学评价",
    "cross_subject": "跨学科迁移",
}


def _build_appendix_html(refs_by_dim: dict[str, list[dict[str, Any]]]) -> str:
    """把 refs_by_dim 拼成结构化 HTML 片段（按 6 维 + 跨学科分组）。"""
    if not refs_by_dim:
        return ""

    # 总条数
    total = sum(len(refs) for refs in refs_by_dim.values())
    if total == 0:
        return ""

    blocks: list[str] = []
    blocks.append('<section class="kb-appendix" style="margin-top:32px; padding:20px 24px; border:1px solid #d1d9e0; border-radius:12px; background:linear-gradient(135deg,#f7fafc 0%,#eef2f7 100%);">')
    blocks.append('<h2 style="font-size:1.4em; font-weight:700; color:#1a365d; margin:0 0 8px 0; border-bottom:2px solid #cbd5e0; padding-bottom:8px;">📚 附录：知识库引用清单</h2>')
    blocks.append(f'<p style="color:#4a5568; font-size:0.9em; margin:0 0 16px 0;">本教案引用知识库 <strong>{total}</strong> 条参考资料（含案例 / 反例 / 改进建议 / 跨学科迁移），按 6 维度 + 跨学科矩阵分组如下：</p>')

    for dim_key in _DIM_ORDER:
        if dim_key not in refs_by_dim:
            continue
        refs = refs_by_dim[dim_key]
        if not refs:
            continue
        # 跨学科矩阵单独标记
        if dim_key == "cross_subject":
            heading = '<h3 style="font-size:1.1em; color:#2c5282; margin:16px 0 8px 0;">🌐 跨学科迁移</h3>'
        else:
            heading = f'<h3 style="font-size:1.1em; color:#2c5282; margin:16px 0 8px 0;">{_DIM_LABEL[dim_key]}</h3>'
        blocks.append(heading)
        blocks.append('<ul style="list-style:none; padding-left:0; margin:0;">')
        for r in refs:
            rid = r.get("id", "?")
            content = r.get("content", "")
            md = r.get("metadata", {}) or {}
            level = md.get("level", "")
            doc_type = md.get("doc_type", "")
            # 跨学科条目 meta 不同
            pair = md.get("pair", "")
            weight = md.get("weight", "")
            case_id = md.get("case_id", "")
            school = md.get("school", "")

            # 拼 meta 标签
            tags: list[str] = []
            if level:
                tags.append(f'<span style="display:inline-block; background:#48bb78; color:white; padding:2px 8px; border-radius:4px; font-size:0.75em; margin-right:4px;">{level}</span>')
            if doc_type:
                tags.append(f'<span style="display:inline-block; background:#4299e1; color:white; padding:2px 8px; border-radius:4px; font-size:0.75em; margin-right:4px;">{doc_type}</span>')
            if case_id:
                tags.append(f'<span style="display:inline-block; background:#ed8936; color:white; padding:2px 8px; border-radius:4px; font-size:0.75em; margin-right:4px;">{case_id}</span>')
            if school:
                tags.append(f'<span style="display:inline-block; background:#a0aec0; color:white; padding:2px 8px; border-radius:4px; font-size:0.75em; margin-right:4px;">{school}</span>')
            if pair:
                tags.append(f'<span style="display:inline-block; background:#9f7aea; color:white; padding:2px 8px; border-radius:4px; font-size:0.75em; margin-right:4px;">{pair}</span>')
            if weight:
                tags.append(f'<span style="display:inline-block; background:#f6ad55; color:white; padding:2px 8px; border-radius:4px; font-size:0.75em; margin-right:4px;">权重 {weight}</span>')

            tags_html = " ".join(tags)
            content_short = content[:160] + ("…" if len(content) > 160 else "")
            blocks.append(
                f'<li style="margin-bottom:8px; padding:8px 12px; background:white; border-radius:6px; border-left:3px solid #4299e1;">'
                f'<code style="background:#edf2f7; padding:1px 6px; border-radius:3px; font-size:0.85em; color:#2d3748;">{rid}</code> '
                f'{tags_html}'
                f'<div style="color:#4a5568; font-size:0.9em; margin-top:4px;">{content_short}</div>'
                f'</li>'
            )
        blocks.append('</ul>')

    blocks.append('</section>')
    return "\n".join(blocks)


def _r2dict(r: SearchResult) -> dict[str, Any]:
    return {
        "id": r.id,
        "content": r.content,
        "score": r.score,
        "metadata": dict(r.metadata),
    }


def make_draft(llm: LLMProvider) -> Callable[[LessonState], dict[str, Any]]:
    def _node(state: LessonState) -> dict[str, Any]:
        user = DRAFT_USER.format(
            course_name=state.get("course_name", ""),
            hours=state.get("hours", "32"),
            desc=state.get("desc", ""),
            syllabus_text=state.get("syllabus_text", "")[:2000],
            context_refs=_format_context(state.get("context_refs", [])),
        )
        result: DraftLLMResult = llm.invoke_json(  # type: ignore[assignment]
            system=DRAFT_SYSTEM, user=user, schema=DraftLLMResult, max_tokens=6000
        )
        return {
            "draft_html": result.html,
            "draft_modules": [m.model_dump() for m in result.modules],
            "design_rationale": result.design_rationale,
            "cycle_index": 0,
        }

    return _node


def make_audit(llm: LLMProvider, hybrid: HybridRetriever) -> Callable[[LessonState], dict[str, Any]]:
    """self_audit 节点：使用 hybrid.search_for_audit 路由检索。"""

    def _node(state: LessonState) -> dict[str, Any]:
        cycle_idx = (state.get("cycle_index", 0) or 0) + 1
        # 把历史 refs_by_dim 转回 SearchResult（取最后一条 history）
        audit_history = state.get("audit_history", [])
        # 检索：按 failed_dims 路由，failed 维度 3 条 / passed 1 条
        refs_by_dim = hybrid.search_for_audit(
            draft_html=state.get("draft_html", ""),
            failed_dims=state.get("failed_dims") or [],
            audit_history=audit_history,
        )
        # 拼成 markdown
        six_dim_text = _format_six_dim_refs(
            refs_by_dim, failed_dims=state.get("failed_dims")
        )

        user = AUDIT_USER.format(
            cycle_index=cycle_idx,
            draft_html=state.get("draft_html", "")[:4000],
            audit_history=json.dumps(audit_history[-3:], ensure_ascii=False)[:1500],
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
        history = list(audit_history)
        history.append(cycle.model_dump())
        outcome = "pass" if cycle.overall_pass else "fail"
        workflow_cycles_total.labels(node="self_audit", outcome=outcome).inc()
        return {
            "audit_history": history,
            "cycle_index": cycle_idx,
            "failed_dims": result.failed,
            "suggestion": result.suggestion,
            "refs_by_dim": {k: [_r2dict(r) for r in v] for k, v in refs_by_dim.items()},
        }

    return _node


def make_revise(llm: LLMProvider, hybrid: HybridRetriever) -> Callable[[LessonState], dict[str, Any]]:
    """revise 节点：复用 audit 的 6 维 refs，focus 在 failed_dims。"""

    def _node(state: LessonState) -> dict[str, Any]:
        # 如果 state 里有上一轮 audit 留下的 refs_by_dim，直接复用
        raw = state.get("refs_by_dim") or {}
        refs_by_dim: dict[str, list[SearchResult]] = {}
        for dim, items in raw.items():
            refs_by_dim[dim] = [
                SearchResult(
                    id=it.get("id", ""),
                    content=it.get("content", ""),
                    score=float(it.get("score", 0.0)),
                    metadata=dict(it.get("metadata", {})),
                )
                for it in items
            ]

        # 没有就重新检索
        if not refs_by_dim or not refs_by_dim.get("教学目标"):
            refs_by_dim = hybrid.search_for_audit(
                draft_html=state.get("draft_html", ""),
                failed_dims=state.get("failed_dims") or [],
                audit_history=state.get("audit_history", []),
            )

        six_dim_text = _format_six_dim_refs(
            refs_by_dim, failed_dims=state.get("failed_dims")
        )
        cross_text = _format_cross_subject_refs(
            refs_by_dim.get(CROSS_SUBJECT_COLL, [])
        )

        user = REVISE_USER.format(
            draft_html=state.get("draft_html", "")[:4000],
            failed_dims="、".join(state.get("failed_dims", [])),
            suggestion=state.get("suggestion", ""),
            six_dim_refs=six_dim_text,
            cross_subject_refs=cross_text,
        )
        result: DraftLLMResult = llm.invoke_json(  # type: ignore[assignment]
            system=REVISE_SYSTEM, user=user, schema=DraftLLMResult, max_tokens=8000
        )
        workflow_cycles_total.labels(node="revise", outcome="ok").inc()
        return {
            "draft_html": result.html,
            "design_rationale": result.design_rationale,
            "refs_by_dim": {k: [_r2dict(r) for r in v] for k, v in refs_by_dim.items()},
        }

    return _node


def make_finalize() -> Callable[[LessonState], dict[str, Any]]:
    def _node(state: LessonState) -> dict[str, Any]:
        settings = get_settings()
        # 收集所有 refs（优先 refs_by_dim，回退 context_refs）
        refs_by_dim = state.get("refs_by_dim") or {}
        if not refs_by_dim:
            ctx_refs = state.get("context_refs") or []
            if ctx_refs:
                refs_by_dim = {"legacy": ctx_refs}
        # 把 case_refs 从 refs_by_dim 拼出来（按维度 + 跨学科）
        case_refs: list[dict[str, Any]] = []
        for dim_key, refs in refs_by_dim.items():
            for r in refs:
                md = dict(r.get("metadata") or {})
                raw_content = r.get("content", "")
                case_refs.append({
                    "id": r.get("id", ""),
                    "name": r.get("id", ""),
                    "category": dim_key,
                    "level": md.get("level", ""),
                    "doc_type": md.get("doc_type", ""),
                    "award": md.get("case_id", "") or md.get("pair", ""),
                    # 弹窗用的扩展字段（与 CaseRef schema 对齐）
                    "caseId": md.get("case_id", ""),
                    "pair": md.get("pair", ""),
                    "weight": float(md.get("weight") or 0.0),
                    "school": md.get("school", ""),
                    "content": raw_content[:300],
                    "contentFull": raw_content,
                    "points": [],
                    "score": float(r.get("score", 0.0)),
                })
        # rag_options：跨学科权重（mock 模式硬编码，保持与原 app.py 一致）
        rag_options: dict[str, Any] = {
            "enhanced": True,
            "crossSubjectWeights": {
                "历史→政治学": 0.9,
                "物理→工程": 0.85,
                "化学→生物": 0.7,
                "计算机→信管": 0.8,
            },
            "maxAuditCycles": settings.max_audit_cycles,
        }
        # 终态拼接：剥 → 注入内联上标 → 追加标准附录
        appendix = _build_appendix_html(refs_by_dim)
        base_html = state.get("draft_html", "") or state.get("final_html", "")
        # 1) 总是先剥掉 LLM 自己写的 kb-appendix 段（可能内容陈旧），稍后统一追加
        body = re.sub(
            r'<section\s+class="kb-appendix"[^>]*>.*?</section>',
            "",
            base_html,
            flags=re.IGNORECASE | re.DOTALL,
        )
        # 2) 在正文里插入内联引用上标（allowlist = case_refs ∖ cross_subject ∖ mat-）
        modified_body, citation_index = inject_inline_citations(body, case_refs)
        # 3) 追加我们的标准附录
        final_html = modified_body + ("\n" + appendix if appendix else "")
        return {
            "final_html": final_html,
            "case_refs": case_refs,
            "rag_options": rag_options,
            "citation_index": citation_index,  # 可观测/调试用
        }

    return _node


def route_after_audit(state: LessonState, max_cycles: int) -> str:
    """条件边：failed 为空 或 达到 max_cycles → finalize；否则 revise。"""
    if not state.get("failed_dims") or state.get("cycle_index", 0) >= max_cycles:
        return "finalize"
    return "revise"


__all__ = [
    "make_retrieve",
    "make_draft",
    "make_audit",
    "make_revise",
    "make_finalize",
    "route_after_audit",
    "AppError",
    "ErrorCode",
    "Retriever",
]
