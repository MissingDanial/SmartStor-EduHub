"""ReviewService：人工复核工单。"""

from __future__ import annotations

from cdes.repositories.review_ticket_repo import ReviewTicketRepository
from cdes.schemas.review import ManualReviewReq, ManualReviewResp


class ReviewService:
    def __init__(self, db) -> None:
        self.db = db
        self.repo = ReviewTicketRepository(db)

    def request_review(self, req: ManualReviewReq) -> ManualReviewResp:
        ticket = self.repo.create(
            dispute_points=req.disputePoints,
            diagnosis_public_id=req.diagnosisId or None,
            lesson_public_id=req.lessonId,
        )
        return ManualReviewResp(
            success=True,
            ticketId=ticket.ticket_id,
            status=ticket.status,  # type: ignore[arg-type]
            message="已提交人工复核请求，专家将在24h内反馈",
        )
