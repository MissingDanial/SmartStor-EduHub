"""Repository 单测。"""

from __future__ import annotations

import json

import pytest

from cdes.repositories.chat_message_repo import ChatMessageRepository
from cdes.repositories.diagnosis_repo import DiagnosisRepository
from cdes.repositories.lesson_repo import LessonRepository
from cdes.repositories.review_ticket_repo import ReviewTicketRepository


def test_lesson_repo_crud(db):
    repo = LessonRepository(db)
    lesson = repo.create(
        course_name="测试课程",
        hours="32",
        desc="desc",
        syllabus_text="syll",
        html="<p>html</p>",
        design_rationale="r",
        case_refs=[{"name": "x", "award": "y", "points": []}],
        audit_cycles=[],
        rag_options={"enhanced": True},
    )
    assert lesson.public_id.startswith("LES-")
    assert json.loads(lesson.case_refs_json)[0]["name"] == "x"

    fetched = repo.get_by_public_id(lesson.public_id)
    assert fetched is not None
    assert fetched.course_name == "测试课程"

    listed = repo.list_recent(limit=10)
    assert len(listed) == 1


def test_diagnosis_repo_crud(db):
    repo = DiagnosisRepository(db)
    d = repo.create(doc_content="content", dimensions=[{"name": "教学目标", "level": "A"}])
    assert d.public_id.startswith("DIA-")
    f = repo.get_by_public_id(d.public_id)
    assert f is not None
    assert json.loads(f.dimensions_json)[0]["level"] == "A"


def test_review_ticket_repo_with_diagnosis(db):
    d_repo = DiagnosisRepository(db)
    d = d_repo.create(doc_content="x", dimensions=[])
    t_repo = ReviewTicketRepository(db)
    t = t_repo.create(
        dispute_points=["维度1评估不准"],
        diagnosis_public_id=d.public_id,
    )
    assert t.ticket_id.startswith("REV-")
    assert t.diagnosis_id == d.id
    assert json.loads(t.dispute_points_json)[0] == "维度1评估不准"


def test_review_ticket_repo_unknown_ids(db):
    t_repo = ReviewTicketRepository(db)
    t = t_repo.create(dispute_points=["p"], diagnosis_public_id="DIA-NOTEXIST")
    assert t.diagnosis_id is None
    assert t.status == "pending"


def test_chat_message_repo(db):
    repo = ChatMessageRepository(db)
    repo.append(session_id="s1", role="user", content="hi")
    repo.append(session_id="s1", role="assistant", content="hello", references=[{"name": "r"}])
    msgs = repo.list_by_session("s1")
    assert len(msgs) == 2
    assert msgs[0].role == "user"
    assert msgs[1].role == "assistant"
    assert json.loads(msgs[1].references_json)[0]["name"] == "r"
