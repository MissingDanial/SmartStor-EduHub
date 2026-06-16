"""Lesson 教案 ORM。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from cdes.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from cdes.models.review_ticket import ReviewTicket  # noqa: F401


class Lesson(Base, TimestampMixin):
    """教案主表。html 存渲染后的 HTML 字符串，case_refs/audit_cycles/rag_options 用 JSON 字符串。"""

    __tablename__ = "lessons"

    id: Mapped[int] = mapped_column(primary_key=True)
    public_id: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    course_name: Mapped[str] = mapped_column(String(200), index=True)
    hours: Mapped[str] = mapped_column(String(20), default="32")
    desc: Mapped[str] = mapped_column(Text, default="")
    syllabus_text: Mapped[str] = mapped_column(Text, default="")

    html: Mapped[str] = mapped_column(Text, default="")
    design_rationale: Mapped[str] = mapped_column(Text, default="")
    case_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    audit_cycles_json: Mapped[str] = mapped_column(Text, default="[]")
    rag_options_json: Mapped[str] = mapped_column(Text, default="{}")

    # 1:N → ReviewTicket
    tickets: Mapped[list["ReviewTicket"]] = relationship(
        back_populates="lesson",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
