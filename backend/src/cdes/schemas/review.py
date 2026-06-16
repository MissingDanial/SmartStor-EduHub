"""人工复核 Pydantic Schema。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ManualReviewReq(BaseModel):
    """POST /api/manual-review/request 请求体。"""

    diagnosisId: str = ""
    lessonId: str | None = None
    disputePoints: list[str] = Field(min_length=1)

    model_config = ConfigDict(extra="ignore")


class ManualReviewResp(BaseModel):
    """POST /api/manual-review/request 响应体。"""

    success: bool = True
    ticketId: str
    status: Literal["pending", "in_progress", "resolved", "rejected"] = "pending"
    message: str
    request_id: str | None = None
