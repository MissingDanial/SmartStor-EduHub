"""统一错误处理。

- AppError: 业务错误（含 code / status_code / details）
- ErrorCode: 错误码枚举
- install_error_handlers: 注册到 FastAPI（AppError / RequestValidationError / 兜底 Exception）
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from cdes.core.logging import get_logger, get_request_id

log = get_logger("errors")


class ErrorCode(str, Enum):
    """业务错误码。"""

    VALIDATION_ERROR = "VALIDATION_ERROR"
    NOT_FOUND = "NOT_FOUND"
    PARSE_FAILED = "PARSE_FAILED"
    LLM_ERROR = "LLM_ERROR"
    INTERNAL = "INTERNAL"
    UPLOAD_TOO_LARGE = "UPLOAD_TOO_LARGE"
    UNSUPPORTED_FORMAT = "UNSUPPORTED_FORMAT"


class AppError(Exception):
    """业务异常。

    Examples:
        >>> raise AppError(ErrorCode.NOT_FOUND, "lesson not found", status_code=404)
    """

    def __init__(
        self,
        code: ErrorCode | str,
        message: str,
        *,
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        if isinstance(code, ErrorCode):
            code = code.value
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(message)


def _error_response(
    *,
    code: str,
    message: str,
    status_code: int,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    body = {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "request_id": get_request_id(),
            "details": details or {},
        },
    }
    # 用 jsonable_encoder 避免 details 里出现 ValueError 等不可序列化对象
    safe_body = jsonable_encoder(body)
    resp = JSONResponse(status_code=status_code, content=safe_body)
    resp.headers["X-Request-ID"] = get_request_id()
    return resp


def _sanitize_validation_errors(errors: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """把 Pydantic 2.x errors() 里的 ctx / input 等不可序列化值剥掉。"""
    safe: list[dict[str, Any]] = []
    for e in errors:
        clean = {k: v for k, v in e.items() if k not in ("ctx",)}
        # input 可能含 UploadFile 等不可序列化对象
        if "input" in clean:
            try:
                jsonable_encoder(clean["input"])
            except Exception:
                clean["input"] = str(type(clean.get("input")).__name__)
        safe.append(clean)
    return safe


def install_error_handlers(app: FastAPI) -> None:
    """注册全局错误 handler。"""

    @app.exception_handler(AppError)
    async def _app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        log.warning(
            "app.error",
            code=exc.code,
            message=exc.message,
            status=exc.status_code,
        )
        return _error_response(
            code=exc.code,
            message=exc.message,
            status_code=exc.status_code,
            details=exc.details,
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_handler(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Pydantic 2.x 的 errors() 里 ctx / input 可能含 ValueError / UploadFile
        details = {"errors": _sanitize_validation_errors(exc.errors())}
        return _error_response(
            code=ErrorCode.VALIDATION_ERROR.value,
            message="Request validation failed",
            status_code=422,
            details=details,
        )

    @app.exception_handler(Exception)
    async def _unhandled_handler(_: Request, exc: Exception) -> JSONResponse:
        log.error("app.unhandled", error=str(exc), exc_info=True)
        return _error_response(
            code=ErrorCode.INTERNAL.value,
            message="Internal server error",
            status_code=500,
        )

    @app.exception_handler(404)
    async def _not_found_handler(_: Request, exc: Exception) -> JSONResponse:
        return _error_response(
            code=ErrorCode.NOT_FOUND.value,
            message="Resource not found",
            status_code=404,
        )

    @app.exception_handler(405)
    async def _method_not_allowed_handler(_: Request, exc: Exception) -> JSONResponse:
        return _error_response(
            code=ErrorCode.NOT_FOUND.value,
            message="Method not allowed",
            status_code=405,
        )
