"""LLM Provider 单测（mock 完整覆盖；Anthropic 仅做构造与错误分支）。"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from cdes.core.errors import AppError
from cdes.rag.llm.anthropic_provider import AnthropicProvider
from cdes.rag.llm.factory import get_llm_provider
from cdes.rag.llm.mock_provider import MockProvider
from cdes.schemas.diagnosis import SixDimResp
from cdes.schemas.lesson import AuditLLMResult, DraftLLMResult


def test_mock_provider_draft():
    p = MockProvider()
    out = p.invoke_json(system="s", user="课程：测试", schema=DraftLLMResult)
    assert isinstance(out, DraftLLMResult)
    assert "课程导入" in out.html


def test_mock_provider_audit_3_cycles():
    p = MockProvider()
    r1 = p.invoke_json(system="s", user="cycle=1", schema=AuditLLMResult)
    assert not r1.overall_pass
    assert "教学目标" in r1.failed
    r2 = p.invoke_json(system="s", user="cycle=2", schema=AuditLLMResult)
    assert not r2.overall_pass
    assert len(r2.failed) < len(r1.failed)
    r3 = p.invoke_json(system="s", user="cycle=3", schema=AuditLLMResult)
    assert r3.overall_pass
    assert r3.failed == []


def test_factory_returns_mock():
    p = get_llm_provider()
    assert isinstance(p, MockProvider)


def test_anthropic_provider_no_key_raises():
    with pytest.raises(AppError) as ei:
        AnthropicProvider(api_key="")
    assert "API_KEY" in str(ei.value.message)


def test_anthropic_invoke_text_with_mock_client():
    """通过 mock SDK 客户端验证 invoke() 解析 content。"""
    fake_block = MagicMock()
    fake_block.type = "text"
    fake_block.text = "hello"
    fake_resp = MagicMock()
    fake_resp.content = [fake_block]

    fake_client = MagicMock()
    fake_client.messages.create.return_value = fake_resp

    with patch("anthropic.Anthropic", return_value=fake_client):
        p = AnthropicProvider(api_key="test-key", model="claude-sonnet-4-6")
        # 替换 _client（mock 已生效，但保险起见显式覆盖）
        p._client = fake_client
        out = p.invoke(system="sys", user="usr")
    assert out == "hello"
    fake_client.messages.create.assert_called_once()


def test_anthropic_invoke_network_error_translates_to_app_error():
    """SDK 抛异常时，我们的包装应该转成 AppError(LLM_ERROR)。"""
    fake_client = MagicMock()
    fake_client.messages.create.side_effect = Exception("network down")

    with patch("anthropic.Anthropic", return_value=fake_client):
        p = AnthropicProvider(api_key="test-key", model="claude-sonnet-4-6", max_retries=0)
        p._client = fake_client
        with pytest.raises(AppError) as ei:
            p.invoke(system="sys", user="usr")
    assert ei.value.status_code == 502
    assert "LLM_ERROR" in ei.value.code or "Anthropic" in ei.value.message


def test_anthropic_invoke_json_repairs_markdown_text_output():
    bad_block = MagicMock()
    bad_block.type = "text"
    bad_block.text = "```html\n<h1>不是 JSON</h1>\n```"
    bad_resp = MagicMock()
    bad_resp.content = [bad_block]
    bad_resp.stop_reason = "end_turn"

    good_payload = {"html": "<h1>教案</h1>", "design_rationale": "结构化修复", "modules": []}
    good_block = MagicMock()
    good_block.type = "tool_use"
    good_block.input = good_payload
    good_resp = MagicMock()
    good_resp.content = [good_block]
    good_resp.stop_reason = "tool_use"

    fake_client = MagicMock()
    fake_client.messages.create.side_effect = [bad_resp, good_resp]

    with patch("anthropic.Anthropic", return_value=fake_client):
        p = AnthropicProvider(api_key="test-key", model="claude-sonnet-4-6")
        p._client = fake_client
        out = p.invoke_json(system="sys", user="usr", schema=DraftLLMResult)

    assert isinstance(out, DraftLLMResult)
    assert out.design_rationale == "结构化修复"
    assert fake_client.messages.create.call_count == 2
    repair_call = fake_client.messages.create.call_args_list[1]
    assert "JSON 修复器" in repair_call.kwargs["system"]


def test_anthropic_invoke_json_for_diagnosis_schema():
    payload = {
        "success": True,
        "dimensions": [
            {
                "name": "教学目标",
                "level": "A",
                "reason": "目标明确",
                "case": "案例",
                "suggestions": ["补充可测指标"],
                "evidenceRefs": [
                    {
                        "id": "obj-001",
                        "category": "教学目标",
                        "title": "目标示例",
                        "source": "教创赛案例",
                        "content": "完整内容",
                        "score": 0.88,
                    }
                ],
                "benchmarkCase": {
                    "name": "华南理工《电路原理》",
                    "award": "教创赛国一(2021)",
                    "points": ["三维目标对应"],
                },
                "riskTips": ["目标粒度偏粗"],
            }
        ],
        "diagnosisId": "DIA-TEST",
    }
    fake_block = MagicMock()
    fake_block.type = "tool_use"
    fake_block.input = payload
    fake_resp = MagicMock()
    fake_resp.content = [fake_block]
    fake_client = MagicMock()
    fake_client.messages.create.return_value = fake_resp

    with patch("anthropic.Anthropic", return_value=fake_client):
        p = AnthropicProvider(api_key="test-key", model="claude-sonnet-4-6")
        p._client = fake_client
        out = p.invoke_json(system="sys", user="usr", schema=SixDimResp)
    assert isinstance(out, SixDimResp)
    assert out.dimensions[0].benchmarkCase is not None
    assert out.dimensions[0].evidenceRefs[0].id == "obj-001"


def test_mock_provider_diagnosis_schema():
    p = MockProvider()
    out = p.invoke_json(system="s", user="doc", schema=SixDimResp)
    assert isinstance(out, SixDimResp)
    assert len(out.dimensions) == 6
    assert out.dimensions[0].evidenceRefs == []

