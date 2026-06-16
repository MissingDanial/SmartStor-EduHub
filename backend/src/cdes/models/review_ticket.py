"""ReviewTicket 人工复核工单 ORM。"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from cdes.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from cdes.models.lesson import Lesson  # noqa: F401
    from cdes.models.diagnosis import Diagnosis  # noqa: F401


class ReviewTicket(Base, TimestampMixin):
    """人工复核工单。可关联到 Lesson 或 Diagnosis。"""

    __tablename__ = "review_tickets"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)

    # 关联：可空，二选一或都为空
    diagnosis_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("diagnoses.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    lesson_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("lessons.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    dispute_points_json: Mapped[str] = mapped_column(Text, default="[]")
    resolution_note: Mapped[str] = mapped_column(Text, default="")

    diagnosis: Mapped[Optional["Diagnosis"]] = relationship(back_populates="tickets")
    lesson: Mapped[Optional["Lesson"]] = relationship(back_populates="tickets")
