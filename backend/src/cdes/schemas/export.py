"""教案导出 Pydantic Schema。"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ExportReq(BaseModel):
    """POST /api/export/lesson 请求体。"""

    html: str = Field(min_length=1)

    model_config = ConfigDict(extra="ignore")
