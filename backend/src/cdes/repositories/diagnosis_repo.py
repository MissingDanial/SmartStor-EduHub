"""DiagnosisRepository：六维诊断数据访问。"""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from cdes.models.diagnosis import Diagnosis


def _new_public_id() -> str:
    return "DIA-" + uuid.uuid4().hex[:12].upper()


class DiagnosisRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        *,
        doc_content: str,
        dimensions: list[dict[str, Any]],
        source: str = "api",
    ) -> Diagnosis:
        d = Diagnosis(
            public_id=_new_public_id(),
            doc_content=doc_content,
            dimensions_json=json.dumps(dimensions, ensure_ascii=False),
            source=source,
        )
        self.db.add(d)
        self.db.commit()
        self.db.refresh(d)
        return d

    def get_by_public_id(self, public_id: str) -> Diagnosis | None:
        stmt = select(Diagnosis).where(Diagnosis.public_id == public_id)
        return self.db.execute(stmt).scalar_one_or_none()
