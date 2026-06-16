"""关键词检索器：兼容原 app.py 行为，可被 LLM 节点调用。"""

from __future__ import annotations

import json
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class Retriever(Protocol):
    def search(self, query: str, top_k: int = 3) -> list[dict[str, Any]]: ...
    def cross_subject_weights(self) -> dict[str, float]: ...


class KeywordRetriever:
    """基于关键词子串匹配的简易检索。"""

    def __init__(self, kb: dict[str, list[dict[str, Any]]]) -> None:
        self._kb = kb

    def search(self, query: str, top_k: int = 3) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for category, items in self._kb.items():
            if not isinstance(items, list):
                continue
            for item in items:
                text = json.dumps(item, ensure_ascii=False)
                if any(kw and kw in text for kw in query.split()):
                    results.append({"category": category, **item})
                    if len(results) >= top_k:
                        return results
        return results

    def cross_subject_weights(self) -> dict[str, float]:
        weights = self._kb.get("迁移权重", {})
        if isinstance(weights, list) and weights:
            # 兜底（list 形式）
            return weights[0] if isinstance(weights[0], dict) else {}
        if isinstance(weights, dict):
            return weights
        return {}


def get_default_retriever() -> Retriever:
    """工厂：从 DB 加载 KB。调用方需在 lifespan 后再调用。"""
    from cdes.db.session import session_scope
    from cdes.rag.knowledge_base import load_kb

    with session_scope() as db:
        kb = load_kb(db)
    return KeywordRetriever(kb)
