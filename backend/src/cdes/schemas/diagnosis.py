"""六维诊断 Pydantic Schema。"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class SixDimReq(BaseModel):
    """POST /api/diagnose/six-dim 请求体。"""

    docContent: str = ""
    diagnosisId: str | None = None

    model_config = ConfigDict(extra="ignore")


class EvidenceRef(BaseModel):
    """诊断证据引用。"""

    id: str = ""
    category: str = ""
    title: str = ""
    source: str = ""
    content: str = ""
    score: float = 0.0


class BenchmarkCase(BaseModel):
    """对标案例。"""

    name: str = ""
    award: str = ""
    points: list[str] = Field(default_factory=list)


class DimensionOut(BaseModel):
    name: str
    level: str
    reason: str
    case: str = ""
    suggestions: list[str] = Field(default_factory=list)
    evidenceRefs: list[EvidenceRef] = Field(default_factory=list)
    benchmarkCase: BenchmarkCase | None = None
    riskTips: list[str] = Field(default_factory=list)


class SixDimResp(BaseModel):
    """POST /api/diagnose/six-dim 响应体。"""

    success: bool = True
    dimensions: list[DimensionOut]
    diagnosisId: str | None = None
    request_id: str | None = None
