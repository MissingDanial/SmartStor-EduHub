"""结构化日志（structlog + JSON renderer + request_id contextvar）。

每条日志自动带：timestamp、level、request_id、component。
"""

from __future__ import annotations

import logging
import sys
from contextvars import ContextVar

import structlog

# ContextVar: 用于在请求/任务链路里传递 request_id
request_id_var: ContextVar[str] = ContextVar("request_id", default="-")


def get_request_id() -> str:
    return request_id_var.get()


def set_request_id(rid: str) -> None:
    request_id_var.set(rid)


def configure_logging(level: str = "INFO", *, json_output: bool = True) -> None:
    """初始化 structlog + stdlib logging。

    - json_output=True  → 测试/生产用 JSON 行
    - json_output=False → 开发可读
    """
    log_level = getattr(logging, level.upper(), logging.INFO)

    # 共享 processors
    shared_processors: list = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    if json_output:
        renderer: structlog.types.Processor = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer(colors=True)

    structlog.configure(
        processors=[
            *shared_processors,
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=True,
    )

    # 让 stdlib logging 也走 structlog 渲染器（uvicorn / sqlalchemy 用）
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
        force=True,
    )


def get_logger(name: str = "cdes") -> structlog.stdlib.BoundLogger:
    """获取绑定 component 字段的 logger。"""
    return structlog.get_logger(name).bind(component=name)
