"""LangGraph stream delta → SSE event 列表（纯函数，便于单测）。"""

from __future__ import annotations

import json

EVT_PHASE = "phase"
EVT_AUDIT = "audit"
EVT_DONE = "done"
EVT_ERROR = "error"

# Chat 流式额外事件
EVT_REFERENCES = "references"  # 一次性返回 KB refs 列表（在 token 之前）
EVT_TOKEN = "token"            # 增量文本 chunk（模拟 LLM 流式打字）


def delta_to_events(delta):
    evts = []
    for node_name, payload in delta.items():
        if node_name == "retrieve_context":
            evts.append({"event": EVT_PHASE, "data": {"phase": "retrieve", "message": "正在检索教学素材…"}})
        elif node_name == "draft_lesson":
            evts.append({"event": EVT_PHASE, "data": {"phase": "draft", "message": "正在起草教案…"}})
        elif node_name == "self_audit":
            history = payload.get("audit_history") or []
            if history:
                evts.append({"event": EVT_AUDIT, "data": history[-1]})
        elif node_name == "revise":
            evts.append({"event": EVT_PHASE, "data": {"phase": "revise", "message": "正在根据审核意见修订…"}})
        elif node_name == "finalize":
            evts.append({"event": EVT_PHASE, "data": {"phase": "finalize", "message": "整理教案与附录…"}})
    return evts


def format_sse(event, data):
    payload = json.dumps(data, ensure_ascii=False)
    return f"event: {event}\ndata: {payload}\n\n".encode("utf-8")