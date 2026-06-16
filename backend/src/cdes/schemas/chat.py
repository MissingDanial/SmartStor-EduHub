"""苏格拉底对话 Pydantic Schema。"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ChatMessageIn(BaseModel):
    """对话历史中的一条（前端 context 数组的元素）。"""

    role: str
    content: str


class SocraticReq(BaseModel):
    """POST /api/chat/socratic 请求体。"""

    message: str = Field(min_length=1)
    context: list[dict[str, Any]] = Field(default_factory=list)
    sessionId: str | None = None  # 可选；不传则后端生成
    lessonId: str | None = None
    diagnosisId: str | None = None
    reviewTicketId: str | None = None

    model_config = ConfigDict(extra="ignore")


class SocraticResp(BaseModel):
    """POST /api/chat/socratic 响应体。"""

    success: bool = True
    reply: str
    references: list[dict[str, Any]] = Field(default_factory=list)
    sessionId: str | None = None
    lessonId: str | None = None
    diagnosisId: str | None = None
    reviewTicketId: str | None = None
    boundIds: dict[str, str] = Field(default_factory=dict)
    request_id: str | None = None
