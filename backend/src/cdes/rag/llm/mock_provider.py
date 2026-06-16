"""Mock LLM Provider：用于测试和默认 mock 模式。

按 cycle_index 阶段返回不同结果，模拟原 app.py 的三轮审核语义。
"""

from __future__ import annotations

import json
import re
from typing import Any

from pydantic import BaseModel

from cdes.rag.llm.provider import LLMProvider

ALL_DIMS = ["教学目标", "教学内容", "教学模型", "教学方法", "教学组织", "教学评价"]


def _strip_json_fence(s: str) -> str:
    s = s.strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s, flags=re.MULTILINE)
    return s.strip()


class MockProvider(LLMProvider):
    """本地 mock：所有节点返回可预测结构化数据。"""

    name = "mock"

    def __init__(self, *, draft_template: str | None = None) -> None:
        self._draft_template = draft_template

    def invoke(
        self,
        *,
        system: str,
        user: str,
        max_tokens: int = 2048,
        temperature: float | None = None,
    ) -> str:
        # 简易模板渲染（draft 节点调用）
        if "courseName" in user or "course_name" in user or "课程" in user:
            return self._mock_draft_html()
        return "Mock LLM response."

    def invoke_json(
        self,
        *,
        system: str,
        user: str,
        schema: type[BaseModel],
        max_tokens: int = 1024,
        temperature: float | None = None,
    ) -> BaseModel:
        # 探测：audit 节点会传 AuditLLMResult
        if schema.__name__ == "AuditLLMResult":
            cycle = self._extract_cycle(user)
            return self._mock_audit(cycle)
        if schema.__name__ == "DraftLLMResult":
            return self._mock_draft()
        if schema.__name__ == "SixDimResp":
            return self._mock_diagnosis()
        # 未知 schema：返回空实例
        return schema()

    # ── 内部 ──────────────────────────────────
    @staticmethod
    def _extract_cycle(user: str) -> int:
        m = re.search(r"cycle[_\s]*[:=]?\s*(\d+)", user, re.IGNORECASE)
        return int(m.group(1)) if m else 1

    def _mock_audit(self, cycle: int) -> BaseModel:
        # 与原 app.py:128-152 行为一致：3 轮逐步收敛
        from cdes.schemas.lesson import AuditLLMResult

        if cycle <= 1:
            return AuditLLMResult(
                passed=["教学内容", "教学组织"],
                failed=["教学目标", "教学模型", "教学方法", "教学评价"],
                suggestion="教学目标C级, 教学方法待改进 → 触发修改",
                overall_pass=False,
            )
        if cycle == 2:
            return AuditLLMResult(
                passed=["教学内容", "教学评价", "教学组织"],
                failed=["教学目标", "教学模型"],
                suggestion="教学内容/评价通过, 教学模型需细化 → 再次修改",
                overall_pass=False,
            )
        return AuditLLMResult(
            passed=ALL_DIMS,
            failed=[],
            suggestion="全部维度达标 ✅ 审核通过",
            overall_pass=True,
        )

    def _mock_draft(self) -> BaseModel:
        from cdes.schemas.lesson import DraftLLMResult

        html = self._mock_draft_html()
        return DraftLLMResult(
            html=html,
            design_rationale="基于BOPPPS+PBL混合模型，融合跨学科迁移权重（mock 模式）",
            modules=[
                {
                    "moduleId": "module-1",
                    "title": "课程导入",
                    "phase": "导入",
                    "duration": "15min",
                    "html": "<h4>📖 课程导入 (15min)</h4><p>设计理由：激发认知冲突。</p>",
                    "designRationale": "基于BOPPPS bridge-in环节激发学生兴趣。",
                    "caseSupport": "mock 模式案例支撑",
                    "suggestions": ["补充学情数据作为导入依据"],
                    "riskTips": ["导入问题需要避免停留在表层兴趣"],
                },
                {
                    "moduleId": "module-2",
                    "title": "新知讲授",
                    "phase": "新知讲授",
                    "duration": "45min",
                    "html": "<h4>🧠 新知讲授 (45min)</h4><p>设计理由：匹配布鲁姆高阶目标。</p>",
                    "designRationale": "通过案例分析和小组研讨支撑应用/分析层级。",
                    "caseSupport": "mock 模式案例支撑",
                    "suggestions": ["明确关键概念与活动任务的对应关系"],
                    "riskTips": ["讲授比例过高会削弱PBL探究"],
                },
                {
                    "moduleId": "module-3",
                    "title": "合作探究与成果展示",
                    "phase": "合作探究",
                    "duration": "30min",
                    "html": "<h4>💡 合作探究 & 成果展示 (30min)</h4><p>设计理由：形成性评价嵌入量规。</p>",
                    "designRationale": "通过同伴互评和展示形成过程性证据。",
                    "caseSupport": "mock 模式案例支撑",
                    "suggestions": ["细化展示评价量规"],
                    "riskTips": ["展示环节需要控制时间并保留反馈证据"],
                },
            ],
        )

    def _mock_diagnosis(self) -> BaseModel:
        from cdes.schemas.diagnosis import DimensionOut, SixDimResp

        dimensions = [
            DimensionOut(
                name=dim,
                level="A" if i % 2 == 0 else "B+",
                reason=f"{dim}结构完整，已覆盖核心教学设计要点",
                case="mock 模式案例支撑",
                suggestions=[f"继续细化{dim}的证据链和评价标准"],
                riskTips=[f"{dim}仍需结合真实课堂数据复核"],
            )
            for i, dim in enumerate(ALL_DIMS)
        ]
        return SixDimResp(success=True, dimensions=dimensions)

    def _mock_draft_html(self) -> str:
        if self._draft_template:
            return self._draft_template
        return """<div class="space-y-4">
<div class="border-l-4 border-indigo-400 pl-4">
<h4 class="font-bold">📖 课程导入 (15min)</h4>
<p>设计理由：基于BOPPPS模型bridge-in环节，结合学生认知冲突激发兴趣。</p>
<p class="text-xs text-gray-400">案例支撑：mock 模式（无真实 LLM）</p>
</div>
<div class="border-l-4 border-indigo-400 pl-4">
<h4 class="font-bold">🧠 新知讲授 (45min) - 项目式学习</h4>
<p>设计理由：匹配布鲁姆"应用/分析"层级，使用案例分析+小组研讨。</p>
</div>
<div class="border-l-4 border-indigo-400 pl-4">
<h4 class="font-bold">💡 合作探究 & 成果展示 (30min)</h4>
<p>设计理由：支架式教学，学生互评。形成性评价嵌入量规。</p>
</div>
</div>"""


def _json_or_text(s: str) -> dict[str, Any] | str:
    s = _strip_json_fence(s)
    try:
        return json.loads(s)
    except Exception:
        return s
