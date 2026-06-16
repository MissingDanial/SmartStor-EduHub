"""Prometheus 指标。"""

from __future__ import annotations

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
)

# 用默认 registry（也可以新建独立 registry 避免被默认污染）
REGISTRY: CollectorRegistry = CollectorRegistry(auto_describe=True)

# HTTP 请求计数（按 route + method + status）
http_requests_total = Counter(
    "cdes_http_requests_total",
    "Total HTTP requests",
    ["method", "route", "status"],
    registry=REGISTRY,
)

# HTTP 请求耗时
http_request_duration_seconds = Histogram(
    "cdes_http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "route"],
    registry=REGISTRY,
)

# LLM 调用次数
llm_invocations_total = Counter(
    "cdes_llm_invocations_total",
    "Total LLM invocations",
    ["provider", "model", "node", "outcome"],
    registry=REGISTRY,
)

# LLM 调用耗时
llm_latency_seconds = Histogram(
    "cdes_llm_latency_seconds",
    "LLM invocation latency in seconds",
    ["provider", "node"],
    registry=REGISTRY,
)

# 工作流循环计数
workflow_cycles_total = Counter(
    "cdes_workflow_cycles_total",
    "LangGraph audit cycle outcomes",
    ["node", "outcome"],
    registry=REGISTRY,
)


def metrics_response() -> tuple[bytes, dict[str, str]]:
    """/metrics 端点响应：(body, headers)。"""
    return generate_latest(REGISTRY), {"Content-Type": CONTENT_TYPE_LATEST}


__all__ = [
    "http_requests_total",
    "http_request_duration_seconds",
    "llm_invocations_total",
    "llm_latency_seconds",
    "workflow_cycles_total",
    "metrics_response",
    "REGISTRY",
]
