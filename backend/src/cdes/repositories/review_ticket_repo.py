"""ReviewTicketRepository：人工复核工单数据访问。"""

from __future__ import annotations

import json
import uuid
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from cdes.models.diagnosis import Diagnosis
from cdes.models.lesson import Lesson
from cdes.models.review_ticket import ReviewTicket


def _new_ticket_id() -> str:
    return "REV-" + uuid.uuid4().hex[:8].upper()


class ReviewTicketRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        *,
        dispute_points: list[str],
        diagnosis_public_id: str | None = None,
        lesson_public_id: str | None = None,
    ) -> ReviewTicket:
        diagnosis_id: Optional[int] = None
        lesson_id: Optional[int] = None

        if diagnosis_public_id:
            d = self.db.execute(
                select(Diagnosis).where(Diagnosis.public_id == diagnosis_public_id)
            ).scalar_one_or_none()
            if d is not None:
                diagnosis_id = d.id

        if lesson_public_id:
            l = self.db.execute(
                select(Lesson).where(Lesson.public_id == lesson_public_id)
            ).scalar_one_or_none()
            if l is not None:
                lesson_id = l.id

        ticket = ReviewTicket(
            ticket_id=_new_ticket_id(),
            dispute_points_json=json.dumps(dispute_points, ensure_ascii=False),
            diagnosis_id=diagnosis_id,
            lesson_id=lesson_id,
            status="pending",
        )
        self.db.add(ticket)
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def get_by_ticket_id(self, ticket_id: str) -> ReviewTicket | None:
        stmt = select(ReviewTicket).where(ReviewTicket.ticket_id == ticket_id)
        return self.db.execute(stmt).scalar_one_or_none()
