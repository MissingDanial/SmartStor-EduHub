"""DiagnosisService：六维诊断。

提供 mock + LLM 两种实现。Mock 保留原 app.py 行为（前端契约稳定）。
LLM 模式根据 settings.llm_provider 自动切换。
"""

from __future__ import annotations

import json

from cdes.core.errors import AppError, ErrorCode
from cdes.core.logging import get_logger
from cdes.rag.llm.factory import get_llm_provider
from cdes.rag.llm.provider import LLMProvider
from cdes.rag.prompts import DIAGNOSIS_SYSTEM, DIAGNOSIS_USER
from cdes.rag.retriever import Retriever, get_default_retriever
from cdes.repositories.diagnosis_repo import DiagnosisRepository
from cdes.schemas.diagnosis import DimensionOut, SixDimReq, SixDimResp

log = get_logger("diagnosis.service")

_MOCK_DIMENSIONS: list[dict] = [
    {
        "name": "教学目标",
        "level": "A (优秀)",
        "reason": "三维目标明确，动词可测，与毕业指标点对应",
        "case": "参考: 华南理工《电路原理》国一案例，目标设定高度匹配学情",
    },
    {
        "name": "教学内容",
        "level": "B+ (良好)",
        "reason": "前沿性体现充分，但思政元素融合略显生硬",
        "case": "对标: 复旦《思政+专业》融合教创赛获奖教案，建议增加学科史叙事",
    },
    {
        "name": "教学模型",
        "level": "A-",
        "reason": "采用BOPPPS结构完整，参与式学习环节充分",
        "case": "引用: BOPPPS模型库(2023版) + 山东大学PBL变式",
    },
    {
        "name": "教学方法",
        "level": "B",
        "reason": "方法多元但互动频率不足布鲁姆高阶",
        "case": "迁移学科: 心理学案例教学法权重0.82，建议增加角色扮演",
    },
    {
        "name": "教学组织",
        "level": "A",
        "reason": "环节衔接清晰，时间规划合理",
        "case": "获奖案例: 浙大《组织行为学》省特等奖课堂节奏设计",
    },
    {
        "name": "教学评价",
        "level": "B+",
        "reason": "形成性评价覆盖，但量规粒度可细化",
        "case": "评价库模板: 高阶量规rubric参考CMU教学设计范例",
    },
]


class DiagnosisService:
    def __init__(
        self,
        db,
        llm: LLMProvider | None = None,
        retriever: Retriever | None = None,
    ) -> None:
        self.db = db
        self.repo = DiagnosisRepository(db)
        self.llm = llm or get_llm_provider()
        self.retriever = retriever

    def _use_mock(self) -> bool:
        return getattr(self.llm, "name", "") == "mock"

    def _ensure_retriever(self) -> Retriever:
        if self.retriever is not None:
            return self.retriever
        try:
            from cdes.rag.hybrid_retriever import get_hybrid_retriever

            self.retriever = get_hybrid_retriever()
        except Exception as exc:
            log.warning("diagnosis.retriever_fallback", error=str(exc))
            self.retriever = get_default_retriever()
        return self.retriever

    def _build_context(self, doc_content: str) -> tuple[str, str]:
        retriever = self._ensure_retriever()
        query = doc_content.strip() or "教学设计 诊断"
        refs: list[dict[str, object]] = []
        weights: dict[str, float] = {}

        try:
            weights = retriever.cross_subject_weights()
        except Exception as exc:
            log.warning("diagnosis.weights_failed", error=str(exc))

        try:
            if hasattr(retriever, "search_for_audit"):
                routed = retriever.search_for_audit(
                    draft_html=doc_content,
                    failed_dims=[],
                    audit_history=[],
                    top_per_passed=1,
                    top_per_failed=1,
                    matrix_top=2,
                )
                for dim_name, items in routed.items():
                    for item in items:
                        refs.append(
                            {
                                "category": dim_name,
                                "id": item.id,
                                "content": item.content,
                                "score": item.score,
                                "metadata": dict(item.metadata),
                            }
                        )
            else:
                refs = retriever.search(query, top_k=6)
        except Exception as exc:
            log.warning("diagnosis.refs_failed", error=str(exc))

        return (
            json.dumps(refs[:8], ensure_ascii=False, indent=2),
            json.dumps(weights, ensure_ascii=False, indent=2),
        )

    def _mock_dimensions(self) -> list[DimensionOut]:
        return [DimensionOut(**d) for d in _MOCK_DIMENSIONS]

    def _llm_dimensions(self, req: SixDimReq) -> list[DimensionOut]:
        context_refs, cross_subject_weights = self._build_context(req.docContent)
        resp = self.llm.invoke_json(
            system=DIAGNOSIS_SYSTEM,
            user=DIAGNOSIS_USER.format(
                doc_content=req.docContent,
                context_refs=context_refs,
                cross_subject_weights=cross_subject_weights,
            ),
            schema=SixDimResp,
            max_tokens=2048,
            temperature=0.2,
        )
        return [DimensionOut.model_validate(item) for item in resp.dimensions]

    def diagnose(self, req: SixDimReq) -> SixDimResp:
        if self._use_mock():
            dimensions = self._mock_dimensions()
        else:
            try:
                dimensions = self._llm_dimensions(req)
            except AppError:
                raise
            except Exception as exc:
                log.error("diagnosis.llm_failed", error=str(exc), exc_info=True)
                raise AppError(
                    ErrorCode.LLM_ERROR,
                    "六维诊断 LLM 调用失败",
                    status_code=502,
                ) from exc

        try:
            created = self.repo.create(
                doc_content=req.docContent,
                dimensions=[d.model_dump() for d in dimensions],
            )
            diagnosis_id = created.public_id
        except Exception as exc:
            log.warning("diagnosis.persist_failed", error=str(exc))
            diagnosis_id = req.diagnosisId

        return SixDimResp(
            success=True,
            dimensions=dimensions,
            diagnosisId=diagnosis_id,
        )
