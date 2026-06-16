"""LessonRepository：教案数据访问。"""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from cdes.models.lesson import Lesson


def _new_public_id() -> str:
    return "LES-" + uuid.uuid4().hex[:12].upper()


class LessonRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        *,
        course_name: str,
        hours: str,
        desc: str,
        syllabus_text: str,
        html: str,
        design_rationale: str,
        case_refs: list[dict[str, Any]],
        audit_cycles: list[dict[str, Any]],
        rag_options: dict[str, Any],
    ) -> Lesson:
        lesson = Lesson(
            public_id=_new_public_id(),
            course_name=course_name,
            hours=hours,
            desc=desc,
            syllabus_text=syllabus_text,
            html=html,
            design_rationale=design_rationale,
            case_refs_json=json.dumps(case_refs, ensure_ascii=False),
            audit_cycles_json=json.dumps(audit_cycles, ensure_ascii=False),
            rag_options_json=json.dumps(rag_options, ensure_ascii=False),
        )
        self.db.add(lesson)
        self.db.commit()
        self.db.refresh(lesson)
        return lesson

    def get_by_public_id(self, public_id: str) -> Lesson | None:
        stmt = select(Lesson).where(Lesson.public_id == public_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def list_recent(self, limit: int = 20) -> list[Lesson]:
        stmt = select(Lesson).order_by(Lesson.created_at.desc()).limit(limit)
        return list(self.db.execute(stmt).scalars().all())
