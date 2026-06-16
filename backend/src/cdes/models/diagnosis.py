"""Diagnosis 六维诊断 ORM。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from cdes.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from cdes.models.review_ticket import ReviewTicket  # noqa: F401


class Diagnosis(Base, TimestampMixin):
    """六维诊断记录。dimensions_json 存 6 个维度的评估结果。"""

    __tablename__ = "diagnoses"

    id: Mapped[int] = mapped_column(primary_key=True)
    public_id: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    doc_content: Mapped[str] = mapped_column(Text, default="")
    dimensions_json: Mapped[str] = mapped_column(Text, default="[]")
    source: Mapped[str] = mapped_column(String(20), default="api")  # api / manual

    # 1:N → ReviewTicket
    tickets: Mapped[list["ReviewTicket"]] = relationship(
        back_populates="diagnosis",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
