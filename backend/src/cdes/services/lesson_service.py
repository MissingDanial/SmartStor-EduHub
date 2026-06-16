"""LessonService：调用 LangGraph 生成教案。

默认走 HybridRetriever（6 维路由 + query 补全 + RRF 融合）。
如需回退到旧版 KeywordRetriever，构造时显式传 retriever=KeywordRetriever(...)。
"""

from __future__ import annotations

import re

from cdes.core.logging import get_logger
from cdes.rag.graph import build_graph
from cdes.rag.llm.factory import get_llm_provider
from cdes.rag.retriever import Retriever
from cdes.rag.state import LessonState
from cdes.repositories.lesson_repo import LessonRepository
from cdes.schemas.lesson import (
    AuditCycle,
    CaseRef,
    GenerateLessonReq,
    GenerateLessonResp,
    LessonModule,
    LessonOut,
    ModuleRationale,
    RagOptions,
)

log = get_logger("lesson.service")

_HEADING_RE = re.compile(
    r"<h[1-6][^>]*>(?P<title>.*?)</h[1-6]>",
    re.IGNORECASE | re.DOTALL,
)
_TAG_RE = re.compile(r"<[^>]+>")
_DURATION_RE = re.compile(
    r"\((?P<duration>\d+\s*(?:min|分钟|课时|h))\)",
    re.IGNORECASE,
)
_RATIONALE_RE = re.compile(r"设计理由[：:]\s*(?P<text>[^<\n]+)")
_CASE_RE = re.compile(r"(?:案例支撑|参考案例|跨学科迁移)[：:]\s*(?P<text>[^<\n]+)")


def _strip_tags(value: str) -> str:
    return _TAG_RE.sub("", value).strip()


def _phase_from_title(title: str, index: int) -> str:
    if "导入" in title:
        return "导入"
    if "讲授" in title or "新知" in title:
        return "新知讲授"
    if "探究" in title or "展示" in title or "合作" in title:
        return "合作探究"
    return f"模块{index}"


def _extract_modules(
    html: str,
    case_refs: list[CaseRef],
    audit_cycles: list[AuditCycle],
) -> list[LessonModule]:
    headings = list(_HEADING_RE.finditer(html))
    audit_suggestion = audit_cycles[-1].suggestion if audit_cycles else ""
    modules: list[LessonModule] = []

    if not headings:
        return [
            LessonModule(
                moduleId="module-1",
                title="整体教案",
                phase="整体",
                html=html,
                designRationale="基于整体教案内容生成",
                evidenceRefs=case_refs[:3],
                benchmarkCase=case_refs[0] if case_refs else None,
                auditSuggestion=audit_suggestion,
            )
        ]

    for idx, match in enumerate(headings, start=1):
        start = match.start()
        end = headings[idx].start() if idx < len(headings) else len(html)
        block_html = html[start:end]
        title = _strip_tags(match.group("title"))
        duration_match = _DURATION_RE.search(title)
        rationale_match = _RATIONALE_RE.search(_strip_tags(block_html))
        case_match = _CASE_RE.search(_strip_tags(block_html))
        module_refs = case_refs[:3]
        modules.append(
            LessonModule(
                moduleId=f"module-{idx}",
                title=title,
                phase=_phase_from_title(title, idx),
                duration=duration_match.group("duration") if duration_match else "",
                html=block_html,
                designRationale=(
                    rationale_match.group("text").strip()
                    if rationale_match
                    else "围绕本环节教学目标组织活动与评价证据。"
                ),
                caseSupport=case_match.group("text").strip() if case_match else "",
                evidenceRefs=module_refs,
                suggestions=[audit_suggestion] if audit_suggestion else [],
                benchmarkCase=module_refs[0] if module_refs else None,
                riskTips=["需结合真实课堂数据复核该环节目标达成度"],
                auditSuggestion=audit_suggestion,
            )
        )
    return modules


