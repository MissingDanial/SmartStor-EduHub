"""HTTP 中间件。

- RequestIDMiddleware: 注入/回传 X-Request-ID，挂到 ContextVar
- AccessLogMiddleware: 记录 method/path/status/duration
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from cdes.core.config import Settings
from cdes.core.logging import get_logger, set_request_id

log = get_logger("http")


class RequestIDMiddleware(BaseHTTPMiddleware):
    """给每个请求分配或继承 X-Request-ID，挂在 contextvar 上。"""

    HEADER = "X-Request-ID"

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        rid = request.headers.get(self.HEADER) or uuid.uuid4().hex[:12]
        set_request_id(rid)
        request.state.request_id = rid
        response = await call_next(request)
        response.headers[self.HEADER] = rid
        return response


class AccessLogMiddleware(BaseHTTPMiddleware):
    """结构化访问日志。"""

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        start = time.perf_counter()
        # 不记录 /metrics 噪声
        if request.url.path == "/metrics":
            return await call_next(request)

        try:
            response = await call_next(request)
            status = response.status_code
            return response
        except Exception as exc:
            status = 500
            log.exception("http.exception", path=request.url.path, error=str(exc))
            raise
        finally:
            duration_ms = (time.perf_counter() - start) * 1000
            log.info(
                "http.request",
                method=request.method,
                path=request.url.path,
                status=status,
                duration_ms=round(duration_ms, 2),
            )


def install_middlewares(app: FastAPI, _settings: Settings) -> None:
    """按从外到内顺序注册：RequestID → AccessLog。"""
    app.add_middleware(AccessLogMiddleware)
    app.add_middleware(RequestIDMiddleware)
