"""Query Expander：用 LLM 把'课程名+描述+失败维度'扩写成 3-5 个检索 query。

目的：弥补单 query 召回不足。
例如输入 failed_dims=['教学目标','教学评价'] + draft_html 摘要：
  → 输出:
     "教学目标三维可测动词 布鲁姆层级"
     "毕业要求指标点对应"
     "形成性评价 终结性评价 量规 rubric"
     "评价覆盖度 高阶认知层级"

温度 0.7 保留多样性；失败时降级到规则补全（用失败维度名直接当 query）。
"""

from __future__ import annotations

import json
import re
from typing import Any

from cdes.core.logging import get_logger
from cdes.rag.llm.provider import LLMProvider
from cdes.vectorstore.base import SearchResult

log = get_logger("rag.query_expander")

EXPAND_SYSTEM = """你是 CDES-Agent 检索专家。把用户输入（教案摘要 + 失败维度）扩写成 3-5 个中文检索短语，用于从向量库召回相关评估标准 / 案例 / 反例。

要求：
1. 短句形式，10-20 字 / 条
2. 包含同义词、近义词、上位概念
3. 覆盖失败维度的主要检查点
4. 输出 JSON: {"queries": ["query1", "query2", ...]}
5. 不要解释，不要前缀，直接输出 JSON"""

EXPAND_USER = """教案摘要：
{draft_snippet}

失败维度：{failed_dims}

历史评估重点：{history_hint}

请输出 3-5 个检索短语的 JSON。"""


class QueryExpander:
    """LLM 驱动的检索 query 补全器。"""

    def __init__(self, llm: LLMProvider, max_queries: int = 5) -> None:
        self._llm = llm
        self._max = max_queries

    def expand(
        self,
        draft_html: str = "",
        failed_dims: list[str] | None = None,
        audit_history: list[dict[str, Any]] | None = None,
    ) -> list[str]:
        """返回 3-5 个检索 query（去重，去空）。"""
        failed_dims = failed_dims or []
        audit_history = audit_history or []

        # 兜底：失败维度名直接当 query
        fallback = list(failed_dims) if failed_dims else ["教学设计"]
        if not fallback:
            fallback = ["教学设计"]

        # 1) 提取 draft 摘要（剥 HTML，取前 500 字）
        snippet = _strip_html(draft_html)[:500]
        history_hint = _extract_history_hint(audit_history)

        # 2) LLM 扩写
        try:
            from cdes.rag.llm.factory import _extract_json  # type: ignore[attr-defined]
        except ImportError:
            _extract_json = None

        user = EXPAND_USER.format(
            draft_snippet=snippet or "（无）",
            failed_dims="、".join(failed_dims) or "（无）",
            history_hint=history_hint or "（无）",
        )
        try:
            text = self._llm.invoke(
                system=EXPAND_SYSTEM,
                user=user,
                max_tokens=400,
                temperature=0.7,
            )
            queries = _parse_queries(text, max_n=self._max)
            if queries:
                # 合并兜底 + LLM 输出（去重保序）
                seen: set[str] = set()
                merged: list[str] = []
                for q in fallback + queries:
                    q = q.strip()
                    if q and q not in seen:
                        seen.add(q)
                        merged.append(q)
                return merged[: self._max + 2]
        except Exception as exc:  # pragma: no cover
            log.warning("query_expander.llm_failed", error=str(exc))

        return fallback

    def expand_for_draft(self, course_name: str, desc: str) -> list[str]:
        """draft 节点用：从课程名+描述扩写。"""
        cn = (course_name or "").strip()
        d = (desc or "").strip()
        if not cn and not d:
            return ["教学设计", "BOPPPS 模型", "课程导入"]
        fallback = [cn] if cn else ["教学设计"]
        try:
            text = self._llm.invoke(
                system=EXPAND_SYSTEM,
                user=f"课程名：{cn}\n描述：{d}\n请输出 3-5 个检索短语。",
                max_tokens=300,
                temperature=0.7,
            )
            queries = _parse_queries(text, max_n=4)
            if queries:
                seen: set[str] = set()
                merged: list[str] = []
                for q in fallback + queries:
                    q = q.strip()
                    if q and q not in seen:
                        seen.add(q)
                        merged.append(q)
                return merged[:6]
        except Exception:
            pass
        return fallback


# ── helpers ──────────────────────────────────────────────
def _strip_html(s: str) -> str:
    if not s:
        return ""
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def _extract_history_hint(history: list[dict[str, Any]]) -> str:
    """从历史 audit 里提取最近一轮的 suggestion 当 hint。"""
    if not history:
        return ""
    last = history[-1] if isinstance(history[-1], dict) else {}
    suggestion = (last.get("suggestion") or "").strip()
    return suggestion[:200]


def _parse_queries(text: str, max_n: int) -> list[str]:
    """从 LLM 输出中提取 query 列表。容忍多种格式。"""
    if not text:
        return []
    # 尝试 JSON
    m = re.search(r"\{[^{}]*\"queries\"[^{}]*\[.*?\][^{}]*\}", text, re.S)
    if m:
        try:
            data = json.loads(m.group(0))
            qs = data.get("queries", [])
            if isinstance(qs, list):
                return [str(x) for x in qs if x][:max_n]
        except Exception:
            pass
    # 兜底：按行切，取非空行
    lines = [ln.strip().lstrip("0123456789.-•• ").strip() for ln in text.splitlines()]
    return [ln for ln in lines if 2 <= len(ln) <= 60][:max_n]


__all__ = ["QueryExpander", "SearchResult"]


# 避免循环 import：上面已经导入了
_ = SearchResult