def _hydrate_structured_modules(
    raw_modules: list[dict],
    case_refs: list[CaseRef],
    audit_cycles: list[AuditCycle],
) -> list[LessonModule]:
    audit_suggestion = audit_cycles[-1].suggestion if audit_cycles else ""
    modules: list[LessonModule] = []
    for idx, raw in enumerate(raw_modules, start=1):
        module = LessonModule.model_validate(raw)
        if not module.moduleId:
            module.moduleId = f"module-{idx}"
        if not module.phase:
            module.phase = _phase_from_title(module.title, idx)
        if not module.evidenceRefs:
            module.evidenceRefs = case_refs[:3]
        if module.benchmarkCase is None and module.evidenceRefs:
            module.benchmarkCase = module.evidenceRefs[0]
        if not module.suggestions and audit_suggestion:
            module.suggestions = [audit_suggestion]
        if not module.riskTips:
            module.riskTips = ["需结合真实课堂数据复核该环节目标达成度"]
        if not module.auditSuggestion:
            module.auditSuggestion = audit_suggestion
        modules.append(module)
    return modules


def _module_rationales(modules: list[LessonModule]) -> list[ModuleRationale]:
    return [
        ModuleRationale(
            moduleId=m.moduleId,
            title=m.title,
            phase=m.phase,
            duration=m.duration,
            designRationale=m.designRationale,
            evidenceRefs=m.evidenceRefs,
            suggestions=m.suggestions,
            benchmarkCase=m.benchmarkCase,
            riskTips=m.riskTips,
            auditSuggestion=m.auditSuggestion,
        )
        for m in modules
    ]


def _lesson_suggestions(audit_cycles: list[AuditCycle]) -> list[str]:
    return [c.suggestion for c in audit_cycles if c.suggestion]


class LessonService:
    def __init__(self, db, llm=None, retriever: Retriever | None = None) -> None:
        self.db = db
        self.repo = LessonRepository(db)
        self.llm = llm or get_llm_provider()
        self.retriever = retriever  # None → 走 hybrid

    def _ensure_retriever(self) -> Retriever:
        if self.retriever is not None:
            return self.retriever
        from cdes.rag.hybrid_retriever import get_hybrid_retriever

        self.retriever = get_hybrid_retriever()
        return self.retriever

    def generate(self, req: GenerateLessonReq) -> GenerateLessonResp:
        rag = self._ensure_retriever()
        graph = build_graph(self.llm, rag)
        initial: LessonState = {
            "course_name": req.courseName,
            "hours": str(req.hours),
            "desc": req.desc,
            "syllabus_text": req.syllabusText,
        }
        log.info("lesson.generate.start", course=req.courseName, llm=self.llm.name)
        final_state: LessonState = graph.invoke(initial)  # type: ignore[assignment]
        log.info("lesson.generate.done", cycles=len(final_state.get("audit_history", [])))

        audit_cycles = [AuditCycle(**c) for c in final_state.get("audit_history", [])]
        case_refs = [CaseRef(**c) for c in final_state.get("case_refs", [])]
        html = final_state.get("final_html", "") or final_state.get("draft_html", "")
        raw_modules = final_state.get("draft_modules", [])
        modules = _hydrate_structured_modules(raw_modules, case_refs, audit_cycles)
        if not modules:
            modules = _extract_modules(html, case_refs, audit_cycles)
        benchmark = case_refs[0] if case_refs else None
        lesson_out = LessonOut(
            html=html,
            courseName=req.courseName,
            hours=req.hours,
            designRationale=final_state.get("design_rationale", ""),
            caseRefs=case_refs,
            evidenceRefs=case_refs,
            suggestions=_lesson_suggestions(audit_cycles),
            benchmarkCase=benchmark,
            riskTips=["生成内容需经教师结合本校学情进行最终复核"],
            moduleRationales=_module_rationales(modules),
            modules=modules,
        )
        rag_options = RagOptions(
            enhanced=final_state.get("rag_options", {}).get("enhanced", True),
            crossSubjectWeights=final_state.get("rag_options", {}).get(
                "crossSubjectWeights", {}
            ),
        )

        lesson_id: str | None = None
        try:
            created = self.repo.create(
                course_name=req.courseName,
                hours=str(req.hours),
                desc=req.desc,
                syllabus_text=req.syllabusText,
                html=lesson_out.html,
                design_rationale=lesson_out.designRationale,
                case_refs=[c.model_dump() for c in lesson_out.caseRefs],
                audit_cycles=[c.model_dump() for c in audit_cycles],
                rag_options=rag_options.model_dump(),
            )
            lesson_id = created.public_id
            lesson_out.lessonId = lesson_id
        except Exception as exc:  # pragma: no cover
            log.warning("lesson.repo.persist_failed", error=str(exc))

        return GenerateLessonResp(
            success=True,
            lesson=lesson_out,
            auditCycles=audit_cycles,
            ragOptions=rag_options,
            lessonId=lesson_id,
        )
