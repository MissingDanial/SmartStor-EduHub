"""通用 Pydantic Schema：ApiResponse[T] / ErrorResponse / Page[T]。"""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """统一成功响应（目前各接口不强求嵌套，request_id 由中间件注入响应头）。"""

    success: bool = True
    data: T | None = None
    request_id: str | None = None

    model_config = ConfigDict(extra="ignore")


class ErrorPayload(BaseModel):
    code: str
    message: str
    request_id: str | None = None
    details: dict = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    success: bool = False
    error: ErrorPayload


class Page(BaseModel, Generic[T]):
    """分页响应（预留）。"""

    items: list[T]
    total: int
    page: int = 1
    size: int = 20
