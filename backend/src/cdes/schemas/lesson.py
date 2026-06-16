"""教案相关 Pydantic Schema。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class GenerateLessonReq(BaseModel):
    """POST /api/lesson/generate 请求体。

    字段名与前端 JS 字面量保持一致（驼峰），不要改！
    """

    courseName: str = Field(min_length=1, max_length=200)
    hours: str | int = "32"
    desc: str = ""
    syllabusText: str = ""

    model_config = ConfigDict(extra="ignore")


class CaseRef(BaseModel):
    """知识库引用条目。前端可基于此渲染"附录"卡片列表。"""

    # 兼容性字段（保留旧名以免前端破坏）
    name: str = ""
    award: str = ""
    points: list[str] = Field(default_factory=list)
    # 扩展字段
    id: str = ""
    category: str = ""  # 6 维名 或 "跨学科矩阵"
    level: str = ""  # A/A-/B/B+/.../rubric
    doc_type: str = ""  # rubric / case / counter_example / improvement
    content: str = ""  # 摘要（300 字符以内）
    score: float = 0.0  # RRF 分数
    # 内联引用弹窗用的扩展字段（v2 — 全文 content + 跨学科元数据）
    contentFull: str = ""  # 不截断的完整正文，弹窗用
    school: str = ""  # 元数据中的 school（北师大 / 清华 等）
    caseId: str = ""  # 元数据中的 case_id（与 award 拆开）
    pair: str = ""  # 跨学科条目的 pair（如"历史→政治学"）
    weight: float = 0.0  # 跨学科条目的 weight


class RagOptions(BaseModel):
    enhanced: bool = True
    crossSubjectWeights: dict[str, float] = Field(default_factory=dict)


class ModuleRationale(BaseModel):
    moduleId: str = ""
    title: str = ""
    phase: str = ""
    duration: str = ""
    designRationale: str = ""
    evidenceRefs: list[CaseRef] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    benchmarkCase: CaseRef | None = None
    riskTips: list[str] = Field(default_factory=list)
    auditSuggestion: str = ""


class LessonModule(BaseModel):
    moduleId: str = ""
    title: str = ""
    phase: str = ""
    duration: str = ""
    html: str = ""
    designRationale: str = ""
    caseSupport: str = ""
    evidenceRefs: list[CaseRef] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    benchmarkCase: CaseRef | None = None
    riskTips: list[str] = Field(default_factory=list)
    auditSuggestion: str = ""


class LessonOut(BaseModel):
    html: str
    courseName: str
    hours: str | int
    designRationale: str = ""
    caseRefs: list[CaseRef] = Field(default_factory=list)
    evidenceRefs: list[CaseRef] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    benchmarkCase: CaseRef | None = None
    riskTips: list[str] = Field(default_factory=list)
    moduleRationales: list[ModuleRationale] = Field(default_factory=list)
    modules: list[LessonModule] = Field(default_factory=list)
    lessonId: str | None = None


class AuditCycle(BaseModel):
    cycle: int
    passed: list[str] = Field(default_factory=list)
    failed: list[str] = Field(default_factory=list)
    suggestion: str = ""
    overall_pass: bool = False


class GenerateLessonResp(BaseModel):
    """POST /api/lesson/generate 响应体。"""

    success: bool = True
    lesson: LessonOut
    auditCycles: list[AuditCycle]
    ragOptions: RagOptions
    lessonId: str | None = None
    request_id: str | None = None


class GetLessonResp(BaseModel):
    success: bool = True
    lesson: LessonOut
    publicId: str
    createdAt: str


# ── 内部 LangGraph 状态结构（API 不可见）────────────────────
class AuditLLMResult(BaseModel):
    """self_audit 节点 LLM 结构化输出。"""

    passed: list[str] = Field(default_factory=list)
    failed: list[str] = Field(default_factory=list)
    suggestion: str = ""
    overall_pass: bool = False
    rationale: str = ""


class DraftLLMResult(BaseModel):
    """draft_lesson / revise 节点 LLM 结构化输出。"""

    html: str
    design_rationale: str = ""
    modules: list[LessonModule] = Field(default_factory=list)


class LessonStatus(str):
    """预留：lesson 状态枚举占位。"""

    pass


__all__ = [
    "GenerateLessonReq",
    "GenerateLessonResp",
    "GetLessonResp",
    "LessonOut",
    "LessonModule",
    "ModuleRationale",
    "AuditCycle",
    "CaseRef",
    "RagOptions",
    "AuditLLMResult",
    "DraftLLMResult",
    "Literal",
]
