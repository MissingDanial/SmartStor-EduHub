"""LangGraph delta → SSE event 工具函数的单元测试。"""

from __future__ import annotations

import json

from cdes.rag.streaming import (
    EVT_AUDIT,
    EVT_DONE,
    EVT_ERROR,
    EVT_PHASE,
    delta_to_events,
    format_sse,
)


def test_draft_emits_phase():
    evts = delta_to_events({"draft_lesson": {"cycle_index": 0, "draft_html": "<p/>"}})
    assert len(evts) == 1
    assert evts[0]["event"] == EVT_PHASE
    assert evts[0]["data"]["phase"] == "draft"
    assert "起草" in evts[0]["data"]["message"]


def test_audit_extracts_last_cycle():
    c1 = {"cycle": 1, "passed": ["a"], "failed": [], "suggestion": "ok", "overall_pass": True}
    c2 = {"cycle": 2, "passed": ["a", "b"], "failed": ["c"], "suggestion": "fix c", "overall_pass": False}
    evts = delta_to_events({"self_audit": {"audit_history": [c1, c2], "cycle_index": 2}})
    assert len(evts) == 1
    assert evts[0]["event"] == EVT_AUDIT
    assert evts[0]["data"] is c2


def test_unknown_node_emits_nothing():
    assert delta_to_events({"foo": {"x": 1}}) == []
    assert delta_to_events({}) == []


def test_revise_and_finalize_and_retrieve():
    e1 = delta_to_events({"revise": {"draft_html": "x"}})
    assert len(e1) == 1 and e1[0]["data"]["phase"] == "revise"

    e2 = delta_to_events({"finalize": {"final_html": "x"}})
    assert len(e2) == 1 and e2[0]["data"]["phase"] == "finalize"

    e3 = delta_to_events({"retrieve_context": {"context_refs": []}})
    assert len(e3) == 1 and e3[0]["data"]["phase"] == "retrieve"


def test_self_audit_with_empty_history_emits_nothing():
    evts = delta_to_events({"self_audit": {"audit_history": []}})
    assert evts == []


def test_format_sse_byte_protocol():
    frame = format_sse("audit", {"cycle": 1, "passed": ["a"], "failed": [], "overall_pass": True})
    assert isinstance(frame, bytes)
    text = frame.decode("utf-8")
    assert text.startswith("event: audit\n")
    data_line = text.split("\n", 2)[1]
    assert data_line.startswith("data: ")
    payload = json.loads(data_line[len("data: "):])
    assert payload["cycle"] == 1
    assert payload["overall_pass"] is True
    assert text.endswith("\n\n")


def test_format_sse_preserves_chinese():
    frame = format_sse("phase", {"phase": "draft", "message": "正在起草教案…"})
    text = frame.decode("utf-8")
    assert "正在起草教案" in text
    assert "\\u" not in text


def test_format_sse_done_event():
    payload = {
        "success": True,
        "lesson": {"html": "<p>hi</p>", "caseRefs": [{"id": "obj-001", "name": "obj-001"}]},
        "auditCycles": [{"cycle": 1, "passed": ["教学目标"], "failed": [], "overall_pass": True}],
    }
    frame = format_sse("done", payload)
    text = frame.decode("utf-8")
    obj = json.loads(text.split("data: ", 1)[1].rsplit("\n\n", 1)[0])
    assert obj["success"] is True
    assert obj["lesson"]["caseRefs"][0]["id"] == "obj-001"